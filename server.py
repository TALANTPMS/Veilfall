"""Standalone multiplayer game server. Run with Python 3.10 or newer."""
from __future__ import annotations

import argparse
import gzip
import hashlib
import ipaddress
import json
import mimetypes
import os
import random
import re
import secrets
import sqlite3
import threading
import time
import unicodedata
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit
from zlib import crc32

if __package__:
    from . import npc_effects, veil, wallet
else:
    import npc_effects
    import veil
    import wallet

PUBLIC = Path(__file__).resolve().parent / "public"
TURN_MS = 2400
REVIVE_TURNS = 2  # 4.8 seconds on the same deterministic AFK clock.
BATCH = 600
BULK_CHEST_LIMIT = 96
BULK_WIN_LIMIT = 2048
BULK_SCAN_LIMIT = 512
RARITIES = ("Обычный", "Необычный", "Редкий", "Эпический",
            "Мифический", "Легендарный", "Ультра", "Нереальный")
# Legacy inputs kept so chests earned under the old odds still verify.
BASE_ZONES = [
    ('Лесная опушка', ('slug', 'hare'), (3000, 800, 0, 0, 0, 0, 0, 0)),
    ('Глухая чаща', ('hare', 'slug'), (5100, 1100, 0, 0, 0, 0, 0, 0)),
    ('Волчий склон', ('wolf', 'hare'), (5600, 1400, 300, 0, 0, 0, 0, 0)),
    ('Кабаний кряж', ('boar', 'wolf'), (5900, 1600, 550, 0, 0, 0, 0, 0)),
    ('Горный тракт', ('bandit', 'boar'), (4900, 2050, 720, 180, 0, 0, 0, 0)),
    ('Медвежий утёс', ('bear', 'bandit'), (4400, 2200, 840, 300, 80, 0, 0, 0)),
    ('Замковые ворота', ('knight', 'bandit', 'bear'), (4000, 2400, 980, 380, 125, 35, 0, 0)),
    ('Чёрная цитадель', ('knight', 'knight', 'bandit'), (3600, 2871, 1281, 490, 180, 65, 13, 0)),
    ('Лавовый разлом', ('knight', 'bear', 'knight'), (3300, 3485, 1771, 590, 240, 90, 24, 0)),
    ('Пасть вулкана', ('dragon',), (3000, 4241, 2497, 750, 320, 140, 45, 7)),
    ('Ледяной перевал', ('frostwolf', 'frostwolf'), (2900, 5826, 3819, 820, 400, 175, 52, 8)),
    ('Погребённый акведук', ('relicguard', 'relicguard'), (2760, 7644, 5396, 950, 470, 210, 61, 9)),
    ('Топь блуждающих огней', ('bogbeast', 'frostwolf'), (2610, 9726, 7211, 1060, 545, 265, 73, 10)),
    ('Лунная обсерватория', ('starwarden', 'relicguard'), (2460, 11787, 8993, 1190, 635, 325, 98, 12)),
    ('Сердце Завесы', ('veilwyrm',), (2200, 14140, 11030, 1350, 750, 380, 135, 15)),
]
SEASON_MULTIPLIERS = (22, 18, 14, 12, 10, 8, 7, 6, 5, 4, 3, 2.5, 2, 1.6, 1.4)
FIRST_CHEST = (800000, 200000, 0, 0, 0, 0, 0, 0)
LEGACY_ZONES = [
    (name, foes, tuple(round(weight * (m if tier < 3 else 1 + (m - 1) / 4))
                       for tier, weight in enumerate(weights)))
    for (name, foes, weights), m in zip(BASE_ZONES, SEASON_MULTIPLIERS, strict=True)
]


# Version 2 odds per million, shared by loot rolls and the zone screen.
LOOT_VERSION = 2
ZONE_DROP_WEIGHTS = (
    (71000, 19000, 0, 0, 0, 0, 0, 0),
    (75000, 19500, 0, 0, 0, 0, 0, 0),
    (75000, 19500, 4500, 0, 0, 0, 0, 0),
    (74000, 22000, 7500, 0, 0, 0, 0, 0),
    (66000, 28500, 10500, 3500, 0, 0, 0, 0),
    (56000, 32500, 16500, 7000, 1500, 0, 0, 0),
    (47000, 34500, 22500, 11500, 2500, 500, 0, 0),
    (36000, 34500, 26500, 16000, 6500, 2000, 500, 0),
    (29000, 32000, 25500, 24500, 9500, 4000, 1000, 0),
    (23000, 28000, 23000, 30500, 16500, 6500, 2100, 400),
    (16000, 23000, 20500, 35500, 24500, 11000, 3800, 700),
    (10500, 17500, 17500, 41500, 30000, 16000, 6000, 1000),
    (7000, 11500, 13500, 46000, 36500, 21500, 7600, 1400),
    (3500, 5500, 8500, 50000, 39500, 28000, 10200, 1800),
    (1200, 1800, 4500, 54000, 43000, 31000, 12500, 2000),
)
ZONES = [(name, foes, weights) for (name, foes, _), weights
         in zip(BASE_ZONES, ZONE_DROP_WEIGHTS, strict=True)]


def drop_weights(zone, win, version=LOOT_VERSION):
    zones = LEGACY_ZONES if version == 1 else ZONES
    return FIRST_CHEST if win == 1 else zones[zone - 1][2]


ARENAS = ("wood", "wood", "day", "day", "day", "night", "night", "night", "fire", "fire",
          "frost", "aqueduct", "mire", "observatory", "veil")
BOSS_ZONES = {10: 3, 15: 3}
ZONE_INFO = [
    dict(id=i, name=name, level=i, arena=ARENAS[i-1], enemies=types, chances=[n / 10000 for n in weights],
         empty=(1000000 - sum(weights)) / 10000,
         petChance=(sum(weights) / 2_000_000 if i >= 3 else 0))
    for i, (name, types, weights) in enumerate(ZONES, 1)
]
MONSTERS = {"slug": "Лесной слизень", "hare": "Заяц", "wolf": "Волк", "boar": "Кабан",
            "bandit": "Разбойник", "bear": "Медведь", "knight": "Рыцарь", "dragon": "Дракон",
            "frostwolf": "Инейный волк", "relicguard": "Страж акведука",
            "bogbeast": "Болотный зверь", "starwarden": "Звёздный страж",
            "veilwyrm": "Змей Завесы"}
# HP spread by species (percent around the zone/party baseline), armor as
# a fraction of its base hit. Soft targets and heavy plates play differently.
ENEMY_VARIANCE = {
    "slug": (6, 0), "hare": (10, 0), "wolf": (12, 7), "boar": (14, 15),
    "bandit": (11, 9), "bear": (16, 9), "knight": (8, 20), "dragon": (7, 13),
    "frostwolf": (13, 9), "relicguard": (10, 20), "bogbeast": (18, 8),
    "starwarden": (12, 15), "veilwyrm": (6, 8),
}

# Slot, variant, ability, attack, armour, health, name. The first 14 variants are ordinary loot.
EQUIPMENT = (
    ("weapon", "weapon", "cleave", 5, 0, 0, "Клинок бури"),
    ("offhand", "shield", "shield", 0, 2, 12, "Башенный щит"),
    ("offhand", "dagger", "counter", 2, 1, 5, "Парный кинжал"),
    ("head", "head", None, 0, 1, 6, "Шлем разведчика"),
    ("shoulderL", "shoulderL", None, 0, 1, 3, "Левый наплечник"),
    ("shoulderR", "shoulderR", None, 0, 1, 3, "Правый наплечник"),
    ("chest", "chest", None, 0, 2, 8, "Кираса дозора"),
    ("belt", "belt", None, 1, 0, 4, "Пояс странника"),
    ("legs", "legs", None, 0, 1, 6, "Поножи стража"),
    ("knees", "knees", None, 0, 1, 2, "Наколенники"),
    ("bootL", "bootL", None, 1, 0, 3, "Левый сапог"),
    ("bootR", "bootR", None, 1, 0, 3, "Правый сапог"),
    ("enchant", "enchant", None, 3, 0, 0, "Руна остроты"),
    ("decor", "decor", None, 1, 0, 5, "Подвеска путника"),
    ("pet", "hawk", None, 7, 0, 10, "Ястреб"),
    ("pet", "hound", None, 3, 2, 20, "Гончая"),
)
COSTS = (1000, 2500, 60000, 150000, 350000, 850000, 2000000, 5000000)
SALVAGE = (15, 40)
MIN_TRADE_RARITY = 2
LOT_LIMIT = 10
LOT_TTL_MS = 72 * 60 * 60 * 1000
KEEPER_ID = 0
# (variant, rarity). Each lot is one specific, unupgraded item.
KEEPER_STOCK = ((0, 2), (1, 2), (2, 3), (6, 3), (12, 4), (14, 2))
# Behind a proxy that hides addresses everybody shares one limit, so a host can raise it.
LOGIN_LIMIT = int(os.getenv("VEILFALL_LOGIN_LIMIT", "5"))
LOGIN_WINDOW_MS = 10 * 60 * 1000
MAX_PRICE = 1_000_000_000
MAX_UPGRADE = 10
# Common gear is useful immediately without multiplying every slot through +10.
# Indexed by the original stable equipment IDs. Prices and upgrades stay unchanged.
COMMON_STATS = (
    (4, 0, 0), (0, 1, 8), (1, 0, 3), (0, 1, 3),
    (0, 0, 2), (0, 0, 2), (0, 2, 6), (0, 0, 2),
    (0, 1, 4), (0, 0, 2), (0, 0, 2), (0, 0, 2),
    (1, 0, 0), (0, 0, 2), (3, 0, 6), (1, 1, 8),
)
# HP %, extra attack, extra armor by zone. Early fights retain their pacing;
# late encounters pressure both offense and defense rather than just DPS.
ENCOUNTER_TUNING = (
    (100, 0, 0), (100, 0, 0), (105, 0, 0), (110, 1, 1), (116, 2, 2),
    (125, 3, 3), (135, 5, 4), (148, 7, 6), (163, 9, 8), (175, 13, 10),
    (190, 19, 13), (210, 26, 16), (232, 34, 19), (256, 43, 23), (285, 67, 29),
)


SCHEMA = """
CREATE TABLE IF NOT EXISTS rooms (
 id INTEGER PRIMARY KEY, code TEXT UNIQUE, leader INTEGER, zone INTEGER NOT NULL DEFAULT 1,
 active INTEGER NOT NULL DEFAULT 1, updated INTEGER NOT NULL, partial INTEGER NOT NULL DEFAULT 0,
 battle TEXT NOT NULL DEFAULT '{}'
);
CREATE TABLE IF NOT EXISTS players (
 id INTEGER PRIMARY KEY, name TEXT NOT NULL, normalized TEXT NOT NULL UNIQUE,
 digest TEXT UNIQUE NOT NULL, room INTEGER NOT NULL REFERENCES rooms,
 level INTEGER NOT NULL DEFAULT 1, xp INTEGER NOT NULL DEFAULT 0,
 coins INTEGER NOT NULL DEFAULT 0 CHECK(coins>=0), wins INTEGER NOT NULL DEFAULT 0,
 losses INTEGER NOT NULL DEFAULT 0, elapsed INTEGER NOT NULL DEFAULT 0,
 zats INTEGER NOT NULL DEFAULT 0 CHECK(zats>=0), opened INTEGER NOT NULL DEFAULT 0, power INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS members ON players(room);
CREATE TABLE IF NOT EXISTS registrations (address_hash TEXT NOT NULL, at INTEGER NOT NULL);
CREATE INDEX IF NOT EXISTS registration_time ON registrations(at);
CREATE INDEX IF NOT EXISTS registration_address ON registrations(address_hash);
CREATE TABLE IF NOT EXISTS items (
 id INTEGER PRIMARY KEY AUTOINCREMENT, owner INTEGER NOT NULL REFERENCES players, slot TEXT NOT NULL, variant INTEGER NOT NULL, upgrade INTEGER NOT NULL DEFAULT 0,
 rarity INTEGER NOT NULL, equipped INTEGER NOT NULL DEFAULT 0
);
CREATE UNIQUE INDEX IF NOT EXISTS one_per_slot ON items(owner,slot) WHERE equipped=1;
CREATE INDEX IF NOT EXISTS inventory ON items(owner);
CREATE TABLE IF NOT EXISTS lots (
 id INTEGER PRIMARY KEY AUTOINCREMENT, item INTEGER UNIQUE NOT NULL REFERENCES items,
 seller INTEGER NOT NULL REFERENCES players, price INTEGER NOT NULL CHECK(price>0), expires INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS seller_lots ON lots(seller);
CREATE TABLE IF NOT EXISTS chests (
 id INTEGER PRIMARY KEY AUTOINCREMENT, player INTEGER NOT NULL REFERENCES players,
 first INTEGER NOT NULL, last INTEGER NOT NULL, zone INTEGER NOT NULL, height INTEGER NOT NULL, hash TEXT, loot_version INTEGER NOT NULL DEFAULT 1
);
CREATE INDEX IF NOT EXISTS sealed_chests ON chests(height) WHERE hash IS NULL;
CREATE INDEX IF NOT EXISTS player_chests ON chests(player);
CREATE TABLE IF NOT EXISTS proofs (
 item INTEGER PRIMARY KEY REFERENCES items ON DELETE CASCADE, chest INTEGER NOT NULL, hero INTEGER NOT NULL,
 win INTEGER NOT NULL, zone INTEGER NOT NULL, height INTEGER NOT NULL, hash TEXT NOT NULL,
 loot_version INTEGER NOT NULL DEFAULT 1
);
CREATE TABLE IF NOT EXISTS events (
 id INTEGER PRIMARY KEY, player INTEGER NOT NULL REFERENCES players, at INTEGER NOT NULL,
 kind TEXT NOT NULL, text TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS history ON events(player,id DESC);
CREATE TABLE IF NOT EXISTS feed (
 id INTEGER PRIMARY KEY, name TEXT NOT NULL, item TEXT NOT NULL, rarity INTEGER NOT NULL, at INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS drops_by_time ON feed(at DESC,id DESC);
"""


# Confirmed old QA logins only; require exact case, six ASCII digits,
# and original creation evidence within a 15-second window. Fail open.
QA_ANCHORS = (
    ("PreviewQA", 1797758049000),
    ("ReviveQA", 1797760191585),
    ("TestnetQA", 1797762113831),
)
HUNT_STARTED = "Лесная опушка · Охота началась"


class GameError(Exception):
    def __init__(self, message, status=400):
        self.status = status
        super().__init__(message)


def require(condition, message, status=400):
    if not condition:
        raise GameError(message, status)


def digest(token):
    return hashlib.sha256(token.encode()).hexdigest()


def base_price(slot, tier):
    return COSTS[tier] * (5 if slot == "pet" else 1)


def proof_of(item):
    """Everything needed to recompute this item from a public block, or None."""
    if not item.get("proofHash"):
        return None
    return dict(hero=item["proofHero"], win=item["proofWin"], zone=item["proofZone"],
                height=item["proofHeight"], hash=item["proofHash"], lootVersion=item["proofLootVersion"])


ITEM_WITH_PROOF = """i.*, c.hero AS proofHero, c.win AS proofWin, c.zone AS proofZone,
    c.height AS proofHeight, c.hash AS proofHash, c.loot_version AS proofLootVersion"""


def catalog(item):
    slot, kind, skill, attack, armor, hp, name = EQUIPMENT[item["variant"]]
    tier, plus = item["rarity"], item["upgrade"]
    if tier == 0:
        attack, armor, hp = COMMON_STATS[item["variant"]]
        attack, armor, hp = (n + (n * plus + MAX_UPGRADE - 1) // MAX_UPGRADE for n in (attack, armor, hp))
    else:
        factor = (1, 2, 3, 5, 8, 12, 18, 26)[tier] + plus
        attack, armor, hp = (n * factor for n in (attack, armor, hp))
    base = base_price(slot, tier)
    cost = 0 if plus >= MAX_UPGRADE else 10 * (plus + 1) ** 2 * (tier + 1)
    return dict(id=item["id"], slot=slot, kind=kind, name=name, rarity=tier, skill=skill,
                attack=attack, armor=armor, hp=hp, base=base,
                upgrade=plus, cost=cost, equipped=bool(item["equipped"]), listed=bool(item.get("listed")),
                variant=item["variant"], proof=proof_of(item),
                sellable=tier >= MIN_TRADE_RARITY,
                salvage=SALVAGE[tier] if tier < len(SALVAGE) else 0)


def power_score(attack, armor, hp, skills):
    return attack * 5 + armor * 4 + hp + 20 * skills


def stats(p, equipment):
    n = p["level"] - 1
    attack, armor, hp = 12 + 5 * n, 2 + n, 54 + 18 * n
    s = dict(baseAttack=attack, baseArmor=armor, baseHp=hp, skills=[], pet=None)
    for item in equipment:
        attack += item["attack"]
        armor += item["armor"]
        hp += item["hp"]
        if item["skill"]:
            s["skills"].append(item["skill"])
        if item["slot"] == "pet":
            s["pet"] = item["kind"]
    s.update(attack=attack, armor=armor, maxHp=hp,
             power=power_score(attack, armor, hp, len(s["skills"])))
    return s


XP_PER_WIN = (1, 2, 3, 4, 5, 5, 6, 6, 7, 7, 8, 8, 9, 9, 10)


def next_xp(level):
    return 5 * level * level if level < 6 else 30 * level * level - 900


def battle_vitals(battle):
    return {hero["id"]: (hero["hp"], hero.get("shield", 0), hero.get("wardUsed", True))
            for hero in battle.get("heroes", ())}


def damage_range(attack):
    spread = max(1, attack // 10)
    return max(1, attack - spread), attack + spread


def roll_damage(battle, actor_id, base_attack, attack_key=0):
    # Replayable per-strike rolls: saved battles and offline catch-up must not
    # depend on poll frequency or consume the separate item-drop RNG.
    if "combatSeed" not in battle:
        return base_attack
    low, high = damage_range(base_attack)
    seed = f"{battle['combatSeed']}:{battle['round']}:{actor_id}:{attack_key}"
    return low + crc32(seed.encode()) % (high - low + 1)


def new_battle(players, zone, number=1, carry=None, revive_fallen=False):
    heroes = []
    carry = carry or {}
    for p in players:
        ident, cap = f"p{p['id']}", p["maxHp"]
        previous = carry.get(ident)
        hp, shield, ward_used = previous if previous is not None else (cap, 0, False)
        hp = min(cap, hp)
        revived = hp == 0 and revive_fallen
        if revived:
            hp, ward_used = cap, False
        if hp <= 0 or "shield" not in p["skills"]:
            shield = 0
        elif previous is None or revived:
            shield, ward_used = cap // 3, True
        else:
            shield = min(shield, cap // 3)
        heroes.append(dict(id=ident, name=p["name"], hp=hp, maxHp=cap,
                           shield=shield, wardUsed=ward_used))
    types = ZONES[zone-1][1]
    count = 1 if (zone == 1 or zone in BOSS_ZONES) else min(3, len(types) + len(players) - 1)
    if zone == 2 and len(players) == 1 and number % 2:
        count = 1
    seed = ':'.join(str(n) for n in (zone, number, *(p['id'] for p in players)))
    spawn_rng = random.Random(seed)
    enemies = []
    hp_percent, extra_attack, extra_armor = ENCOUNTER_TUNING[zone - 1]
    for i in range(count):
        kind = types[(number - 1 + i) % len(types)]
        hp = (32 + 8 * (zone - 1)) * (100, 76, 62)[count-1] // 100
        hp = hp * (100 + 50 * (len(players) - 1)) // 100
        hp = hp * BOSS_ZONES.get(zone, 1) * hp_percent // 100
        # Every fourth encounter is stronger. The following fight returns to normal.
        leader = number % 4 == 0 and zone not in BOSS_ZONES and i == 0
        hp = hp * (180 if number % 4 == 0 else 100) // 100
        spread, protection = ENEMY_VARIANCE[kind]
        spread_hp = max(1, hp * spread // 100)
        hp = spawn_rng.randint(max(1, hp - spread_hp), hp + spread_hp)
        attack = 10 + 5 * (zone - 1) // 2 + extra_attack
        armor = attack * protection // 100
        if protection:
            armor = max(1, armor + spawn_rng.choice((-1, 0, 1)))
        armor += extra_armor
        low, high = damage_range(attack)
        enemies.append(dict(id=f"e{i}", name=f"Вожак · {MONSTERS[kind]}" if leader else MONSTERS[kind],
                            type=kind, leader=leader,
                            hp=hp, maxHp=hp, shield=0, attack=attack, armor=armor,
                            minDamage=low, maxDamage=high))
    first = next((hero for hero in heroes if hero["hp"] > 0), heroes[0])
    battle = dict(heroes=heroes, enemies=enemies, turn=first["id"], round=1,
                  number=number, last=None, outcome=None, combatSeed=seed)
    if any(hero["hp"] == 0 for hero in heroes):
        battle["reviveTurns"] = REVIVE_TURNS
    return battle


def enemy_threat(enemy, player):
    """Compare effective hits to fall with that player's hits to win, one on one."""
    atk = max(1, player["attack"] - enemy.get("armor", 0))
    incoming = max(1, enemy["attack"] - player["armor"])
    vitality = player["maxHp"]
    if "shield" in player["skills"]:
        vitality += vitality // 3
    to_win = (enemy["maxHp"] + atk - 1) // atk
    to_fall = (vitality + incoming - 1) // incoming
    if to_win >= to_fall:
        return "danger"
    if to_win * 2 >= to_fall:
        return "even"
    return "low"


def combat_step(battle, players, at):
    """Resolve one living actor. Return 'win', 'loss' or 'hit'."""
    heroes, enemies = battle["heroes"], battle["enemies"]
    actors = heroes + enemies
    index = next(i for i, a in enumerate(actors) if a["id"] == battle["turn"])
    a = actors[index]
    impacts = []
    wounds = npc_effects.tick_afflictions(a) if index < len(heroes) else []
    if not a["hp"]:
        targets = []
        text = f"{a['name']} · " + " · ".join(wounds) + " · Герой пал"
    elif index < len(heroes):
        p = players[index]
        targets = [e for e in enemies if e["hp"] > 0]
        if "cleave" not in p["skills"]:
            targets = targets[:1]
        hits = []
        for i, target in enumerate(targets):
            base = p["attack"] if not i else max(1, p["attack"] * 7 // 10)
            raw = roll_damage(battle, a["id"], base, i)
            blocked = min(target.get("armor", 0), raw - 1)
            damage = min(target["hp"], raw - blocked)
            target["hp"] -= damage
            impact = dict(target=target["id"], damage=damage)
            if blocked:
                impact["blockedArmor"] = blocked
            impacts.append(impact)
            suffix = f" (броня −{blocked})" if blocked else ""
            hits.append(f"{target['name']} −{damage}" + suffix + (" (повержен)" if not target["hp"] else ""))
        verb = "Удар мечом" if "cleave" in p["skills"] else "Удар кулаком"
        if len(hits) > 1:
            verb = "Круговой удар"
        text = f"{a['name']} · {verb} → " + ", ".join(hits)
        if wounds:
            text = f"{a['name']} · " + " · ".join(wounds) + " · " + text
    else:
        living = [i for i, h in enumerate(heroes) if h["hp"]]
        target_i = living[(battle["round"] + index - len(heroes) - 1) % len(living)]
        h, p = heroes[target_i], players[target_i]
        targets = [h]
        damage = max(1, roll_damage(battle, a["id"], a["attack"]) - p["armor"])
        damage, blocked = npc_effects.take_hit(h, damage)
        impacts.append(dict(target=h["id"], damage=damage))
        text = f"{a['name']} → {h['name']} −{damage}"
        if blocked:
            text += f" · Щит поглотил {blocked}"
        ability = npc_effects.enemy_ability(a)
        if ability == "double" and h["hp"]:
            extra_roll = roll_damage(battle, a["id"], max(1, a["attack"] * 3 // 5), "extra")
            extra, absorbed = npc_effects.take_hit(h, max(1, extra_roll - p["armor"]))
            impacts[0]["damage"] += extra
            impacts[0]["strikes"] = 2
            text += f" · Двойной удар −{extra}"
            if absorbed:
                text += f" · Щит поглотил {absorbed}"
        elif ability in ("bleed", "burn") and npc_effects.add_affliction(h, ability, damage):
            text += f" · {npc_effects.LABELS[ability]} (2 хода)"
        if not h["hp"]:
            text += " · Герой пал"
        elif "counter" in p["skills"]:
            raw = roll_damage(battle, h["id"], max(1, p["attack"] * 3 // 5), f"counter:{a['id']}")
            blocked_armor = min(a.get("armor", 0), raw - 1)
            retaliation = min(a["hp"], raw - blocked_armor)
            a["hp"] -= retaliation
            impact = dict(target=a["id"], damage=retaliation)
            if blocked_armor:
                impact["blockedArmor"] = blocked_armor
            impacts.append(impact)
            text += f" · Контрудар −{retaliation}"
            if blocked_armor:
                text += f" (броня −{blocked_armor})"
            if not a["hp"]:
                text += " (враг повержен)"
    kind = "hit"
    if not any(e["hp"] for e in enemies):
        kind = "win"
    elif not any(h["hp"] for h in heroes):
        kind = "loss"
    else:
        while True:
            index = (index + 1) % len(actors)
            if index == 0:
                battle["round"] += 1
            if actors[index]["hp"]:
                battle["turn"] = actors[index]["id"]
                break
    if kind != "hit":
        battle.update(outcome=kind, turn=None)
    battle["last"] = dict(hits=impacts, actor=a["id"], targets=[t["id"] for t in targets],
                          text=text, at=at, kind=kind)
    return kind


class Game:
    """SQLite is authoritative. A transaction covers the clock, combat and all awards."""
    def __init__(self, db_path, clock=time.time, rng=None, *, snapshot=None, beacon=None):
        # With a beacon every victory is sealed to a future testnet block. Without one
        # (demo and tests) the server rolls at once and the item carries no proof.
        self.beacon = beacon
        self.clock = clock
        self.rng = rng if rng is not None else random.SystemRandom()
        self.lock = threading.RLock()
        self.db = sqlite3.connect(db_path, isolation_level=None, timeout=15, check_same_thread=False)
        self.db.row_factory = lambda cur, row: dict(zip([col[0] for col in cur.description], row))
        if snapshot is not None:
            self.db.deserialize(snapshot)
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.executescript(SCHEMA)
        with self._transaction(initializing=True) as now:
            self._prepare_season(now)

    def _prepare_season(self, now):
        # Old rows retain their original odds; new seals opt into the new table.
        for table in ("chests", "proofs"):
            if not self._one(f"SELECT 1 FROM pragma_table_info('{table}') WHERE name='loot_version'"):
                self.db.execute(f"ALTER TABLE {table} ADD COLUMN loot_version INTEGER NOT NULL DEFAULT 1")
        # A pre-season save can have cheaper lots, including common gear.
        # Retire those offers without changing ownership or charging anyone.
        if not self._one("SELECT 1 FROM pragma_table_info('players') WHERE name='opened'"):
            self.db.execute("ALTER TABLE players ADD COLUMN opened INTEGER NOT NULL DEFAULT 0")
        if not self._one("SELECT 1 FROM pragma_table_info('lots') WHERE name='expires'"):
            self.db.execute("ALTER TABLE lots ADD COLUMN expires INTEGER NOT NULL DEFAULT 0")
            kept = {}
            for row in self._all("""SELECT i.*,l.id AS lot,l.seller,l.price FROM lots l
                                    JOIN items i ON i.id=l.item ORDER BY l.id DESC"""):
                seller = row["seller"]
                if (row["rarity"] < MIN_TRADE_RARITY or row["price"] < catalog(row)["base"]
                        or kept.get(seller, 0) >= LOT_LIMIT):
                    self.db.execute("DELETE FROM lots WHERE id=?", (row["lot"],))
                else:
                    kept[seller] = kept.get(seller, 0) + 1
            self.db.execute("UPDATE lots SET expires=?", (now + LOT_TTL_MS,))
        self.db.execute("CREATE INDEX IF NOT EXISTS lot_expiry ON lots(expires)")
        if not self._one("SELECT 1 FROM players WHERE id=?", KEEPER_ID):
            self.db.execute("INSERT INTO rooms(id,active,updated) VALUES(?,0,?)", (KEEPER_ID, now))
            # Neither the internal name nor the digest can be produced by a login.
            self.db.execute("""INSERT INTO players(id,name,normalized,digest,room)
                               VALUES(?,'Смотритель','@keeper','!',?)""", (KEEPER_ID, KEEPER_ID))
            for variant, tier in KEEPER_STOCK:
                self._stock(variant, tier, now)

    def _stock(self, variant, tier, now):
        slot = EQUIPMENT[variant][0]
        item = self.db.execute("INSERT INTO items(owner,slot,variant,rarity) VALUES(?,?,?,?)",
                               (KEEPER_ID, slot, variant, tier)).lastrowid
        self._list(item, KEEPER_ID, base_price(slot, tier), now)

    def _list(self, item, seller, price, now):
        self.db.execute("INSERT INTO lots(item,seller,price,expires) VALUES(?,?,?,?)",
                        (item, seller, price, now + LOT_TTL_MS))

    def _expire_lots(self, now):
        # Run before wallet receipt lookup too. A late payment stays on balance.
        expired = self._all("SELECT item,price FROM lots WHERE expires<=? AND seller=?",
                            now, KEEPER_ID)
        self.db.execute("DELETE FROM lots WHERE expires<=?", (now,))
        for row in expired:
            self._list(row["item"], KEEPER_ID, row["price"], now)

    def close(self):
        with self.lock:
            self.db.close()

    @contextmanager
    def _transaction(self, *, initializing=False):
        with self.lock:
            self.db.execute("BEGIN IMMEDIATE")
            try:
                now = int(round(self.clock() * 1000))
                if not initializing:
                    self._expire_lots(now)
                    self.db.execute("DELETE FROM registrations WHERE at<=?", (now - LOGIN_WINDOW_MS,))
                yield now
                self.db.commit()
            except BaseException:
                self.db.rollback()
                raise

    def _one(self, sql, *args):
        return self.db.execute(sql, args).fetchone()

    def _all(self, sql, *args):
        return self.db.execute(sql, args).fetchall()

    def _auth(self, token):
        require(isinstance(token, str) and token, "Войдите в игру", 401)
        p = self._one("SELECT * FROM players WHERE digest=?", digest(token))
        require(p, "Сохранение не найдено на этом сервере", 401)
        return p

    def _players(self, room):
        rows = self._all("SELECT * FROM players WHERE room=? ORDER BY id", room)
        for p in rows:
            items = self._all("SELECT * FROM items WHERE owner=? AND equipped=1 ORDER BY slot", p["id"])
            p["gear"] = [catalog(it) for it in items]
            p.update(stats(p, p["gear"]))
        return rows

    def _room(self, room):
        r = self._one("SELECT * FROM rooms WHERE id=?", room)
        r["battle"] = json.loads(r["battle"])
        return r

    def _save(self, r):
        self.db.execute("""UPDATE rooms SET code=:code, leader=:leader, zone=:zone,
            active=:active, updated=:updated, partial=:partial, battle=:battle WHERE id=:id""",
            {**r, "battle": json.dumps(r["battle"], ensure_ascii=False, separators=(",", ":"))})

    def _event(self, pid, at, kind, text):
        self.db.execute("INSERT INTO events(player,at,kind,text) VALUES(?,?,?,?)", (pid, at, kind, text))

    def _new_room(self, now, leader=None, zone=1, active=True):
        return self.db.execute("INSERT INTO rooms(updated,leader,zone,active) VALUES(?,?,?,?)",
                               (now, leader, zone, active)).lastrowid

    def _restart(self, r, now, text, carry=None):
        players = self._players(r["id"])
        carry = battle_vitals(r["battle"]) if carry is None else carry
        r.update(battle=new_battle(players, r["zone"], carry=carry),
                 updated=max(now, r["updated"]), partial=0)
        for p in players:
            self._event(p["id"], now, "info", text)
            self.db.execute("UPDATE players SET power=:power WHERE id=:id", p)
        self._save(r)

    def login(self, name, *, address=None):
        require(isinstance(name, str), "Введите ник")
        name = unicodedata.normalize("NFC", name.strip())
        require(re.fullmatch(r"[\w -]{2,18}", name) and any(c.isalnum() for c in name),
                "Ник от 2 до 18 знаков. Буквы, цифры, пробел, дефис или подчёркивание")
        token = secrets.token_urlsafe(32)
        with self._transaction() as now:
            if address is not None:
                # The reservation commits only if this transaction creates a hero.
                addr = digest(address)
                count = self._one("SELECT COUNT(*) AS n FROM registrations WHERE address_hash=?", addr)
                require(count["n"] < LOGIN_LIMIT, "Не более 5 новых героев за 10 минут", 429)
                self.db.execute("INSERT INTO registrations VALUES(?,?)", (addr, now))
            key = name.casefold()
            require(not self._one("SELECT id FROM players WHERE normalized=?", key), "Ник уже занят", 409)
            room = self._new_room(now)
            pid = self.db.execute("INSERT INTO players(name,normalized,digest,room) VALUES(?,?,?,?)",
                                  (name, key, digest(token), room)).lastrowid
            r = self._room(room)
            r["leader"] = pid
            self._restart(r, now, HUNT_STARTED)
            return dict(token=token, state=self._snapshot(pid, r, now))

    def _seal(self, p, zone):
        """Promise the block before it exists. Victories in a row share one row."""
        height = self.beacon.target()
        row = self._one("""SELECT id FROM chests WHERE player=? AND last=? AND zone=? AND height=?
                           AND hash IS NULL AND loot_version=?""",
                        p["id"], p["wins"] - 1, zone, height, LOOT_VERSION)
        if row:
            self.db.execute("UPDATE chests SET last=? WHERE id=?", (p["wins"], row["id"]))
        else:
            self.db.execute("INSERT INTO chests(player,first,last,zone,height,loot_version) VALUES(?,?,?,?,?,?)",
                            (p["id"], p["wins"], p["wins"], zone, height, LOOT_VERSION))

    def _assign_chest_heights(self):
        # A win during an outage must use a future block, not an already known one.
        target = self.beacon.target() if self.beacon else 0
        if target:
            self.db.execute("UPDATE chests SET height=? WHERE height=0 AND hash IS NULL", (target,))

    def _ready_chest_hash(self, chest):
        if chest["hash"] or not self.beacon or not chest["height"]:
            return None
        tip = self.beacon.tip
        if tip is None or chest["height"] > tip - veil.DEPTH:
            return None
        # A cached confirmed hash stays usable if the network drops. A missing older
        # hash is fetched asynchronously by the beacon and is not ready yet.
        return self.beacon.hash(chest["height"])

    def _chest_payload(self, chest):
        row = {key: chest[key] for key in ("id", "first", "last", "zone", "height", "hash")}
        row["lootVersion"] = chest["loot_version"]
        row["ready"] = bool(self._ready_chest_hash(chest))
        row["items"] = ([p["item"] for p in self._all(
            "SELECT item FROM proofs WHERE chest=? ORDER BY item", chest["id"])] if chest["hash"] else [])
        return row

    def _open_chest_row(self, player, chest, block, now):
        """Award one owned, ready row inside the caller's write transaction."""
        pid, number = player["id"], chest["id"]
        self.db.execute("UPDATE chests SET hash=? WHERE id=?", (block, number))
        for win in range(chest["first"], chest["last"] + 1):
            found = veil.loot(drop_weights(chest["zone"], win, chest["loot_version"]), chest["zone"],
                              *veil.rolls(block, pid, win, chest["zone"]))
            if found:
                item = self._award(pid, player["name"], *found, now, f"Блок {chest['height']}")
                self.db.execute("""INSERT INTO proofs(item,chest,hero,win,zone,height,hash,loot_version)
                                   VALUES(?,?,?,?,?,?,?,?)""",
                                (item, number, pid, win, chest["zone"], chest["height"], block, chest["loot_version"]))
        chest["hash"] = block
        return self._chest_payload(chest)

    def _record_chest_openings(self, pid, opened, wins):
        if not opened:
            return
        self.db.execute("UPDATE players SET opened=opened+? WHERE id=?", (wins, pid))
        # Pending rows do not compete with history. Keep every row in this claim
        # available even when it is older than the ordinary 200 opened rows.
        keep = tuple(c["id"] for c in opened)
        slots = ",".join("?" for _ in keep)
        self.db.execute(f"""DELETE FROM chests WHERE player=? AND hash IS NOT NULL
            AND id NOT IN ({slots}) AND id < (SELECT id FROM chests WHERE player=? AND hash IS NOT NULL
            ORDER BY id DESC LIMIT 1 OFFSET 199)""", (pid, *keep, pid))

    def _claim_chest(self, token, raw_id):
        with self._transaction() as now:
            player = self._auth(token)
            number = self._number(raw_id)
            chest = self._one("SELECT * FROM chests WHERE id=? AND player=?", number, player["id"])
            require(chest, "Сундук не найден", 404)
            require(not chest["hash"], "Сундук уже открыт", 409)
            block = self._ready_chest_hash(chest)
            require(block, "Сундук ещё не готов", 409)
            opened = self._open_chest_row(player, chest, block, now)
            self._record_chest_openings(player["id"], [opened], chest["last"] - chest["first"] + 1)
            result = self._snapshot(player["id"], self._room(player["room"]), now)
            result["openedChest"] = opened
            return result

    def _claim_ready_chests(self, token, raw_cursor):
        with self._transaction() as now:
            player = self._auth(token)
            after = self._number(raw_cursor) if raw_cursor is not None else 0
            pid = player["id"]
            tip = self.beacon.tip if self.beacon else None
            candidates = [] if tip is None else self._all("""SELECT * FROM chests
                WHERE player=? AND hash IS NULL AND id>? AND height>0 AND height<=?
                ORDER BY id LIMIT ?""", pid, after, tip - veil.DEPTH, BULK_SCAN_LIMIT + 1)
            opened, wins, cursor, block_cache = [], 0, after, {}
            more = len(candidates) > BULK_SCAN_LIMIT
            for chest in candidates[:BULK_SCAN_LIMIT]:
                height = chest["height"]
                if height not in block_cache:
                    block_cache[height] = self._ready_chest_hash(chest)
                block = block_cache[height]
                if block:
                    count = chest["last"] - chest["first"] + 1
                    # A pre-existing oversized row must still be claimable atomically.
                    if len(opened) >= BULK_CHEST_LIMIT or (opened and wins + count > BULK_WIN_LIMIT):
                        more = True
                        break
                    opened.append(self._open_chest_row(player, chest, block, now))
                    wins += count
                cursor = chest["id"]
            self._record_chest_openings(pid, opened, wins)
            result = self._snapshot(pid, self._room(player["room"]), now)
            result.update(openedChests=opened, moreReadyChests=more,
                          nextReadyChestCursor=cursor if more else None)
            return result

    def _award(self, pid, name, tier, variant, at, source="Добыча"):
        slot, title = EQUIPMENT[variant][0], EQUIPMENT[variant][6]
        item = self.db.execute("INSERT INTO items(owner,slot,variant,rarity) VALUES(?,?,?,?)",
                               (pid, slot, variant, tier)).lastrowid
        self.db.execute("INSERT INTO feed(name,item,rarity,at) VALUES(?,?,?,?)", (name, title, tier, at))
        self._event(pid, at, "drop", f"{source} · {title} · {RARITIES[tier]}")
        return item

    def _drop(self, p, zone, at):
        # Count resolutions, including empty ones. A pending chest is not opened.
        p["opened"] += 1
        roll = int(self.rng.random() * 1_000_000)
        for tier, weight in enumerate(drop_weights(zone, p["wins"])):
            if roll < weight:
                variant_roll = self.rng.random()
                if zone >= 3 and variant_roll >= 0.995:
                    variant = 14 if variant_roll < 0.9975 else 15
                else:
                    variant = int(variant_roll * 14 / (0.995 if zone >= 3 else 1))
                self._award(p["id"], p["name"], tier, variant, at)
                return
            roll -= weight

    def _finish(self, p, zone, at, kind):
        name = ZONES[zone-1][0]
        if kind == "loss":
            p["losses"] += 1
            self._event(p["id"], at, kind, f"Поражение · {name}")
            return
        p["wins"] += 1
        coins = 4 + zone * 2
        p["coins"] += coins
        xp = XP_PER_WIN[zone - 1]
        p["xp"] += xp
        text = f"Победа · {name} · +{coins} монет · +{xp} опыта"
        while p["xp"] >= next_xp(p["level"]):
            p["xp"] -= next_xp(p["level"])
            p["level"] += 1
            p.update(stats(p, p["gear"]))
            text += f" · Уровень {p['level']}"
        self._event(p["id"], at, kind, text)
        if self.beacon:
            self._seal(p, zone)
        else:
            self._drop(p, zone, at)

    def _advance(self, r, now):
        if not r["active"] or now <= r["updated"]:
            return
        elapsed = now - r["updated"]
        due = r["partial"] + elapsed
        turns = min(BATCH, due // TURN_MS)
        if not turns:
            return
        players = self._players(r["id"])
        at = r["updated"] - r["partial"]
        r["partial"] = 0
        b = r["battle"]
        for _ in range(turns):
            at += TURN_MS
            if b.get("reviveTurns", 0):
                b["reviveTurns"] -= 1
                if b["reviveTurns"] == 0:
                    b = new_battle(players, r["zone"], b["number"] + bool(b["outcome"]),
                                   battle_vitals(b), revive_fallen=True)
                continue
            if b["outcome"]:
                # Only a fallen hero revives. Survivors retain their actual HP.
                b = new_battle(players, r["zone"], b["number"] + 1,
                               battle_vitals(b), revive_fallen=True)
                continue
            kind = combat_step(b, players, at)
            for p in players:
                self._event(p["id"], at, "hit", b["last"]["text"])
                if kind != "hit":
                    self._finish(p, r["zone"], at, kind)
            if kind != "hit" and any(h["hp"] == 0 for h in b["heroes"]):
                b["reviveTurns"] = REVIVE_TURNS
        for p in players:
            p["elapsed"] += at - r["updated"]
            self.db.execute("""UPDATE players SET elapsed=:elapsed, level=:level, xp=:xp, coins=:coins,
                wins=:wins, losses=:losses, opened=:opened, power=:power WHERE id=:id""", p)
            if turns > 20 or (p["elapsed"] // TURN_MS) % 40 < turns:
                self.db.execute("""DELETE FROM events WHERE player=? AND id < (
                    SELECT id FROM events WHERE player=? ORDER BY id DESC LIMIT 1 OFFSET 599)""",
                    (p["id"], p["id"]))
        r.update(updated=at, battle=b)
        self._save(r)

    def tick(self):
        """Run one bounded batch for each due room, yielding the lock between rooms."""
        with self.lock:
            rooms = self._all("SELECT id FROM rooms WHERE active=1 AND updated-partial+?<=?",
                              TURN_MS, round(self.clock() * 1000))
        for row in rooms:
            with self._transaction() as now:
                if self._one("SELECT id FROM rooms WHERE id=?", row["id"]):
                    self._advance(self._room(row["id"]), now)
        if self.beacon and self.beacon.online():
            with self.lock:
                unassigned = self._one("SELECT 1 FROM chests WHERE height=0 AND hash IS NULL LIMIT 1")
            if unassigned:
                with self._transaction():
                    self._assign_chest_heights()

    def state(self, token):
        with self._transaction() as now:
            p = self._auth(token)
            r = self._room(p["room"])
            self._advance(r, now)
            self._assign_chest_heights()
            return self._snapshot(p["id"], r, now)

    @staticmethod
    def _number(value, limit=2**53 - 1):
        require(type(value) is int and 0 < value <= limit, "Ожидается положительное целое число")
        return value

    def _owned(self, pid, number):
        item = self._one("""SELECT i.*, l.id AS listed FROM items i LEFT JOIN lots l ON l.item=i.id
                            WHERE i.id=? AND i.owner=?""", self._number(number), pid)
        require(item, "Предмет не найден", 409)
        require(not item["listed"], "Этот предмет уже выставлен на рынке", 409)
        return catalog(item)

    def _buy(self, pid, lot_id, price, now):
        """Called inside a transaction by the client command or confirmed wallet receipt."""
        offer = self._one("""SELECT i.*, l.seller, l.price FROM lots l JOIN items i ON i.id=l.item
                             WHERE l.id=?""", self._number(lot_id, 2**63 - 1))
        require(offer, "Лот уже недоступен", 409)
        item = catalog(offer)
        seller, amount = offer["seller"], offer["price"]
        require(pid != seller, "Собственный лот купить нельзя")
        require(seller == offer["owner"] and not item["equipped"], "Лот недоступен", 409)
        require(item["sellable"] and item["base"] <= amount <= MAX_PRICE, "Цена лота недействительна", 409)
        require(self._number(price, MAX_PRICE) == amount, "Цена отличается от цены лота", 409)
        debit = self.db.execute("""UPDATE players SET zats=zats-?
                                   WHERE id=? AND zats>=?""", (amount, pid, amount))
        require(debit.rowcount == 1, "Недостаточно средств Zcash Testnet", 409)
        self.db.execute("UPDATE players SET zats=zats+? WHERE id=?", (amount, seller))
        self.db.execute("UPDATE items SET owner=? WHERE id=?", (pid, item["id"]))
        self.db.execute("DELETE FROM lots WHERE id=?", (lot_id,))
        self._event(pid, now, "market", f"Покупка · {item['name']} · −{amount} затоши")
        if seller == KEEPER_ID:
            self._stock(offer["variant"], offer["rarity"], now)
        else:
            self._event(seller, now, "market", f"Продажа · {item['name']} · +{amount} затоши")

    def _market(self, pid, data, now):
        action = data["action"]
        if action in ("sell", "salvage"):
            item = self._owned(pid, data.get("item"))
            require(not item["equipped"], "Сначала снимите предмет")
            if action == "salvage":
                coins = item["salvage"]
                require(coins, "Разобрать можно только обычный или необычный предмет")
                self.db.execute("DELETE FROM items WHERE id=?", (item["id"],))
                self.db.execute("UPDATE players SET coins=coins+? WHERE id=?", (coins, pid))
                self._event(pid, now, "info", f"Разбор · {item['name']} · +{coins} монет")
                return
            require(item["sellable"], "На рынке продаются предметы от редкого и выше")
            count = self._one("SELECT COUNT(*) AS n FROM lots WHERE seller=?", pid)
            require(count["n"] < LOT_LIMIT, "Можно выставить не более 10 лотов", 409)
            price = self._number(data.get("price"), MAX_PRICE)
            require(price >= item["base"], f"Минимальная цена {item['base']} затоши")
            self._list(item["id"], pid, price, now)
            self._event(pid, now, "market", f"Выставлено · {item['name']} · {price} затоши")
        else:
            lot = self._number(data.get("lot"))
            if action == "cancel":
                deleted = self.db.execute("DELETE FROM lots WHERE id=? AND seller=?", (lot, pid))
                require(deleted.rowcount == 1, "Ваш лот не найден", 409)
                self._event(pid, now, "market", "Лот снят с продажи")
            else:
                row = self._one("SELECT price FROM lots WHERE id=?", lot)
                require(row, "Лот уже недоступен", 409)
                self._buy(pid, lot, data.get("price", row["price"]), now)

    def _equipment(self, pid, r, data, now):
        action = data["action"]
        item = self._owned(pid, data.get("item"))
        if action == "upgrade":
            price = item["cost"]
            require(price, "Улучшено до максимума")
            paid = self.db.execute("UPDATE players SET coins=coins-? WHERE id=? AND coins>=?",
                                   (price, pid, price))
            require(paid.rowcount == 1, "Недостаточно монет", 409)
            self.db.execute("UPDATE items SET upgrade=upgrade+1 WHERE id=?", (item["id"],))
            text = f"Улучшение · {item['name']} +{item['upgrade'] + 1} · −{price} монет"
        elif action == "equip":
            require(not item["equipped"], "Предмет уже надет")
            self.db.execute("UPDATE items SET equipped=0 WHERE owner=? AND slot=?", (pid, item["slot"]))
            self.db.execute("UPDATE items SET equipped=1 WHERE id=?", (item["id"],))
            text = "Надето · " + item["name"]
        else:
            require(item["equipped"], "Предмет уже снят")
            self.db.execute("UPDATE items SET equipped=0 WHERE id=?", (item["id"],))
            text = "Снято · " + item["name"]
        self._event(pid, now, "info", text)
        self._refresh_equipment(pid, r)

    def _equip_best(self, pid, r, now):
        """Maximize additive hero power by picking the best owned item per slot."""
        best = {}
        for row in self._all("""SELECT i.* FROM items i LEFT JOIN lots l ON l.item=i.id
                             WHERE i.owner=? AND l.id IS NULL""", pid):
            item = catalog(row)
            score = power_score(item["attack"], item["armor"], item["hp"], bool(item["skill"]))
            # Keep the current item on a tie; otherwise pick consistently by ID.
            rank = (score, item["equipped"], -item["id"])
            slot = item["slot"]
            if slot not in best or rank > best[slot][0]:
                best[slot] = (rank, item)
        changed = [item for _, item in best.values() if not item["equipped"]]
        if not changed:
            return 0
        self.db.executemany("UPDATE items SET equipped=0 WHERE owner=? AND slot=? AND equipped=1",
                            ((pid, item["slot"]) for item in changed))
        self.db.executemany("UPDATE items SET equipped=1 WHERE id=?",
                            ((item["id"],) for item in changed))
        self._event(pid, now, "info", f"Обновлено слотов: {len(changed)}")
        self._refresh_equipment(pid, r)
        return len(changed)

    def _refresh_equipment(self, pid, r):
        p = next(p for p in self._players(r["id"]) if p["id"] == pid)
        self.db.execute("UPDATE players SET power=:power WHERE id=:id", p)
        battle = r["battle"]
        h = next(h for h in battle["heroes"] if h["id"] == f"p{pid}")
        h.update(maxHp=p["maxHp"], hp=min(h["hp"], p["maxHp"]))
        if "shield" not in p["skills"]:
            h["shield"] = 0
        elif h["hp"] > 0 and not h["wardUsed"] and not battle["outcome"]:
            h.update(wardUsed=True, shield=h["maxHp"] // 3)
        self._save(r)

    def _stamp(self, r, now):
        # Settle a partial turn before changing participants, zone or pause state.
        if r["active"] and now > r["updated"]:
            delta = now - r["updated"]
            self.db.execute("UPDATE players SET elapsed=elapsed+? WHERE room=?", (delta, r["id"]))
            r["partial"] += delta
        r["updated"] = max(now, r["updated"])
        self._save(r)

    def _party(self, p, r, destination, data, now):
        pid = p["id"]
        if data["action"] == "create":
            require(not r["code"], "Вы уже в группе")
            while True:
                code = "".join(secrets.choice("ABCDEFGHJKLMNPQRSTUVWXYZ23456789") for _ in range(6))
                if not self._one("SELECT id FROM rooms WHERE code=?", code):
                    break
            r["code"] = code
            self._save(r)
            self._event(pid, now, "info", "Комната создана")
            return r
        if data["action"] == "join":
            require(not r["code"], "Сначала выйдите из своей группы")
            require(len(self._players(destination["id"])) < 3, "В группе уже три героя", 409)
            require(p["level"] >= destination["zone"], "Сначала откройте зону этой группы")
            carry = {**battle_vitals(r["battle"]), **battle_vitals(destination["battle"])}
            self._stamp(self._room(r["id"]), now)
            self._stamp(destination, now)
            self.db.execute("UPDATE players SET room=? WHERE id=?", (destination["id"], pid))
            self.db.execute("DELETE FROM rooms WHERE id=?", (r["id"],))
            self._restart(destination, now, f"{p['name']} в группе · Новый бой", carry)
            return destination
        require(r["code"], "Вы уже играете соло")
        self._stamp(r, now)
        carry = battle_vitals(r["battle"])
        solo_id = self._new_room(now, pid, r["zone"], False)
        self.db.execute("UPDATE players SET room=? WHERE id=?", (solo_id, pid))
        others = self._players(r["id"])
        if others:
            if r["leader"] == pid:
                r["leader"] = others[0]["id"]
            self._restart(r, now, f"{p['name']} покидает группу · Новый бой")
        else:
            self.db.execute("DELETE FROM rooms WHERE id=?", (r["id"],))
        solo = self._room(solo_id)
        self._restart(solo, now, "Соло · Охота на паузе", carry)
        return solo

    def action(self, token, data):
        require(isinstance(data, dict), "Неверный запрос")
        action = data.get("action")
        if action == "openChest":
            # Claiming inventory loot cannot affect a battle already in progress.
            return self._claim_chest(token, data.get("chest"))
        if action == "openReadyChests":
            return self._claim_ready_chests(token, data.get("afterChest"))
        # Finish pending history in bounded commits before commands can change gear or membership.
        while True:
            with self._transaction() as now:
                p = self._auth(token)
                pid = p["id"]
                r = self._room(p["room"])
                destination = None
                rooms = [r]
                if action == "join":
                    code = data.get("code")
                    require(isinstance(code, str), "Введите код комнаты")
                    target = self._one("SELECT id FROM rooms WHERE code=?", code.strip().upper())
                    require(target and target["id"] != r["id"], "Комната не найдена или вы уже в ней", 409)
                    destination = self._room(target["id"])
                    rooms.append(destination)
                for room in rooms:
                    self._advance(room, now)
                if any(self._behind(room, now) for room in rooms):
                    continue
                if action in ("farm", "zone"):
                    require(r["leader"] == pid, "Управлять охотой может только лидер", 409)
                    self._stamp(r, now)
                    if action == "farm":
                        active = data.get("active")
                        require(type(active) is bool, "Неверное состояние охоты")
                        if active != bool(r["active"]):
                            r["active"] = int(active)
                            self._save(r)
                            for member in self._players(r["id"]):
                                self._event(member["id"], now, "info",
                                            "Охота продолжается" if active else "Охота на паузе")
                    else:
                        zone = self._number(data.get("zone"), len(ZONES))
                        require(all(m["level"] >= zone for m in self._players(r["id"])),
                                "Все участники должны открыть эту зону")
                        if zone != r["zone"]:
                            r["zone"] = zone
                            self._restart(r, now, "Новая зона · " + ZONES[zone-1][0])
                elif action in ("join", "create", "leave"):
                    r = self._party(self._auth(token), r, destination, data, now)
                elif action == "equipBest":
                    updated = self._equip_best(pid, r, now)
                    return dict(self._snapshot(pid, r, now), equippedBestCount=updated)
                elif action in ("equip", "unequip", "upgrade"):
                    self._equipment(pid, r, data, now)
                elif action in ("sell", "buy", "cancel", "salvage"):
                    self._market(pid, data, now)
                else:
                    raise GameError("Неизвестное действие")
                return self._snapshot(pid, r, now)

    def _chain(self):
        if not self.beacon:
            return None
        return dict(tip=self.beacon.tip, online=self.beacon.online(), depth=veil.DEPTH,
                    firstChances=[n / 10000 for n in FIRST_CHEST],
                    legacyChances=[[n / 10000 for n in weights] for _, _, weights in LEGACY_ZONES])

    def _chests(self, pid):
        """Oldest unclaimed chests first so long AFK sessions cannot hide the starter chest."""
        rows = self._all("""SELECT id,first,last,zone,height,hash,loot_version FROM chests
                            WHERE player=? AND hash IS NULL ORDER BY id LIMIT 50""", pid)
        rows += self._all("""SELECT id,first,last,zone,height,hash,loot_version FROM chests
                             WHERE player=? AND hash IS NOT NULL ORDER BY id DESC LIMIT 8""", pid)
        return [self._chest_payload(row) for row in rows]

    @staticmethod
    def _behind(r, now):
        return bool(r["active"] and now - r["updated"] + r["partial"] >= TURN_MS)

    def _public_qa_names(self):
        # No mutations: even hidden QA accounts retain their own inventory and log.
        checks, params = [], []
        for prefix, timestamp in QA_ANCHORS:
            checks.append("(p.name GLOB ? AND e.at >= ? AND e.at < ?)")
            params.extend((prefix + "[0-9]" * 6, timestamp - 7500, timestamp + 7500))
        if not checks:
            return ()
        where = " OR ".join(checks)
        return tuple(r["name"] for r in self._all(f"""SELECT p.name FROM players p
            JOIN events e ON e.id = (SELECT id FROM events WHERE player=p.id ORDER BY id LIMIT 1)
            WHERE ({where}) AND e.kind='info' AND e.text=?""", *params, HUNT_STARTED))

    def _snapshot(self, pid, r, now):
        players = self._players(r["id"])
        p = next(m for m in players if m["id"] == pid)
        me = {k: p[k] for k in ("id", "name", "level", "xp", "coins", "zats", "wins", "losses",
                                "opened", "attack", "armor", "maxHp", "power", "skills", "pet",
                                "baseAttack", "baseArmor", "baseHp")}
        fraction = max(0, now - r["updated"]) if r["active"] else 0
        me.update(nextXp=next_xp(p["level"]), maxZone=min(len(ZONES), p["level"]),
                  seconds=(p["elapsed"] + fraction) // 1000)
        items = [catalog(it) for it in self._all(f"""SELECT {ITEM_WITH_PROOF},l.id AS listed FROM items i
            LEFT JOIN lots l ON l.item=i.id LEFT JOIN proofs c ON c.item=i.id WHERE i.owner=? ORDER BY i.id DESC""", pid)]
        offers = self._all(f"""SELECT {ITEM_WITH_PROOF}, l.id AS listed,l.price,l.seller,l.expires FROM lots l
                              JOIN items i ON i.id=l.item LEFT JOIN proofs c ON c.item=i.id ORDER BY l.id DESC""")
        market = [dict(id=it["listed"], price=it["price"], mine=it["seller"] == pid,
                       shop=it["seller"] == KEEPER_ID, expiresAt=it["expires"], item=catalog(it)) for it in offers]
        party = dict(code=r["code"], leader=r["leader"],
                     members=[{key: m[key] for key in ("id", "name", "level", "power", "pet")}
                              for m in players])
        for m, member in zip(players, party["members"]):
            member["gear"] = [{k: gear[k] for k in ("slot", "kind", "rarity", "upgrade")}
                              for gear in m["gear"]]
        battle = dict(**r["battle"], zone=r["zone"], active=bool(r["active"]),
                      catchingUp=self._behind(r, now), duration=TURN_MS,
                                             remaining=max(0, TURN_MS - r["partial"] - fraction),
                       reviveRemaining=max(0, r["battle"].get("reviveTurns", 0) * TURN_MS
                                           - r["partial"] - fraction))
        battle.pop("combatSeed", None)
        me["minDamage"], me["maxDamage"] = damage_range(me["attack"])
        battle["enemies"] = [
            dict({"armor": 0, "minDamage": enemy["attack"], "maxDamage": enemy["attack"]},
                 **enemy, level=r["zone"], ability=npc_effects.ability_name(enemy))
            for enemy in battle["enemies"]
        ]
        log = self._all("SELECT id,at,text,kind FROM events WHERE player=? ORDER BY id DESC LIMIT 100", pid)
        results = self._all("""SELECT id,at,text,kind FROM events WHERE player=?
                              AND kind IN ('win','loss') ORDER BY id DESC LIMIT 50""", pid)
        hidden = self._public_qa_names()
        placeholders = ",".join("?" for _ in hidden)
        feed_where = f"WHERE name NOT IN ({placeholders})" if hidden else ""
        ranks_where = f"AND p.name NOT IN ({placeholders})" if hidden else ""
        feed = self._all(f"SELECT * FROM feed {feed_where} ORDER BY at DESC,id DESC LIMIT 30", *hidden)
        ranks = {}
        for key, expr in (("seconds", "(elapsed+active*MAX(0,?-updated))/1000"),
                          ("opened", "opened"), ("power", "power")):
            args = (pid, now) if key == "seconds" else (pid,)
            rows = self._all(f"""SELECT p.name,p.id=? AS me,{expr} AS value
                                 FROM players p JOIN rooms r ON r.id=p.room
                                 WHERE p.id != ? {ranks_where}
                                 ORDER BY value DESC,p.id LIMIT 100""", *args, KEEPER_ID, *hidden)
            for row in rows:
                row["me"] = bool(row["me"])
            ranks[key] = rows
        return dict(season=True, me=me, items=items, zones=ZONE_INFO, rarities=RARITIES, party=party,
                    battle=battle, enemyThreats={e["id"]: enemy_threat(e, p) for e in battle["enemies"]},
                    log=log, results=results, market=market, feed=feed, ranks=ranks,
                    chain=self._chain(), chests=self._chests(pid),
                    wallet=wallet.info(self, p["id"]))


CSP = ("default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; "
       "connect-src 'self' https://api.testnet.cipherscan.app; base-uri 'none'; "
       "form-action 'none'; frame-ancestors 'none'")


def client_address(peer, forwarded):
    # The one trusted reverse proxy must append or replace the final address.
    if os.getenv("VEILFALL_PROXY") == "1" and forwarded:
        candidate = forwarded.rsplit(",", 1)[-1].strip()
        try:
            if "%" not in candidate:
                peer = str(ipaddress.ip_address(candidate))
        except ValueError:
            pass
    try:
        ip = ipaddress.ip_address(peer)
    except ValueError:
        return "unknown"
    return str(getattr(ip, "ipv4_mapped", None) or ip)


def accepts_gzip(header):
    # An explicit gzip;q=0 overrides a wildcard in either order.
    wildcard = False
    for part in header.lower().split(","):
        encoding, _, params = part.partition(";")
        encoding = encoding.strip()
        if encoding not in ("gzip", "*"):
            continue
        q = params.strip().partition("=")
        try:
            enabled = not params or (q[0].strip() == "q" and 0 < float(q[2]) <= 1)
        except ValueError:
            enabled = False
        if encoding == "gzip":
            return enabled
        wildcard = enabled
    return wildcard


def response_body(content, accept_encoding, headers):
    headers.append(("Content-Security-Policy", CSP))
    if len(content) > 1024:
        headers.append(("Vary", "Accept-Encoding"))
        if accepts_gzip(accept_encoding):
            headers.append(("Content-Encoding", "gzip"))
            return gzip.compress(content, compresslevel=1)
    return content


def make_server(host, port, game):
    class Handler(BaseHTTPRequestHandler):
        def _reply(self, status, content, mime="application/json; charset=utf-8"):
            if not isinstance(content, bytes):
                content = json.dumps(content, ensure_ascii=False).encode()
            headers = []
            content = response_body(content, ",".join(self.headers.get_all("Accept-Encoding", [])), headers)
            self.send_response(status)
            for key, value in headers:
                self.send_header(key, value)
            self.send_header("Content-Type", mime)
            self.send_header("Content-Length", str(len(content)))
            cache = "private, max-age=3600" if mime.startswith(("image/", "font/")) else "no-store"
            self.send_header("Cache-Control", cache)
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(content)

        def _dispatch(self):
            path = urlsplit(self.path).path
            token = self.headers.get("Authorization", "")
            token = token[7:] if token.startswith("Bearer ") else None
            if self.command in ("GET", "HEAD"):
                if path == "/api/state":
                    return self._reply(200, game.state(token))
                # Static files are strictly confined to the public directory.
                path = "index.html" if path == "/" else unquote(path[1:])
                require("\0" not in path, "Не найдено", 404)
                file = (PUBLIC / path).resolve()
                require(file.is_relative_to(PUBLIC) and file.is_file(), "Не найдено", 404)
                mime = mimetypes.guess_type(file.name)[0] or "application/octet-stream"
                if mime.startswith("text/"):
                    mime += "; charset=utf-8"
                return self._reply(200, file.read_bytes(), mime)
            require(path in ("/api/login", "/api/action"), "Не найдено", 404)
            size = self.headers.get("Content-Length", "")
            require(size.isdigit() and len(size) < 6 and 0 < int(size) <= 8192, "Неверный размер запроса")
            try:
                data = json.loads(self.rfile.read(int(size)))
            except (ValueError, RecursionError):
                raise GameError("Неверный JSON")
            require(isinstance(data, dict), "Неверный формат команды")
            if path == "/api/login":
                forwarded = ",".join(self.headers.get_all("X-Forwarded-For", []))
                address = client_address(self.client_address[0], forwarded)
                return self._reply(200, game.login(data.get("name"), address=address))
            return self._reply(200, game.action(token, data))

        def do_GET(self):
            try:
                self._dispatch()
            except GameError as exc:
                self._reply(exc.status, {"error": str(exc)})
            except (ConnectionError, TimeoutError):
                pass
            except Exception:
                import traceback
                traceback.print_exc()
                self._reply(500, {"error": "Ошибка сервера"})

        do_POST = do_HEAD = do_GET

        def log_message(self, *args):
            pass

    return ThreadingHTTPServer((host, port), Handler)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8080)
    parser.add_argument("--db", default=str(PUBLIC.parent / "game.sqlite3"))
    parser.add_argument("--offline-loot", action="store_true",
                        help="roll loot on this server instead of waiting for testnet blocks")
    args = parser.parse_args()
    beacon = None if args.offline_loot else veil.Beacon()
    game = Game(args.db, beacon=beacon)
    stop = threading.Event()

    def worker():
        while not stop.wait(0.4):
            try:
                game.tick()
            except Exception:
                import traceback
                traceback.print_exc()

    with make_server(args.host, args.port, game) as server:
        stop_wallet = wallet.start(game)
        thread = threading.Thread(target=worker, daemon=True)
        thread.start()
        print(f"http://{args.host}:{server.server_port}/", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            stop.set()
            thread.join()
            stop_wallet()
            if beacon:
                beacon.close()
            game.close()


if __name__ == "__main__":
    main()
