"""Read-only zecd and Zallet adapters for a dedicated Zcash testnet receiving wallet.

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
                address=adapter.address, memo=memo, confirmations=DEPTH,
                # Seen on the network but not credited yet: [{amount, lot, confirmations}]
                incoming=getattr(adapter, 'incoming', {}).get(memo, []))


class Zallet:
    every = 12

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
            raise ValueError("Wallet RPC unavailable")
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


class Zecd(Zallet):
    """The same ledger over zecd, which follows the testnet without a full node.

    A wallet made with `zecd init --ufvk` is enough: it can see payments and cannot spend.
    """
    every, page = 5, 200

    def __init__(self, url, address, auth='', cookie=''):
        super().__init__(url, address, auth)
        # zecd writes a new cookie at every start, so the file is read again for each call.
        self.cookie, self.receivers, self.credited, self.incoming = cookie, {}, set(), {}

    def rpc(self, method, params):
        if self.cookie:
            with open(self.cookie, encoding='ascii') as f:
                self.auth = f.read().strip()
        return super().rpc(method, params)

    def read(self):
        chain = self.rpc('getblockchaininfo', [])
        if chain.get('chain') != 'test' or not chain['blocks'] or chain['headers'] - chain['blocks'] > 2:
            raise ValueError('Expected a synced Zcash testnet wallet')
        entries, skip = [], 0
        while True:
            page = self.rpc('z_listtransactions', [self.page, skip])
            entries += page
            skip += self.page
            if len(page) < self.page or all(self.key(e) in self.credited for e in page):
                return entries

    @staticmethod
    def key(entry):
        return entry.get('txid'), entry.get('pool'), entry.get('outindex')

    def sync(self, game):
        incoming = {}
        for entry in self.read():
            try:
                note = dict(txid=entry['txid'], pool=entry['pool'], outindex=entry['outindex'],
                            address=entry['address'], valueZat=entry['amountZat'], memo=entry['memo'],
                            walletInternal=entry['category'] != 'receive' or bool(entry['change']))
                parsed = self.parse({**note, 'confirmations': DEPTH})
                depth = entry['confirmations'] if entry['status'] == 'mined' else 0
                if not parsed or entry['status'] not in ('mined', 'waiting') or type(depth) is not int:
                    continue
            except (KeyError, TypeError, ValueError, AttributeError, InvalidOperation):
                continue
            if depth >= DEPTH:
                self.apply(game, *parsed)
                self.credited.add(self.key(entry))
            else:
                _, _, _, amount, memo, lot = parsed
                incoming.setdefault(memo, []).append(dict(amount=amount, lot=lot, confirmations=depth))
        self.incoming, self.last = incoming, time.monotonic()


def choose():
    """The adapter described by the environment, or None."""
    env = os.environ.get
    if env('ZECD_RPC') or env('ZECD_ADDRESS'):
        if not (env('ZECD_RPC') and env('ZECD_ADDRESS')):
            raise ValueError('Set both ZECD_RPC and ZECD_ADDRESS')
        return Zecd(env('ZECD_RPC'), env('ZECD_ADDRESS'), env('ZECD_AUTH', ''), env('ZECD_COOKIE', ''))
    if env('ZALLET_RPC') or env('ZALLET_ADDRESS'):
        if not (env('ZALLET_RPC') and env('ZALLET_ADDRESS')):
            raise ValueError('Set both ZALLET_RPC and ZALLET_ADDRESS')
        return Zallet(env('ZALLET_RPC'), env('ZALLET_ADDRESS'), env('ZALLET_AUTH', ''))


def start(game):
    stop = threading.Event()
    adapter = choose()
    if not adapter:
        return stop.set
    adapter.attach(game)
    def loop():
        while not stop.is_set():
            try:
                adapter.sync(game)
            except Exception as exc:
                adapter.last = float('-inf')
                print('Wallet sync failed:', type(exc).__name__, flush=True)
            stop.wait(adapter.every)
    t = threading.Thread(target=loop,daemon=True)
    t.start()
    def finish():
        stop.set()
        t.join()
    return finish
