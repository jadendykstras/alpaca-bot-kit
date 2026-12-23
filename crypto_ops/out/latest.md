# Crypto desk, 2026-12-23 10:25 UTC

Paper only. Trading switch: ON.

## Analyst

Signal for the daily bar of 2026-12-22 (UTC): target 7% invested.
- BTC: score 0.11. 2/9 breakout models are long; momentum vote is flat (1 of 4 lookbacks up: 14d +1.5%, 28d -19.7%, 56d -40.6%, 112d -38.0%). Target 4.7% of the bot's money.
  - 5d model is long; it switches off on a daily close below 46486.2.
  - 10d model is long; it switches off on a daily close below 45979.4.
- ETH: score 0.06. 1/9 breakout models are long; momentum vote is flat (1 of 4 lookbacks up: 14d +8.2%, 28d -7.9%, 56d -34.2%, 112d -36.1%). Target 2.3% of the bot's money.
  - 10d model is long; it switches off on a daily close below 1460.89.

## Risk officer

- GO: 0 order(s) checked (0 buy, 0 sell); paper mode, crypto ACTIVE, within caps
- BTC: no trade: target 4.7% vs 4.7% is inside the trading band; score 0.11 (breakout 2/9 models long, momentum vote flat)
- ETH: no trade: target 2.3% vs 2.4% is inside the trading band; score 0.06 (breakout 1/9 models long, momentum vote flat)

## Trader

Ran `trade` once (exit 0):
```
already executed for bar 2026-12-22 at 2026-12-23T05:48:46.657753+00:00; use --force to rerun
Bar 2026-12-22 | mode paper | account $99,490.47 | bot equity $99,490.47
Risk: drawdown -0.5%, today -0.0%, buys allowed
  BTC   no trade: target 4.7% vs 4.7% is inside the trading band; score 0.11 (breakout 2/9 models long, momentum vote flat)
  ETH   no trade: target 2.3% vs 2.4% is inside the trading band; score 0.06 (breakout 1/9 models long, momentum vote flat)
Orders: none
```

## Reporter

Account (status):
    Mode paper | equity $99,490.47 | cash $92,488.93 | crypto status ACTIVE
      BTCUSD   qty 0.09831560  value $4,642.11  P&L $10.93
      ETHUSD   qty 1.55409741  value $2,359.43  P&L $-59.44
    Risk state: peak $100,000.00, day start $99,491.76
    Last run: {"bar_date": "2026-12-22", "executed_at": "2026-12-23T05:48:46.657753+00:00"}
Last executed run: bar 2026-12-22, generated 2026-12-23T05:48:43.760886+00:00
  drawdown -0.5%, change today +0.0%, buys allowed
  buy BTC: filled filled 0.098562004 @ 47105.184

Paper fills are more generous than real ones; a paper profit is not proof the strategy works.
