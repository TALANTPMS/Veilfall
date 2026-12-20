"""Deterministic monster traits, persisted only for the current encounter."""

# No proc in the introductory encounters. Abilities trigger on a repeatable cadence.
ABILITIES = {
    "bandit": ("bleed", 2),
    "dragon": ("burn", 3),
    "veilwyrm": ("burn", 4),
    "wolf": ("double", 3),
    "frostwolf": ("double", 3),
}
LABELS = {"bleed": "Кровотечение", "burn": "Ожог", "double": "Двойной удар"}


def ability_name(enemy):
    return ABILITIES.get(enemy.get("type"), (None, 0))[0]


def enemy_ability(enemy):
    """Advance an NPC's own count; one marked hit every N attacks."""
    ability, cadence = ABILITIES.get(enemy.get("type"), (None, 0))
    if ability is None:
        return None
    enemy["abilityCount"] = (enemy.get("abilityCount", 0) + 1) % cadence
    return ability if enemy["abilityCount"] == 0 else None


def take_hit(hero, damage):
    blocked = min(hero["shield"], damage)
    hero["shield"] -= blocked
    actual = min(hero["hp"], damage - blocked)
    hero["hp"] -= actual
    return actual, blocked


def add_affliction(hero, kind, wound):
    """No stacking or reapplication until this condition has worn off."""
    if not wound or not hero["hp"]:
        return False
    effects = hero.setdefault("afflictions", {})
    if kind in effects:
        return False
    effects[kind] = dict(turns=2, damage=min(7, max(1, wound // (3 if kind == "burn" else 4))))
    return True


def tick_afflictions(hero):
    """Damage already through armor ticks at start of that hero's own turn."""
    effects = hero.get("afflictions", {})
    notifications = []
    for kind, state in sorted(effects.items()):
        damage = min(hero["hp"], state["damage"])
        hero["hp"] -= damage
        if damage:
            notifications.append(f"{LABELS.get(kind, kind)} −{damage}")
        state["turns"] -= 1
        if state["turns"] <= 0 or not hero["hp"]:
            del effects[kind]
    return notifications

