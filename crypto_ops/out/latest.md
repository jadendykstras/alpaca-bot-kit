# Crypto desk, 2026-12-19 06:53 UTC

Paper only. Trading switch: ON.

## Analyst

Signal for the daily bar of 2026-12-18 (UTC): target 5% invested.
- BTC: score 0.00. 0/9 breakout models are long; momentum vote is flat (1 of 4 lookbacks up: 14d +0.6%, 28d -22.3%, 56d -43.6%, 112d -41.3%). Target 0.0% of the bot's money.
- ETH: score 0.11. 2/9 breakout models are long; momentum vote is flat (1 of 4 lookbacks up: 14d +7.2%, 28d -6.4%, 56d -36.5%, 112d -38.0%). Target 4.6% of the bot's money.
  - 5d model is long; it switches off on a daily close below 1436.79.
  - 10d model is long; it switches off on a daily close below 1436.79.

## Risk officer

- GO: 0 order(s) checked (0 buy, 0 sell); paper mode, crypto ACTIVE, within caps
- BTC: hold at 0.0%: score 0.00 (breakout 0/9 models long, momentum vote flat)
- ETH: no trade: target 4.6% vs 4.6% is inside the trading band; score 0.11 (breakout 2/9 models long, momentum vote flat)

## Trader

Ran `trade` once (exit 0):
```
already executed for bar 2026-12-18 at 2026-12-19T04:55:14.301094+00:00; use --force to rerun
Bar 2026-12-18 | mode paper | account $99,800.89 | bot equity $99,800.89
Risk: drawdown -0.2%, today +0.0%, buys allowed
  BTC   hold at 0.0%: score 0.00 (breakout 0/9 models long, momentum vote flat)
  ETH   no trade: target 4.6% vs 4.6% is inside the trading band; score 0.11 (breakout 2/9 models long, momentum vote flat)
Orders: none
```

## Reporter

Account (status):
    Mode paper | equity $99,800.89 | cash $95,245.78 | crypto status ACTIVE
      ETHUSD   qty 2.91086906  value $4,555.11  P&L $24.50
    Risk state: peak $100,000.00, day start $99,787.74
    Last run: {"bar_date": "2026-12-18", "executed_at": "2026-12-19T04:55:14.301094+00:00"}
Last executed run: bar 2026-12-18, generated 2026-12-19T04:55:11.284494+00:00
  drawdown -0.2%, change today +0.0%, buys allowed
  buy ETH: filled filled 2.918164477 @ 1556.445

Paper fills are more generous than real ones; a paper profit is not proof the strategy works.
