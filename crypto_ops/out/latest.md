# Crypto desk, 2026-12-22 06:32 UTC

Paper only. Trading switch: ON.

## Analyst

Signal for the daily bar of 2026-12-21 (UTC): target 2% invested.
- BTC: score 0.00. 0/9 breakout models are long; momentum vote is flat (0 of 4 lookbacks up: 14d -5.1%, 28d -26.5%, 56d -43.8%, 112d -42.7%). Target 0.0% of the bot's money.
- ETH: score 0.06. 1/9 breakout models are long; momentum vote is flat (1 of 4 lookbacks up: 14d +3.0%, 28d -13.0%, 56d -36.0%, 112d -39.8%). Target 2.3% of the bot's money.
  - 10d model is long; it switches off on a daily close below 1460.89.

## Risk officer

- GO: 2 order(s) checked (0 buy, 2 sell); paper mode, crypto ACTIVE, within caps
- BTC: exit 2.3% -> 0: score 0.00 (breakout 0/9 models long, momentum vote flat)
- ETH: resize 4.3% -> 2.3%: score 0.06 (breakout 1/9 models long, momentum vote flat)

## Trader

Ran `trade` once (exit 0):
```
sell BTC: sent (pending_new)
sell ETH: sent (pending_new)
Bar 2026-12-21 | mode paper | account $99,413.03 | bot equity $99,413.03
Risk: drawdown -0.6%, today +0.0%, buys allowed
  BTC   exit 2.3% -> 0: score 0.00 (breakout 0/9 models long, momentum vote flat)
  ETH   resize 4.3% -> 2.3%: score 0.06 (breakout 1/9 models long, momentum vote flat)
Order: sell BTC 0.05013929 units limit 44675.1  id ack-20261221-BTC-sell  filled
Order: sell ETH 1.35677165 units limit 1453.26  id ack-20261221-ETH-sell  filled
```

## Reporter

Account (status):
    Mode paper | equity $99,406.36 | cash $97,131.71 | crypto status ACTIVE
      ETHUSD   qty 1.55409741  value $2,274.65  P&L $-144.21
    Risk state: peak $100,000.00, day start $99,413.03
    Last run: {"bar_date": "2026-12-21", "executed_at": "2026-12-22T06:32:31.353832+00:00"}
Last executed run: bar 2026-12-21, generated 2026-12-22T06:32:28.256907+00:00
  drawdown -0.6%, change today +0.0%, buys allowed
  sell BTC: filled filled 0.050139287 @ 44866.66
  sell ETH: filled filled 1.356771651 @ 1458.667

Paper fills are more generous than real ones; a paper profit is not proof the strategy works.
