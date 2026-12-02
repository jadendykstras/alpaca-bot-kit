# Gate report

Suggested results only. A module is passed only when a human sets
`passed: true` in state/curriculum_progress.json.

## M3: Trend core — suggested: PASS

| Criterion | Value | Rule | Suggested |
|---|---|---|---|
| OOS Sharpe | 0.934 | >= 0.4 | pass |
| OOS max drawdown / equal-weight buy-and-hold max drawdown | 0.5174 | <= 0.75 | pass |
| share of parameter grid with OOS Sharpe > 0 | 1.0 | >= 0.7 | pass |
| OOS Sharpe with doubled costs | 0.8881 | >= 0.3 | pass |
| deflated Sharpe probability | 0.9151 | >= 0.9 | pass |

## M6: RSI(2) satellite — suggested: FAIL

| Criterion | Value | Rule | Suggested |
|---|---|---|---|
| OOS trades | 33.0 | >= 60 | FAIL |
| mean OOS trade return net of slippage | 0.0055 | > 0.0 | pass |
| random-entry baseline p-value | 0.032 | < 0.1 | pass |
| core+RSI(2) improves OOS Sharpe or drawdown (1=yes) | 1.0 | >= 1.0 | pass |
