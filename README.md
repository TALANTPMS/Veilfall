# Veilfall

**A browser RPG where a Zcash block decides the loot in every chest.** Win a fight and the game names a testnet block that does not exist yet. When it is mined, its hash decides your loot. Anyone can check the result in the browser, without a wallet. Rare items can be bought with a shielded testnet payment that does not show the buyer, the amount or the item on the chain.

### [▶ Play now](https://veilfall-production.up.railway.app/)

No install, no wallet, no account. English and Russian.

![A hero in the forest. Under the arena, a chest is ready: its testnet block has been confirmed](docs/battle.webp)

## For judges: three minutes

1. **Play.** [Open the game](https://veilfall-production.up.railway.app/), type a name and watch. Win a fight, wait for its Testnet block to be confirmed, then click **Open chest** (or **Open all ready chests** if several have accumulated). The first chest always holds an item. Block timing varies.
2. **Check your chest.** After opening, press **Verify result**. Your browser asks a public explorer for the block hash, repeats the calculation and shows every step. Change one digit of the hash and the check fails.
3. **See a real purchase.** [This testnet transaction](https://testnet.cipherscan.app/tx/7872893ab9e272ea95d1a629b61a343b3d804e35f3226f018fe556350f7566c8) bought an item in the game. The explorer shows a fee and two Ironwood actions. It does not show who paid, how much or for what. The public copy does not take payments: we made this purchase on our own server with a test wallet connected, and [the steps are here](deploy/TESTNET.md).

You can also run it yourself with one command and no packages: `python server.py`, then open <http://127.0.0.1:8080>.

## 1. Team

- Name: Arman ([ArmanDev89](https://github.com/ArmanDev89)). Role: block-linked chests, testnet payments, English interface, testing
- Name: Artur Artyomov ([Ravexi1](https://github.com/Ravexi1)). Role: season balance, shop, privacy, limits, CI
- Name: Saveliy ([TALANTPMS](https://github.com/TALANTPMS)). Role: game design, combat, art, interface, hosting

The game was written during Build Weekend, on 20 December 2026. The Manrope and Oswald fonts are reused under the [Open Font License](public/). The team used AI assistants, including Claude Code, for code, tests and text. We used generative AI for some item icons and equipment sprites. The team selected, adapted and integrated those assets into the game.

## 2. Project Description

**What problem does it solve?** A loot game asks players to believe that its dice are fair and that nobody sees what they spend. Usually neither can be checked. The server rolls in secret, and a purchase on a public chain shows everyone who bought what.

**Who is it for?** Players who want fair loot, and developers who want a working example of two Zcash patterns: a block hash as public randomness, and a shop that takes shielded payments without holding a spending key.

**How does it work?**

1. Your hero fights on its own, also after you close the page. Gear changes the look, the numbers and the skills. Up to three heroes can fight as a party.
2. Every victory seals a chest to a future block. Its hash decides the loot. After confirmation, the player opens every ready chest with one click or by pressing **E** under the arena. Chests still awaiting a block remain sealed.
3. Spare common gear becomes coins for upgrades. Rare gear and better can be sold on the market.
4. The Keeper's shop always has six specific items. The game sells items, never chances.

The season runs faster than normal so that a short visit shows progress. The game says so on the screen. There are 15 zones, 13 kinds of enemies and two bosses.

![The check repeats the calculation in the browser](docs/check.webp)

![The market. The Keeper always sells six specific items](docs/market.webp)

## 3. Zcash Integration

| Zcash feature | What it does here | Code |
| --- | --- | --- |
| Testnet block hash | Decides every chest. The block is three ahead of the tip and makes the chest available once it has another block on top; the player then chooses when to open it | [`veil.py`](veil.py), [`public/veil.js`](public/veil.js) |
| Shielded payments with memos | Pay for a specific listing. The memo links the payment to the hero and the listing | [`wallet.py`](wallet.py) |
| Viewing keys | The game host runs a watch-only wallet. It sees payments and cannot spend them | [`deploy/TESTNET.md`](deploy/TESTNET.md) |
| ZIP 321 payment links | Open a wallet with the address, the amount and the memo filled in | [`public/game.js`](public/game.js) |

**Tools.** [zecd](https://github.com/zecrocks/zecd) 0.11.0-rc1 as a light wallet, and the CipherScan testnet API for block hashes.

**How a chest is calculated.** `HMAC-SHA256(block hash, "veilfall/chest/v1|hero|victory|zone|0")` gives two numbers below 1,000,000 without modulo bias. The first is compared with the [published odds](DropRates.md), the second picks the item. Python and JavaScript share [224 test vectors](vectors.json).

**What stays private, and who can see it**

| | A purchase | Loot |
| --- | --- | --- |
| People watching the chain | That a shielded transaction happened, its time and its fee | Nothing |
| Other players | That a listing is gone. No names | The public feed: hero name and item. An item for sale carries the number of the hero who found it |
| The game server | Buyer, seller, item and amount | Everything |
| The explorer | The game server's address, and yours when you check a chest | The block you ask about |

**What you trust us with.** The server keeps the items and the game balance. It names the block before that block is mined, and your browser remembers every promise it has seen, so a later change is visible. For victories while the page is closed you rely on the server to name the block in time. The check recalculates every victory in a chest, so a withheld item is visible too. Like any game server, it could still refuse to record a victory.

## 4. Installation

- Prerequisites: Python 3.10 or newer and a current browser
- Dependencies: none for the game. Node.js is needed only to compare the test vectors
- Installation steps:

```bash
git clone https://github.com/TALANTPMS/Veilfall
cd Veilfall
```

## 5. Running the Project

```bash
python server.py                  # http://127.0.0.1:8080, chest loot decided by Testnet blocks
python demo.py --showcase         # http://127.0.0.1:8081, all zones and a pretend balance, no Zcash
```

- The game needs outgoing access to `api.testnet.cipherscan.app`. Without it, fights go on and chests stay sealed until the network returns.
- Progress is stored in `game.sqlite3`. Use `--db PATH` for another file.
- To play from a phone in the same network, add `--host 0.0.0.0`.
- Real testnet payments need a receiving wallet. [`deploy/TESTNET.md`](deploy/TESTNET.md) has the steps. Without one the shop explains how a purchase works and links to a real one. The public copy runs this way.
- The public copy runs the standalone Python server on Railway. [`deploy/railway.Dockerfile`](deploy/railway.Dockerfile) builds the server with its database on `/data`. Saves from the old host were not migrated.

`--showcase` is for looking at late zones and the market. Its loot is scripted and carries no proof, and the game labels it as a test.

## 6. Testing

```bash
python -m unittest                # 88 tests, 3 are skipped without PostgreSQL
python check_vectors.py           # 224 shared vectors passed in Python and JavaScript
```

Both finish in under a minute and need no network or coins. CI runs them on every push, with PostgreSQL and a full [Chromium scenario](check_browser.py) with three players.

Failure cases covered by tests include:

- **Chests:** the block is not mined or not confirmed yet, the network is gone, the server restarts, the hero is absent, a confirmed chest waits for the player, claiming twice does not duplicate an award, and changed data is noticed. The browser check is tried with honest chests, salvaged items, withheld items and items the block did not make.
- **Payments:** wrong amount, a listing that is already sold or expired, the same payment read again, a payment to another address, an unsynced wallet, the wrong network.
- **Server:** two buyers at once, two hosted instances with one game, too many new heroes, old saves, malformed requests.

On 20 December 2026 we also ran on the public testnet:

| Check | Result |
| --- | --- |
| A purchase with a real shielded payment | Block 4,766,101. The game saw it after 11 s and delivered the item after 131 s |
| Chests, ten minutes with the prototype | 1,923 opened victories from 19 blocks recomputed independently, 0 differences |

Both wallets in the purchase were ours, and the item was placed in the shop for the test. [All results and steps](deploy/TESTNET.md#what-we-ran-on-20-december-2026).

## 7. Project Limitations

- Incomplete features:
  - The public copy has no wallet connected, so shielded purchases work only on a server you set up yourself.
  - A seller is credited inside the game. There are no withdrawals to a wallet yet.
  - A listing is not reserved while you pay. If it is sold first, your payment stays on your game balance.
  - Ownership lives in the game database, not on the chain. Zcash has no native game assets.
- Known issues:
  - The chest check asks one explorer. The hash can be compared by height in any other testnet explorer or node.
  - If the explorer falls behind the network, a promise can name a block that somebody has already seen. The server stops naming blocks after 90 seconds without an answer.
  - A reorganization deeper than one block can replace the hash of an opened chest. The check then shows a difference.
  - A testnet miner could in theory discard a block to avoid an unwanted result.
  - A listing disappears when it is paid, so the time of a sale can be compared with transactions on the chain.
  - The public copy uses free hosting plans with monthly limits. If it is down, `python server.py` runs the same game.
  - Testnet blocks are irregular. The longest wait for a first item in our runs was 219 seconds.
  - An account is a key in your browser. Copy it in Settings before you clear browser data.
- Test funds only. This is a prototype, do not use it with real ZEC.

Licensed under [MIT](LICENSE).
