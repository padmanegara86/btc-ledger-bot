#!/usr/bin/env python3
"""
Backtest for the BTC Ledger bot (main.py) — honest, reproducible.

Data: real 15-minute candles from Coinbase Exchange public API
(no key), pairs ETH-BTC and SOL-BTC. RAY-BTC is NOT listed on
Coinbase, so the third named asset (RAY) cannot be backtested here
— the bot's logic is asset-generic, so RAY is exercised only by the
synthetic smoke test in test_smoke.py, not by this real-data run.
Binance was tried first and is region-blocked (HTTP 451).

Method:
  * Fetch the last 7 days of 15m candles per asset (672 bars each),
    interleave them by timestamp (oldest first), feed them to main.py
    as JSONL on stdin, read one decision per line on stdout.
  * Score with an INDEPENDENT house mirror in this file (not the
    bot's internal ledger): start 1.0 BTC, 0.3% fee per trade,
    buy pct = % of total holdings, sell pct = % of that position.
    A decision the mirror cannot execute (e.g. buy with insufficient
    cash) is counted as a rejection and ignored.
  * score = final BTC x (1 - worst drawdown).

Run:
  python3 backtest.py [--days 7] [--out backtest-result.json]

Requires network access to api.exchange.coinbase.com. No key.
Writes backtest-result.json and prints the table to stdout.
"""
import argparse
import json
import subprocess
import sys
import urllib.request
from datetime import datetime, timedelta, timezone

FEE = 0.003
PRODUCTS = {"ETH": "ETH-BTC", "SOL": "SOL-BTC"}
API = "https://api.exchange.coinbase.com/products/{}/candles"


def fetch_candles(product, start, end):
    """Coinbase candles: [time, low, high, open, close, volume]. Max 300/request."""
    out = []
    cur = start
    while cur < end:
        nxt = min(cur + timedelta(minutes=15 * 300), end)
        url = (API.format(product)
               + "?granularity=900"
               + "&start=" + cur.strftime("%Y-%m-%dT%H:%M:%SZ")
               + "&end=" + nxt.strftime("%Y-%m-%dT%H:%M:%SZ"))
        req = urllib.request.Request(url, headers={"User-Agent": "btc-ledger-bot/1.0"})
        with urllib.request.urlopen(req, timeout=20) as r:
            rows = json.load(r)
        for t, low, high, op, close, vol in rows:
            out.append({"time": t, "open": op, "high": high, "low": low,
                        "close": close, "volume": vol})
        cur = nxt
    out.sort(key=lambda c: c["time"])
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=7)
    ap.add_argument("--out", default="backtest-result.json")
    args = ap.parse_args()

    end = datetime.now(timezone.utc).replace(second=0, microsecond=0)
    start = end - timedelta(days=args.days)

    feed = []  # (time, asset, candle-line dict)
    per_asset = {}
    for asset, product in PRODUCTS.items():
        candles = fetch_candles(product, start, end)
        per_asset[asset] = len(candles)
        for c in candles:
            line = {"asset": asset, "open": c["open"], "high": c["high"],
                    "low": c["low"], "close": c["close"], "time": c["time"]}
            feed.append((c["time"], asset, line))
    feed.sort(key=lambda x: (x[0], x[1]))
    print(f"candles fetched: {per_asset}  total lines fed: {len(feed)}", file=sys.stderr)

    inp = "".join(json.dumps(line) + "\n" for _, _, line in feed)
    proc = subprocess.run([sys.executable, "main.py"], input=inp,
                          capture_output=True, text=True, cwd=".")
    if proc.returncode != 0:
        print(proc.stderr, file=sys.stderr)
        raise SystemExit(f"main.py exited {proc.returncode}")
    decisions = [json.loads(l) for l in proc.stdout.splitlines() if l.strip()]
    assert len(decisions) == len(feed), f"{len(decisions)} decisions for {len(feed)} lines"

    # --- independent house mirror ---
    cash, units, prices = 1.0, {}, {}
    peak = 1.0
    worst_dd = 0.0
    trades, rejects = 0, 0
    for (_, asset, line), dec in zip(feed, decisions):
        close = line["close"]
        prices[asset] = close
        equity = cash + sum(q * prices.get(a, 0.0) for a, q in units.items())
        peak = max(peak, equity)
        worst_dd = max(worst_dd, (peak - equity) / peak if peak else 0.0)
        action = dec.get("action")
        pct = dec.get("pct", 0)
        if action == "buy":
            spend = equity * pct / 100.0
            if spend <= 0 or cash < spend or not (20 <= pct <= 100):
                rejects += 1
                continue
            units[asset] = units.get(asset, 0.0) + spend * (1 - FEE) / close
            cash -= spend
            trades += 1
        elif action == "sell":
            qty = units.get(asset, 0.0)
            if qty <= 0 or not (20 <= pct <= 100):
                rejects += 1
                continue
            sell_qty = qty * pct / 100.0
            cash += sell_qty * close * (1 - FEE)
            units[asset] = qty - sell_qty
            if units[asset] <= 1e-12:
                del units[asset]
            trades += 1
        # hold: nothing

    final_equity = cash + sum(q * prices.get(a, 0.0) for a, q in units.items())
    peak = max(peak, final_equity)
    worst_dd = max(worst_dd, (peak - final_equity) / peak if peak else 0.0)
    score = final_equity * (1 - worst_dd)

    result = {
        "window_days": args.days,
        "window_start_utc": start.isoformat(),
        "window_end_utc": end.isoformat(),
        "candles_per_asset": per_asset,
        "decisions": len(decisions),
        "trades": trades,
        "rejected_decisions": rejects,
        "final_btc": round(final_equity, 6),
        "worst_drawdown_pct": round(worst_dd * 100, 2),
        "score_btc": round(score, 6),
        "open_positions": {a: round(q, 6) for a, q in units.items()},
        "cash_btc": round(cash, 6),
        "data_source": "Coinbase Exchange public API, ETH-BTC + SOL-BTC, 15m",
        "note": ("RAY-BTC not listed on Coinbase, so RAY is not in this "
                 "backtest. Binance blocked (HTTP 451). Score is on real "
                 "price data but on a different 7-day window than the "
                 "bounty practice window, so it is NOT comparable to "
                 "other entrants' published practice-window scores."),
    }
    with open(args.out, "w") as f:
        json.dump(result, f, indent=2)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
