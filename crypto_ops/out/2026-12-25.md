# Crypto desk, 2026-12-25 05:43 UTC

Paper only. Trading switch: ON.

## Analyst

Signal for the daily bar of 2026-12-24 (UTC): target 9% invested.
- BTC: score 0.11. 2/9 breakout models are long; momentum vote is flat (1 of 4 lookbacks up: 14d +4.9%, 28d -18.7%, 56d -36.8%, 112d -39.5%). Target 4.6% of the bot's money.
  - 5d model is long; it switches off on a daily close below 47088.7.
  - 10d model is long; it switches off on a daily close below 46581.8.
- ETH: score 0.11. 2/9 breakout models are long; momentum vote is flat (1 of 4 lookbacks up: 14d +7.7%, 28d -7.6%, 56d -30.6%, 112d -37.8%). Target 4.5% of the bot's money.
  - 5d model is long; it switches off on a daily close below 1522.89.
  - 10d model is long; it switches off on a daily close below 1460.89.

## Risk officer

- GO: 1 order(s) checked (1 buy, 0 sell); paper mode, crypto ACTIVE, within caps
- BTC: no trade: target 4.6% vs 4.9% is inside the trading band; score 0.11 (breakout 2/9 models long, momentum vote flat)
- ETH: resize 2.5% -> 4.5%: score 0.11 (breakout 2/9 models long, momentum vote flat)

## Trader

Ran `trade` once (exit 0):
```
buy ETH: sent (pending_new)
Bar 2026-12-24 | mode paper | account $99,824.20 | bot equity $99,824.20
Risk: drawdown -0.2%, today +0.0%, buys allowed
  BTC   no trade: target 4.6% vs 4.9% is inside the trading band; score 0.11 (breakout 2/9 models long, momentum vote flat)
  ETH   resize 2.5% -> 4.5%: score 0.11 (breakout 2/9 models long, momentum vote flat)
Order: buy ETH $2,071.06 limit 1581.4  id ack-20261224-ETH-buy  filled
```

## Reporter

Account (status):
    Mode paper | equity $99,817.41 | cash $90,425.45 | crypto status ACTIVE
      BTCUSD   qty 0.09831560  value $4,888.57  P&L $257.39
      ETHUSD   qty 2.86046035  value $4,503.39  P&L $26.21
    Risk state: peak $100,000.00, day start $99,824.20
    Last run: {"bar_date": "2026-12-24", "executed_at": "2026-12-25T05:43:57.114803+00:00"}
Last executed run: bar 2026-12-24, generated 2026-12-25T05:43:54.188667+00:00
  drawdown -0.2%, change today +0.0%, buys allowed
  buy ETH: filled filled 1.30963703 @ 1575.61

Paper fills are more generous than real ones; a paper profit is not proof the strategy works.
