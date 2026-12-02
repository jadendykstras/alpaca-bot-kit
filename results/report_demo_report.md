# Demo report (synthetic data only)

This proves the machinery works. It says nothing about real markets. On random walks the strategy should lose about its costs; if it shows a real profit there, something is leaking future data.

# A. Random walks (no edge exists), 8 seeds

Gross should average near zero (any one seed can trend by chance) and net should sit below gross by the costs.

| Seed | Gross mean annual | Net mean annual | Turnover |
|---|---|---|---|
| 1 | -2.32% | -2.43% | 2.7x |
| 2 | +3.05% | +2.86% | 4.7x |
| 3 | -1.20% | -1.23% | 4.4x |
| 4 | +0.38% | +0.26% | 4.9x |
| 5 | +3.34% | +3.12% | 4.1x |
| 6 | +0.25% | +0.14% | 2.5x |
| 7 | -1.28% | -1.31% | 4.1x |
| 8 | +1.37% | +1.22% | 4.3x |
| **Average** | **+0.45%** | **+0.33%** | |

# B. Persistent trends (trend core should profit)

Period: 2016-01-01 to 2022-09-01 (out-of-sample from 2020-09-02)

## Full period

|                                  | CAGR   | Vol   |   Sharpe | Max DD   |   Calmar |
|----------------------------------|--------|-------|----------|----------|----------|
| Strategy                         | 5.3%   | 6.4%  |     0.84 | 9.3%     |     0.57 |
| SPY buy & hold                   | 20.7%  | 16.5% |     1.23 | 19.8%    |     1.05 |
| Equal-weight universe buy & hold | 9.6%   | 9.9%  |     0.97 | 14.6%    |     0.65 |

## Out-of-sample only

|                                  | CAGR   | Vol   |   Sharpe | Max DD   |   Calmar |
|----------------------------------|--------|-------|----------|----------|----------|
| Strategy                         | -3.4%  | 4.9%  |    -0.67 | 9.3%     |    -0.37 |
| SPY buy & hold                   | 13.4%  | 15.4% |     0.9  | 11.5%    |     1.16 |
| Equal-weight universe buy & hold | -3.8%  | 9.7%  |    -0.35 | 14.6%    |    -0.26 |

## Trading

- Average exposure: 57% of equity
- Annual turnover: 4.6x equity
- Fees paid (regulatory model): $6.67
- Fills: 661

Backtests are simulations with assumed costs, not forecasts. Not financial advice.

# C. Intraday momentum sleeve (synthetic sessions)

- No effect planted: {"signal_days": 511, "mean_net_per_trade": -0.00106, "t_stat": -8.16791, "mean_gross_per_trade": -3e-05, "hit_rate": 0.35421, "total_net_return": -0.42022}
- Effect planted:    {"signal_days": 511, "mean_net_per_trade": 0.00119, "t_stat": 8.76464, "mean_gross_per_trade": 0.00222, "hit_rate": 0.66341, "total_net_return": 0.83396}