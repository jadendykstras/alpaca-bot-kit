# Crypto desk, 2026-12-29 06:55 UTC

Paper only. Trading switch: ON.

## Analyst

Signal for the daily bar of 2026-12-28 (UTC): target 7% invested.
- BTC: score 0.06. 1/9 breakout models are long; momentum vote is flat (1 of 4 lookbacks up: 14d +7.1%, 28d -17.8%, 56d -36.1%, 112d -38.1%). Target 2.3% of the bot's money.
  - 10d model is long; it switches off on a daily close below 47434.6.
- ETH: score 0.11. 2/9 breakout models are long; momentum vote is flat (1 of 4 lookbacks up: 14d +13.7%, 28d -5.4%, 56d -30.1%, 112d -36.8%). Target 4.5% of the bot's money.
  - 10d model is long; it switches off on a daily close below 1536.92.
  - 20d model is long; it switches off on a daily close below 1473.38.

## Risk officer

- GO: 2 order(s) checked (0 buy, 2 sell); paper mode, crypto ACTIVE, within caps
- BTC: resize 4.8% -> 2.3%: score 0.06 (breakout 1/9 models long, momentum vote flat)
- ETH: resize 6.8% -> 4.5%: score 0.11 (breakout 2/9 models long, momentum vote flat)

## Trader

Ran `trade` once (exit 0):
```
sell BTC: sent (pending_new)
sell ETH: sent (pending_new)
Bar 2026-12-28 | mode paper | account $99,747.80 | bot equity $99,747.80
Risk: drawdown -0.3%, today +0.0%, buys allowed
  BTC   resize 4.8% -> 2.3%: score 0.06 (breakout 1/9 models long, momentum vote flat)
  ETH   resize 6.8% -> 4.5%: score 0.11 (breakout 2/9 models long, momentum vote flat)
Order: sell BTC 0.05144467 units limit 48699.7  id ack-20261228-BTC-sell  filled
Order: sell ETH 1.45680269 units limit 1564.18  id ack-20261228-ETH-sell  filled
```

## Reporter

Account (status):
    Mode paper | equity $99,729.06 | cash $92,935.81 | crypto status ACTIVE
      BTCUSD   qty 0.04687092  value $2,293.89  P&L $86.02
      ETHUSD   qty 2.86173294  value $4,499.36  P&L $25.97
    Risk state: peak $100,017.10, day start $99,747.80
    Last run: {"bar_date": "2026-12-28", "executed_at": "2026-12-29T06:55:52.585242+00:00"}
Last executed run: bar 2026-12-28, generated 2026-12-29T06:55:49.610746+00:00
  drawdown -0.3%, change today +0.0%, buys allowed
  sell BTC: filled filled 0.051444674 @ 48869.9
  sell ETH: filled filled 1.456802693 @ 1570.114

Paper fills are more generous than real ones; a paper profit is not proof the strategy works.
