# Veilfall preview on Vercel

Deploy the project root (the directory containing `vercel.json` and `server.py`)
as a Vercel **Preview**. Keep Vercel Authentication enabled for that environment.
Vercel serves `public/` directly and executes the WSGI endpoints in `api/`.
There is no long-running Python process, no worker, and no wallet integration
in this deployment. Windows/local `run.bat` and `python demo.py` are unchanged.

1. Use an isolated Postgres database or a dedicated provider branch for the
   demo, ideally near the Vercel Function region. Do not reuse a production
   database or a real wallet database. Run `vercel-schema.sql` with its owner
   or provisioner before deploying. For a fresh, dedicated Vercel Preview DB,
   you can set `VEILFALL_INIT_PREVIEW_DB=1` on the Preview branch instead,
   then open `/api/ready` to initialize the schema without resetting progress.
   Remove the flag after initialization. Normally the runtime role needs only
   schema USAGE and SELECT/UPDATE on `veilfall_demo_state`.
2. Set **VEILFALL_DATABASE_URL** only in the intended Vercel Preview
   environment. Use the provider's pooled Postgres URI with a trusted TLS
   hostname. The adapter verifies both the certificate and hostname via
   the bundled certifi CA file. Never commit, share, or print the URI.
3. Deploy a preview from the private repository. Verify authentication, open
   the root page, create a fresh hero, observe ordinary combat, reload, and
   verify the session still works. Request `/api/state` without a bearer
   token to confirm 401 after you pass Vercel Authentication. Verify a second
   hero can join the first hero's party from a different browser profile.

## Behavior and limits

- Starting level and drop odds are unchanged: Lv1 and 0.30% for Common in
  the first zone. Showcase mode is unavailable. Wallet/RPC and real or Testnet
  transactions are disabled. The standard zero starting trade balance is
  unchanged, so this deployment doesn't fund market purchases.
- A shared Postgres row synchronizes all serverless instances. Each accepted
  write loads the existing SQLite game inside a transaction, then persists it
  before replying. A restart of a Function does not reset the world.
- With all players away, there is no continuously running compute. On return,
  the game processes the elapsed battle turns in batches for the player's
  room. A control request may briefly tell the player the room is catching up.
  This is an invite-only playtest, not a production game backend.
- The preview world uses an 8 MiB database bound and serializes writes. Use
  provider backups if retaining progress matters. Bigger player populations
  are a reason to migrate the authoritative tables to Postgres, not to keep
  raising the snapshot limit.
- Run network-free tests: `python -m unittest test_hosted test_server test_flow`.
  To also run the real concurrency checks against a disposable TLS Postgres
  instance, install `requirements.txt` and set `VEILFALL_TEST_DATABASE_URL`
  to a **direct**, non-pooler test connection with schema creation permission.
  Integration tests isolate and remove their own randomly named schema.
