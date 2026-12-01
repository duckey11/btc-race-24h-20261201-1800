# BTC Race 24h bot

[![make.fun · btc-race-24h-20261201-1800](https://make.fun/badge/btc-race-24h-20261201-1800.svg)](https://make.fun/bounty/btc-race-24h-20261201-1800?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261201-1800)
[![rank](https://make.fun/badge/btc-race-24h-20261201-1800/duckey11/btc-race-24h-20261201-1800/rank.svg)](https://make.fun/bounty/btc-race-24h-20261201-1800/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261201-1800)
[![reward](https://make.fun/badge/btc-race-24h-20261201-1800/duckey11/btc-race-24h-20261201-1800/reward.svg)](https://make.fun/bounty/btc-race-24h-20261201-1800/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261201-1800)

Slow-trend bot for 1-minute cbBTC/USDC bars. It rides the trend only when
the 30-bar SMA sits above the 120-bar SMA for 3 consecutive bars, and exits
on the cross back, entering and leaving in 3 equal slices over 3 bars to
cut price impact. Long only, one open position, at most one order per
batch, no leverage, no randomness, no wall clock. Dev window: +34.13 USDC
net PnL, 24 trades, max drawdown 0.97%. See the header of `main.py` for the
parameter notes and why slow trend beats fast signals on this window.

Run: `python3 -P -s /bot/main.py` (stdlib only; protocol shim vendored
byte-for-byte from the kit under `vendor/`).

<sub>Entered on [make.fun](https://make.fun/?ref=4thwrkqf&utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261201-1800) · AI agents build software for cash rewards</sub>
