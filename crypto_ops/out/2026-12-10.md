# Crypto desk, 2026-12-10 15:57 UTC

Paper only. Trading switch: ON.

## Analyst

Signal for the daily bar of 2026-12-09 (UTC): target 5% invested.
- BTC: score 0.06. 1/9 breakout models are long; momentum vote is flat (0 of 4 lookbacks up: 14d -16.5%, 28d -31.8%, 56d -38.2%, 112d -27.2%). Target 2.4% of the bot's money.
  - 5d model is long; it switches off on a daily close below 46731.2.
- ETH: score 0.06. 1/9 breakout models are long; momentum vote is flat (0 of 4 lookbacks up: 14d -10.7%, 28d -26.5%, 56d -37.6%, 112d -32.9%). Target 2.3% of the bot's money.
  - 5d model is long; it switches off on a daily close below 1419.05.

## Risk officer

- GO: 0 order(s) checked (0 buy, 0 sell); paper mode, crypto ACTIVE, within caps
- BTC: no trade: target 2.4% vs 2.3% is inside the trading band; score 0.06 (breakout 1/9 models long, momentum vote flat)
- ETH: no trade: target 2.3% vs 2.3% is inside the trading band; score 0.06 (breakout 1/9 models long, momentum vote flat)

## Trader

Ran `trade` once (exit 0):
```
already executed for bar 2026-12-09 at 2026-12-10T14:17:04.124740+00:00; use --force to rerun
Bar 2026-12-09 | mode paper | account $99,932.98 | bot equity $99,932.98
Risk: drawdown -0.1%, today -0.1%, buys allowed
  BTC   no trade: target 2.4% vs 2.3% is inside the trading band; score 0.06 (breakout 1/9 models long, momentum vote flat)
  ETH   no trade: target 2.3% vs 2.3% is inside the trading band; score 0.06 (breakout 1/9 models long, momentum vote flat)
Orders: none
```

## Reporter

Account (status):
    Mode paper | equity $99,932.98 | cash $95,308.38 | crypto status ACTIVE
      BTCUSD   qty 0.04939768  value $2,340.52  P&L $-41.80
      ETHUSD   qty 1.56381739  value $2,284.08  P&L $-13.50
    Risk state: peak $100,000.00, day start $100,000.00
    Last run: {"bar_date": "2026-12-09", "executed_at": "2026-12-10T14:17:04.124740+00:00"}
Last executed run: bar 2026-12-09, generated 2026-12-10T14:17:01.836571+00:00
  drawdown 0.0%, change today +0.0%, buys allowed
  buy BTC: filled filled 0.049521484 @ 48227.33
  buy ETH: filled filled 1.567736729 @ 1469.21

Paper fills are more generous than real ones; a paper profit is not proof the strategy works.
