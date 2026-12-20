"""Checks for monster identity, deterministic persistence, shield and party behavior."""
import json
import unittest

import npc_effects as fx
from server import combat_step, new_battle


def hero(n=1, hp=200, skills=()):
    return dict(id=n, name=f"Игрок {n}", maxHp=hp, attack=5, armor=2, skills=skills)


class MonsterAbilities(unittest.TestCase):
    def test_introduction_unmodified_and_late_enemies_use_distinct_cadences(self):
        spider = {"type": "slug"}
        self.assertEqual([fx.enemy_ability(spider) for _ in range(7)], [None] * 7)
        self.assertNotIn("abilityCount", spider)
        for monster, name, cadence in (
            ("bandit", "bleed", 2), ("dragon", "burn", 3), ("wolf", "double", 3)
        ):
            enemy = {"type": monster}
            result = [fx.enemy_ability(enemy) for _ in range(6)]
            self.assertEqual([i for i, v in enumerate(result, 1) if v == name], list(range(cadence,7,cadence)))
            self.assertEqual(fx.ability_name(enemy), name)

    def test_one_bounded_status_ticks_twice_on_own_turn(self):
        defender = {"hp": 100, "shield": 10}
        self.assertEqual(fx.take_hit(defender, 6), (0, 6))
        self.assertFalse(fx.add_affliction(defender, "bleed", 0))
        self.assertTrue(fx.add_affliction(defender, "bleed", 100))
        self.assertFalse(fx.add_affliction(defender, "bleed", 100))
        self.assertEqual(defender["afflictions"]["bleed"]["turns"], 2)
        self.assertEqual(fx.tick_afflictions(defender), ["Кровотечение −7"])
        self.assertEqual(fx.tick_afflictions(defender), ["Кровотечение −7"])
        self.assertEqual(fx.tick_afflictions(defender), [])
        self.assertEqual((defender["hp"], defender["shield"]), (86, 4))

    def test_two_hits_damage_shield_and_health_twice_in_same_turn(self):
        p = hero()
        battle = new_battle([p], 3)
        foe = battle["enemies"][0]
        self.assertEqual(foe["type"], "wolf")
        foe["abilityCount"] = 2
        battle["turn"] = foe["id"]
        self.assertEqual(combat_step(battle, [p], 200), "hit")
        self.assertEqual(battle["turn"], "e1")
        self.assertEqual(battle["last"]["hits"][0]["strikes"], 2)
        self.assertIn("Двойной удар", battle["last"]["text"])
        self.assertEqual(battle["heroes"][0]["hp"], 200 - battle["last"]["hits"][0]["damage"])

    def test_periodic_kill_skips_attack_and_passes_to_next_living_hero(self):
        players = [hero(1, 10), hero(2)]
        battle = new_battle(players, 5)
        dying = battle["heroes"][0]
        dying["hp"] = 1
        fx.add_affliction(dying, "bleed", 8)
        enemies = [e["hp"] for e in battle["enemies"]]
        self.assertEqual(combat_step(battle, players, 300), "hit")
        self.assertEqual(battle["turn"], "p2")
        self.assertEqual([e["hp"] for e in battle["enemies"]], enemies)
        self.assertEqual(battle["last"]["targets"], [])
        self.assertIn("Герой пал", battle["last"]["text"])
        self.assertEqual(dying["afflictions"], {})

    def test_saved_encounter_keeps_cadence_and_wounds_exact(self):
        players = [hero(hp=600)]
        battle = new_battle(players, 10, number=2)
        for step in range(6):
            combat_step(battle, players, step)
        self.assertIn("Ожог", battle["last"]["text"])
        self.assertEqual(battle["heroes"][0]["afflictions"]["burn"]["turns"], 2)
        restored = json.loads(json.dumps(battle))
        for step in range(6,12):
            self.assertEqual(combat_step(battle, players, step), combat_step(restored, players, step))
            self.assertEqual(battle, restored)

if __name__ == '__main__':
    unittest.main()


