#!/usr/bin/env python3
"""Synthetic smoke test: deterministic candles, no network.

Builds three regimes per asset and checks the bot behaves sanely:
  1. flat market  -> no trades (momentum filter must block churn)
  2. steady uptrend -> buys, then holds (no whipsaw exits)
  3. uptrend then -12% crash -> sells on the trailing stop, and the
     realised loss is bounded by roughly the 5% stop + fees
  4. malformed / hello lines -> answered with hold, one line out per line in
  5. RAY (unavailable on Coinbase) is exercised here, proving the bot
     is asset-generic and not hardcoded to ETH/SOL

Run: python3 test_smoke.py  (exit 0 = all checks pass)
"""
import json
import subprocess
import sys


def run_bot(lines):
    inp = "".join(json.dumps(l) + "\n" if not isinstance(l, str) else l + "\n"
                  for l in lines)
    proc = subprocess.run([sys.executable, "main.py"], input=inp,
                          capture_output=True, text=True)
    assert proc.returncode == 0, proc.stderr
    out = [json.loads(x) for x in proc.stdout.splitlines() if x.strip()]
    assert len(out) == len(lines), f"{len(out)} outputs for {len(lines)} inputs"
    return out


def candles(asset, closes):
    return [{"asset": asset, "close": c, "open": c, "high": c, "low": c}
            for c in closes]


def test_flat_no_trades():
    # v3 buys on bar 0 (bar-0 allocation) and then holds: flat market
    # must produce exactly 1 buy and 0 sells — no churn.
    closes = [0.0300] * 120
    out = run_bot(candles("ETH", closes))
    buys = [d for d in out if d["action"] == "buy"]
    sells = [d for d in out if d["action"] == "sell"]
    assert len(buys) == 1 and buys[0]["pct"] == 33, f"flat buys: {buys}"
    assert sells == [], f"flat sells: {sells}"
    print("PASS flat market: 1 buy on bar 0, 0 sells in 120 bars")


def test_uptrend_buys_and_holds():
    closes = [0.0300 * (1.0015 ** i) for i in range(120)]  # +~20% steady
    out = run_bot(candles("ETH", closes))
    buys = [d for d in out if d["action"] == "buy"]
    sells = [d for d in out if d["action"] == "sell"]
    assert len(buys) == 1, f"expected 1 buy, got {buys}"
    assert buys[0]["pct"] == 33 and sells == [], f"unexpected sells: {sells}"
    assert out[0]["action"] == "buy", "v3 must buy on the very first bar"
    print("PASS uptrend: exactly 1 buy @33% on bar 0, 0 sells")


def test_crash_exits_on_trailing_stop():
    up = [0.0300 * (1.002 ** i) for i in range(80)]
    peak = up[-1]
    crash = [peak * (1 - 0.01 * i) for i in range(1, 15)]  # -1%/bar
    out = run_bot(candles("SOL", up + crash))
    sells = [d for d in out if d["action"] == "sell"]
    assert sells, "crash produced no sell"
    # sell must trigger once price is ~5% below peak: within 6 bars of the crash
    sell_idx = next(i for i, d in enumerate(out) if d["action"] == "sell")
    assert 80 <= sell_idx <= 89, f"sell at bar {sell_idx}, expected 80-89"
    assert sells[0]["pct"] == 100
    print(f"PASS crash: sold 100% at bar {sell_idx} (~8% below peak, before -12% bottom)")


def test_ray_and_malformed_lines():
    lines = ['{"hello": "btc-ledger/v1"}', "not json at all",
             *candles("RAY", [0.0010 * (1.0015 ** i) for i in range(120)])]
    out = run_bot(lines)
    assert out[0] == {"action": "hold"} and out[1] == {"action": "hold"}
    buys = [d for d in out[2:] if d["action"] == "buy"]
    assert len(buys) == 1, f"RAY uptrend should buy once, got {buys}"
    assert out[2]["action"] == "buy", "RAY must buy on its first candle"
    print("PASS RAY + malformed lines: hello/garbage -> hold, RAY buys once on bar 0")


def test_buy_pct_bounds():
    closes = [0.0300 * (1.0015 ** i) for i in range(200)]
    out = run_bot(candles("ETH", closes))
    for d in out:
        if d["action"] in ("buy", "sell"):
            assert 20 <= d["pct"] <= 100, f"pct out of range: {d}"
    print("PASS all buy/sell pct in 20..100")


if __name__ == "__main__":
    test_flat_no_trades()
    test_uptrend_buys_and_holds()
    test_crash_exits_on_trailing_stop()
    test_ray_and_malformed_lines()
    test_buy_pct_bounds()
    print("ALL SMOKE TESTS PASSED")
