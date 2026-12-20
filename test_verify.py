"""The check that runs in the browser (public/veil.js), tried with honest and dishonest chests."""
import json
import shutil
import subprocess
import unittest
from pathlib import Path

import veil

BLOCK, OTHER = "ab" * 32, "cd" * 32
WEIGHTS = [300_000, 100_000, 50_000, 0, 0, 0, 0, 0]
SCRIPT = """
const V=require(process.argv[1]),d=JSON.parse(process.argv[2]);
V.checkChest({hero:7,zone:1},d.first,d.last,()=>d.weights,new Map(d.kept),d.hash)
 .then(rows=>console.log(JSON.stringify(rows.map(r=>r.state))));
"""


def outcome(win):
    return veil.loot(WEIGHTS, 1, *veil.rolls(BLOCK, 7, win, 1))


@unittest.skipUnless(shutil.which("node"), "needs Node.js")
class BrowserCheck(unittest.TestCase):
    def setUp(self):
        self.drops = {w: outcome(w) for w in range(1, 41) if outcome(w)}
        self.empty = [w for w in range(1, 41) if w not in self.drops]
        self.assertTrue(len(self.drops) > 5 and len(self.empty) > 5)

    def states(self, first, last, kept, block=BLOCK):
        data = dict(first=first, last=last, hash=block, weights=WEIGHTS,
                    kept=[[w, dict(rarity=r, variant=v)] for w, (r, v) in kept.items()])
        path = str(Path(__file__).parent / "public" / "veil.js")
        run = subprocess.run(["node", "-e", SCRIPT, path, json.dumps(data)],
                             capture_output=True, text=True, timeout=30, check=True)
        return dict(zip(range(first, last + 1), json.loads(run.stdout), strict=True))

    def test_every_victory_of_an_honest_chest_matches(self):
        for win, state in self.states(1, 40, self.drops).items():
            self.assertEqual(state, "same" if win in self.drops else "empty")

    def test_a_salvaged_item_is_not_called_fake(self):
        win, *rest = self.drops
        states = self.states(1, 40, {w: self.drops[w] for w in rest})
        self.assertEqual(states[win], "gone")
        self.assertNotIn("wrong", states.values())

    def test_a_withheld_item_does_not_pass(self):
        win = min(self.drops)
        self.assertEqual(self.states(win, win, {})[win], "gone")

    def test_an_item_the_block_did_not_make_is_wrong(self):
        (win, (rarity, variant)), empty = next(iter(self.drops.items())), self.empty[0]
        self.assertEqual(self.states(win, win, {win: (rarity, variant + 1)})[win], "wrong")
        self.assertEqual(self.states(empty, empty, {empty: (0, 0)})[empty], "wrong")

    def test_another_hash_fails(self):
        self.assertIn("wrong", self.states(1, 40, self.drops, OTHER).values())


if __name__ == "__main__":
    unittest.main()
