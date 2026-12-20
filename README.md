# Veilfall

**Veilfall is an idle browser RPG where Zcash Testnet blocks decide your loot.** Send your hero into battle, open chests, and gear up for tougher zones. Anyone can check a chest's result in the browser. The marketplace also supports private Testnet payments on a wallet-enabled server.

**[Play the public demo](https://veilfall-production.up.railway.app/)** · **[See a real Testnet purchase](deploy/TESTNET.md#what-we-ran-on-20-december-2026)** · **[Run locally](#run-locally)**

No install or wallet needed to play. English and Russian. Built for Zcash Build Weekend.

> **AI disclosure:** We used AI extensively throughout the project, not just for polish. AI assistants, including Claude Code, helped with the concept and game design, gameplay and Zcash integration code, UI and balance, testing and debugging, translation, and documentation. Generative AI also helped create game art, including item icons and equipment sprites. The team directed the work, selected and integrated outputs, and tested the game. The sound effects are reused [CC0 recordings](public/sfx/CREDITS.md), not AI-generated.

## Where Zcash and zero-knowledge proofs are used

| Where | What players get |
| --- | --- |
| **Marketplace: Zcash's native ZK proofs** | Zcash verifies that a fully shielded payment is valid without publishing the sender's or recipient's address or the amount. An encrypted memo lets the receiving service match the payment to a listing without putting the order details on the public chain. The game uses [Zcash's built-in zero-knowledge proofs](https://zcash.readthedocs.io/en/master/rtd_pages/basics.html); it does not implement its own proof system. |
| **Receiving payments: watch-only wallet** | A [viewing key](deploy/TESTNET.md#payments-with-zecd) lets the game host recognize incoming payments without giving it a spending key. |
| **Loot: a public block hash, not a ZK proof** | A victory is linked to a future Testnet block before its hash is known. Once confirmed, that hash and the [published drop table](DropRates.md) determine the chest result. Players can fetch the hash from a public explorer and reproduce the result in the browser instead of taking a hidden server roll on faith. |

**Testnet only.** The public demo has verifiable chests but does not accept payments. We completed a [real shielded Testnet purchase](https://testnet.cipherscan.app/tx/7872893ab9e272ea95d1a629b61a343b3d804e35f3226f018fe556350f7566c8) on a separate wallet-enabled server. The game server still knows which account bought which item, and item ownership stays in the game database. Zcash does not verify combat or inventory, and there are no wallet withdrawals.

## Main features

- **Idle combat and co-op:** automatic turn-based battles continue while you're away. Play solo or form a party of up to three.
- **15 zones, 13 enemy types, and two bosses:** later zones hit harder and shift loot toward higher rarities. A stronger weapon helps, but armor matters too.
- **Chests you open yourself:** wait for the block, then open the ready chests in one click or press **E**. The first victory always awards an item.
- **Gear that changes the hero:** equipment changes appearance, stats and abilities. Upgrade individual pieces or use **Equip Best** to outfit all slots at once.
- **Fixed-price marketplace:** list rare gear or buy a specific item from another player or the Keeper. Salvage lower-tier gear for upgrade coins. The shop sells items, not random rolls.

![Veilfall’s battle screen with a Zcash Testnet chest](docs/battle.webp)

## Try it as a judge

1. [Open the game](https://veilfall-production.up.railway.app/), name your hero, and win a fight. Save your game key if you want to return on another device.
2. Once the first chest is ready, click **Open chest**, then **Verify result**. The browser fetches the block hash from a public explorer and calculates the result. Block times vary.
3. Open the [Testnet purchase record](deploy/TESTNET.md#what-we-ran-on-20-december-2026) to see the transaction and how the game delivered the item.

[Chest verification screenshot](docs/check.webp) · [Marketplace screenshot](docs/market.webp)

## Run locally

Requires Python 3.10+ and a browser. No Python packages are needed for the standalone game.

```bash
git clone https://github.com/TALANTPMS/Veilfall
cd Veilfall
python server.py
```

Open <http://127.0.0.1:8080>. Testnet chests need access to the CipherScan API. If it is unavailable, battles continue and chests wait. Progress is saved in SQLite. To try late zones right away, run `python demo.py --showcase` on port 8081. That mode uses scripted loot and a demo balance, not Testnet.

- [Testnet wallet setup and test results](deploy/TESTNET.md)
- [Railway deployment](deploy/railway.Dockerfile)
- [Drop rates and previous chest odds](DropRates.md)

## Testing and limits

```bash
python -m unittest
python check_vectors.py    # requires Node.js
```

CI also runs PostgreSQL-backed tests and a [three-player Chromium scenario](check_browser.py). In documented Testnet runs, the team reproduced 1,923 victory rolls across 19 blocks with zero differences. The shielded purchase delivered its item after 131 seconds. [Test conditions and full results](deploy/TESTNET.md#what-we-ran-on-20-december-2026).

The chest check validates the result for the recorded block; it does not prove that the server recorded every victory. It relies on an explorer for the block hash, which can also be checked by height in another explorer or node. The shielded payment keeps order details off the chain, but the game still sees the purchase. Sellers receive in-game credit, not a wallet payout.

## Team

- **Saveliy** ([@TALANTPMS](https://github.com/TALANTPMS)): game design, combat, art, interface and hosting
- **Arman** ([@ArmanDev89](https://github.com/ArmanDev89)): block-linked chests, Testnet payments, English interface and testing
- **Artur Artyomov** ([@Ravexi1](https://github.com/Ravexi1)): season balance, shop, privacy, limits and CI

[MIT License](LICENSE) · [Sound credits](public/sfx/CREDITS.md)
