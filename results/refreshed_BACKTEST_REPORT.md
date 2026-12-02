# Backtest report: two-engine crypto trend strategy for Alpaca

Generated 2026-12-02 04:17 UTC from `data/coinbase_daily.csv.gz`: Coinbase daily candles, 2015-07-20 to 2026-12-01, 32 coins that Alpaca lists. Test window starts 2016-07-20 (the first day BTC has a full year of history).

Costs in every test: Alpaca's tier-1 taker fee (0.25%) plus 0.05% slippage on every trade, unless a row says otherwise. Trades fill at the next day's open, after the signal is known. Returns are before taxes. Cash earns nothing in these tests.

## Headline

|  | Yearly return | Volatility | Sharpe | Worst drop | Return / worst drop | Avg invested | Costs / yr | Apr 2025 - now |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Strategy (default) | 42.1% | 26.7% | 1.45 | -24.9% | 1.69 | 32.3% | 4.0% | 1.0% |
| This morning's trend core (BTC+ETH) | 40.1% | 22.6% | 1.61 | -26.7% | 1.50 | 24.0% | 3.5% | 6.5% |
| Buy & hold BTC | 54.2% | 67.0% | 0.98 | -83.8% | 0.65 | 100.0% | 0.0% | -30.0% |
| Buy & hold BTC+ETH (monthly rebalance) | 67.7% | 74.1% | 1.07 | -87.4% | 0.77 | 100.0% | 0.3% | -19.1% |

'Apr 2025 - now' is the stretch after the breakout paper's data ends, so neither engine's rules could have been fitted to it. 'This morning's trend core' is crypto_bot_kit's trend core re-implemented from its default settings; its funding-rate filter (which only ever shrinks positions) is left out because it needs perpetual-futures data.

![growth_of_1.png](growth_of_1.png)

![drawdowns.png](drawdowns.png)

![exposure.png](exposure.png)

## Year by year

| Year | Strategy | Morning trend core | Buy & hold BTC | Buy & hold BTC+ETH (monthly rebalance) |
|---|---:|---:|---:|---:|
| 2016 (from Jul 20) | 23.5% | 28.1% | 45.5% | 1.1% |
| 2017 | 203.4% | 275.7% | 1324.2% | 4594.6% |
| 2018 | -8.5% | -15.2% | -73.4% | -75.3% |
| 2019 | 56.8% | 56.4% | 94.1% | 42.6% |
| 2020 | 121.2% | 107.4% | 304.6% | 402.8% |
| 2021 | 64.8% | 35.7% | 59.4% | 206.9% |
| 2022 | -9.0% | -4.4% | -64.2% | -65.2% |
| 2023 | 60.4% | 45.4% | 155.8% | 122.3% |
| 2024 | 45.3% | 25.3% | 120.8% | 81.0% |
| 2025 | -3.8% | 4.3% | -6.3% | -5.1% |
| 2026 (to Dec 01) | -4.4% | 0.8% | -31.9% | -37.9% |

## Sub-periods (yearly return within each period)

|  | Jul 2016-2018 | 2019-2021 | 2022-2024 | 2025-now |
|---|---:|---:|---:|---:|
| Strategy (default) | 65.4% | 78.7% | 28.4% | -4.4% |
| This morning's trend core (BTC+ETH) | 77.6% | 63.9% | 20.3% | 2.6% |
| Buy & hold BTC | 100.8% | 129.4% | 25.1% | -21.3% |
| Buy & hold BTC+ETH (monthly rebalance) | 173.2% | 175.2% | 10.9% | -24.5% |

## Robustness: change one thing at a time

Every row below changes a single setting from the default. A strategy that only works at one exact setting is usually a fluke; this one should look similar across nearby settings.

|  | Yearly return | Sharpe | Worst drop | Turnover / yr | Costs / yr | Apr 2025 - now |
|---|---:|---:|---:|---:|---:|---:|
| Risk dial: target_vol 0.25 (paper) | 21.6% | 1.43 | -15.0% | 6.8x | 2.0% | 0.4% |
| Risk dial: target_vol 0.50 (default) | 42.1% | 1.45 | -24.9% | 13.2x | 4.0% | 1.0% |
| Risk dial: target_vol 0.75 | 54.9% | 1.40 | -36.0% | 17.4x | 5.2% | 2.8% |
| Engines: breakout engine only | 33.8% | 1.31 | -29.0% | 8.8x | 2.6% | -1.5% |
| Engines: momentum engine only | 49.4% | 1.47 | -32.3% | 19.2x | 5.7% | 4.0% |
| Engines: breakout without 5d and 10d | 41.3% | 1.41 | -27.6% | 11.4x | 3.4% | 3.2% |
| Engines: breakout without 250d and 360d | 42.0% | 1.44 | -25.8% | 14.4x | 4.3% | 1.8% |
| Engines: momentum lookbacks halved (7-56d) | 38.8% | 1.40 | -28.3% | 17.1x | 5.1% | 7.5% |
| Engines: momentum lookbacks doubled (28-224d) | 41.5% | 1.40 | -27.1% | 9.8x | 2.9% | -4.3% |
| Coins: BTC only | 34.3% | 1.37 | -36.6% | 10.1x | 3.0% | 0.4% |
| Coins: + altcoin satellite (1/3 risk, 8 coins, BTC gate) | 34.6% | 1.39 | -24.8% | 11.9x | 3.6% | -3.9% |
| Coins: + satellite without BTC gate | 33.9% | 1.35 | -24.8% | 11.8x | 3.5% | -2.0% |
| Costs: maker fills (0.15% fee + 0.02%) | 44.5% | 1.51 | -23.3% | 13.2x | 2.2% | 5.1% |
| Costs: 0.50% per trade | 38.5% | 1.35 | -27.6% | 13.2x | 6.6% | -5.1% |
| Costs: 1.00% per trade | 29.9% | 1.11 | -40.0% | 13.2x | 13.2% | -18.7% |
| Execution: fills a full day late | 39.7% | 1.37 | -29.9% | 13.4x | 4.0% | 2.1% |
| Execution: no trading band | 40.8% | 1.42 | -25.9% | 15.8x | 4.7% | 0.0% |
| Execution: wide band (5% / 50%) | 41.4% | 1.43 | -26.0% | 11.5x | 3.4% | 7.8% |
| Sizing: vol window 30d | 42.9% | 1.43 | -27.6% | 15.2x | 4.6% | 0.3% |
| Sizing: vol window 180d | 41.7% | 1.46 | -24.7% | 12.6x | 3.8% | 0.7% |

## Does the timing matter? (random-timing test)

200 copies of the strategy were run with each coin's signal shifted to random dates. They hold the same coins, for the same share of the time, at the same sizes; only the timing is scrambled.

- Real strategy Sharpe: **1.45**
- Scrambled copies: median 0.54, 95th percentile 1.02, best 1.85
- Share of scrambled copies at least as good as the real one: **0.030**

## What it holds right now

As of the last close in the data (2026-12-01): **0% invested (all cash)**.

- **BTC** at $59,626.54: score 0.00. Breakout models long: 0/9. Momentum vote: flat (14d -8%, 28d -23%, 56d -30%, 112d -6%).
- **ETH** at $1,661.60: score 0.00. Breakout models long: 0/9. Momentum vote: flat (14d -9%, 28d -27%, 56d -38%, 112d -12%).

## Read this before trusting the numbers

- **Past results, one history.** 2016-2021 contained the biggest crypto bull runs on record. Most of the long-run return comes from them; 2022 to now was much flatter.
- **Coin choice.** BTC and ETH were picked because they are the deepest markets on Alpaca, but we also know today that they survived and led. That flatters any BTC/ETH test.
- **Two strategies were compared, and this one was built from both.** The breakout engine comes from a published paper and the momentum engine was written before any of this data was tested, but the satellite on/off choice and the 50% risk setting were made after seeing results. Expect live results to be worse than the backtest.
- **Coinbase prices, Alpaca fills.** Alpaca now prices crypto on its own exchange, so fills can differ from Coinbase by a few hundredths of a percent; the 0.05% slippage allowance covers normal days, not crashes.
- **Paper fills are too kind.** Alpaca paper trading does not charge real slippage. Judge the bot by its signals and risk behaviour in paper, not its paper P&L.
- **Not financial advice.** This is a research tool. Moving to real money is your decision.

## Settings used

- Breakout lookbacks: [5, 10, 20, 30, 60, 90, 150, 250, 360]; momentum lookbacks: [14, 28, 56, 112] (enter at +0.5, exit at +0.0); breakout share 0.50
- Coins: core ['BTC', 'ETH'] with 100% of risk; satellite top 0 (BTC gate on)
- Sizing: target_vol 0.50 per position, vol window 90d, cap 2.0x, max 50% per coin, max 100% total
- Trading band: 1.0% of equity or 25% of target; fills at next_open
- Costs: fee 0.25% + slippage 0.05% per trade

Reproduce: `python -m alpacacrypto.cli research`
