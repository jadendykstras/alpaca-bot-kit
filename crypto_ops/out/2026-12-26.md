# Crypto desk, 2026-12-26 05:38 UTC

Paper only. Trading switch: ON.

## Analyst

Signal for the daily bar of 2026-12-25 (UTC): target 11% invested.
- BTC: score 0.11. 2/9 breakout models are long; momentum vote is flat (1 of 4 lookbacks up: 14d +6.3%, 28d -16.7%, 56d -35.4%, 112d -37.4%). Target 4.6% of the bot's money.
  - 5d model is long; it switches off on a daily close below 47434.6.
  - 10d model is long; it switches off on a daily close below 46927.8.
- ETH: score 0.17. 3/9 breakout models are long; momentum vote is flat (1 of 4 lookbacks up: 14d +9.6%, 28d -4.4%, 56d -29.1%, 112d -35.4%). Target 6.8% of the bot's money.
  - 5d model is long; it switches off on a daily close below 1536.92.
  - 10d model is long; it switches off on a daily close below 1473.38.
  - 20d model is long; it switches off on a daily close below 1473.38.

## Risk officer

- GO: 1 order(s) checked (1 buy, 0 sell); paper mode, crypto ACTIVE, within caps
- BTC: no trade: target 4.6% vs 4.8% is inside the trading band; score 0.11 (breakout 2/9 models long, momentum vote flat)
- ETH: resize 4.5% -> 6.8%: score 0.17 (breakout 3/9 models long, momentum vote flat)

## Trader

Ran `trade` once (exit 0):
```
buy ETH: sent (pending_new)
Bar 2026-12-25 | mode paper | account $99,698.83 | bot equity $99,698.83
Risk: drawdown -0.3%, today +0.0%, buys allowed
  BTC   no trade: target 4.6% vs 4.8% is inside the trading band; score 0.11 (breakout 2/9 models long, momentum vote flat)
  ETH   resize 4.5% -> 6.8%: score 0.17 (breakout 3/9 models long, momentum vote flat)
Order: buy ETH $2,288.25 limit 1565.44  id ack-20261225-ETH-buy  filled
```

## Reporter

Account (status):
    Mode paper | equity $99,693.76 | cash $88,146.37 | crypto status ACTIVE
      BTCUSD   qty 0.09831560  value $4,812.20  P&L $181.03
      ETHUSD   qty 4.31853563  value $6,735.19  P&L $-15.38
    Risk state: peak $100,017.10, day start $99,698.83
    Last run: {"bar_date": "2026-12-25", "executed_at": "2026-12-26T05:38:49.315346+00:00"}
Last executed run: bar 2026-12-25, generated 2026-12-26T05:38:46.334192+00:00
  drawdown -0.3%, change today +0.0%, buys allowed
  buy ETH: filled filled 1.461729609 @ 1559.164

Paper fills are more generous than real ones; a paper profit is not proof the strategy works.
