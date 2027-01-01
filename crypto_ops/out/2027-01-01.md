# Crypto desk, 2027-01-01 11:25 UTC

Paper only. Trading switch: ON.

## Analyst

Signal for the daily bar of 2026-12-31 (UTC): target 14% invested.
- BTC: score 0.17. 3/9 breakout models are long; momentum vote is flat (1 of 4 lookbacks up: 14d +10.2%, 28d -6.5%, 56d -35.1%, 112d -35.6%). Target 6.8% of the bot's money.
  - 5d model is long; it switches off on a daily close below 48989.1.
  - 10d model is long; it switches off on a daily close below 48475.9.
  - 20d model is long; it switches off on a daily close below 46965.7.
- ETH: score 0.17. 3/9 breakout models are long; momentum vote is flat (1 of 4 lookbacks up: 14d +11.3%, 28d -0.9%, 56d -28.5%, 112d -34.5%). Target 6.7% of the bot's money.
  - 5d model is long; it switches off on a daily close below 1566.66.
  - 10d model is long; it switches off on a daily close below 1560.86.
  - 20d model is long; it switches off on a daily close below 1478.04.

## Risk officer

- GO: 0 order(s) checked (0 buy, 0 sell); paper mode, crypto ACTIVE, within caps
- BTC: no trade: target 6.8% vs 6.6% is inside the trading band; score 0.17 (breakout 3/9 models long, momentum vote flat)
- ETH: no trade: target 6.7% vs 6.6% is inside the trading band; score 0.17 (breakout 3/9 models long, momentum vote flat)

## Trader

Ran `trade` once (exit 0):
```
already executed for bar 2026-12-31 at 2027-01-01T06:32:52.615829+00:00; use --force to rerun
Bar 2026-12-31 | mode paper | account $99,543.45 | bot equity $99,543.45
Risk: drawdown -0.5%, today +0.2%, buys allowed
  BTC   no trade: target 6.8% vs 6.6% is inside the trading band; score 0.17 (breakout 3/9 models long, momentum vote flat)
  ETH   no trade: target 6.7% vs 6.6% is inside the trading band; score 0.17 (breakout 3/9 models long, momentum vote flat)
Orders: none
```

## Reporter

Account (status):
    Mode paper | equity $99,543.45 | cash $86,442.37 | crypto status ACTIVE
      BTCUSD   qty 0.13263806  value $6,573.13  P&L $-44.22
      ETHUSD   qty 4.03678581  value $6,527.95  P&L $-11.84
    Risk state: peak $100,017.10, day start $99,393.31
    Last run: {"bar_date": "2026-12-31", "executed_at": "2027-01-01T06:32:52.615829+00:00"}
Last executed run: bar 2026-12-31, generated 2027-01-01T06:32:49.860026+00:00
  drawdown -0.6%, change today +0.0%, buys allowed
  no orders that day

Paper fills are more generous than real ones; a paper profit is not proof the strategy works.
