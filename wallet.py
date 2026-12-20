"""Read-only Zallet adapter for a dedicated Zcash testnet receiving wallet.

Payments are detected from the wallet, never from browser-supplied txids.
The server ledger is custodial and closed-loop; no private keys or payouts.
"""
import base64
from decimal import Decimal, InvalidOperation
import json
import os
import re
import secrets
import threading
import time
import urllib.request
from urllib.parse import urlsplit

DEPTH = 3
SCHEMA = """
CREATE TABLE IF NOT EXISTS inbox(
    pid INTEGER PRIMARY KEY REFERENCES players, memo TEXT UNIQUE NOT NULL
);
CREATE TABLE IF NOT EXISTS receipts(
    txid TEXT, pool TEXT, idx INTEGER, pid INTEGER REFERENCES players,
    value INTEGER, at INTEGER, lot INTEGER, PRIMARY KEY(txid,pool,idx)
);
CREATE TABLE IF NOT EXISTS treasury(address TEXT PRIMARY KEY);
"""


def info(game, pid):
    adapter = getattr(game, 'adapter', None)
    if not adapter:
        return dict(mode='offline', online=False)
    row = game._one("SELECT memo FROM inbox WHERE pid=?", pid)
    if not row:
        memo = "VEIL-" + secrets.token_hex(16)
        game.db.execute("INSERT INTO inbox VALUES (?,?)", (pid, memo))
    else:
        memo = row['memo']
    return dict(mode="testnet", online=time.monotonic()-adapter.last < 45,
                address=adapter.address, memo=memo, confirmations=DEPTH)


class Zallet:
    def __init__(self, url, address, auth=''):
        u = urlsplit(url)
        if u.scheme != "http" or u.hostname not in ('127.0.0.1','localhost','::1') or u.username:
            raise ValueError("Use a local HTTP RPC endpoint")
        if not re.fullmatch(r"utest1[a-z0-9]{40,500}",address):
            raise ValueError("Expected a testnet unified address")
        self.address, self.url, self.auth, self.last = address, url, auth, float('-inf')

    def rpc(self,method,params):
        headers = {'Content-Type':'application/json'}
        if self.auth:
            headers['Authorization'] = 'Basic ' + base64.b64encode(self.auth.encode()).decode()
        payload = json.dumps(dict(jsonrpc="2.0", method=method, id=1, params=params)).encode()
        req = urllib.request.Request(self.url, payload, headers)
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open(req, timeout=8) as result:
            data = json.load(result, parse_float=Decimal)
        if data.get('error') or data.get('result') is None:
            raise ValueError("Zallet RPC unavailable")
        return data['result']

    def read(self):
        self.receivers = self.rpc("z_listunifiedreceivers", [self.address])
        if not isinstance(self.receivers,dict) or not any(self.receivers.get(k) for k in ("sapling","orchard")):
            raise ValueError("Missing shielded receiver")
        notes = self.rpc("z_listunspent", [DEPTH, 9999999, True, [self.address]])
        if not isinstance(notes,list):
            raise ValueError("Expected output list")
        return notes

    def attach(self, game):
        game.db.executescript(SCHEMA)
        with game._transaction():
            row = game._one("SELECT address FROM treasury")
            if row and row['address'] != self.address:
                raise ValueError("This database is bound to a different receiving wallet.")
            game.db.execute("INSERT OR IGNORE INTO treasury VALUES(?)", (self.address,))
            game.adapter = self

    def sync(self, game):
        for note in self.read():
            try:
                parsed = self.parse(note)
            except (KeyError, TypeError, ValueError, AttributeError, InvalidOperation):
                continue
            if parsed:
                self.apply(game, *parsed)
        self.last = time.monotonic()

    def parse(self, n):
        # An account filter alone does not distinguish diversifiers.
        receiver = self.receivers.get("orchard" if n['pool']=="ironwood" else n["pool"])
        if (not n.get('address') or n['address'] not in (self.address,receiver)
                or n.get("walletInternal") is not False or
                n['confirmations'] < DEPTH or n['pool'] not in ('orchard','sapling','ironwood')):
            return
        tx, i = n['txid'], n['outindex']
        if not re.fullmatch('[0-9a-fA-F]{64}', tx) or type(i) is not int or i < 0:
            return
        amount = n['valueZat']
        if not (type(amount) is int and 0 < amount <= 21000000*100000000):
            return
        memo = bytes.fromhex(n['memo']).rstrip(b'\0').decode('ascii')
        m = re.fullmatch(r'(VEIL-[a-f0-9]{32})(?:/([1-9][0-9]{0,16}))?', memo)
        if m:
            return tx.lower(), n['pool'], i, int(amount), m[1], int(m[2] or 0)

    @staticmethod
    def apply(game, tx, pool, i, amount, memo, lot):
        with game._transaction() as now:
            row = game._one("SELECT pid FROM inbox WHERE memo=?", memo)
            if not row:
                return
            pid = row['pid']
            added = game.db.execute("INSERT OR IGNORE INTO receipts VALUES(?,?,?,?,?,?,?)",
                                   (tx,pool,i,pid,amount,now,lot)).rowcount
            if not added:
                return
            game.db.execute('UPDATE players SET zats=zats+? WHERE id=?',(amount,pid))
            game._event(pid,now,'market',f'Zcash Testnet · +{amount} затоши')
            if lot:
                offer = game._one("SELECT * FROM lots WHERE id=?", lot)
                if offer and offer['seller'] != pid and amount == offer['price']:
                    game._buy(pid,lot,amount,now)
                else:
                    game._event(pid,now,'market','Лот недоступен или сумма отличается. Платёж зачислен на баланс.')

def start(game):
    url = os.environ.get('ZALLET_RPC')
    address = os.environ.get('ZALLET_ADDRESS')
    stop = threading.Event()
    if not url and not address:
        return stop.set
    if not url or not address:
        raise ValueError('Set both ZALLET_RPC and ZALLET_ADDRESS')
    adapter = Zallet(url, address, os.environ.get("ZALLET_AUTH", ""))
    adapter.attach(game)
    def loop():
        while not stop.is_set():
            try:
                adapter.sync(game)
            except Exception as exc:
                adapter.last = float('-inf')
                print('Zallet sync failed:', type(exc).__name__, flush=True)
            stop.wait(12)
    t = threading.Thread(target=loop,daemon=True)
    t.start()
    def finish():
        stop.set()
        t.join()
    return finish
