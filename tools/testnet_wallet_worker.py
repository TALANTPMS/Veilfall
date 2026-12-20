"""Relay received Testnet outputs from a local, synced Zallet. Never sends ZEC."""
from collections import OrderedDict
import json
import os
from pathlib import Path
import re
import sys
import time
from urllib.parse import urlsplit
from urllib.request import Request, build_opener, HTTPRedirectHandler

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from wallet import Zallet  # noqa: E402
from payment_relay import BATCH_LIMIT, TOKEN_RE  # noqa: E402


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def expected_note(adapter, note):
    try:
        parsed = adapter.parse(note)
        if parsed and type(note["confirmations"]) is int:
            tx, pool, index, amount, memo, lot = parsed
            return {"txid": tx, "pool": pool, "index": index, "amount": amount,
                    "memo": memo, "lot": lot, "confirmations": note["confirmations"]}
    except (KeyError, TypeError, ValueError, AttributeError):
        pass
    return None


def main():
    url = os.environ["VEILFALL_TESTNET_SYNC_URL"]
    u = urlsplit(url)
    if (u.scheme != "https" or not re.fullmatch(r"veilfall[a-z0-9-]*\.vercel\.app", u.netloc)
            or u.path != "/api/wallet-sync" or u.query or u.fragment):
        raise SystemExit("Expected the HTTPS Veilfall relay URL")
    token = os.environ["VEILFALL_TESTNET_RELAY_TOKEN"]
    if not TOKEN_RE.fullmatch(token):
        raise SystemExit("Invalid relay credential")
    adapter = Zallet(os.environ["ZALLET_RPC"], os.environ["ZALLET_ADDRESS"],
                     os.environ.get("ZALLET_AUTH", ""))
    node_url = os.getenv("ZEBRA_RPC")
    node = Zallet(node_url, adapter.address, os.environ.get("ZEBRA_RPC_AUTH", "")) if node_url else adapter
    opener = build_opener(NoRedirect())
    seen = OrderedDict()

    def send(batch):
        data = {"network": "testnet", "address": adapter.address, "receipts": batch}
        req = Request(url, json.dumps(data, separators=(",", ":")).encode(),
                      {"Content-Type": "application/json", "Authorization": "Bearer " + token})
        with opener.open(req, timeout=15) as reply:
            if not json.load(reply).get("accepted"):
                raise ValueError("Relay rejected the observation")

    while True:
        try:
            chain = node.rpc("getblockchaininfo", [])
            done = chain.get("initial_block_download_complete")
            if done is None and "initialblockdownload" in chain:
                done = chain["initialblockdownload"] is False
            if done is None:
                done = chain.get("verificationprogress") == 1
            height = chain["blocks"]
            if (chain.get("chain") != "test" or done is not True or type(height) is not int
                    or height < 1 or height < max(chain.get("estimatedheight", height),
                                                  chain.get("headers", height)) - 2):
                raise ValueError("Expected a synced Zcash testnet node")
            pending = []
            for note in adapter.read():
                receipt = expected_note(adapter, note)
                if receipt:
                    key = (receipt["txid"], receipt["pool"], receipt["index"])
                    if key not in seen:
                        pending.append((key, receipt))
            if not pending:
                send([])
            for i in range(0, len(pending), BATCH_LIMIT):
                batch = pending[i:i+BATCH_LIMIT]
                send([receipt for _, receipt in batch])
                for key, _ in batch:
                    seen[key] = True
                    if len(seen) > 10000:
                        seen.popitem(last=False)
        except Exception as exc:
            print("Testnet sync paused:", type(exc).__name__, flush=True)
        time.sleep(15)


if __name__ == "__main__":
    main()
