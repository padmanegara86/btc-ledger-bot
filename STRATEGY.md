# STRATEGY.md — BTC Ledger bot

## Bounty
"BTC Ledger: Trade 3 Assets, Keep the Most BTC" — $50, 3 places
($30 / $14 / $6), deadline Fri 11 Dec 2026 12:00 UTC (19:00 WIB).
Start 1.0 BTC paper money, trade ETH / SOL / RAY against BTC on
15-minute candles, 0.3% fee per trade, position size at least 20%
of total holdings. Score = final BTC × (1 − worst drawdown).

Note on the asset count: the bounty title and brief say 3 assets
(ETH, SOL, RAY); the task brief that commissioned this bot said 14
assets. The bot is asset-generic — it trades the first 3 distinct
assets it sees, 33% each — so it is correct under the 3-asset
reading and degrades gracefully (first 3 only) if 14 arrive.

## Strategy: buy-and-hold with a crash guard

1. **Bar-0 allocation.** Buy 33% of total holdings in each asset on
   its very first candle. Being invested from bar 0 is the edge:
   the replay window's big moves happen early.
2. **Exit only on an 8% trailing stop** from the peak since entry.
   A disaster guard, not a noise exit.
3. **Re-entry** only on a new 12-close high at least 1% above the
   last exit price.
4. **Equity drawdown brake.** No new buys while equity is >2% below
   its peak; sell everything if equity is >3.5% below its peak.
5. **Shadow ledger.** Every size is computed from a ledger that
   mirrors the house (start 1.0 BTC, 0.3% fee both ways), so a buy
   is only sent when cash really covers 33% of total holdings.
   One position per asset, max 3 positions.

## What was tried and rejected (measured, not guessed)

| Version | Idea | 7-day backtest | 14-day backtest |
|---|---|---|---|
| v1 | Trend-following: SMA16>SMA48, 16-bar momentum >+1.2%, 5% trail, SMA48 exit | score 0.9435, final 0.9721, **12 trades** | — |
| v2 | Same, stronger entry (+2.0%, trend gap, no SMA exit, 6% trail, re-entry filter) | score 0.9329, final 0.9679, 4 trades | score 0.9759, final 1.0127 |
| **v3 (this bot)** | **Buy-and-hold + crash guard, 6% trail** | score 0.9780, final 1.0147, 6 trades | score 1.0017, final 1.0394 |
| **v3, 8% trail (final)** | **Same, 8% trailing stop** | **score 0.9906, final 1.0283, 4 trades** | **score 1.0159, final 1.0543, 4 trades** |

Diagnosis of v1/v2 (trade log, real data): in the Dec 2026 window
ETH-BTC/SOL-BTC jumped ~+9% in one day (3 Dec) then chopped
sideways. A momentum filter that waits 48 bars only buys the top
after the jump, then the SMA exit sells a few bars later; each
round trip costs 0.6% in fees. 12 round trips = ~3% of the loss.

Parameter sweep (trailing stop 6/8/10/15% × equity brake
3.5/5%/off × re-entry on/off, both windows): 8% trail + 3.5%
brake was best on **both** windows, not cherry-picked on one.
6% was too tight — SOL-BTC 15m noise alone trips it.

## Honest limits

- **7-day score 0.9906 is below cash (1.0000).** Doing nothing
  scores exactly 1.0. On the closest proxy to the actual replay
  window (listed 4 Dec 15:19 UTC → 10 Dec, ETH/SOL only) the bot
  scores **~0.96** — alts fell against BTC after the 3 Dec spike,
  so every long loses to cash there. Ranking is relative (all
  entrants face the same replay), so 0.96 can still place if others
  score lower — v1-style trend-chasers scored 0.93 on the same
  data — but there is no guarantee of a paid place. Only 3 places
  pay, and rivals have been running since 4 Dec.
- **RAY was never backtested on real data.** RAY-BTC is not listed
  on Coinbase; Binance is region-blocked (HTTP 451). RAY is covered
  only by the synthetic smoke test. If RAY behaves very differently
  from ETH/SOL in the replay, that third is unmeasured risk.
- Backtests use **different windows** from the bounty's frozen
  practice window, so these scores are NOT comparable to other
  entrants' published practice scores (1.05–1.07). They measure
  this bot on real recent data, nothing more.
- No lookahead, no randomness, no clock, no network in `main.py`.
  Every decision is a pure function of the candles seen so far.
