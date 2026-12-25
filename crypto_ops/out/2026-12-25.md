# Crypto desk, 2026-12-25 10:48 UTC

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

- GO: 0 order(s) checked (0 buy, 0 sell); paper mode, crypto ACTIVE, within caps
- BTC: no trade: target 4.6% vs 5.0% is inside the trading band; score 0.11 (breakout 2/9 models long, momentum vote flat)
- ETH: no trade: target 4.5% vs 4.6% is inside the trading band; score 0.11 (breakout 2/9 models long, momentum vote flat)

## Trader

Ran `trade` once (exit 0):
```
already executed for bar 2026-12-24 at 2026-12-25T05:43:57.114803+00:00; use --force to rerun
Bar 2026-12-24 | mode paper | account $100,017.10 | bot equity $100,017.10
Risk: drawdown 0.0%, today +0.2%, buys allowed
  BTC   no trade: target 4.6% vs 5.0% is inside the trading band; score 0.11 (breakout 2/9 models long, momentum vote flat)
  ETH   no trade: target 4.5% vs 4.6% is inside the trading band; score 0.11 (breakout 2/9 models long, momentum vote flat)
Orders: none
```

## Reporter

Account (status):
    Mode paper | equity $100,017.10 | cash $90,425.45 | crypto status ACTIVE
      BTCUSD   qty 0.09831560  value $4,963.82  P&L $332.64
      ETHUSD   qty 2.86046035  value $4,627.84  P&L $150.65
    Risk state: peak $100,017.10, day start $99,824.20
    Last run: {"bar_date": "2026-12-24", "executed_at": "2026-12-25T05:43:57.114803+00:00"}
Last executed run: bar 2026-12-24, generated 2026-12-25T05:43:54.188667+00:00
  drawdown -0.2%, change today +0.0%, buys allowed
  buy ETH: filled filled 1.30963703 @ 1575.61

Paper fills are more generous than real ones; a paper profit is not proof the strategy works.
