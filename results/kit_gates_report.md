# Gate report

Suggested results only. A module is passed only when a human sets
`passed: true` in state/curriculum_progress.json.

## M3: Trend core — suggested: PASS

| Criterion | Value | Rule | Suggested |
|---|---|---|---|
| OOS Sharpe | 0.9352 | >= 0.4 | pass |
| OOS max drawdown / equal-weight buy-and-hold max drawdown | 0.5174 | <= 0.75 | pass |
| share of parameter grid with OOS Sharpe > 0 | 1.0 | >= 0.7 | pass |
| OOS Sharpe with doubled costs | 0.8888 | >= 0.3 | pass |
| deflated Sharpe probability | 0.9162 | >= 0.9 | pass |

## M6: RSI(2) satellite — suggested: FAIL

| Criterion | Value | Rule | Suggested |
|---|---|---|---|
| OOS trades | 33.0 | >= 60 | FAIL |
| mean OOS trade return net of slippage | 0.0055 | > 0.0 | pass |
| random-entry baseline p-value | 0.046 | < 0.1 | pass |
| core+RSI(2) improves OOS Sharpe or drawdown (1=yes) | 1.0 | >= 1.0 | pass |

## M7: Intraday momentum satellite — suggested: FAIL

| Criterion | Value | Rule | Suggested |
|---|---|---|---|
| OOS signal days | 255.0 | >= 250 | pass |
| OOS mean net return per trade | -0.0012 | > 0.0 | FAIL |
| OOS t-stat | -10.3596 | >= 2.0 | FAIL |
| share of median windows with positive OOS mean | 0.0 | >= 0.6 | FAIL |
