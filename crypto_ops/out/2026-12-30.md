# Crypto desk, 2026-12-30 10:56 UTC

Paper only. Trading switch: ON.

## Analyst

Signal for the daily bar of 2026-12-29 (UTC): target 5% invested.
- BTC: score 0.06. 1/9 breakout models are long; momentum vote is flat (1 of 4 lookbacks up: 14d +8.6%, 28d -19.4%, 56d -37.9%, 112d -38.8%). Target 2.3% of the bot's money.
  - 10d model is long; it switches off on a daily close below 47434.6.
- ETH: score 0.06. 1/9 breakout models are long; momentum vote is flat (1 of 4 lookbacks up: 14d +11.4%, 28d -7.6%, 56d -32.4%, 112d -38.2%). Target 2.2% of the bot's money.
  - 20d model is long; it switches off on a daily close below 1473.38.

## Risk officer

- GO: 0 order(s) checked (0 buy, 0 sell); paper mode, crypto ACTIVE, within caps
- BTC: no trade: target 2.3% vs 2.3% is inside the trading band; score 0.06 (breakout 1/9 models long, momentum vote flat)
- ETH: no trade: target 2.3% vs 2.3% is inside the trading band; score 0.06 (breakout 1/9 models long, momentum vote flat)

## Trader

Ran `trade` once (exit 0):
```
already executed for bar 2026-12-29 at 2026-12-30T05:59:17.731479+00:00; use --force to rerun
Bar 2026-12-29 | mode paper | account $99,724.17 | bot equity $99,724.17
Risk: drawdown -0.3%, today +0.0%, buys allowed
  BTC   no trade: target 2.3% vs 2.3% is inside the trading band; score 0.06 (breakout 1/9 models long, momentum vote flat)
  ETH   no trade: target 2.3% vs 2.3% is inside the trading band; score 0.06 (breakout 1/9 models long, momentum vote flat)
Orders: none
```

## Reporter

Account (status):
    Mode paper | equity $99,724.17 | cash $95,178.50 | crypto status ACTIVE
      BTCUSD   qty 0.04687092  value $2,284.96  P&L $77.09
      ETHUSD   qty 1.43246090  value $2,260.71  P&L $16.61
    Risk state: peak $100,017.10, day start $99,708.95
    Last run: {"bar_date": "2026-12-29", "executed_at": "2026-12-30T05:59:17.731479+00:00"}
Last executed run: bar 2026-12-29, generated 2026-12-30T05:59:14.982646+00:00
  drawdown -0.3%, change today +0.0%, buys allowed
  sell ETH: filled filled 1.429272039 @ 1573.05

Paper fills are more generous than real ones; a paper profit is not proof the strategy works.
