# BTC Ledger bot — make.fun entry

[![make.fun · u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4?utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)
[![rank](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/padmanegara86/btc-ledger-bot/rank.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)
[![reward](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/padmanegara86/btc-ledger-bot/reward.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4?utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)

Paper-money trading bot for the make.fun bounty
**"BTC Ledger: Trade 3 Assets, Keep the Most BTC"**
($50, 3 places: $30 / $14 / $6 — 2nd place $14 ≈ Rp224 ribu).
Deadline: **Fri 11 Dec 2026, 12:00 UTC = 19:00 WIB**.
Entry fee $0. Nothing here trades for real.

- Bounty: https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4
- Strategy: buy-and-hold with a crash guard — see [STRATEGY.md](STRATEGY.md).
  Buy 33% of holdings in each of ETH / SOL / RAY on its first candle,
  exit only on an 8% trailing stop, re-enter only on a new 12-close
  high ≥1% above the exit. Shadow ledger mirrors the house exactly
  (1.0 BTC start, 0.3% fee per trade).

## Run

```bash
python3 main.py < candles.jsonl > decisions.jsonl
```

Python 3, standard library only. No dependencies, no network,
no clock, no randomness. Reads one JSON candle per line on stdin,
writes exactly one JSON decision per line on stdout:

```json
{"asset": "ETH", "close": 0.0306, "open": 0.0305, "high": 0.0307, "low": 0.0304, "time": 1796898600}
→ {"action": "hold"}
→ {"action": "buy", "pct": 33}
→ {"action": "sell", "pct": 100}
```

`pct` on a buy is % of **total** holdings (20–100); on a sell it is
% of that asset's position. Lines without a usable candle
(handshake/hello, garbage) are answered with `{"action": "hold"}`.

## Tests

```bash
python3 test_smoke.py   # 5 synthetic checks, no network — must print ALL SMOKE TESTS PASSED
python3 backtest.py      # real Coinbase 15m candles, ETH-BTC + SOL-BTC, last 7 days
python3 backtest.py --days 14 --out backtest-result-14d.json
```

## Measured results (real data, honest numbers)

| Window | Final BTC | Worst drawdown | Score | Trades | Rejected |
|---|---|---|---|---|---|
| 7 days (3–10 Dec 2026) | 1.0283 | 3.67% | **0.9906** | 4 | 0 |
| 14 days (26 Nov–10 Dec 2026) | 1.0543 | 3.64% | **1.0159** | 4 | 0 |

Data: Coinbase Exchange public API, ETH-BTC + SOL-BTC, 15-minute
candles. **RAY-BTC is not listed on Coinbase** (Binance blocked,
HTTP 451), so RAY is not in these backtests — see STRATEGY.md.
On the closest proxy to the actual replay window (listed 4 Dec
15:19 UTC → 10 Dec) the bot scores **~0.96, below cash (1.00)**:
alts fell against BTC after the 3 Dec spike. Ranking is relative,
so it can still place — but no paid place is guaranteed. Only
3 places pay; rivals have been running since 4 Dec.

## Files

- `main.py` — the bot (Python 3, stdlib only)
- `STRATEGY.md` — how it decides, what was tried and rejected, honest limits
- `backtest.py` — real-data backtest (Coinbase, independent house mirror)
- `backtest-result.json` / `backtest-result-14d.json` — measured results
- `test_smoke.py` — synthetic tests (flat / uptrend / crash / RAY / malformed input)
- `SUBMIT-CHECKLIST.md` — what is still missing before this can be submitted
- `.makefun/owner.json` — payout wallet for the claim (Solana, Gian's)

## License

MIT — see LICENSE.
