# Crypto desk, 2026-12-28 08:46 UTC

Paper only. Trading switch: ON.

## Analyst

Signal for the daily bar of 2026-12-27 (UTC): target 11% invested.
- BTC: score 0.11. 2/9 breakout models are long; momentum vote is flat (1 of 4 lookbacks up: 14d +3.5%, 28d -17.8%, 56d -37.0%, 112d -38.7%). Target 4.6% of the bot's money.
  - 5d model is long; it switches off on a daily close below 48438.1.
  - 10d model is long; it switches off on a daily close below 47434.6.
- ETH: score 0.17. 3/9 breakout models are long; momentum vote is flat (1 of 4 lookbacks up: 14d +7.4%, 28d -4.6%, 56d -30.6%, 112d -37.3%). Target 6.8% of the bot's money.
  - 5d model is long; it switches off on a daily close below 1556.2.
  - 10d model is long; it switches off on a daily close below 1536.92.
  - 20d model is long; it switches off on a daily close below 1473.38.

## Risk officer

- GO: 0 order(s) checked (0 buy, 0 sell); paper mode, crypto ACTIVE, within caps
- BTC: no trade: target 4.6% vs 4.8% is inside the trading band; score 0.11 (breakout 2/9 models long, momentum vote flat)
- ETH: no trade: target 6.8% vs 6.7% is inside the trading band; score 0.17 (breakout 3/9 models long, momentum vote flat)

## Trader

Ran `trade` once (exit 0):
```
already executed for bar 2026-12-27 at 2026-12-28T05:58:35.475975+00:00; use --force to rerun
Bar 2026-12-27 | mode paper | account $99,508.08 | bot equity $99,508.08
Risk: drawdown -0.5%, today -0.1%, buys allowed
  BTC   no trade: target 4.6% vs 4.8% is inside the trading band; score 0.11 (breakout 2/9 models long, momentum vote flat)
  ETH   no trade: target 6.8% vs 6.7% is inside the trading band; score 0.17 (breakout 3/9 models long, momentum vote flat)
Orders: none
```

## Reporter

Account (status):
    Mode paper | equity $99,508.08 | cash $88,146.37 | crypto status ACTIVE
      BTCUSD   qty 0.09831560  value $4,731.20  P&L $100.03
      ETHUSD   qty 4.31853563  value $6,630.51  P&L $-120.12
    Risk state: peak $100,017.10, day start $99,611.89
    Last run: {"bar_date": "2026-12-27", "executed_at": "2026-12-28T05:58:35.475975+00:00"}
Last executed run: bar 2026-12-27, generated 2026-12-28T05:58:33.209848+00:00
  drawdown -0.4%, change today +0.0%, buys allowed
  no orders that day

Paper fills are more generous than real ones; a paper profit is not proof the strategy works.
