# Crypto ideas, written down before testing (2026-12-01)

> **Status: ON HOLD (owner's decision, 2026-12-01).** Rule F, idea A and idea B all failed their gates. Nothing in
> this folder trades or runs on a schedule. 60 crypto variants have been tried so far; any future idea counts on top.

Rule F (Jax's 20-day breakout) failed its gate on 2021-2026 Alpaca data (see `crypto-test-results`).
These two replacement ideas, their numbers and the pass rules are fixed HERE, before any result is seen.
Nothing below changes after the results come back. Lessons from rule F that shaped them:
- Fees (~0.6% a round trip with slippage) killed short-term trading, so both ideas trade at most once a week.
- Rule F's losses came mostly from smaller coins (LTC, LINK), so idea A sticks to BTC and ETH.

Common to both: long only, spot, daily UTC bars from Alpaca. The decision is made at Sunday's close and traded at
Monday's open. Between rebalances, weights drift with prices and no extra trades are made. Costs are 0.25% fee
plus 0.05% slippage per side, charged on every change in weight. A coin with a missing day is treated as sold at
its last close and can't be bought until its data returns. Nothing is forward-filled.

## Idea A: BTC/ETH trend with a volatility cap

- Coins: BTC and ETH, each with up to half the account.
- Hold a coin only if its 28-day return is positive.
- Its weight is 1/2 x min(1, 40% / its 30-day annualized volatility), so it is smaller when the coin is wild.
- Robustness grid (nothing is picked from it): lookback {14, 28, 56} x volatility target {30%, 40%, 60%}.

## Idea B: dual momentum across the 7 coins

- Coins: BTC, ETH, SOL, XRP, AVAX, LINK, LTC (whichever have data that day).
- Hold the top 2 by 28-day return, but only those whose 28-day return is positive, at 50% each. The rest is cash.
- Robustness grid: lookback {14, 28, 56} x number held {1, 2, 3}.

## Pass rules (the kit's M3 gate), out-of-sample = the last 30% of each idea's history

| Criterion | Rule |
|---|---|
| OOS Sharpe | >= 0.4 |
| OOS max drawdown / equal-weight buy-and-hold max drawdown | <= 0.75 |
| share of the grid with OOS Sharpe > 0 | >= 0.7 |
| OOS Sharpe with doubled costs | >= 0.3 |
| deflated Sharpe probability | >= 0.9 |

The deflated Sharpe counts every crypto variant tried so far: 6 rules in the old bot's replay, 36 in rule F's grid
and 18 here, so 60 trials.

If an idea passes, the next step is a simulated forward test, never straight to the paper account. If neither
passes, crypto stays shelved. We don't go looking for a third idea straight away, because each new try makes
luck more likely.
