# Crypto desk, 2026-12-31 06:00 UTC

Paper only. Trading switch: ON.

## Analyst

Signal for the daily bar of 2026-12-30 (UTC): target 14% invested.
- BTC: score 0.17. 3/9 breakout models are long; momentum vote is flat (1 of 4 lookbacks up: 14d +13.6%, 28d -15.1%, 56d -37.9%, 112d -36.2%). Target 6.8% of the bot's money.
  - 5d model is long; it switches off on a daily close below 48989.1.
  - 10d model is long; it switches off on a daily close below 47472.5.
  - 20d model is long; it switches off on a daily close below 46965.7.
- ETH: score 0.17. 3/9 breakout models are long; momentum vote is flat (1 of 4 lookbacks up: 14d +17.3%, 28d -3.1%, 56d -34.2%, 112d -35.4%). Target 6.7% of the bot's money.
  - 5d model is long; it switches off on a daily close below 1565.18.
  - 10d model is long; it switches off on a daily close below 1540.11.
  - 20d model is long; it switches off on a daily close below 1476.57.

## Risk officer

- GO: 2 order(s) checked (2 buy, 0 sell); paper mode, crypto ACTIVE, within caps
- BTC: resize 2.4% -> 6.8%: score 0.17 (breakout 3/9 models long, momentum vote flat)
- ETH: resize 2.4% -> 6.7%: score 0.17 (breakout 3/9 models long, momentum vote flat)

## Trader

Ran `trade` once (exit 0):
```
buy BTC: sent (pending_new)
buy ETH: sent (pending_new)
Bar 2026-12-30 | mode paper | account $99,942.89 | bot equity $99,942.89
Risk: drawdown -0.1%, today +0.0%, buys allowed
  BTC   resize 2.4% -> 6.8%: score 0.17 (breakout 3/9 models long, momentum vote flat)
  ETH   resize 2.4% -> 6.7%: score 0.17 (breakout 3/9 models long, momentum vote flat)
Order: buy BTC $4,434.38 limit 51573.3  id ack-20261230-BTC-buy  filled
Order: buy ETH $4,333.44 limit 1659.78  id ack-20261230-ETH-buy  filled
```

## Reporter

Account (status):
    Mode paper | equity $99,897.07 | cash $86,442.37 | crypto status ACTIVE
      BTCUSD   qty 0.13263806  value $6,795.03  P&L $178.61
      ETHUSD   qty 4.03678581  value $6,659.67  P&L $109.84
    Risk state: peak $100,017.10, day start $99,942.89
    Last run: {"bar_date": "2026-12-30", "executed_at": "2026-12-31T06:00:07.921252+00:00"}
Last executed run: bar 2026-12-30, generated 2026-12-31T06:00:05.209734+00:00
  drawdown -0.1%, change today +0.0%, buys allowed
  buy BTC: filled filled 0.085982087 @ 51401.5
  buy ETH: filled filled 2.61085204 @ 1653.3

Paper fills are more generous than real ones; a paper profit is not proof the strategy works.
