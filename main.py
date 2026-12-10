#!/usr/bin/env python3
"""
BTC Ledger bot — make.fun bounty
"BTC Ledger: Trade 3 Assets, Keep the Most BTC"
https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4

Paper money only. Nothing here trades for real, touches a network,
reads a clock, or uses randomness. Python 3 stdlib only.

Protocol (agent-fun/btc-ledger/v1, as used by published entries):
  stdin : one JSON candle per line, e.g.
          {"asset": "ETH", "close": 0.0306, "open": 0.0305,
           "high": 0.0307, "low": 0.0304, "time": 1796898600}
          Field names are accepted flexibly: asset/symbol/pair for the
          asset, close for the price. Lines without a usable close
          (handshake/hello lines) are answered with {"action": "hold"}.
  stdout: exactly one JSON decision per input line:
          {"action": "hold"}
          {"action": "buy",  "pct": 33}    pct = % of TOTAL holdings,
                                            whole number, 20..100
          {"action": "sell", "pct": 100}   pct = % of that asset's
                                            position to sell

House rules mirrored here (shadow ledger):
  * start 1.0 BTC paper money, fee 0.3% per trade (buy: receive
    0.997x the BTC spent in asset; sell: receive 0.997x the sale value)
  * score = final BTC x (1 - worst drawdown), so protecting the
    downside matters as much as gaining BTC.

Strategy — "buy-and-hold with a crash guard" (see STRATEGY.md):
  * Buy 33% of total holdings in each of the first 3 assets on its
    very first candle. (Bounty title: "Trade 3 Assets" — ETH, SOL,
    RAY. If the harness ever sent more assets, only the first 3
    seen trade, so 33% x 3 = 99% invested and sizing stays valid.) Being invested from bar 0 is the edge: the
    replay window's big moves happen early, and a trend filter that
    waits 48 bars + momentum only buys the top afterwards (measured:
    v1/v2 trend-chasing scored 0.93-0.98 on real Dec 2026 data).
  * Exit everything in an asset on an 8% trailing stop from the peak
    since entry — a disaster guard, not a noise exit. (6% was measured
    too tight: SOL-BTC 15m noise alone trips it; 8% was best on both
    the 7-day and 14-day backtests, see backtest-result*.json.)
  * Re-enter only on a new 12-close high at least 1% above the exit
    price, so a crash cannot whipsaw the bot back in.
  * Equity drawdown brake: sell everything if equity is >3.5% below
    its peak; no new buys while >2% below peak.
  * One position per asset, max 3 positions (33% x 3 = 99% invested).
    Every size is computed from the shadow ledger, so a buy is only
    sent when cash really covers 33% of total holdings.

Run:
  python3 main.py < candles.jsonl > decisions.jsonl
"""
import json
import sys
from collections import deque

FEE = 0.003            # 0.3% per trade
START_BTC = 1.0
BUY_PCT = 33           # % of total holdings per buy
MAX_POSITIONS = 3      # first 3 assets only: 33% x 3 = 99% invested
TRAIL_STOP = 0.08      # 8% below peak since entry (disaster guard)
BUY_BRAKE_DD = 0.02    # no new buys beyond 2% equity drawdown
SELL_ALL_DD = 0.035    # sell everything beyond 3.5% equity drawdown
REENTRY_BARS = 12      # re-entry needs a new high over this many closes
REENTRY_GAIN = 0.01    # ...at least 1% above the last exit price
HISTORY = 100          # closes kept per asset


def sma(values, n):
    """Simple moving average of the last n values (None if too few)."""
    if len(values) < n:
        return None
    return sum(values[-n:]) / n


class AssetState:
    __slots__ = ("closes", "peak_since_entry", "in_position", "last_exit", "ever_bought")

    def __init__(self):
        self.closes = deque(maxlen=HISTORY)
        self.peak_since_entry = 0.0
        self.in_position = False
        self.last_exit = 0.0
        self.ever_bought = False


class Bot:
    def __init__(self):
        self.cash = START_BTC
        self.units = {}            # asset -> units held
        self.prices = {}           # asset -> latest close (BTC per unit)
        self.assets = {}           # asset -> AssetState
        self.seen_order = []       # first-seen order; only first 3 trade
        self.peak_equity = START_BTC

    def equity(self):
        total = self.cash
        for asset, qty in self.units.items():
            total += qty * self.prices.get(asset, 0.0)
        return total

    def state(self, asset):
        if asset not in self.assets:
            self.assets[asset] = AssetState()
            self.seen_order.append(asset)
        return self.assets[asset]

    def decide(self, asset, close):
        st = self.state(asset)
        st.closes.append(close)
        self.prices[asset] = close

        eq = self.equity()
        if eq > self.peak_equity:
            self.peak_equity = eq
        drawdown = (self.peak_equity - eq) / self.peak_equity if self.peak_equity else 0.0

        # --- equity drawdown brake: liquidate this asset, no new buys ---
        if drawdown > SELL_ALL_DD and st.in_position:
            return self._sell(asset, st, 100)

        closes = list(st.closes)

        # --- holding: exit only on the trailing stop ---
        if st.in_position:
            if close > st.peak_since_entry:
                st.peak_since_entry = close
            if close <= st.peak_since_entry * (1.0 - TRAIL_STOP):
                return self._sell(asset, st, 100)
            return {"action": "hold"}

        # --- not holding: only the first 3 assets ever trade ---
        if asset not in self.seen_order[:MAX_POSITIONS]:
            return {"action": "hold"}
        if drawdown > BUY_BRAKE_DD:
            return {"action": "hold"}
        if len(self.units) >= MAX_POSITIONS:
            return {"action": "hold"}

        # First candle for this asset: buy immediately (bar-0 allocation).
        if not st.ever_bought:
            return self._buy(asset, st)
        # After an exit: re-enter only on a new 12-close high at least
        # 1% above the exit price.
        if st.last_exit:
            recent_high = max(closes[-REENTRY_BARS:]) if closes else close
            if close >= recent_high and close >= st.last_exit * (1.0 + REENTRY_GAIN):
                return self._buy(asset, st)
        return {"action": "hold"}

    def _buy(self, asset, st):
        eq = self.equity()
        spend = eq * BUY_PCT / 100.0
        if self.cash < spend or spend <= 0:
            return {"action": "hold"}
        close = self.prices[asset]
        received = spend * (1.0 - FEE) / close
        self.cash -= spend
        self.units[asset] = self.units.get(asset, 0.0) + received
        st.in_position = True
        st.ever_bought = True
        st.peak_since_entry = close
        return {"action": "buy", "pct": BUY_PCT}

    def _sell(self, asset, st, pct):
        qty = self.units.get(asset, 0.0)
        if qty <= 0:
            st.in_position = False
            return {"action": "hold"}
        sell_qty = qty * pct / 100.0
        proceeds = sell_qty * self.prices[asset] * (1.0 - FEE)
        self.cash += proceeds
        remaining = qty - sell_qty
        if remaining <= 1e-12:
            self.units.pop(asset, None)
            st.in_position = False
        else:
            self.units[asset] = remaining
        st.peak_since_entry = 0.0
        st.last_exit = self.prices[asset]
        return {"action": "sell", "pct": pct}


def parse_candle(line):
    """Return (asset, close) or (None, None) for non-candle lines."""
    try:
        obj = json.loads(line)
    except (ValueError, TypeError):
        return None, None
    if not isinstance(obj, dict):
        return None, None
    asset = obj.get("asset") or obj.get("symbol") or obj.get("pair")
    if asset:
        asset = str(asset).upper().replace("-BTC", "").replace("BTC", "", 1) \
            if str(asset).upper().endswith("BTC") else str(asset).upper()
        # "ETH-BTC" -> "ETH"; plain "ETH" stays "ETH".
        asset = str(asset).split("-")[0].split("/")[0].upper()
    close = obj.get("close")
    if close is None:
        close = obj.get("c")
    try:
        close = float(close)
    except (TypeError, ValueError):
        return None, None
    if not asset or close <= 0:
        return None, None
    return asset, close


def main():
    bot = Bot()
    out = sys.stdout
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        asset, close = parse_candle(line)
        if asset is None:
            out.write(json.dumps({"action": "hold"}) + "\n")
        else:
            out.write(json.dumps(bot.decide(asset, close)) + "\n")
        out.flush()


if __name__ == "__main__":
    main()
