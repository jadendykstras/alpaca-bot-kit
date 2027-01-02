# Crypto desk, 2027-01-02 10:36 UTC

Paper only. Trading switch: ON.

## Analyst

Signal for the daily bar of 2027-01-01 (UTC): target 4% invested.
- BTC: score 0.06. 1/9 breakout models are long; momentum vote is flat (2 of 4 lookbacks up: 14d +3.6%, 28d +4.2%, 56d -37.5%, 112d -38.7%). Target 2.3% of the bot's money.
  - 20d model is long; it switches off on a daily close below 46965.7.
- ETH: score 0.06. 1/9 breakout models are long; momentum vote is flat (2 of 4 lookbacks up: 14d +2.2%, 28d +9.5%, 56d -30.7%, 112d -38.5%). Target 2.2% of the bot's money.
  - 20d model is long; it switches off on a daily close below 1478.04.

## Risk officer

- GO: 0 order(s) checked (0 buy, 0 sell); paper mode, crypto ACTIVE, within caps
- BTC: no trade: target 2.3% vs 2.3% is inside the trading band; score 0.06 (breakout 1/9 models long, momentum vote flat)
- ETH: no trade: target 2.2% vs 2.2% is inside the trading band; score 0.06 (breakout 1/9 models long, momentum vote flat)

## Trader

Ran `trade` once (exit 0):
```
already executed for bar 2027-01-01 at 2027-01-02T05:52:08.198692+00:00; use --force to rerun
Bar 2027-01-01 | mode paper | account $98,790.06 | bot equity $98,790.06
Risk: drawdown -1.2%, today +0.0%, buys allowed
  BTC   no trade: target 2.3% vs 2.3% is inside the trading band; score 0.06 (breakout 1/9 models long, momentum vote flat)
  ETH   no trade: target 2.2% vs 2.2% is inside the trading band; score 0.06 (breakout 1/9 models long, momentum vote flat)
Orders: none
```

## Reporter

Account (status):
    Mode paper | equity $98,790.06 | cash $94,328.34 | crypto status ACTIVE
      BTCUSD   qty 0.04777239  value $2,251.71  P&L $-131.67
      ETHUSD   qty 1.45014063  value $2,210.01  P&L $-139.28
    Risk state: peak $100,017.10, day start $98,789.59
    Last run: {"bar_date": "2027-01-01", "executed_at": "2027-01-02T05:52:08.198692+00:00"}
Last executed run: bar 2027-01-01, generated 2027-01-02T05:52:05.814013+00:00
  drawdown -1.2%, change today +0.0%, buys allowed
  sell BTC: filled filled 0.084865669 @ 46763.825
  sell ETH: filled filled 2.58664518 @ 1522.093

Paper fills are more generous than real ones; a paper profit is not proof the strategy works.
