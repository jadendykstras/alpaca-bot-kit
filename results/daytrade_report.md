# All-day and overnight bots (designs in daytrade_track/IDEAS.md, written before testing)

Costs per side: 0.02% regular hours, 0.05% overnight, plus 0.003% sell fees. Long only.

## U2: 30-minute opening range breakout (regular hours): suggested FAIL

2016-01-04 to 2026-12-01 (2744 sessions); OOS from 2023-08-21.

| | Trades | Win rate | Avg gross | Avg net | t-stat |
|---|---|---|---|---|---|
| Full period | 3751 | 46% | +0.0266% | -0.0164% | -1.59 |
| OOS | 1125 | 47% | +0.0232% | -0.0198% | -1.17 |
| OOS, doubled costs | 1125 | 43% | | -0.0598% | -3.52 |

Whole account (half SPY, half QQQ): full period CAGR -3.1%, Sharpe -0.37, max DD 33.7%; OOS CAGR -3.5%, Sharpe -0.54, max DD 16.1%.

| Year | Trades | Avg net |
|---|---|---|
| 2016 | 332 | -0.0122% |
| 2017 | 340 | -0.0191% |
| 2018 | 359 | -0.0424% |
| 2019 | 334 | -0.0186% |
| 2020 | 372 | -0.0485% |
| 2021 | 339 | +0.0384% |
| 2022 | 327 | -0.0034% |
| 2023 | 343 | +0.0065% |
| 2024 | 349 | -0.0298% |
| 2025 | 345 | +0.0013% |
| 2026 | 311 | -0.0499% |

### Gate

| Criterion | Value | Rule | Suggested |
|---|---|---|---|
| OOS trades (SPY + QQQ) | 1125.0000 | >= 60 | pass |
| OOS mean net return per trade | -0.0002 | > 0 | FAIL |
| OOS t-stat of net trade returns | -1.1656 | >= 2.0 | FAIL |
| OOS mean net per trade, doubled costs | -0.0006 | > 0 | FAIL |
| share of grid with positive OOS mean | 0.0000 | >= 0.6 | FAIL |

### Robustness grid (OOS; nothing is picked from it)

| range_min | stop | OOS trades | OOS avg net | t-stat |
|---|---|---|---|---|
| 15 | low | 1228 | -0.0207% | -1.27 |
| 15 | mid | 1228 | -0.0320% | -2.29 |
| 30 | low | 1125 | -0.0198% | -1.17 |
| 30 | mid | 1125 | -0.0302% | -2.02 |
| 60 | low | 973 | -0.0031% | -0.16 |
| 60 | mid | 973 | -0.0205% | -1.26 |

## N1: overnight drift: suggested FAIL

2024-09-30 to 2026-12-01 (544 sessions); OOS from 2026-04-09.

| | Trades | Win rate | Avg gross | Avg net | t-stat |
|---|---|---|---|---|---|
| Full period | 1088 | 42% | +0.0249% | -0.0781% | -6.09 |
| OOS | 328 | 41% | -0.0023% | -0.1052% | -4.16 |
| OOS, doubled costs | 328 | 28% | | -0.2051% | -8.11 |

Whole account (half SPY, half QQQ): full period CAGR -18.0%, Sharpe -3.05, max DD 35.7%; OOS CAGR -23.5%, Sharpe -3.94, max DD 17.6%.

| Year | Trades | Avg net |
|---|---|---|
| 2024 | 128 | -0.0627% |
| 2025 | 498 | -0.0561% |
| 2026 | 462 | -0.1062% |

### Gate

| Criterion | Value | Rule | Suggested |
|---|---|---|---|
| OOS trades (SPY + QQQ) | 328.0000 | >= 60 | pass |
| OOS mean net return per trade | -0.0011 | > 0 | FAIL |
| OOS t-stat of net trade returns | -4.1571 | >= 2.0 | FAIL |
| OOS mean net per trade, doubled costs | -0.0021 | > 0 | FAIL |
| share of grid with positive OOS mean | 0.0000 | >= 0.6 | FAIL |

### Robustness grid (OOS; nothing is picked from it)

| entry_min | exit_min | OOS trades | OOS avg net | t-stat |
|---|---|---|---|---|
| 0 | 300 | 328 | -0.1224% | -5.35 |
| 0 | 475 | 328 | -0.1052% | -4.16 |
| 60 | 300 | 328 | -0.1168% | -6.58 |
| 60 | 475 | 328 | -0.0995% | -4.49 |
| 120 | 300 | 328 | -0.1118% | -7.36 |
| 120 | 475 | 328 | -0.0945% | -4.64 |

## N2: Asia reaction: suggested FAIL

2024-09-30 to 2026-12-01 (544 sessions); OOS from 2026-04-09.

| | Trades | Win rate | Avg gross | Avg net | t-stat |
|---|---|---|---|---|---|
| Full period | 160 | 39% | -0.0006% | -0.1036% | -2.73 |
| OOS | 56 | 41% | +0.0027% | -0.1003% | -2.04 |
| OOS, doubled costs | 56 | 32% | | -0.2001% | -4.07 |

Whole account (half SPY, half QQQ): full period CAGR -3.8%, Sharpe -1.38, max DD 8.3%; OOS CAGR -4.2%, Sharpe -2.12, max DD 2.8%.

| Year | Trades | Avg net |
|---|---|---|
| 2024 | 13 | -0.0441% |
| 2025 | 68 | -0.1007% |
| 2026 | 79 | -0.1159% |

### Gate

| Criterion | Value | Rule | Suggested |
|---|---|---|---|
| OOS trades (SPY + QQQ) | 56.0000 | >= 60 | FAIL |
| OOS mean net return per trade | -0.0010 | > 0 | FAIL |
| OOS t-stat of net trade returns | -2.0377 | >= 2.0 | FAIL |
| OOS mean net per trade, doubled costs | -0.0020 | > 0 | FAIL |
| share of grid with positive OOS mean | 0.1111 | >= 0.6 | FAIL |

### Robustness grid (OOS; nothing is picked from it)

| threshold | window_end | OOS trades | OOS avg net | t-stat |
|---|---|---|---|---|
| 0.001 | 60 | 81 | -0.0771% | -1.68 |
| 0.001 | 120 | 109 | -0.0894% | -2.95 |
| 0.001 | 180 | 102 | -0.0774% | -3.02 |
| 0.002 | 60 | 38 | -0.0313% | -0.38 |
| 0.002 | 120 | 56 | -0.1003% | -2.04 |
| 0.002 | 180 | 62 | -0.0635% | -1.77 |
| 0.004 | 60 | 8 | +0.1404% | 0.50 |
| 0.004 | 120 | 18 | -0.1174% | -0.92 |
| 0.004 | 180 | 18 | -0.0134% | -0.15 |

Backtests are simulations with assumed costs, not forecasts. Paper trading only. Not financial advice.
