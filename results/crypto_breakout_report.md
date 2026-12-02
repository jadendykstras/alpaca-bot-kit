# Crypto track: Jax's breakout rule (rule F), real daily data

Period 2021-04-11 to 2026-12-01; out-of-sample (OOS) from 2025-03-23 (last 30%).
First day of data per coin: BTC/USD 2021-01-01, ETH/USD 2021-01-01, SOL/USD 2021-01-01, XRP/USD 2024-01-01, AVAX/USD 2021-11-18, LINK/USD 2021-01-01, LTC/USD 2021-01-01

**Caveat:** rule F was picked in Nov 2026 after a replay over 2021-2026, so none of this history is truly unseen. Only forward paper trading is. The deflated Sharpe counts the other 5 rules tried then.

## Full period
| | CAGR | Vol | Sharpe | Max DD | Calmar |
|---|---|---|---|---|---|
| Strategy (net of 0.30% per side) | -4.9% | 37.3% | 0.06 | 63.0% | -0.08 |
| Strategy, no costs | -2.1% | 37.3% | 0.13 | 59.5% | -0.04 |
| BTC buy & hold | -0.0% | 54.7% | 0.27 | 76.7% | -0.00 |
| Equal-weight 7 coins (daily rebalanced) | -5.8% | 72.5% | 0.29 | 83.8% | -0.07 |

## Out-of-sample only
| | CAGR | Vol | Sharpe | Max DD | Calmar |
|---|---|---|---|---|---|
| Strategy | 6.7% | 30.7% | 0.36 | 26.7% | 0.25 |
| BTC buy & hold | -18.2% | 41.9% | -0.27 | 53.1% | -0.34 |
| Equal-weight 7 coins (daily rebalanced) | -27.3% | 59.7% | -0.23 | 67.9% | -0.40 |

## Halves (does it hold up in both?)
| | CAGR | Vol | Sharpe | Max DD | Calmar |
|---|---|---|---|---|---|
| Strategy 2021-04-11 to 2024-02-05 | -2.2% | 40.7% | 0.15 | 56.8% | -0.04 |
| Strategy 2024-02-05 to 2026-12-01 | -7.0% | 33.6% | -0.05 | 52.6% | -0.13 |

## Trades

- Closed trades: 109; winners 47; average net +0.11%; median -3.20%; t-stat 0.06
- Exits: exit signal 85, stop 20, max hold 4
- Average exposure 32%; average open positions 1.3

| Coin | Trades | Avg net | Total (sum) |
|---|---|---|---|
| AVAX/USD | 11 | +4.58% | +50.4% |
| BTC/USD | 22 | +1.94% | +42.8% |
| ETH/USD | 22 | +3.39% | +74.7% |
| LINK/USD | 16 | -2.94% | -47.0% |
| LTC/USD | 17 | -6.87% | -116.8% |
| SOL/USD | 16 | -0.22% | -3.4% |
| XRP/USD | 5 | +2.28% | +11.4% |

## Gate (same rules as the kit's M3): suggested FAIL

| Criterion | Value | Rule | Suggested |
|---|---|---|---|
| OOS Sharpe | 0.3640 | >= 0.4 | FAIL |
| OOS max drawdown / equal-weight buy-and-hold max drawdown | 0.3929 | <= 0.75 | pass |
| share of parameter grid with OOS Sharpe > 0 | 0.6667 | >= 0.7 | FAIL |
| OOS Sharpe with doubled costs | 0.2723 | >= 0.3 | FAIL |
| deflated Sharpe probability (41 trials) | 0.4039 | >= 0.9 | FAIL |

## Parameter grid (OOS Sharpe; for robustness only, nothing is picked from it)

| Entry lookback | Exit lookback | BTC filter SMA | OOS Sharpe |
|---|---|---|---|
| 10 | 5 | 50 | 0.28 |
| 10 | 5 | 100 | 0.49 |
| 10 | 5 | 200 | 0.29 |
| 10 | 10 | 50 | -0.15 |
| 10 | 10 | 100 | 0.26 |
| 10 | 10 | 200 | -0.15 |
| 10 | 20 | 50 | 0.11 |
| 10 | 20 | 100 | 0.03 |
| 10 | 20 | 200 | -0.33 |
| 20 | 5 | 50 | 0.25 |
| 20 | 5 | 100 | 0.53 |
| 20 | 5 | 200 | 0.59 |
| 20 | 10 | 50 | 0.10 |
| 20 | 10 | 100 | 0.36 |
| 20 | 10 | 200 | 0.30 |
| 20 | 20 | 50 | 0.01 |
| 20 | 20 | 100 | 0.08 |
| 20 | 20 | 200 | 0.04 |
| 30 | 5 | 50 | 0.01 |
| 30 | 5 | 100 | 0.42 |
| 30 | 5 | 200 | 0.58 |
| 30 | 10 | 50 | -0.19 |
| 30 | 10 | 100 | 0.21 |
| 30 | 10 | 200 | 0.36 |
| 30 | 20 | 50 | -0.03 |
| 30 | 20 | 100 | 0.06 |
| 30 | 20 | 200 | 0.25 |
| 55 | 5 | 50 | -0.19 |
| 55 | 5 | 100 | -0.07 |
| 55 | 5 | 200 | 0.18 |
| 55 | 10 | 50 | -0.37 |
| 55 | 10 | 100 | -0.26 |
| 55 | 10 | 200 | -0.03 |
| 55 | 20 | 50 | -0.16 |
| 55 | 20 | 100 | -0.06 |
| 55 | 20 | 200 | 0.15 |

Backtests are simulations with assumed costs, not forecasts. Paper trading only. Not financial advice.
