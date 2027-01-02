# Crypto desk, 2027-01-02 05:52 UTC

Paper only. Trading switch: ON.

## Analyst

Signal for the daily bar of 2027-01-01 (UTC): target 4% invested.
- BTC: score 0.06. 1/9 breakout models are long; momentum vote is flat (2 of 4 lookbacks up: 14d +3.6%, 28d +4.2%, 56d -37.5%, 112d -38.7%). Target 2.3% of the bot's money.
  - 20d model is long; it switches off on a daily close below 46965.7.
- ETH: score 0.06. 1/9 breakout models are long; momentum vote is flat (2 of 4 lookbacks up: 14d +2.2%, 28d +9.5%, 56d -30.7%, 112d -38.5%). Target 2.2% of the bot's money.
  - 20d model is long; it switches off on a daily close below 1478.04.

## Risk officer

- GO: 2 order(s) checked (0 buy, 2 sell); paper mode, crypto ACTIVE, within caps
- BTC: resize 6.3% -> 2.3%: score 0.06 (breakout 1/9 models long, momentum vote flat)
- ETH: resize 6.2% -> 2.2%: score 0.06 (breakout 1/9 models long, momentum vote flat)

## Trader

Ran `trade` once (exit 0):
```
sell BTC: sent (pending_new)
sell ETH: sent (pending_new)
Bar 2027-01-01 | mode paper | account $98,789.59 | bot equity $98,789.59
Risk: drawdown -1.2%, today +0.0%, buys allowed
  BTC   resize 6.3% -> 2.3%: score 0.06 (breakout 1/9 models long, momentum vote flat)
  ETH   resize 6.2% -> 2.2%: score 0.06 (breakout 1/9 models long, momentum vote flat)
Order: sell BTC 0.08486567 units limit 46599  id ack-20270101-BTC-sell  filled
Order: sell ETH 2.58664518 units limit 1516.41  id ack-20270101-ETH-sell  filled
```

## Reporter

Account (status):
    Mode paper | equity $98,769.68 | cash $94,328.34 | crypto status ACTIVE
      BTCUSD   qty 0.04777239  value $2,235.97  P&L $-147.41
      ETHUSD   qty 1.45014063  value $2,205.37  P&L $-143.92
    Risk state: peak $100,017.10, day start $98,789.59
    Last run: {"bar_date": "2027-01-01", "executed_at": "2027-01-02T05:52:08.198692+00:00"}
Last executed run: bar 2027-01-01, generated 2027-01-02T05:52:05.814013+00:00
  drawdown -1.2%, change today +0.0%, buys allowed
  sell BTC: filled filled 0.084865669 @ 46763.825
  sell ETH: filled filled 2.58664518 @ 1522.093

Paper fills are more generous than real ones; a paper profit is not proof the strategy works.
