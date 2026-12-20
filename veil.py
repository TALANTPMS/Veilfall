"""Loot decided by a Zcash testnet block that does not exist yet.

A victory is sealed to the third block after the current tip. When that block is
mined and has one more on top, its hash decides the loot. Nobody, the operator
included, knows the hash at the moment of sealing. Anyone can repeat the
calculation from public data: public/veil.js does it in the browser.
"""
import hashlib
import hmac
import json
import threading
import time
import urllib.request

AHEAD = 3     # Two blocks can appear between two looks at the network, three almost never do.
DEPTH = 1     # One block on top, so a replaced tip does not open anything.
STALE = 90    # Seconds without the network after which nothing is sealed to a height.
LIMIT = 4_294_000_000    # The largest multiple of 1,000,000 below 2**32: no modulo bias.
EXPLORER = "https://api.testnet.cipherscan.app/api"


def rolls(block, hero, win, zone):
    """Two independent numbers from 0 to 999,999."""
    key, out, part = bytes.fromhex(block), [], 0
    while len(out) < 2:
        message = f"veilfall/chest/v1|{hero}|{win}|{zone}|{part}".encode()
        digest = hmac.new(key, message, hashlib.sha256).digest()
        for i in range(0, 32, 4):
            word = int.from_bytes(digest[i:i + 4], "big")
            if word < LIMIT and len(out) < 2:
                out.append(word % 1_000_000)
        part += 1
    return out


def loot(weights, zone, first, second):
    """None or [rarity, variant]. The weights are the published odds per million."""
    for rarity, weight in enumerate(weights):
        if first < weight:
            # Pets are the last half percent, from the third zone on.
            if zone >= 3 and second >= 995_000:
                return [rarity, 14 if second < 997_500 else 15]
            return [rarity, second * 14 // (995_000 if zone >= 3 else 1_000_000)]
        first -= weight
    return None


class Beacon:
    """Follows the testnet. Combat never waits for it: without the network victories stay sealed."""
    def __init__(self, url=EXPLORER, every=3, thread=True, clock=time.monotonic, timeout=8):
        self.url, self.clock, self.timeout = url, clock, timeout
        self.tip, self.at, self.hashes, self.wanted = None, 0, {}, set()
        self.lock, self.stop = threading.Lock(), threading.Event()
        if thread:
            threading.Thread(target=self._follow, args=(every,), daemon=True).start()

    def _follow(self, every):
        while not self.stop.is_set():
            self.refresh()
            self.stop.wait(every)

    def _get(self, path):
        request = urllib.request.Request(self.url + path, headers={"User-Agent": "veilfall"})
        with urllib.request.urlopen(request, timeout=self.timeout) as reply:
            return json.load(reply)

    @staticmethod
    def _block(block):
        height, value = int(block["height"]), block["hash"].lower()
        if height < 1 or len(bytes.fromhex(value)) != 32:
            raise ValueError("Unexpected block")
        return height, value

    def refresh(self):
        """One look at the network: the latest blocks, then a few older ones somebody waits for."""
        try:
            latest = dict(self._block(b) for b in self._get("/blocks?limit=20")["blocks"])
            tip = max(latest)
            with self.lock:
                missing = sorted(h for h in self.wanted if h <= tip - DEPTH and h not in latest)[:10]
            for height in missing:
                found, value = self._block(self._get(f"/block/{height}"))
                if found == height:
                    latest[height] = value
            with self.lock:
                for height, value in latest.items():
                    if height <= tip - DEPTH:
                        # The first answer stays: an opened block is never rewritten here.
                        self.hashes.setdefault(height, value)
                        self.wanted.discard(height)
                self.tip, self.at = max(tip, self.tip or 0), self.clock()
        except Exception as exc:
            print("Testnet beacon paused:", type(exc).__name__, flush=True)

    def online(self):
        return self.tip is not None and self.clock() - self.at < STALE

    def target(self):
        """The block for a victory right now, or 0 while the network is unknown."""
        return self.tip + AHEAD if self.online() else 0

    def hash(self, height):
        with self.lock:
            value = self.hashes.get(height)
            if value is None:
                self.wanted.add(height)
            return value

    def close(self):
        self.stop.set()
