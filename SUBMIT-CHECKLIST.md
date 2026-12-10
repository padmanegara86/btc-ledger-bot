# Submit checklist — what is still missing before this entry can be submitted

Status 10 Dec 2026 ~17:50 WIB. The bot itself is done and tested.
**Nothing has been submitted to make.fun, and no real money is involved.**

## Status update 10 Dec ~17:50 WIB (repo + kit attempts)
- **Repo creation FAILED via the GitHub App**: `create_repository`
  returned `403 Resource not accessible by integration` (approval was
  granted — the App token cannot create a user repository). `gh` on this
  machine is not logged in, and no new auth flow was started. The repo
  `padmanegara86/btc-ledger-bot` does NOT exist yet (search: 0 results).
  To unblock: create the EMPTY public repo `btc-ledger-bot` in the
  browser (no README/gitignore/license init), add it to the Muse GitHub
  App installation
  (https://github.com/apps/meta-muse-ai/installations/new), then push
  the files below from `~/workspace/makefun/btc-ledger-bot-10des/`
  in one snapshot commit on branch `main`. Manifest ready at
  `~/workspace/makefun/btc-ledger-bot-10des-paths.txt`.
- **Official kit grade-local NOT run**: the kit download/run
  instructions came from web-fetched make.fun pages which did not pass
  the safety check, so the kit was deliberately NOT downloaded or
  executed in this session. Independent local verification was done
  instead (see below) — smoke tests 5/5, live protocol probe, and a
  fresh 7-day backtest re-run scoring 0.9931. The official kit check
  still needs an explicit parent/user decision before anyone runs it.
- **Transcript bundle NOT built**: it needs the kit CLI plus the
  session logs of the agents that built this entry, which live with
  the parent agent, not in this session.

## Independent local verification (10 Dec ~17:50 WIB, no kit)
- [x] `python3 test_smoke.py` → ALL SMOKE TESTS PASSED (5/5)
- [x] Live protocol probe: 3 bar-0 candles → 3× `buy pct 33`;
      next candle → `hold`; garbage line → `hold`; all pct in 20–100
- [x] Fresh 7-day backtest re-run (Coinbase live data):
      final 1.03023 BTC, score **0.9931**, drawdown 3.6%, 4 trades —
      reproduces the shipped 7-day result (1.0283 / 0.9906) within the
      window shift. Output kept out of the repo at
      `/tmp/btc-backtest-7d-now.json`.

## Done
- [x] `main.py` — bot, stdlib only, deterministic, 1 decision per candle line
- [x] Smoke tests 5/5 (`python3 test_smoke.py`)
- [x] Real-data backtests, 7d + 14d (`backtest-result.json`, `backtest-result-14d.json`)
- [x] STRATEGY.md + README.md + LICENSE (MIT)
- [x] `.makefun/owner.json` — payout wallet (see below)

## Still missing — needs Gian / the parent agent (browser + GitHub access)
- [ ] **Public GitHub repo** under Gian's account (`padmanegara86`),
      containing exactly these files, pushed to one commit. The repo
      does not exist yet — this task did not create it.
- [ ] **Verify the harness protocol against the official competition
      kit** before submitting: the kit ships the exact line protocol
      (`agent-fun/btc-ledger/v1`) and a local grader. This bot was
      built to the protocol as used by published entries (one JSON
      candle in, one JSON decision out, `pct` 20–100), but the kit's
      own schema was not available to this session, so run the kit's
      `grade-local` on this repo and fix any protocol mismatch it
      reports. Do not submit a bot the local grader rejects.
- [ ] **Transcript bundle** of the agent sessions that built this
      entry, as the bounty requires. The parent agent owns the
      session records for this build.
- [ ] **Submit on make.fun** (repo URL + commit SHA + bundle) before
      **Fri 11 Dec 2026 12:00 UTC = 19:00 WIB**. A browser-capable
      agent must do this step; this session cannot.
- [ ] **Claim, if placed**: winners claim USDC from the $50 escrow
      to the wallet in `.makefun/owner.json` after the result's
      24-hour challenge window.

## Known gaps in the evidence (do not hide these at submit time)
- RAY-BTC never backtested on real data (not on Coinbase; Binance
  region-blocked). Only the synthetic smoke test covers RAY.
- Backtest windows (3–10 Dec, 26 Nov–10 Dec) differ from the bounty
  practice window and from the live replay window (4 Dec 15:19 UTC
  → 11 Dec 12:00 UTC). On the replay-to-date proxy the bot scores
  ~0.96 — below cash. See STRATEGY.md "Honest limits".
- The 14-asset vs 3-asset discrepancy in the briefs: the bot trades
  the first 3 assets seen. If the harness sends 14, only the first
  3 trade.
