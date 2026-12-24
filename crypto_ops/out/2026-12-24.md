# Crypto desk, 2026-12-24 10:39 UTC

Paper only. Trading switch: ON.

## Analyst

Signal for the daily bar of 2026-12-23 (UTC): target 7% invested.
- BTC: score 0.11. 2/9 breakout models are long; momentum vote is flat (0 of 4 lookbacks up: 14d -6.8%, 28d -22.2%, 56d -42.1%, 112d -39.2%). Target 4.7% of the bot's money.
  - 5d model is long; it switches off on a daily close below 46486.2.
  - 10d model is long; it switches off on a daily close below 45979.4.
- ETH: score 0.06. 1/9 breakout models are long; momentum vote is flat (1 of 4 lookbacks up: 14d +0.9%, 28d -9.8%, 56d -35.3%, 112d -36.2%). Target 2.3% of the bot's money.
  - 10d model is long; it switches off on a daily close below 1460.89.

## Risk officer

- GO: 0 order(s) checked (0 buy, 0 sell); paper mode, crypto ACTIVE, within caps
- BTC: no trade: target 4.7% vs 4.8% is inside the trading band; score 0.11 (breakout 2/9 models long, momentum vote flat)
- ETH: no trade: target 2.3% vs 2.4% is inside the trading band; score 0.06 (breakout 1/9 models long, momentum vote flat)

## Trader

Ran `trade` once (exit 0):
```
already executed for bar 2026-12-23 at 2026-12-24T05:52:22.534240+00:00; use --force to rerun
Bar 2026-12-23 | mode paper | account $99,663.55 | bot equity $99,663.55
Risk: drawdown -0.3%, today +0.1%, buys allowed
  BTC   no trade: target 4.7% vs 4.8% is inside the trading band; score 0.11 (breakout 2/9 models long, momentum vote flat)
  ETH   no trade: target 2.3% vs 2.4% is inside the trading band; score 0.06 (breakout 1/9 models long, momentum vote flat)
Orders: none
```

## Reporter

Account (status):
    Mode paper | equity $99,663.55 | cash $92,488.93 | crypto status ACTIVE
      BTCUSD   qty 0.09831560  value $4,741.21  P&L $110.04
      ETHUSD   qty 1.55409741  value $2,433.41  P&L $14.54
    Risk state: peak $100,000.00, day start $99,577.41
    Last run: {"bar_date": "2026-12-23", "executed_at": "2026-12-24T05:52:22.534240+00:00"}
Last executed run: bar 2026-12-23, generated 2026-12-24T05:52:20.174372+00:00
  drawdown -0.4%, change today +0.0%, buys allowed
  no orders that day

Paper fills are more generous than real ones; a paper profit is not proof the strategy works.
