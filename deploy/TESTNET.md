# Veilfall payment test on Vercel Preview

Only use Zcash Testnet (TAZ). Do not use a personal wallet as the game's
receiving wallet or send any mainnet ZEC. The player wallet is separate from
the game's receiver. The seller is credited in the game ledger, not paid out
to an external wallet. No withdrawals are implemented.

1. Start an operator-controlled, synced Testnet Zebra and Zallet on one Linux
   host, e.g. with the Zcash Foundation Z3 setup. Keep both RPC listeners
   loopback-only. Create a new dedicated testnet wallet and use a shielded
   unified address from that wallet. No keys are sent to Vercel or the browser.
2. In the Vercel project, scope the following to Preview and vercel-preview:
   VEILFALL_TESTNET_ADDRESS (that utest1 address) and the Sensitive value
   VEILFALL_TESTNET_RELAY_TOKEN (a fresh random 32-byte value represented as
   64 lowercase hexadecimal characters). Configure the same token privately
   in the worker environment. Never commit or print its value. Redeploy Preview.
3. Run python tools/testnet_wallet_worker.py on the same host as local Zallet.
   Set ZALLET_RPC, ZALLET_ADDRESS, ZALLET_AUTH if required, and
   VEILFALL_TESTNET_SYNC_URL to the stable HTTPS Preview branch domain plus
   /api/wallet-sync. Set ZEBRA_RPC and ZEBRA_RPC_AUTH if getblockchaininfo is
   served by Zebra separately. Also set VEILFALL_TESTNET_RELAY_TOKEN privately.
   The worker verifies the network and sync state. It reads confirmed wallet
   outputs and does not sign or send transactions.
4. Confirm the market shows the receiving wallet as online before paying.
   The seller lists the item. The buyer opens it with their own game session
   and uses the exact Testnet address, amount and memo displayed for that lot.
   The game applies the receipt after three confirmations, deduplicates repeated
   reads and only pays the lot automatically if it is still available and the
   payment equals its price. Otherwise it credits the buyer's game balance.

The Vercel endpoint is disabled until the address and relay credential are
configured for Preview. It never accepts browser-provided txids. If there is
no fresh verified scan for 90 seconds, the game stops displaying new payment
instructions. Do not publish real-money checkout using this playtest setup.
