"""CBBTC 1-minute trend bot for agent-fun/bars-replay/v1.

Strategy (chosen from the dev window's own numbers, not from a hunch):
  - Dev drift is small but positive (+287 bps over 24h, +0.20 bps/bar) while
    1-minute noise is ~7.2 bps/bar and a full-size round trip costs ~30 bps,
    so fast signals churn themselves to death (simulated EMA 8/21: -107 USDC).
  - Slow trend survives: price above/below its 30-bar vs 120-bar SMA cross,
    confirmed for 3 consecutive bars, kept the bot invested for 850 of 1440
    bars, dodged the worst of the late-day slide, and beat buy-and-hold in
    simulation (+31.5 vs +25.3 USDC) with max drawdown ~1%.
  - Entries/exits are split into 3 equal slices over 3 bars: the pool resets
    every bar, so slicing cuts price impact, and it also lifts the fill count
    to ~24 without adding round trips.
  - Long only, at most one order per batch, never trades during warm-up, and
    never orders on a batch with no close yet. Fully deterministic: integer
    SMA comparison (cross-multiplied sums), integer tranche steps, no clock,
    no environment, no randomness.

Costs are honoured by construction: one order per batch, buy notional capped
by cash on hand, sell quantity capped by the position, max slippage 200 bps
(the largest |open - prev close| move in the dev window is 24 bps), and a
5 USDC minimum trade gap so dust never becomes an order.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars

SYMBOL = "CBBTC"
FAST_N = 30
SLOW_N = 120
CONFIRM_BARS = 3
SLICES = 3
# Planned weight is kept in milli-units: 3000 == 100% invested.
FULL = 3000
# Only trade when the gap between desired and actual position value is at
# least this many micro-USDC (5 USDC).
MIN_GAP = 5_000_000
# Max slippage vs the latest close, in bps. Dev max 1-min open-vs-close
# move is ~24 bps, so 200 bps binds only on a genuine dislocation.
MAX_SLIPPAGE_BPS = 200


class Bot:
    def __init__(self):
        self.closes = []          # close prices, ints at price_scale
        self.fast_sum = 0         # sum of last FAST_N closes
        self.slow_sum = 0         # sum of last SLOW_N closes
        self.confirmed = 0        # confirmed target: 0 cash, 1 invested
        self.run = 0              # consecutive bars raw != confirmed
        self.planned = 0          # planned weight, milli-units 0..FULL
        self.target = 0           # target weight, milli-units 0 or FULL
        self.step = 0             # per-bar tranche step in milli-units
        self.slices_left = 0      # tranche slices still to execute

    def on_batch(self, state, batch):
        if state.warming_up:
            return []
        bar = state.latest.get(SYMBOL)
        if bar is not None:
            close = int(bar["c"])
            self.closes.append(close)
            self.fast_sum += close
            self.slow_sum += close
            if len(self.closes) > FAST_N:
                self.fast_sum -= self.closes[-FAST_N - 1]
            if len(self.closes) > SLOW_N:
                self.slow_sum -= self.closes[-SLOW_N - 1]
        if not self.closes:
            return []

        # Raw signal: fast SMA above slow SMA, compared exactly in integers.
        n_fast = len(self.closes) if len(self.closes) < FAST_N else FAST_N
        n_slow = len(self.closes) if len(self.closes) < SLOW_N else SLOW_N
        raw = 1 if self.fast_sum * n_slow > self.slow_sum * n_fast else 0

        # Confirmation: flip only after CONFIRM_BARS consecutive bars agree.
        if raw == self.confirmed:
            self.run = 0
        else:
            self.run += 1
            if self.run >= CONFIRM_BARS:
                self.confirmed = raw
                self.run = 0
                self.target = self.confirmed * FULL
                diff = self.target - self.planned
                self.step = diff // SLICES if diff >= 0 else -((-diff) // SLICES)
                self.slices_left = SLICES

        # Advance the tranche one slice per bar; land exactly on target.
        if self.slices_left > 0:
            self.planned += self.step
            if self.planned < 0:
                self.planned = 0
            elif self.planned > FULL:
                self.planned = FULL
            self.slices_left -= 1
            if self.slices_left == 0:
                self.planned = self.target

        close = state.close(SYMBOL)
        if close is None:
            return []
        equity = state.equity
        holding = state.positions.get(SYMBOL)
        qty = holding.qty if holding is not None else 0
        cur_val = state.value(SYMBOL, qty, close)
        desired = equity * self.planned // FULL
        gap = desired - cur_val
        if gap >= MIN_GAP:
            notional = gap if gap <= state.cash else state.cash
            if notional >= 1_000_000:
                return [{
                    "side": "buy",
                    "symbol": SYMBOL,
                    "notional_quote_units": notional,
                    "max_slippage_bps": MAX_SLIPPAGE_BPS,
                }]
            return []
        if gap <= -MIN_GAP:
            if -gap >= cur_val:
                sell_qty = qty
            else:
                # qty for a value: value = qty*close*10**quote_scale /
                # 10**(qty_scale+price_scale), so invert with integers.
                sym = state.symbols[SYMBOL]
                factor = 10 ** (sym["qty_scale"] + sym["price_scale"]
                                - state.hello["capital"]["quote_scale"])
                sell_qty = (-gap) * factor // close
                if sell_qty > qty:
                    sell_qty = qty
            if sell_qty > 0:
                return [{
                    "side": "sell",
                    "symbol": SYMBOL,
                    "qty": sell_qty,
                    "max_slippage_bps": MAX_SLIPPAGE_BPS,
                }]
        return []


def main():
    bot = Bot()
    makefun_bars.run(bot.on_batch)


if __name__ == "__main__":
    main()
