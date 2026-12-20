"""Testnet-only: accept observations from our authenticated receiving wallet."""
from dataclasses import dataclass
from hmac import compare_digest
import os
import re
import time

from wallet import SCHEMA, DEPTH, Zallet

BATCH_LIMIT = 20
ONLINE_FOR_MS = 90000
ADDRESS_RE = re.compile(r"utest1[a-z0-9]{40,500}")
TOKEN_RE = re.compile(r"[a-f0-9]{64}")
MEMO_RE = re.compile(r"VEIL-[a-f0-9]{32}")
TX_RE = re.compile(r"[a-f0-9]{64}")
POOLS = {"orchard", "sapling", "ironwood"}


@dataclass(frozen=True)
class Relay:
    address: str
    token: str


@dataclass(frozen=True)
class WalletStatus:
    address: str
    last: float


def configured():
    address = os.getenv("VEILFALL_TESTNET_ADDRESS", "")
    token = os.getenv("VEILFALL_TESTNET_RELAY_TOKEN", "")
    if (os.getenv("VERCEL_ENV") == "preview" and ADDRESS_RE.fullmatch(address)
            and TOKEN_RE.fullmatch(token)):
        return Relay(address, token)
    return None


def authorized(relay, token):
    return bool(relay and TOKEN_RE.fullmatch(token) and compare_digest(relay.token, token))


def prepare(game, relay, now_ms):
    game.db.executescript(SCHEMA + """
    CREATE TABLE IF NOT EXISTS testnet_relay_health(
        id INTEGER PRIMARY KEY CHECK (id=1),
        seen INTEGER NOT NULL
    );
    """)
    bound = game._one("SELECT address FROM treasury")
    if bound and bound["address"] != relay.address:
        raise ValueError("Preview database already bound to another receiving address")
    if not bound:
        game.db.execute("INSERT INTO treasury VALUES(?)", (relay.address,))
    row = game._one("SELECT seen FROM testnet_relay_health WHERE id=1")
    live = bool(row and 0 <= now_ms - row["seen"] < ONLINE_FOR_MS)
    game.adapter = WalletStatus(relay.address, time.monotonic() if live else float("-inf"))


def validated(body, address):
    if body.get("network") != "testnet" or body.get("address") != address:
        raise ValueError("Network or destination mismatch")
    notes = body.get("receipts")
    if not isinstance(notes, list) or len(notes) > BATCH_LIMIT:
        raise ValueError("Invalid receipt batch")
    out = []
    for note in notes:
        if not isinstance(note, dict):
            raise ValueError("Invalid receipt")
        tx, pool, idx, amount, memo, lot, conf = (
            note.get(k) for k in ("txid", "pool", "index", "amount", "memo", "lot", "confirmations")
        )
        if (not isinstance(tx, str) or not TX_RE.fullmatch(tx)
                or not isinstance(pool, str) or pool not in POOLS
                or type(idx) is not int or not 0 <= idx <= 2**31-1
                or type(amount) is not int or not 1 <= amount <= 21_000_000*100_000_000
                or not isinstance(memo, str) or not MEMO_RE.fullmatch(memo)
                or type(lot) is not int or not 0 <= lot <= 2**53-1
                or type(conf) is not int or conf < DEPTH):
            raise ValueError("Invalid receipt fields")
        out.append((tx, pool, idx, amount, memo, lot))
    return out


def record(game, relay, now_ms, valid_notes):
    # The caller holds the shared snapshot lock for this full batch.
    # Use the same ledger and deduplication path as the local Zallet adapter.
    for receipt in valid_notes:
        Zallet.apply(game, *receipt)
    game.db.execute(
        "INSERT INTO testnet_relay_health VALUES(1,?) ON CONFLICT (id) DO UPDATE SET seen=excluded.seen",
        (now_ms,))
