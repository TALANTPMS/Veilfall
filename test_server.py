"""Tests run in temporary databases. No wallet, RPC or production database is used."""
import json
import random
import tempfile
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

if __package__:
    from . import server as srv
    from . import demo
else:
    import server as srv
    import demo


class Clock:
    ms = 100000

    def __call__(self):
        return self.ms / 1000

    def turns(self, n):
        self.ms += n * srv.TURN_MS


class Draws:
    def __init__(self, *samples):
        self.samples = iter(samples)
        self.n = 0

    def random(self):
        self.n += 1
        return next(self.samples, 0.9)


class EngineTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "test.db"
        self.clock = Clock()
        self.draws = Draws()
        self.game = srv.Game(self.path, self.clock, self.draws)
        self.token = self.game.login("Охотник")["token"]

    def tearDown(self):
        self.game.close()
        self.tmp.cleanup()

    def action(self, command, token=None, **params):
        return self.game.action(token or self.token, dict(action=command, **params))

    def state(self, token=None):
        return self.game.state(token or self.token)

    def give(self, variant, tier=0):
        with self.game._transaction():
            slot = srv.EQUIPMENT[variant][0]
            return self.game.db.execute(
                "INSERT INTO items(owner,slot,variant,rarity) VALUES(1,?,?,?)",
                (slot, variant, tier)).lastrowid

    def test_equip_best_is_automatic_scoped_and_idempotent(self):
        self.action("farm", active=False)
        tie_old, tie_worn = self.give(0), self.give(0)
        weaker_head = self.give(3)
        better_head = self.give(3, 1)
        shield = self.give(1, 1)
        listed_sword = self.give(0, 7)
        self.action("equip", item=tie_worn)
        listing = self.action("sell", item=listed_sword, price=srv.COSTS[7])
        listed = next(lot for lot in listing["market"] if lot["mine"])
        other = self.game.login("Teammate")["token"]
        other_id = self.state(other)["me"]["id"]
        other_sword = self.game.db.execute(
            "INSERT INTO items(owner,slot,variant,rarity) VALUES(?,'weapon',0,7)", (other_id,)).lastrowid

        hp = self.state()["battle"]["heroes"][0]["hp"]
        result = self.action("equipBest", item=other_sword)
        self.assertEqual(result["equippedBestCount"], 2)
        self.assertEqual({i["id"] for i in result["items"] if i["equipped"]},
                         {tie_worn, better_head, shield})
        self.assertTrue(all(not i["equipped"] for i in result["items"] if i["id"] in (tie_old, weaker_head, listed_sword)))
        self.assertIn(listed, result["market"])
        self.assertFalse(self.state(other)["items"][0]["equipped"])
        self.assertEqual(result["battle"]["heroes"][0]["hp"], hp)
        self.assertGreater(result["battle"]["heroes"][0]["maxHp"], hp)
        self.assertEqual(result["battle"]["heroes"][0]["shield"], result["me"]["maxHp"] // 3)
        self.assertEqual(self.action("equipBest")["equippedBestCount"], 0)
        self.assertEqual(self.state()["items"], result["items"])

    def test_equip_best_counts_stats_and_upgrades_not_just_rarity(self):
        self.action("farm", active=False)
        rare_dagger = self.give(2, 2)
        uncommon_shield = self.give(1, 1)
        self.action("equip", item=rare_dagger)
        self.game.db.execute("UPDATE items SET upgrade=5 WHERE id=?", (uncommon_shield,))
        result = self.action("equipBest")
        self.assertEqual(result["equippedBestCount"], 1)
        self.assertEqual([it["id"] for it in result["items"] if it["equipped"]], [uncommon_shield])

    def test_privacy_and_identity(self):
        with self.assertRaises(srv.GameError):
            self.game.login("охотник")
        with self.assertRaises(srv.GameError) as ctx:
            self.state("Охотник")
        self.assertEqual(401, ctx.exception.status)
        public = json.dumps(self.state())
        self.assertNotIn(self.token, public)
        self.assertNotIn(srv.digest(self.token), public)
        self.assertEqual(self.state()["me"]["zats"], 0)
        self.assertEqual(self.state()["items"], [])

    def test_public_qa_filter_requires_creation_evidence(self):
        entries = (
            ("PreviewQA123456", 1797758049000, True),
            ("ReviveQA123456", 1797760191585, True),
            ("TestnetQA123456", 1797762113831, True),
            ("PreviewQA234567", 1797758041000, False),
            ("ReviveQA234567", 1797760199585, False),
            ("TestnetQA12345", 1797762113831, False),
            ("previewqa345678", 1797758049000, False),
            ("PartyQA123456", 1797758049000, False),
            ("BalanceQA123456", 1797758049000, False),
            ("Normal player", 1797758049000, False),
            ("PreviewQA456789", 1797758040000, False),
            ("ReviveQA456789", 1797760191585, False),
        )
        tokens = {}
        for name, created, _ in entries:
            self.clock.ms = created
            login = self.game.login(name)
            tokens[name] = login["token"]
            pid = login["state"]["me"]["id"]
            if name == "PreviewQA456789":
                self.game._event(pid, 1797758049000, "info", srv.HUNT_STARTED)
            if name == "ReviveQA456789":
                self.game.db.execute("DELETE FROM events WHERE player=?", (pid,))
                self.game._event(pid, created, "hit", "Not a creation event")
            self.game.db.execute("INSERT INTO feed(name,item,rarity,at) VALUES(?,?,0,?)",
                                 (name, "Fixture", created))
        view = self.state(tokens["Normal player"])
        expected = {name for name, _, hidden in entries if not hidden}
        self.assertEqual({row["name"] for row in view["feed"]}, expected)
        for board in view["ranks"].values():
            self.assertEqual({row["name"] for row in board}, expected | {self.state()["me"]["name"]})
        self.assertEqual(self.state(tokens["TestnetQA123456"])["me"]["name"], "TestnetQA123456")
        self.assertEqual(len(self.game._all("SELECT * FROM feed WHERE item='Fixture'")), len(entries))
        self.assertEqual(len(self.game._all("SELECT id FROM players WHERE id>0")), len(entries) + 1)

    def test_first_fight_and_closure(self):
        self.clock.turns(1)
        first = self.state()["battle"]
        self.assertEqual("slug", first["enemies"][0]["type"])
        self.assertEqual("e0", first["turn"])
        self.assertIn("кулаком", first["last"]["text"])
        [hit] = first["last"]["hits"]
        self.assertEqual(hit["target"], "e0")
        self.assertLessEqual(11, hit["damage"])
        self.assertLessEqual(hit["damage"], 13)
        self.clock.turns(4)
        self.game.close()
        self.game = srv.Game(self.path, self.clock, self.draws)
        won = self.state()
        self.assertEqual(won["battle"]["outcome"], "win")
        self.assertEqual(won["battle"]["enemies"][0]["hp"], 0)
        self.assertEqual(won["me"]["coins"], 6)
        self.assertEqual(won["me"]["wins"], 1)
        self.assertEqual(len(won["feed"]), 1)
        self.assertEqual(won["me"]["opened"], 1)
        for _ in range(10):
            self.game.tick()
            self.assertEqual(won, self.state())
        self.clock.turns(1)
        self.game.tick()
        next_battle = self.state()["battle"]
        self.assertEqual(next_battle["number"], 2)
        self.assertEqual(next_battle["turn"], "p1")
        self.assertIn(next_battle["enemies"][0]["hp"], range(31, 34))

    def test_partial_pause_restart(self):
        self.clock.ms += 11999
        paused = self.action("farm", active=False)
        self.assertEqual(1, paused["battle"]["remaining"])
        self.assertEqual(11, paused["me"]["seconds"])
        self.clock.ms += 7 * 86400000
        self.game.tick()
        # The shared shop rotates even when this room is paused.
        resumed = self.state()
        self.assertNotEqual(paused.pop("market"), resumed.pop("market"))
        self.assertEqual(paused, resumed)
        self.action("farm", active=True)
        self.assertEqual(0, self.state()["me"]["wins"])
        self.clock.ms += 1
        self.assertEqual(1, self.state()["me"]["wins"])
        self.assertEqual(12, self.state()["me"]["seconds"])

    def test_catchup_batches_once(self):
        self.clock.turns(2 * srv.BATCH + 3)
        self.assertTrue(self.state()["battle"]["catchingUp"])
        self.assertTrue(self.state()["battle"]["catchingUp"])
        settled = self.state()
        self.assertFalse(settled["battle"]["catchingUp"])
        self.assertEqual(settled, self.state())
        self.assertEqual(settled["me"]["wins"] + 1, self.draws.n)  # One guaranteed variant.
        self.assertEqual(settled["me"]["wins"], settled["me"]["opened"])
        self.assertEqual(settled["me"]["wins"] * 6, settled["me"]["coins"])
        self.assertEqual(len(settled["items"]), 1)
        self.assertEqual(len(settled["feed"]), 1)

    def test_simultaneous_reconnect_after_offline_victory(self):
        self.clock.turns(5)
        gate = threading.Barrier(3)
        def reconnect(_):
            game = srv.Game(self.path, self.clock, Draws(0, 0))
            try:
                gate.wait(timeout=5)
                return game.state(self.token)
            finally:
                game.close()
        with ThreadPoolExecutor(3) as pool:
            states = list(pool.map(reconnect, range(3)))
        self.assertEqual(states[0], states[1])
        self.assertEqual(states[1], states[2])
        state = self.state()
        self.assertEqual(state["me"]["wins"], 1)
        self.assertEqual(len(state["items"]), 1)
        self.assertEqual(len(state["feed"]), 1)
        self.assertEqual(len(state["results"]), 1)
        self.assertEqual(state["me"]["coins"], 6)

    def test_different_polling_rates_produce_identical_fights(self):
        other_clock = Clock()
        reference = srv.Game(":memory:", other_clock, Draws())
        self.addCleanup(reference.close)
        other_token = reference.login("Охотник")["token"]
        # No heartbeats in one session, irregular foreground polling in the other.
        for n in range(80):
            delta = 13 + (n * 503) % 7301
            self.clock.ms += delta
            other_clock.ms += delta
            reference.state(other_token)
        self.assertEqual(self.state(), reference.state(other_token))

    def test_preview_starts_unboosted(self):
        game = demo.make_game()
        try:
            self.assertIsInstance(game.rng, random.SystemRandom)
            state = game.login("Новый герой")["state"]
            me, zone, hero = state["me"], state["zones"][0], state["battle"]["heroes"][0]
            self.assertEqual((me["level"], me["coins"], me["zats"], hero["maxHp"]), (1, 0, 0, 54))
            self.assertEqual(state["items"], [])
            self.assertEqual(state["wallet"]["mode"], "offline")
            self.assertTrue(state["season"])
            self.assertEqual((zone["chances"][:2], zone["empty"]), ([7.1, 1.9], 91.0))
        finally:
            game.close()

    def test_drops_boundaries_and_pets(self):
        def sample(zone, rarity, variant):
            self.game.rng = Draws(rarity, variant)
            with self.game._transaction() as now:
                p = self.game._auth(self.token)
                self.game._drop(p, zone, now)
        sample(1, 0.09, 0.999)
        self.assertFalse(self.state()["items"])
        sample(1, 0.071, 0.999)
        item = self.state()["items"][0]
        self.assertEqual((item["kind"], item["rarity"]), ("decor", 1))
        sample(1, 0.070999, 0)
        self.assertEqual(0, self.state()["items"][0]["rarity"])
        sample(3, 0.098, 0.995)
        sample(3, 0.098, 0.999)
        pets = self.state()["items"][:2]
        self.assertEqual([p["kind"] for p in pets], ["hound", "hawk"])
        self.assertEqual(pets[0]["rarity"], 2)
        self.assertEqual(pets[0]["base"], srv.COSTS[2] * 5)
        self.assertEqual(len(self.state()["feed"]), 4)
        last = sum(srv.ZONES[9][2])
        sample(10, (last - 1) / 1_000_000, 0)
        self.assertEqual(self.state()["items"][0]["rarity"], 7)
        self.assertEqual(self.state()["zones"][-1]["empty"], 85)
        self.assertEqual(self.state()["zones"][-1]["chances"][3:], [5.4, 4.3, 3.1, 1.25, .2])
        before = len(self.state()["items"])
        sample(15, .15, 0)
        self.assertEqual(len(self.state()["items"]), before)
        sample(15, .149999, 0)
        self.assertEqual(self.state()["items"][0]["rarity"], 7)
        for zone in self.state()["zones"]:
            self.assertAlmostEqual(sum(zone["chances"]) + zone["empty"], 100)
            self.assertAlmostEqual(zone["petChance"],
                                   sum(zone["chances"]) * (0.005 if zone["id"] > 2 else 0))

    def test_persistent_hp_first_loss_and_exact_revive(self):
        self.clock.turns(5)
        win = self.state()
        hp = win["battle"]["heroes"][0]["hp"]
        self.assertEqual(win["battle"]["outcome"], "win")
        self.assertIn(hp, range(36, 41))
        self.clock.turns(1)
        self.assertEqual(self.state()["battle"]["heroes"][0]["hp"], hp)
        self.clock.turns(14)
        death = self.state()
        b = death["battle"]
        self.assertEqual((b["number"], b["outcome"], b["heroes"][0]["hp"]), (4, "loss", 0))
        self.assertGreater(b["enemies"][0]["hp"], 0)
        self.assertEqual((death["me"]["wins"], death["me"]["losses"]), (3, 1))
        self.assertEqual((death["me"]["xp"], death["me"]["coins"]), (3, 18))
        self.assertEqual(b["reviveRemaining"], 4800)
        self.clock.ms += 4799
        still_down = self.state()["battle"]
        self.assertEqual((still_down["heroes"][0]["hp"], still_down["reviveRemaining"]), (0, 1))
        self.clock.ms += 1
        restored = self.state()["battle"]
        self.assertEqual((restored["number"], restored["heroes"][0]["hp"], restored["reviveRemaining"]),
                         (5, 54, 0))

    def test_party_restart_keeps_existing_health(self):
        self.clock.turns(5)
        hp = self.state()["battle"]["heroes"][0]["hp"]
        second = self.game.login("Party HP")["token"]
        code = self.action("create")["party"]["code"]
        joined = self.action("join", second, code=code)
        self.assertEqual([h["hp"] for h in joined["battle"]["heroes"]], [hp, 54])
        self.clock.turns(3)
        injured = self.state()["battle"]["heroes"]
        solo = self.action("leave")
        self.assertEqual(solo["battle"]["heroes"][0]["hp"], injured[0]["hp"])
        self.assertEqual(self.state(second)["battle"]["heroes"][0]["hp"], injured[1]["hp"])

    def test_starter_unlocks_second_zone_on_fifth_win(self):
        self.clock.turns(32)
        me = self.state()["me"]
        self.assertEqual((me["level"], me["maxZone"], me["nextXp"]), (1, 1, 5))
        self.assertEqual(me["xp"], me["wins"])
        self.assertGreater(me["wins"], 0)
        with self.assertRaises(srv.GameError):
            self.action("zone", zone=2)
        self.clock.turns(1)
        me = self.action("zone", zone=2)["me"]
        self.assertEqual((me["level"], me["xp"], me["nextXp"]), (2, 0, 20))

    def test_early_progress_without_items(self):
        with self.assertRaises(srv.GameError):
            self.action("zone", zone=2)
        for zone in range(1, 7):
            current = self.action("zone", zone=zone)
            wins = current["me"]["wins"]
            for _ in range(750):
                self.clock.turns(80)
                current = self.state()
                if current["me"]["level"] > zone:
                    break
            self.assertGreater(current["me"]["level"], zone)
            self.assertGreater(current["me"]["wins"], wins)
        self.assertTrue(current["me"]["losses"])
        self.assertEqual(len(current["items"]), 1)
        self.assertFalse(current["items"][0]["equipped"])

    def test_common_budget_and_finale_streaks(self):
        def build(level, gear):
            result = srv.stats({"level": level}, [
                srv.catalog(dict(id=i, variant=i, rarity=tier, upgrade=plus, equipped=True))
                for i, (tier, plus) in gear.items()
            ])
            return dict(result, id=1, name="Охотник")
        full = (0, 1, *range(3, 15))
        common = {i: (0, 0) for i in full}
        common_max = {i: (0, 10) for i in full}
        mix = {i: (2 if i in (0, 1, 6, 12) else 0, 0) for i in full}
        early_mix = {0: (1, 0), 1: (0, 0), 4: (0, 0), 6: (1, 0), 8: (0, 0),
                     10: (0, 0), 11: (0, 0), 12: (1, 0)}
        fields = ("attack", "armor", "maxHp")
        self.assertEqual(tuple(build(1, common)[k] for k in fields), (20, 7, 95))
        self.assertEqual(tuple(build(1, common_max)[k] for k in fields), (28, 12, 136))
        def streak(zone, player):
            rounds = []
            for n in range(1, 41):
                battle = srv.new_battle([player], zone, n)
                turns = 0
                while battle["outcome"] is None:
                    turns += 1
                    srv.combat_step(battle, [player], turns)
                rounds.append((battle["outcome"], turns))
            return rounds
        starter = streak(1, build(1, {}))
        sword = streak(1, build(1, {0: (0, 0)}))
        self.assertTrue(all(outcome == "win" for outcome, _ in starter + sword))
        self.assertLess(sum(n for _, n in sword), sum(n for _, n in starter))
        self.assertTrue(all(res == "win" for res, _ in streak(9, build(9, early_mix))))
        def hunt(zone, level, gear):
            player = build(level, gear)
            wins = 0
            carry = None
            for n in range(1, 49):
                battle = srv.new_battle([player], zone, n, carry, revive_fallen=True)
                while battle["outcome"] is None:
                    srv.combat_step(battle, [player], 0)
                wins += battle["outcome"] == "win"
                carry = srv.battle_vitals(battle)
            return wins

        # A top sword on its own speeds up early hunting but cannot replace armor.
        sword_only = {0: (7, 10)}
        self.assertEqual(hunt(3, 3, sword_only), 48)
        self.assertTrue(0 < hunt(14, 14, sword_only) < 36)
        self.assertEqual(hunt(15, 15, sword_only), 0)
        self.assertEqual(hunt(15, 15, common_max), 0)
        slots = (0, 1, 3, 4, 5, 6, 8, 9, 10, 11)
        self.assertGreaterEqual(hunt(15, 15, {i: (4, 0) for i in slots}), 24)
        self.assertGreaterEqual(hunt(15, 15, {i: (5, 0) for i in slots}), 40)
        self.assertEqual(srv.new_battle([build(10, mix)], 10)["enemies"][0]["type"], "dragon")

    def test_enemy_profiles_and_damage_spread(self):
        player = dict(srv.stats({"level": 7}, []), id=1, name="Охотник")
        ordinary_knights = [srv.new_battle([player], 7, n)["enemies"][0]
                            for n in range(1, 80, 12)]
        self.assertTrue(all(e["type"] == "knight" for e in ordinary_knights))
        self.assertGreater(len({e["maxHp"] for e in ordinary_knights}), 1)
        self.assertGreater(len({e["armor"] for e in ordinary_knights}), 1)
        self.assertTrue(all(0 < e["armor"] < e["minDamage"] < e["maxDamage"]
                            for e in ordinary_knights))
        for group_size in (1, 3):
            party = [dict(player, id=i+1) for i in range(group_size)]
            battle = srv.new_battle(party, 7)
            for actor, base in (("p1", player["attack"]), ("e0", battle["enemies"][0]["attack"])):
                lo, hi = srv.damage_range(base)
                values = set()
                for rnd in range(1, 120):
                    battle["round"] = rnd
                    values.add(srv.roll_damage(battle, actor, base))
                    self.assertEqual(srv.roll_damage(battle, actor, base),
                                     srv.roll_damage(json.loads(json.dumps(battle)), actor, base))
                self.assertEqual((min(values), max(values)), (lo, hi))
            patched = json.loads(json.dumps(battle))
            patched["enemies"][0]["armor"] = 0
            live_armor = battle["enemies"][0]["armor"]
            srv.combat_step(battle, party, 1000)
            srv.combat_step(patched, party, 1000)
            self.assertEqual(battle["last"]["hits"][0]["blockedArmor"], live_armor)
            self.assertEqual(battle["enemies"][0]["hp"]-patched["enemies"][0]["hp"], live_armor)

    def test_legacy_saved_battle_is_compatible(self):
        with self.game._transaction():
            r = self.game._room(1)
            r["battle"].pop("combatSeed")
            foe = r["battle"]["enemies"][0]
            for attr in ("armor", "minDamage", "maxDamage"):
                foe.pop(attr)
            self.game._save(r)
        self.clock.turns(1)
        public = self.state()["battle"]
        self.assertNotIn("combatSeed", public)
        foe = public["enemies"][0]
        self.assertEqual((foe["armor"], foe["minDamage"], foe["maxDamage"]), (0, 10, 10))
        self.assertEqual(public["last"]["hits"], [dict(target="e0", damage=12)])

    def test_enemy_threat_responds_to_stats_without_mutating_party_battle(self):
        before = self.state()
        e = before["battle"]["enemies"][0]
        self.assertEqual((e["type"], e["level"]), ("slug", 1))
        self.assertEqual(before["enemyThreats"][e["id"]], srv.enemy_threat(e, before["me"]))
        base = dict(attack=10, armor=0, maxHp=20, skills=[])
        strong = dict(base, attack=100, armor=50, maxHp=100)
        self.assertEqual(srv.enemy_threat({"attack": 20, "maxHp": 100}, base), "danger")
        self.assertEqual(srv.enemy_threat({"attack": 20, "maxHp": 100}, strong), "low")

    def test_all_slots_and_appearance(self):
        for variant, _ in enumerate(srv.EQUIPMENT):
            last = self.action("equip", item=self.give(variant))
        gear = last["party"]["members"][0]["gear"]
        self.assertEqual(len(gear), 14)
        self.assertEqual(len({g["slot"] for g in gear}), 14)
        self.assertEqual(last["me"]["pet"], "hound")
        self.assertEqual(last["party"]["members"][0]["pet"], "hound")
        self.assertEqual(set(last["me"]["skills"]), {"counter", "cleave"})
        self.assertEqual(last["me"]["power"], last["ranks"]["power"][0]["value"])

    def test_shield_no_infinite_heal_counter_removed(self):
        shield, dagger = self.give(1), self.give(2)
        self.clock.turns(2)
        before = self.state()["battle"]["heroes"][0]["hp"]
        self.action("equip", item=shield)
        self.clock.turns(2)
        protected = self.state()["battle"]
        self.assertIn("Щит", protected["last"]["text"])
        self.assertEqual(protected["heroes"][0]["hp"], before)
        self.action("unequip", item=shield)
        self.action("equip", item=shield)
        self.assertEqual(0, self.state()["battle"]["heroes"][0]["shield"])
        self.action("equip", item=dagger)
        self.clock.turns(4)
        result = self.state()["battle"]
        self.assertIn("Контрудар", result["last"]["text"])
        self.assertEqual(len(result["last"]["hits"]), 2)
        self.action("unequip", item=dagger)
        self.assertFalse(self.state()["me"]["skills"])

    def test_shield_carries_between_battles_and_only_replenishes_on_revive(self):
        player = {"id": 1, "name": "Test hero", "maxHp": 63, "skills": ["shield"]}
        first = srv.new_battle([player], 1)
        self.assertEqual((0, 5), srv.npc_effects.take_hit(first["heroes"][0], 5))
        second = srv.new_battle([player], 1, 2, srv.battle_vitals(first), revive_fallen=True)
        hero = second["heroes"][0]
        self.assertEqual(16, hero["shield"])
        self.assertEqual((4, 16), srv.npc_effects.take_hit(hero, 20))
        changed_zone = srv.new_battle([player], 2, carry=srv.battle_vitals(second))
        self.assertEqual((59, 0), (changed_zone["heroes"][0]["hp"], changed_zone["heroes"][0]["shield"]))
        srv.npc_effects.take_hit(hero, 100)
        after_defeat = srv.new_battle([player], 1, 3, srv.battle_vitals(second), revive_fallen=True)
        self.assertEqual((63, 21), (after_defeat["heroes"][0]["hp"], after_defeat["heroes"][0]["shield"]))

    def test_weapon_and_enchantment(self):
        with self.game._transaction():
            self.game.db.execute("UPDATE players SET level=3")
        weapon, enchant = self.give(0), self.give(12)
        self.action("zone", zone=3)
        self.action("equip", item=weapon)
        self.clock.turns(1)
        swings = self.state()["battle"]["last"]
        self.assertEqual(len(swings["hits"]), 2)
        self.action("unequip", item=weapon)
        before = self.state()["me"]["attack"]
        after = self.action("equip", item=enchant)["me"]
        self.assertEqual(after["attack"], before + 1)
        self.assertFalse(after["skills"])
        self.clock.turns(3)
        self.assertEqual(len(self.state()["battle"]["last"]["hits"]), 1)

    def test_upgrade_and_sale_rules(self):
        weapon = self.give(0)
        with self.assertRaises(srv.GameError):
            self.action("upgrade", item=weapon)
        self.clock.turns(11)
        self.action("equip", item=weapon)
        upgraded = self.action("upgrade", item=weapon, cost=0)
        self.assertEqual(upgraded["me"]["coins"], 2)
        self.assertEqual(upgraded["me"]["attack"], 17)
        upgraded_item = next(i for i in upgraded["items"] if i["id"] == weapon)
        self.assertEqual(upgraded_item["upgrade"], 1)
        self.assertEqual(upgraded_item["cost"], 40)
        with self.assertRaises(srv.GameError):
            self.action("sell", item=weapon, price=1000)
        self.action("unequip", item=weapon)
        with self.assertRaises(srv.GameError):
            self.action("sell", item=weapon, price=60000)
        weapon = self.give(0, 2)
        self.action("equip", item=weapon)
        with self.assertRaises(srv.GameError):
            self.action("sell", item=weapon, price=60000)
        self.action("unequip", item=weapon)
        for price in (0, True, 59999, 60000.5, "60000", -1000, 10**20):
            with self.assertRaises(srv.GameError):
                self.action("sell", item=weapon, price=price, base=0)
        sale = self.action("sell", item=weapon, price=60000)
        lot = next(l["id"] for l in sale["market"] if l["mine"])
        for command in ("equip", "upgrade", "sell", "salvage"):
            with self.assertRaises(srv.GameError):
                self.action(command, item=weapon, price=70000)
        with self.assertRaises(srv.GameError):
            self.action("buy", lot=lot)
        self.action("cancel", lot=lot)
        self.assertTrue(all(l["shop"] for l in self.state()["market"]))

    def test_concurrent_buyers_independent_sqlite_connections(self):
        item = self.give(0, 2)
        sale = self.action("sell", item=item, price=61000)
        lot = next(l["id"] for l in sale["market"] if l["mine"])
        buyers = [self.game.login(name)["token"] for name in ("Первый", "Второй")]
        with self.assertRaises(srv.GameError):
            self.action("buy", buyers[0], lot=lot)
        # Test-only ledger setup in this disposable SQLite file.
        with self.game._transaction():
            self.game.db.execute("UPDATE players SET zats=65000 WHERE id IN (2,3)")
        for price in (True, 59999, 60000, 61001, 61000.0):
            with self.assertRaises(srv.GameError):
                self.action("buy", buyers[0], lot=lot, price=price)
        self.assertNotIn("Охотник", json.dumps(self.state(buyers[0])["market"], ensure_ascii=False))
        gate = threading.Barrier(2)
        def buy(token):
            game = srv.Game(self.path, self.clock, self.draws)
            try:
                gate.wait(timeout=5)
                game.action(token, dict(action="buy", lot=lot, price=61000))
                return True
            except srv.GameError:
                return False
            finally:
                game.close()
        with ThreadPoolExecutor(2) as pool:
            self.assertEqual(sum(pool.map(buy, buyers)), 1)
        states = [self.state(t) for t in buyers]
        self.assertTrue(all(l["shop"] for l in self.state()["market"]))
        self.assertFalse(self.state()["items"])
        self.assertEqual(self.state()["me"]["zats"], 61000)
        self.assertEqual(sorted(b["me"]["zats"] for b in states), [4000, 65000])
        self.assertEqual(sum(len(b["items"]) for b in states), 1)
        self.assertEqual(set(self.state()["ranks"]), {"seconds", "opened", "power"})

    def test_party_shared_turns_personal_loot_and_leader_transfer(self):
        others = [self.game.login(name)["token"] for name in ("Игрок2", "Игрок3", "Игрок4")]
        code = self.action("create")["party"]["code"]
        for token in others[:2]:
            self.action("join", token, code=code.lower())
        with self.assertRaises(srv.GameError):
            self.action("join", others[2], code=code)
        with self.assertRaises(srv.GameError):
            self.action("farm", others[0], active=False)
        self.game.rng = Draws(0.9, 0, 0.5, 0.9, 0.8, 0.4)
        self.clock.turns(7)
        states = [self.state(t) for t in [self.token, *others[:2]]]
        self.assertEqual([s["me"]["wins"] for s in states], [1,1,1])
        self.assertEqual([len(s["items"]) for s in states], [1,1,1])
        self.assertEqual([s["items"][0]["rarity"] for s in states], [1,0,1])
        self.assertEqual(states[0]["battle"], states[1]["battle"])
        self.assertEqual({row["name"] for row in states[0]["feed"]}, {"Охотник", "Игрок2", "Игрок3"})
        self.assertFalse(self.action("leave")["battle"]["active"])
        self.assertEqual(self.state(others[0])["party"]["leader"], 2)
        self.action("farm", others[0], active=False)
        self.clock.turns(10)
        self.assertEqual(self.state(others[1])["me"]["wins"], 1)


if __name__ == "__main__":
    unittest.main()
