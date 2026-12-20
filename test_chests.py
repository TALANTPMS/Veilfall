"""Chests are sealed to a block that does not exist yet and opened by its hash."""
from contextlib import closing
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import server
import veil

CERTAIN = (0, 1_000_000, 0, 0, 0, 0, 0, 0)


class FakeBeacon:
    def __init__(self, tip=100):
        self.tip, self.up, self.missing = tip, True, set()

    @staticmethod
    def of(height):
        return hashlib.sha256(str(height).encode()).hexdigest()

    def online(self):
        return self.up

    def target(self):
        return self.tip + veil.AHEAD if self.up else 0

    def hash(self, height):
        return None if height in self.missing or height > self.tip - veil.DEPTH else self.of(height)


class Chests(unittest.TestCase):
    def setUp(self):
        self.now, self.beacon = 1000.0, FakeBeacon()
        self.game = server.Game(":memory:", clock=lambda: self.now, beacon=self.beacon)
        self.addCleanup(self.game.close)
        self.token = self.game.login("Aru")["token"]

    def play(self, seconds=0):
        self.now += seconds
        return self.game.state(self.token)

    def claim(self, chest, token=None):
        return self.game.action(token or self.token, {"action": "openChest", "chest": chest})

    def test_nothing_drops_before_the_promised_block_has_one_on_top(self):
        state = self.play(120)
        wins, chest = state["me"]["wins"], state["chests"][0]
        self.assertGreater(wins, 1)
        self.assertEqual((chest["first"], chest["last"], chest["height"], chest["hash"], chest["items"]),
                         (1, wins, 100 + veil.AHEAD, None, []))
        for _ in range(veil.AHEAD):
            self.beacon.tip += 1
            state = self.play()
            self.assertEqual((state["items"], state["me"]["opened"]), ([], 0))
        self.beacon.tip += veil.DEPTH
        state = self.play()
        self.assertEqual((state["items"], state["me"]["opened"]), ([], 0))
        self.assertTrue(state["chests"][0]["ready"])
        self.assertIsNone(state["chests"][0]["hash"])
        state = self.claim(chest["id"])
        self.assertEqual(state["me"]["opened"], wins)
        self.assertEqual(state["openedChest"]["hash"], self.beacon.of(103))
        self.assertFalse(state["openedChest"]["ready"])
        # The first victory always brings something. The block decides what.
        first = state["items"][-1]
        self.assertEqual((first["proof"]["win"], first["proof"]["height"]), (1, 103))
        self.assertIn(first["rarity"], (0, 1))
        self.assertIn(first["id"], state["chests"][0]["items"])

    def test_every_item_can_be_recomputed_and_a_change_is_noticed(self):
        with patch.object(server, "ZONES", [(n, f, CERTAIN) for n, f, _ in server.ZONES]):
            self.play(300)
            self.beacon.tip += 4
            state = self.claim(self.play()["chests"][0]["id"])
            self.assertEqual(len(state["items"]), state["me"]["wins"])
            for item in state["items"]:
                proof = item["proof"]
                weights = server.drop_weights(proof["zone"], proof["win"], proof["lootVersion"])
                again = veil.loot(weights, proof["zone"], *veil.rolls(
                    self.beacon.of(proof["height"]), proof["hero"], proof["win"], proof["zone"]))
                self.assertEqual(again, [item["rarity"], item["variant"]])
        original = veil.rolls("ab" * 32, 7, 41, 3)
        for changed in (("aa" + "ab" * 31, 7, 41, 3), ("ab" * 32, 8, 41, 3),
                        ("ab" * 32, 7, 42, 3), ("ab" * 32, 7, 41, 4)):
            self.assertNotEqual(veil.rolls(*changed), original)

    def test_migrated_rows_keep_original_odds_and_new_wins_get_new_odds(self):
        pid = self.game._auth(self.token)["id"]
        self.game.db.execute("ALTER TABLE chests DROP COLUMN loot_version")
        self.game.db.execute("ALTER TABLE proofs DROP COLUMN loot_version")
        self.game.db.execute("INSERT INTO chests(player,first,last,zone,height) VALUES(?,?,?,?,?)",
                             (pid, 2, 2, 1, 103))
        image = self.game.db.serialize()
        with closing(server.Game(
            ":memory:", clock=lambda: self.now, snapshot=image, beacon=self.beacon
        )) as after:
            after._seal(dict(id=pid, wins=3), 1)
            rows = after._all("SELECT * FROM chests WHERE player=? ORDER BY id", pid)
            self.assertEqual([(r["first"], r["last"], r["loot_version"]) for r in rows],
                             [(2, 2, 1), (3, 3, 2)])
            self.beacon.tip += 4
            with patch.object(veil, "rolls", return_value=(87000, 0)):
                result = after.action(self.token, {"action": "openReadyChests"})
            old, new = result["openedChests"]
            self.assertEqual((old["lootVersion"], old["items"]), (1, []))
            self.assertEqual((new["lootVersion"], len(new["items"])), (2, 1))
            self.assertEqual(result["items"][0]["proof"]["lootVersion"], 2)

    def test_every_victory_is_sealed_and_opened_exactly_once(self):
        for _ in range(25):
            self.play(37)
            self.beacon.tip += 1
        self.beacon.tip += 5
        wins = self.play()["me"]["wins"]
        rows = self.game._all("SELECT * FROM chests ORDER BY id")
        self.assertEqual([w for r in rows for w in range(r["first"], r["last"] + 1)], list(range(1, wins + 1)))
        for row in rows:
            self.assertIsNone(row["hash"])
            self.claim(row["id"])
            with self.assertRaises(server.GameError) as retry:
                self.claim(row["id"])
            self.assertEqual(retry.exception.status, 409)
        before = self.play()
        self.beacon.tip += 5
        self.game.tick()
        after = self.play()
        self.assertEqual(after["me"]["opened"], wins)
        self.assertEqual(after["items"], before["items"])

    def test_without_the_network_combat_goes_on_and_chests_wait(self):
        self.beacon.up = False
        state = self.play(120)
        self.assertGreater(state["me"]["wins"], 0)
        self.assertEqual((state["items"], state["chain"]["online"]), ([], False))
        self.assertEqual({c["height"] for c in state["chests"]}, {0})
        # Blocks mined during the outage are known by now and must not decide anything.
        self.beacon.tip, self.beacon.up = 180, True
        state = self.play()
        self.assertEqual(({c["height"] for c in state["chests"]}, state["items"]), ({183}, []))
        self.beacon.tip = 184
        ready = self.play()
        self.assertEqual(ready["me"]["opened"], 0)
        self.assertTrue(ready["chests"][0]["ready"])
        self.assertEqual(self.claim(ready["chests"][0]["id"])["me"]["opened"], state["me"]["wins"])

    def test_restart_keeps_the_promise_but_waits_for_manual_claim(self):
        with tempfile.TemporaryDirectory() as folder:
            path = str(Path(folder) / "game.sqlite3")
            game = server.Game(path, clock=lambda: self.now, beacon=self.beacon)
            token = game.login("Bolat")["token"]
            self.now += 120
            wins = game.state(token)["me"]["wins"]
            game.close()
            self.beacon.tip, self.beacon.missing = 160, {103}
            game = server.Game(path, clock=lambda: self.now, beacon=self.beacon)
            game.tick()
            self.assertEqual(game._one("SELECT opened FROM players WHERE id=1")["opened"], 0)
            self.beacon.missing = set()
            game.tick()                     # Nobody is connected. The tip has not moved either.
            self.assertEqual(game._one("SELECT opened FROM players WHERE id=1")["opened"], 0)
            state = game.state(token)
            self.assertTrue(state["chests"][0]["ready"])
            claimed = game.action(token, {"action": "openChest", "chest": state["chests"][0]["id"]})
            self.assertEqual(claimed["me"]["opened"], wins)
            self.assertEqual(claimed["items"][-1]["proof"]["height"], 103)
            game.close()
            # Open rows and awarded inventory from old saves do not get moved or paid again.
            game = server.Game(path, clock=lambda: self.now, beacon=self.beacon)
            self.assertEqual(game.state(token)["items"], claimed["items"])
            self.assertEqual(game.state(token)["chests"], claimed["chests"])
            game.close()

    def test_proof_travels_with_the_item_and_salvage_removes_it(self):
        with patch.object(server, "ZONES", [(n, f, CERTAIN) for n, f, _ in server.ZONES]):
            self.play(200)
            self.beacon.tip += 4
            items = self.claim(self.play()["chests"][0]["id"])["items"]
        self.game.action(self.token, dict(action="salvage", item=items[0]["id"]))
        self.assertIsNone(self.game._one("SELECT * FROM proofs WHERE item=?", items[0]["id"]))
        self.game.db.execute("UPDATE items SET rarity=2 WHERE id=?", (items[1]["id"],))
        self.game.action(self.token, dict(action="sell", item=items[1]["id"], price=500_000))
        other = self.game.login("Saya")["token"]
        lot = next(l for l in self.game.state(other)["market"] if not l["shop"])
        self.assertEqual(lot["item"]["proof"], items[1]["proof"])

    def test_early_and_cross_player_claims_never_open_anything(self):
        pending = self.play(60)["chests"][0]
        other = self.game.login("Watcher")["token"]
        for token, chest, status in ((self.token, pending["id"], 409),
                                      (other, pending["id"], 404),
                                      (self.token, True, 400)):
            with self.assertRaises(server.GameError) as failed:
                self.claim(chest, token)
            self.assertEqual(failed.exception.status, status)
        self.beacon.tip = pending["height"] + veil.DEPTH
        self.beacon.missing.add(pending["height"])
        self.assertFalse(self.play()["chests"][0]["ready"])
        with self.assertRaises(server.GameError) as missing:
            self.claim(pending["id"])
        self.assertEqual(missing.exception.status, 409)
        self.beacon.missing.clear()
        self.assertTrue(self.play()["chests"][0]["ready"])
        self.assertEqual(self.play()["items"], [])
        with self.assertRaises(server.GameError) as foreign:
            self.claim(pending["id"], other)
        self.assertEqual(foreign.exception.status, 404)

    def test_claim_allows_one_concurrent_request(self):
        from concurrent.futures import ThreadPoolExecutor
        pending = self.play(60)["chests"][0]
        self.beacon.tip = pending["height"] + veil.DEPTH
        def attempt(_):
            try:
                self.claim(pending["id"])
                return 200
            except server.GameError as exc:
                return exc.status
        with ThreadPoolExecutor(2) as clients:
            self.assertEqual(sorted(clients.map(attempt, range(2))), [200, 409])
        self.assertEqual(self.play()["me"]["opened"], pending["last"])

    def test_pending_oldest_first_and_claim_returns_exact_old_chest(self):
        pid = self.play()["me"]["id"]
        for i in range(1, 61):
            self.game.db.execute("INSERT INTO chests(player,first,last,zone,height,hash) VALUES(?,?,?,?,?,?)",
                                 (pid, i, i, 1, 100, None if i < 52 else self.beacon.of(100)))
        self.beacon.tip = 110
        chests = self.play()["chests"]
        pending = [c for c in chests if not c["hash"]]
        self.assertEqual([c["first"] for c in pending], list(range(1, 51)))
        claimed = self.claim(pending[0]["id"])
        self.assertEqual(claimed["openedChest"]["id"], pending[0]["id"])
        self.assertIn(claimed["openedChest"]["items"][0], [it["id"] for it in claimed["items"]])
        self.assertTrue(all(c["id"] != pending[0]["id"] for c in claimed["chests"]))

    def test_bulk_claims_two_ready_rows_once_but_waits_for_the_rest(self):
        first = self.play(60)["chests"][0]
        self.beacon.tip = 101
        second = self.play(60)["chests"][1]
        self.beacon.tip = 105
        state = self.play(60)
        pending = state["chests"][2]
        self.assertFalse(pending["ready"])
        self.assertEqual(state["items"], [])
        other = self.game.login("OtherBulk")["token"]
        other_pid = self.game.state(other)["me"]["id"]
        self.game.db.execute("INSERT INTO chests(player,first,last,zone,height) VALUES(?,?,?,?,?)",
                             (other_pid, 1, 1, 1, 100))

        request = {"action": "openReadyChests"}
        opened = self.game.action(self.token, request)
        self.assertEqual([c["id"] for c in opened["openedChests"]], [first["id"], second["id"]])
        self.assertEqual(opened["me"]["opened"], second["last"])
        self.assertEqual(set(i["id"] for i in opened["items"]),
                         {i for c in opened["openedChests"] for i in c["items"]})
        self.assertGreater(len(opened["items"]), 0)  # The first victory is guaranteed.
        self.assertFalse(opened["moreReadyChests"])
        self.assertIsNone(opened["nextReadyChestCursor"])
        self.assertTrue(any(c["id"] == pending["id"] and not c["hash"] for c in opened["chests"]))
        self.assertTrue(self.game.state(other)["chests"][0]["ready"])
        replay = self.game.action(self.token, request)
        self.assertEqual((replay["openedChests"], replay["items"]), ([], opened["items"]))
        with self.assertRaises(server.GameError) as repeat:
            self.claim(first["id"])
        self.assertEqual(repeat.exception.status, 409)

    def test_bulk_cursor_skips_unavailable_hash_without_losing_its_chest(self):
        pid = self.play()["me"]["id"]
        for i in range(1, 4):
            self.game.db.execute("INSERT INTO chests(player,first,last,zone,height) VALUES(?,?,?,?,?)",
                                 (pid, i, i, 1, 99+i))
        self.beacon.tip, self.beacon.missing = 110, {100}
        action = {"action": "openReadyChests"}
        with patch.object(server, "BULK_SCAN_LIMIT", 1):
            section = self.game.action(self.token, action)
            self.assertEqual(section["openedChests"], [])
            self.assertTrue(section["moreReadyChests"])
            cursor = section["nextReadyChestCursor"]
            section = self.game.action(self.token, dict(action, afterChest=cursor))
            self.assertEqual([c["first"] for c in section["openedChests"]], [2])
            self.assertTrue(section["moreReadyChests"])
            section = self.game.action(self.token, dict(action, afterChest=section["nextReadyChestCursor"]))
            self.assertEqual([c["first"] for c in section["openedChests"]], [3])
            self.assertFalse(section["moreReadyChests"])
        self.beacon.missing.clear()
        final = self.game.action(self.token, action)
        self.assertEqual([c["first"] for c in final["openedChests"]], [1])
        self.assertEqual(final["me"]["opened"], 3)

    def test_bulk_response_cap_preserves_next_ready_row(self):
        pid = self.play()["me"]["id"]
        for i in range(1, 4):
            self.game.db.execute("INSERT INTO chests(player,first,last,zone,height) VALUES(?,?,?,?,?)",
                                 (pid, i, i, 1, 100))
        self.beacon.tip = 110
        action = {"action": "openReadyChests"}
        with patch.object(server, "BULK_CHEST_LIMIT", 1):
            section = self.game.action(self.token, action)
            self.assertEqual([c["first"] for c in section["openedChests"]], [1])
            self.assertTrue(section["moreReadyChests"])
        final = self.game.action(self.token, dict(action, afterChest=section["nextReadyChestCursor"]))
        self.assertEqual([c["first"] for c in final["openedChests"]], [2, 3])
        self.assertEqual(final["me"]["opened"], 3)

    def test_shared_vectors(self):
        data = json.loads((Path(__file__).parent / "vectors.json").read_text(encoding="utf-8"))
        self.assertGreater(len(data["vectors"]), 100)
        for case in data["vectors"]:
            self.assertEqual(getattr(veil, case["fn"])(*case["args"]), case["expected"])


class BeaconTests(unittest.TestCase):
    def setUp(self):
        self.time, self.blocks, self.paths = 0, {}, []
        self.beacon = veil.Beacon(thread=False, clock=lambda: self.time)
        self.beacon._get = self.answer

    def answer(self, path):
        self.paths.append(path)
        if not self.blocks:
            raise OSError("no network")
        if path.startswith("/blocks"):
            return dict(blocks=[dict(height=str(h), hash=self.blocks[h]) for h in sorted(self.blocks)[-20:]])
        height = int(path.rsplit("/", 1)[1])
        return dict(height=str(height), hash=self.blocks[height])

    def mine(self, *heights):
        self.blocks.update({h: FakeBeacon.of(h) for h in heights})
        self.beacon.refresh()

    def test_tip_itself_is_never_trusted(self):
        self.mine(*range(80, 101))
        self.assertEqual((self.beacon.tip, self.beacon.target()), (100, 103))
        self.assertIsNone(self.beacon.hash(100))
        self.assertEqual(self.beacon.hash(99), FakeBeacon.of(99))
        self.mine(101)
        self.assertEqual(self.beacon.hash(100), FakeBeacon.of(100))

    def test_older_blocks_are_fetched_on_demand(self):
        self.mine(*range(50, 101))
        self.assertIsNone(self.beacon.hash(55))
        self.beacon.refresh()
        self.assertEqual(self.beacon.hash(55), FakeBeacon.of(55))
        self.assertEqual(self.paths.count("/block/55"), 1)

    def test_outage_and_bad_answers(self):
        self.mine(*range(80, 101))
        self.time = veil.STALE + 1
        self.assertEqual((self.beacon.online(), self.beacon.target()), (False, 0))
        for broken in ({}, {101: "not a hash"}, {101: "ab"}):
            self.blocks = broken
            self.beacon.refresh()
            self.assertFalse(self.beacon.online())
        self.assertEqual(self.beacon.tip, 100)


if __name__ == "__main__":
    unittest.main()
