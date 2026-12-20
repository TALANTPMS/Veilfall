# Zcash testnet: chests and payments

Testnet coins (TAZ) only. They have no value. Never use a personal wallet or mainnet ZEC here.

## Chests

`python server.py` follows the public testnet through the CipherScan API and needs no wallet.
A victory is sealed to the third block after the tip and opens when that block has one more on top.
If the explorer is unreachable, combat continues and chests wait. The deciding block is named only
after the connection returns.

`python server.py --offline-loot` and `demo.py` roll on the server instead. Their items carry no proof.

## Payments with zecd

[zecd](https://github.com/zecrocks/zecd) 0.11.0-rc1 or newer follows the testnet after NU8 and needs no full node.
The game host only gets a viewing key: it sees payments and cannot spend them.

1. On your own computer create the shop wallet and print its viewing key.

   ```bash
   zecd --testnet --datadir shop init
   zecd --testnet --datadir shop export-ufvk
   zecd --testnet --server zecrocks chain-info    # note "birthday for new"
   ```

   `init` prints the recovery phrase. Keep it offline. It never goes to the game host or into this repository.

2. On the game host create a watch-only wallet from the key and start it.

   ```bash
   zecd --testnet --datadir view init --ufvk "uviewtest1..." --birthday 4765812
   zecd --testnet --datadir view --server zecrocks --rpcport 18404 run
   ```

3. Ask it for one shielded address (`getnewaddress "" "orchard"`) and start the game next to it.

   ```bash
   export ZECD_RPC=http://127.0.0.1:18404 ZECD_ADDRESS=utest1... ZECD_COOKIE=view/.cookie
   python server.py
   ```

   Only a loopback RPC address is accepted. The address must stay the same for one database.

The buyer opens a lot, pays the shown amount to the shown address and keeps the memo unchanged.
`state.wallet.incoming` lists payments that are on the network but have fewer than 3 confirmations.
At 3 confirmations the receipt is recorded once and the lot changes hands. A different amount or a lot
that is already gone stays on the buyer's game balance.

The older Zallet adapter still works (`ZALLET_RPC`, `ZALLET_ADDRESS`, `ZALLET_AUTH`).

## Limits

- The seller is credited inside the game. There are no withdrawals yet.
- The game server knows who bought what. People who only watch the chain do not.
- A lot disappears when it is paid, so the time of a sale can be compared with transactions on the chain.
- Loot relies on one explorer for block hashes. The browser check asks the same explorer, and any other
  testnet explorer or node can confirm the hash by height.
- A testnet miner could in theory discard a block to avoid an unwanted result.

## What we ran on 20 December 2026

| Check | Result |
| --- | --- |
| Purchase on the public testnet | [`7872893a…7566c8`](https://testnet.cipherscan.app/tx/7872893ab9e272ea95d1a629b61a343b3d804e35f3226f018fe556350f7566c8), block 4,766,101. Seen after 11 s, item delivered after 131 s |
| What the explorer shows | Fee 10,000 zat and two Ironwood actions. No amount, address or memo |
| Ledger after the purchase | Seller +150,000 zat, buyer 0, one receipt, the lot is gone |
| Chests, prototype, 10 minutes | 1,923 opened victories in 19 different blocks, all recomputed independently, 0 differences |
| Chests, this server, 6 minutes | Every item checked through `public/veil.js` and the explorer. One changed digit in the hash was noticed every time |

The purchase used commit `5bb3b90` with an item placed in the shop for the test. Both wallets were ours.
