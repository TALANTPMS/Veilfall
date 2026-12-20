"""Build Weekend acceptance tests. Only in-memory and disposable game saves."""
from concurrent.futures import ThreadPoolExecutor
import gzip
from http.client import HTTPConnection
import json
import os
from pathlib import Path
import sqlite3
import tempfile
import threading
import unittest
from unittest.mock import patch

import server
from test_server import Clock, Draws
from wallet import Zallet


class SeasonTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "season.db"
        self.clock = Clock()
        self.restart()
        self.addCleanup(lambda: self.game.close())
        self.login = self.game.login("FirstHero")
        self.token = self.login["token"]

    def restart(self):
        if hasattr(self, "game"):
            self.game.close()
        self.game = server.Game(self.path, self.clock, Draws())

    def act(self, action, **data):
        return self.game.action(self.token, {"action": action, **data})

    def give(self, tier, variant=0):
        return self.game.db.execute(
            "INSERT INTO items(owner,slot,variant,rarity) VALUES(1,?,?,?)",
            (server.EQUIPMENT[variant][0], variant, tier)).lastrowid

    def test_weights_and_level_thresholds(self):
        self.assertIs(self.login["state"]["season"], True)
        factors = (22, 18, 14, 12, 10, 8, 7, 6, 5, 4, 3, 2.5, 2, 1.6, 1.4)
        empty = []
        for i, m in enumerate(factors):
            base = server.BASE_ZONES[i][2]
            legacy = tuple(round(n * (m if j < 3 else (m + 3) / 4)) for j, n in enumerate(base))
            self.assertEqual(server.drop_weights(i + 1, 2, 1), legacy)
            weights = server.drop_weights(i + 1, 2)
            self.assertEqual(server.ZONE_INFO[i]["chances"], [n / 10000 for n in weights])
            empty.append(server.ZONE_INFO[i]["empty"])
        self.assertEqual((empty[0], empty[-1]), (91, 85))
        self.assertTrue(all(a > b for a, b in zip(empty, empty[1:])))
        finale = server.drop_weights(15, 2)
        self.assertEqual(sum(finale[:3]), 7500)
        self.assertEqual(sum(finale[3:]), 142500)
        self.assertEqual([server.next_xp(n) for n in (1, 2, 5, 6, 7, 15)],
                         [5, 20, 125, 180, 570, 5850])

    def test_first_chest_boundaries_once_per_hero_in_first_three_minutes(self):
        self.assertEqual(server.FIRST_CHEST, (800000, 200000, 0, 0, 0, 0, 0, 0))
        for i, (roll, tier) in enumerate(((0, 0), (.799999, 0), (.8, 1), (.999999, 1))):
            token = self.game.login(f"NewHero{i}")["token"]
            self.game.rng = Draws(roll, 0)
            self.clock.ms += 180_000
            s = self.game.state(token)
            self.assertGreater(s["me"]["wins"], 1)
            self.assertEqual([it["rarity"] for it in s["items"]], [tier])
            self.assertEqual(s["me"]["opened"], s["me"]["wins"])
            self.assertEqual(next(r["value"] for r in s["ranks"]["opened"] if r["me"]), s["me"]["opened"])
            self.restart()
            self.clock.turns(24)
            self.assertEqual(self.game.state(token)["items"], s["items"])

    def test_salvage_only_free_owned_low_tiers_once(self):
        stranger = self.game.login("OtherHero")["token"]
        for tier, coins in enumerate((15, 40)):
            item = self.give(tier)
            with self.assertRaises(server.GameError):
                self.act("sell", item=item, price=1_000_000)
            with self.assertRaises(server.GameError):
                self.game.action(stranger, dict(action="salvage", item=item))
            self.act("equip", item=item)
            with self.assertRaises(server.GameError):
                self.act("salvage", item=item)
            before = self.act("unequip", item=item)
            after = self.act("salvage", item=item, coins=999999)
            self.assertEqual(after["items"], [])
            self.assertEqual(after["me"]["coins"] - before["me"]["coins"], coins)
            self.assertEqual(after["me"]["zats"], 0)
            with self.assertRaises(server.GameError):
                self.act("salvage", item=item)
        with self.assertRaises(server.GameError):
            self.act("salvage", item=self.give(2))

    def test_shop_is_fixed_anonymous_and_restocked_with_fresh_ids(self):
        self.assertEqual(server.COSTS, (1000, 2500, 60000, 150000, 350000, 850000, 2000000, 5000000))
        self.game.db.execute("UPDATE players SET zats=2000000 WHERE id=1")
        s = self.game.state(self.token)
        self.assertEqual(sorted(l["item"]["rarity"] for l in s["market"] if l["item"]["slot"] != "pet"),
                         [2, 2, 3, 3, 4])
        self.assertEqual(sum(l["item"]["slot"] == "pet" for l in s["market"]), 1)
        for lot in s["market"]:
            self.assertTrue(lot["shop"])
            self.assertFalse(lot["mine"])
            self.assertEqual(lot["price"], lot["item"]["base"])
            after = self.act("buy", lot=lot["id"], price=lot["price"])
            self.assertEqual(len(after["market"]), 6)
            self.assertIn(lot["item"]["id"], [it["id"] for it in after["items"]])
            self.assertNotIn(lot["id"], [l["id"] for l in after["market"]])
            new = after["market"][0]
            self.assertNotEqual(new["item"]["id"], lot["item"]["id"])
            for key in ("kind", "rarity", "upgrade", "base"):
                self.assertEqual(new["item"][key], lot["item"][key])
            with self.assertRaises(server.GameError):
                self.act("buy", lot=lot["id"])
        self.restart()
        result = self.game.state(self.token)
        self.assertEqual(result, after)
        for board in result["ranks"].values():
            self.assertEqual([r["name"] for r in board], ["FirstHero"])
        self.assertEqual(set(result["ranks"]), {"opened", "seconds", "power"})
        self.assertEqual(self.game._one("SELECT SUM(zats) AS n FROM players")["n"], 2000000)

    def test_limit_and_expiry_release_items_without_a_sale(self):
        self.act("farm", active=False)
        for _ in range(10):
            s = self.act("sell", item=self.give(2), price=60000)
        extra = self.give(2)
        with self.assertRaises(server.GameError):
            self.act("sell", item=extra, price=60000)
        lots = [l for l in s["market"] if l["mine"]]
        self.assertEqual(len(lots), 10)
        self.assertEqual(lots[0]["expiresAt"], self.clock.ms + 72 * 3600000)
        self.clock.ms += 72 * 3600000 - 1
        self.restart()
        self.assertEqual(len(self.game.state(self.token)["market"]), 16)
        self.clock.ms += 1
        s = self.game.state(self.token)
        self.assertEqual(len(s["market"]), 6)
        self.assertTrue(all(l["shop"] for l in s["market"]))
        self.assertFalse(any(it["listed"] for it in s["items"]))
        self.assertEqual(len(s["items"]), 11)
        self.assertEqual(s["me"]["zats"], 0)
        self.act("sell", item=extra, price=60000)

    def test_late_receipt_credits_once_without_buying_expired_item(self):
        w = Zallet("http://127.0.0.1:28232", "utest1" + "x" * 64)
        w.attach(self.game)
        buyer = self.game.login("OtherHero")
        self.game.action(buyer["token"], dict(action="farm", active=False))
        self.act("farm", active=False)
        item = self.give(2)
        lot = self.act("sell", item=item, price=60000)["market"][0]
        self.clock.ms = lot["expiresAt"]
        for _ in range(2):
            w.apply(self.game, "a" * 64, "orchard", 0, 60000, buyer["state"]["wallet"]["memo"], lot["id"])
        self.assertEqual(self.game.state(buyer["token"])["me"]["zats"], 60000)
        seller = self.game.state(self.token)
        self.assertEqual(seller["me"]["zats"], 0)
        self.assertEqual(seller["items"][0]["id"], item)
        self.assertFalse(seller["items"][0]["listed"])

    def test_old_save_preserves_gear_and_valid_lots(self):
        db = sqlite3.connect(":memory:", isolation_level=None)
        self.addCleanup(db.close)
        old = server.SCHEMA.replace(", expires INTEGER NOT NULL", "").replace("opened INTEGER", "legacy INTEGER")
        db.executescript(old)
        db.execute("INSERT INTO rooms(id,active,updated) VALUES(1,0,0)")
        db.execute("INSERT INTO players(name,normalized,digest,room) VALUES('OldHero','oldhero',?,1)",
                   (server.digest("oldtoken"),))
        for tier, price in [(0, 1000), (2, 6000), (2, 60000)]:
            item = db.execute("INSERT INTO items(owner,slot,variant,rarity) VALUES(1,'weapon',0,?)",
                              (tier,)).lastrowid
            db.execute("INSERT INTO lots(item,seller,price) VALUES(?,1,?)", (item, price))
        with server.Game(":memory:", self.clock, snapshot=db.serialize()).db as migrated:
            self.addCleanup(migrated.close)
            self.assertEqual(migrated.execute("SELECT COUNT(*) AS n FROM items WHERE owner=1").fetchone()["n"], 3)
            self.assertEqual(migrated.execute("SELECT item FROM lots WHERE seller=1").fetchall(), [{"item": 3}])
            self.assertEqual(migrated.execute("PRAGMA foreign_key_check").fetchall(), [])


class HTTPTests(unittest.TestCase):
    def setUp(self):
        self.clock = Clock()
        self.game = server.Game(":memory:", self.clock, Draws())
        self.addCleanup(self.game.close)
        self.http = server.make_server("127.0.0.1", 0, self.game)
        self.addCleanup(self.http.server_close)
        self.addCleanup(self.http.shutdown)
        threading.Thread(target=self.http.serve_forever, kwargs={"poll_interval": .02}, daemon=True).start()
        env = patch.dict(os.environ, VEILFALL_PROXY="0")
        env.start()
        self.addCleanup(env.stop)

    def call(self, path, payload=None, token=None, **headers):
        if token:
            headers["Authorization"] = "Bearer " + token
        conn = HTTPConnection(*self.http.server_address, timeout=8)
        try:
            data = json.dumps(payload).encode() if payload is not None else None
            conn.request("POST" if data else "GET", path, data, headers)
            response = conn.getresponse()
            body = response.read()
            self.assertEqual(int(response.headers["Content-Length"]), len(body))
            self.assertEqual(response.headers["Content-Security-Policy"], server.CSP)
            return response.status, response.headers, body
        finally:
            conn.close()

    def login(self, name, ip="192.0.2.1"):
        return self.call("/api/login", {"name": name}, **{"X-Forwarded-For": ip})

    def test_successful_registrations_only_sliding_window_and_proxy_opt_in(self):
        self.assertEqual(self.login("?")[0], 400)
        token = json.loads(self.login("Person0")[2])["token"]
        self.assertEqual(self.login("Person0")[0], 409)
        self.clock.ms += 1000
        for i in range(1, 5):
            self.assertEqual(self.login(f"Person{i}", f"192.0.2.{i}")[0], 200)
        self.assertEqual(self.login("Person5", "198.51.100.7")[0], 429)
        self.assertEqual(self.call("/api/state", token=token)[0], 200)
        self.clock.ms += 599000 - 1
        self.assertEqual(self.login("Person5")[0], 429)
        self.clock.ms += 1
        self.assertEqual(self.login("Person5")[0], 200)
        self.assertEqual(self.login("Person6")[0], 429)
        os.environ["VEILFALL_PROXY"] = "1"
        self.assertEqual(self.login("Person6", "invalid")[0], 429)
        self.assertEqual(self.login("Person6", "192.0.2.5, 127.0.0.1")[0], 429)
        self.assertEqual(self.login("Person6", "::ffff:127.0.0.1")[0], 429)
        self.assertEqual(self.login("Person6", "192.0.2.10")[0], 200)

    def test_concurrent_registration_limit(self):
        with ThreadPoolExecutor(6) as pool:
            codes = list(pool.map(lambda i: self.login(f"Hero{i}")[0], range(12)))
        self.assertEqual(sorted(codes), [200] * 5 + [429] * 7)

    def test_compression_and_csp(self):
        token = json.loads(self.login("Player")[2])["token"]
        call = lambda value: self.call("/api/state", token=token, **{"Accept-Encoding": value})
        _, headers, raw = call("br, *;q=1, gzip;q=0")
        self.assertNotIn("Content-Encoding", headers)
        self.assertEqual(headers["Vary"], "Accept-Encoding")
        for enc in ("br, GZip;q=0.5", "*", "gzip, deflate"):
            status, headers, data = call(enc)
            self.assertEqual((status, headers["Content-Encoding"]), (200, "gzip"))
            self.assertEqual(gzip.decompress(data), raw)
            self.assertLess(len(data), len(raw))
        for size in (1024, 1025):
            fields = []
            body = server.response_body(b"a" * size, "gzip", fields)
            self.assertEqual("Content-Encoding" in dict(fields), size > 1024)
        self.assertEqual(self.call("/")[0], 200)
        self.assertEqual(self.call("/api/state")[0], 401)
        self.assertNotIn("Content-Encoding", self.call("/missing", **{"Accept-Encoding": "gzip"})[1])

    def test_two_players_one_market(self):
        seller = json.loads(self.login("SellAccount")[2])
        buyer = json.loads(self.login("BuyAccount")[2])
        a, b = seller["token"], buyer["token"]
        # Only the local test ledger provides funds. The item comes from the shop.
        self.game.db.execute("UPDATE players SET zats=100000 WHERE id>0")
        shop = next(l for l in seller["state"]["market"] if l["price"] == 60000)
        def action(token, kind, **kw):
            status, _, data = self.call("/api/action", dict(action=kind, **kw), token)
            return status, json.loads(data)
        def reenter(token):
            return json.loads(self.call("/api/state", token=token)[2])
        status, stock = action(a, "buy", lot=shop["id"], price=shop["price"])
        self.assertEqual(status, 200)
        item = stock["items"][0]["id"]
        self.assertEqual(action(a, "sell", item=item, price=59999)[0], 400)
        status, sale = action(a, "sell", item=item, price=60000)
        self.assertEqual(status, 200)
        lot = next(l for l in sale["market"] if l["mine"])
        public = reenter(b)["market"]
        self.assertIn({**lot, "mine": False}, public)
        self.assertNotRegex(json.dumps(public), r"SellAccount|BuyAccount|seller|owner|buyer")
        self.assertEqual(action(b, "cancel", lot=lot["id"])[0], 409)
        self.assertEqual(action(b, "buy", lot=lot["id"], price=60000)[0], 200)
        left, right = reenter(a), reenter(b)
        self.assertEqual((left["me"]["zats"], right["me"]["zats"]), (100000, 40000))
        self.assertEqual(left["items"], [])
        self.assertEqual([it["id"] for it in right["items"]], [item])
        self.assertNotIn(lot["id"], [l["id"] for l in right["market"]])
        self.assertEqual(action(b, "buy", lot=lot["id"], price=60000)[0], 409)
        self.assertEqual(reenter(b), right)
