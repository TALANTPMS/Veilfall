"""zecd answers are replayed in the exact shape that zecd 0.11.0-rc1 returns."""
import json, os, tempfile, threading, unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from unittest.mock import patch

import wallet
from server import Game

ADDRESS = "utest1" + "x" * 64


class ZecdWallet(unittest.TestCase):
    def setUp(self):
        self.entries, self.chain, self.calls, self.auth = [], dict(chain="test", blocks=100, headers=100), [], []
        test = self

        class Rpc(BaseHTTPRequestHandler):
            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                test.calls.append(body["method"])
                test.auth.append(self.headers.get("Authorization"))
                if body["method"] == "getblockchaininfo":
                    result = test.chain
                else:
                    assert body["method"] == "z_listtransactions", body
                    count, skip = body["params"]
                    newest = test.entries[::-1][skip:skip + count]
                    result = newest[::-1]
                self.send_response(200)
                self.end_headers()
                self.wfile.write(json.dumps(dict(id=1, error=None, result=result)).encode())

            def log_message(self, *args):
                pass
        http = HTTPServer(("127.0.0.1", 0), Rpc)
        threading.Thread(target=http.serve_forever, daemon=True).start()
        self.addCleanup(http.server_close)
        self.addCleanup(http.shutdown)
        self.url = f"http://127.0.0.1:{http.server_port}"
        self.wallet = wallet.Zecd(self.url, ADDRESS)
        self.game = Game(":memory:", clock=lambda: 1000)
        self.addCleanup(self.game.close)
        self.wallet.attach(self.game)
        self.seller, self.buyer = (self.game.login(n)["token"] for n in ("Seller", "Buyer"))

    def me(self, token):
        return self.game.state(token)

    def list_item(self, price):
        seller = self.me(self.seller)["me"]["id"]
        item = self.game.db.execute("INSERT INTO items(owner,slot,variant,rarity) VALUES(?,?,?,?)",
                                    (seller, "weapon", 0, 3)).lastrowid
        self.game.action(self.seller, dict(action="sell", item=item, price=price))
        return item, next(l["id"] for l in self.me(self.buyer)["market"] if l["item"]["id"] == item)

    def pay(self, amount, lot="", confirmations=3, **changes):
        memo = self.me(self.buyer)["wallet"]["memo"] + (f"/{lot}" if lot else "")
        entry = dict(txid=f"{len(self.entries) + 1:064x}", status="mined", confirmations=confirmations, time=1,
                     walletconflicts=[], pool="ironwood", category="receive", amount=amount / 1e8,
                     amountZat=amount, address=ADDRESS, outindex=0, change=False, outgoing=False,
                     memo=memo.encode().hex(), memoStr=memo)
        entry.update(changes)
        self.entries.append(entry)
        return entry

    def test_purchase_is_visible_before_it_is_credited(self):
        item, lot = self.list_item(150_000)
        entry = self.pay(150_000, lot, confirmations=0, status="waiting")
        for depth in (0, 1, 2):
            entry.update(confirmations=depth, status="mined" if depth else "waiting")
            self.wallet.sync(self.game)
            state = self.me(self.buyer)
            self.assertEqual(state["wallet"]["incoming"], [dict(amount=150_000, lot=lot, confirmations=depth)])
            self.assertEqual(state["items"], [])
            # Nobody else learns about the payment.
            self.assertEqual(self.me(self.seller)["wallet"]["incoming"], [])
        entry.update(confirmations=3)
        for _ in range(3):
            self.wallet.sync(self.game)
        state = self.me(self.buyer)
        self.assertEqual([i["id"] for i in state["items"]], [item])
        self.assertEqual((state["wallet"]["incoming"], state["me"]["zats"]), ([], 0))
        self.assertEqual(self.me(self.seller)["me"]["zats"], 150_000)

    def test_wrong_amount_and_sold_lot_stay_on_the_balance(self):
        _, lot = self.list_item(150_000)
        self.pay(149_999, lot)
        self.pay(150_000, lot)
        self.pay(150_000, lot)
        self.wallet.sync(self.game)
        state = self.me(self.buyer)
        self.assertEqual((len(state["items"]), state["me"]["zats"]), (1, 299_999))

    def test_foreign_and_expired_entries_are_ignored(self):
        for change in (dict(category="send", amountZat=-5), dict(change=True), dict(status="expired"),
                       dict(address="utest1other"), dict(address=None), dict(pool="transparent"), dict(memo="00"),
                       dict(memo=None), dict(amountZat=0), dict(amountZat=1.5), dict(confirmations=None)):
            self.pay(100_000, **change)
        self.wallet.sync(self.game)
        self.assertEqual(self.me(self.buyer)["me"]["zats"], 0)
        self.assertEqual(self.wallet.incoming, {})

    def test_every_page_is_read_once(self):
        self.wallet.page = 4
        for _ in range(11):
            self.pay(1_000)
        self.wallet.sync(self.game)
        self.assertEqual(self.me(self.buyer)["me"]["zats"], 11_000)
        self.calls.clear()
        self.wallet.sync(self.game)
        self.assertEqual(self.calls.count("z_listtransactions"), 1)

    def test_unsynced_or_wrong_network_is_refused(self):
        self.pay(100_000)
        for chain in (dict(chain="main", blocks=100, headers=100), dict(chain="test", blocks=0, headers=100),
                      dict(chain="test", blocks=90, headers=100)):
            self.chain = chain
            with self.assertRaises(ValueError):
                self.wallet.sync(self.game)
        self.assertFalse(self.me(self.buyer)["wallet"]["online"])
        self.assertEqual(self.me(self.buyer)["me"]["zats"], 0)

    def test_cookie_is_read_again_after_a_restart(self):
        with tempfile.TemporaryDirectory() as folder:
            cookie = os.path.join(folder, ".cookie")
            env = dict(ZECD_RPC=self.url, ZECD_ADDRESS=ADDRESS, ZECD_COOKIE=cookie)
            with patch.dict(os.environ, env, clear=False):
                adapter = wallet.choose()
            for secret in ("__cookie__:one", "__cookie__:two"):
                with open(cookie, "w", encoding="ascii") as f:
                    f.write(secret)
                adapter.read()
        self.assertEqual(len(set(self.auth)), 2)

    def test_half_a_configuration_is_an_error(self):
        with patch.dict(os.environ, dict(ZECD_RPC=self.url), clear=False), self.assertRaises(ValueError):
            wallet.choose()


if __name__ == "__main__":
    unittest.main()
