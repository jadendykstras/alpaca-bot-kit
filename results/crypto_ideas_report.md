# Crypto ideas A and B (written down in crypto_track/IDEAS.md before testing)

Daily Alpaca bars; weekly decisions at Sunday's close, traded at Monday's open; 0.30% cost per side.

## Idea A: BTC/ETH trend with a volatility cap: suggested FAIL

Period 2021-02-01 to 2026-12-01; out-of-sample (OOS) from 2025-03-03.

### Full period
| | CAGR | Vol | Sharpe | Max DD | Calmar |
|---|---|---|---|---|---|
| Strategy (net of costs) | 28.9% | 28.2% | 1.04 | 27.0% | 1.07 |
| Strategy, no costs | 32.8% | 28.2% | 1.15 | 25.7% | 1.28 |
| BTC buy & hold | 10.6% | 55.9% | 0.46 | 76.7% | 0.14 |
| Equal-weight 7 coins (daily rebalanced) | 9.2% | 73.0% | 0.49 | 83.8% | 0.11 |

### Out-of-sample only
| | CAGR | Vol | Sharpe | Max DD | Calmar |
|---|---|---|---|---|---|
| Strategy | 13.2% | 24.9% | 0.62 | 26.3% | 0.50 |
| BTC buy & hold | -23.0% | 42.9% | -0.39 | 53.1% | -0.43 |
| Equal-weight 7 coins (daily rebalanced) | -35.8% | 61.4% | -0.41 | 67.9% | -0.53 |

### Halves
| | CAGR | Vol | Sharpe | Max DD | Calmar |
|---|---|---|---|---|---|
| Strategy 2021-02-01 to 2024-01-02 | 36.1% | 29.6% | 1.19 | 25.7% | 1.40 |
| Strategy 2024-01-02 to 2026-12-01 | 22.4% | 26.8% | 0.89 | 27.0% | 0.83 |

- Average exposure 39%; turnover 10.1x a year; weekly rebalances that traded: 213
- Average weight held: BTC/USD 21%, ETH/USD 17%

### Gate (the kit's M3 rules)

| Criterion | Value | Rule | Suggested |
|---|---|---|---|
| OOS Sharpe | 0.6239 | >= 0.4 | pass |
| OOS max drawdown / equal-weight buy-and-hold max drawdown | 0.3878 | <= 0.75 | pass |
| share of parameter grid with OOS Sharpe > 0 | 0.7778 | >= 0.7 | pass |
| OOS Sharpe with doubled costs | 0.4826 | >= 0.3 | pass |
| deflated Sharpe probability (60 trials) | 0.4181 | >= 0.9 | FAIL |

### Robustness grid (OOS Sharpe; nothing is picked from it)

| lookback | target_vol | OOS Sharpe |
|---|---|---|
| 14 | 0.3 | -0.19 |
| 14 | 0.4 | -0.12 |
| 14 | 0.6 | 0.05 |
| 28 | 0.3 | 0.60 |
| 28 | 0.4 | 0.62 |
| 28 | 0.6 | 0.79 |
| 56 | 0.3 | 0.26 |
| 56 | 0.4 | 0.35 |
| 56 | 0.6 | 0.59 |

## Idea B: dual momentum, top 2 of 7 coins: suggested FAIL

Period 2021-02-01 to 2026-12-01; out-of-sample (OOS) from 2025-03-03.

### Full period
| | CAGR | Vol | Sharpe | Max DD | Calmar |
|---|---|---|---|---|---|
| Strategy (net of costs) | 38.4% | 66.3% | 0.83 | 62.4% | 0.62 |
| Strategy, no costs | 50.6% | 66.3% | 0.95 | 60.0% | 0.84 |
| BTC buy & hold | 10.6% | 55.9% | 0.46 | 76.7% | 0.14 |
| Equal-weight 7 coins (daily rebalanced) | 9.2% | 73.0% | 0.49 | 83.8% | 0.11 |

### Out-of-sample only
| | CAGR | Vol | Sharpe | Max DD | Calmar |
|---|---|---|---|---|---|
| Strategy | -28.5% | 50.9% | -0.40 | 62.4% | -0.46 |
| BTC buy & hold | -23.0% | 42.9% | -0.39 | 53.1% | -0.43 |
| Equal-weight 7 coins (daily rebalanced) | -35.8% | 61.4% | -0.41 | 67.9% | -0.53 |

### Halves
| | CAGR | Vol | Sharpe | Max DD | Calmar |
|---|---|---|---|---|---|
| Strategy 2021-02-01 to 2024-01-02 | 117.8% | 75.0% | 1.42 | 62.1% | 1.90 |
| Strategy 2024-01-02 to 2026-12-01 | -12.3% | 56.1% | 0.05 | 62.4% | -0.20 |

- Average exposure 67%; turnover 28.1x a year; weekly rebalances that traded: 250
- Average weight held: BTC/USD 10%, ETH/USD 13%, SOL/USD 12%, XRP/USD 4%, AVAX/USD 9%, LINK/USD 11%, LTC/USD 7%

### Gate (the kit's M3 rules)

| Criterion | Value | Rule | Suggested |
|---|---|---|---|
| OOS Sharpe | -0.4048 | >= 0.4 | FAIL |
| OOS max drawdown / equal-weight buy-and-hold max drawdown | 0.9189 | <= 0.75 | FAIL |
| share of parameter grid with OOS Sharpe > 0 | 0.0000 | >= 0.7 | FAIL |
| OOS Sharpe with doubled costs | -0.5767 | >= 0.3 | FAIL |
| deflated Sharpe probability (60 trials) | 0.0892 | >= 0.9 | FAIL |

### Robustness grid (OOS Sharpe; nothing is picked from it)

| lookback | top_n | OOS Sharpe |
|---|---|---|
| 14 | 1 | -0.54 |
| 14 | 2 | -0.33 |
| 14 | 3 | -0.54 |
| 28 | 1 | -1.03 |
| 28 | 2 | -0.40 |
| 28 | 3 | -0.07 |
| 56 | 1 | -0.71 |
| 56 | 2 | -0.32 |
| 56 | 3 | -0.33 |

Backtests are simulations with assumed costs, not forecasts. Paper trading only. Not financial advice.
