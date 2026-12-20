# Odds for one victory

**Build Weekend season, faster progress.** These are the weights the server uses (`ZONES` in [server.py](server.py)), per hero and per victory. This is the current odds table (v2).

The first victory of every hero always brings an item: common with 80%, uncommon with 20%.

| Lv. | Zone | Common | Uncommon | Rare | Epic | Mythic | Legendary | Ultra | Unreal | No item |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | Forest Edge | 7.1% | 1.9% | — | — | — | — | — | — | 91% |
| 2 | Deep Thicket | 7.5% | 1.95% | — | — | — | — | — | — | 90.55% |
| 3 | Wolf Slope | 7.5% | 1.95% | 0.45% | — | — | — | — | — | 90.1% |
| 4 | Boar Ridge | 7.4% | 2.2% | 0.75% | — | — | — | — | — | 89.65% |
| 5 | Mountain Road | 6.6% | 2.85% | 1.05% | 0.35% | — | — | — | — | 89.15% |
| 6 | Bear Cliff | 5.6% | 3.25% | 1.65% | 0.7% | 0.15% | — | — | — | 88.65% |
| 7 | Castle Gate | 4.7% | 3.45% | 2.25% | 1.15% | 0.25% | 0.05% | — | — | 88.15% |
| 8 | Black Citadel | 3.6% | 3.45% | 2.65% | 1.6% | 0.65% | 0.2% | 0.05% | — | 87.8% |
| 9 | Lava Rift | 2.9% | 3.2% | 2.55% | 2.45% | 0.95% | 0.4% | 0.1% | — | 87.45% |
| 10 | Volcano Maw | 2.3% | 2.8% | 2.3% | 3.05% | 1.65% | 0.65% | 0.21% | 0.04% | 87% |
| 11 | Ice Pass | 1.6% | 2.3% | 2.05% | 3.55% | 2.45% | 1.1% | 0.38% | 0.07% | 86.5% |
| 12 | Buried Aqueduct | 1.05% | 1.75% | 1.75% | 4.15% | 3% | 1.6% | 0.6% | 0.1% | 86% |
| 13 | Will-o'-Wisp Mire | 0.7% | 1.15% | 1.35% | 4.6% | 3.65% | 2.15% | 0.76% | 0.14% | 85.5% |
| 14 | Moon Observatory | 0.35% | 0.55% | 0.85% | 5% | 3.95% | 2.8% | 1.02% | 0.18% | 85.3% |
| 15 | Heart of the Veil | 0.12% | 0.18% | 0.45% | 5.4% | 4.3% | 3.1% | 1.25% | 0.2% | 85% |

From the third zone on, 0.5% of found items are pets. The hawk and the hound are equally likely. All other items are equally likely within a rarity.

`veil.loot(weights, zone, first, second)` in [veil.py](veil.py) turns two numbers into an item with this table. The numbers come from the block that opens the chest.

## Previous odds (v1)

Chests earned before the balance update and their items keep these odds for verification.

| Lv. | Zone | Common | Uncommon | Rare | Epic | Mythic | Legendary | Ultra | Unreal | No item |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | Forest Edge | 6.6% | 1.76% | — | — | — | — | — | — | 91.64% |
| 2 | Deep Thicket | 9.18% | 1.98% | — | — | — | — | — | — | 88.84% |
| 3 | Wolf Slope | 7.84% | 1.96% | 0.42% | — | — | — | — | — | 89.78% |
| 4 | Boar Ridge | 7.08% | 1.92% | 0.66% | — | — | — | — | — | 90.34% |
| 5 | Mountain Road | 4.9% | 2.05% | 0.72% | 0.0585% | — | — | — | — | 92.2715% |
| 6 | Bear Cliff | 3.52% | 1.76% | 0.672% | 0.0825% | 0.022% | — | — | — | 93.9435% |
| 7 | Castle Gate | 2.8% | 1.68% | 0.686% | 0.095% | 0.0312% | 0.0088% | — | — | 94.699% |
| 8 | Black Citadel | 2.16% | 1.7226% | 0.7686% | 0.1102% | 0.0405% | 0.0146% | 0.0029% | — | 95.1806% |
| 9 | Lava Rift | 1.65% | 1.7425% | 0.8855% | 0.118% | 0.048% | 0.018% | 0.0048% | — | 95.5332% |
| 10 | Volcano Maw | 1.2% | 1.6964% | 0.9988% | 0.1312% | 0.056% | 0.0245% | 0.0079% | 0.0012% | 95.884% |
| 11 | Ice Pass | 0.87% | 1.7478% | 1.1457% | 0.123% | 0.06% | 0.0262% | 0.0078% | 0.0012% | 96.0183% |
| 12 | Buried Aqueduct | 0.69% | 1.911% | 1.349% | 0.1306% | 0.0646% | 0.0289% | 0.0084% | 0.0012% | 95.8163% |
| 13 | Will-o'-Wisp Mire | 0.522% | 1.9452% | 1.4422% | 0.1325% | 0.0681% | 0.0331% | 0.0091% | 0.0012% | 95.8466% |
| 14 | Moon Observatory | 0.3936% | 1.8859% | 1.4389% | 0.1368% | 0.073% | 0.0374% | 0.0113% | 0.0014% | 96.0217% |
| 15 | Heart of the Veil | 0.308% | 1.9796% | 1.5442% | 0.1485% | 0.0825% | 0.0418% | 0.0148% | 0.0016% | 95.879% |
