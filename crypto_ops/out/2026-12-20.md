# Crypto desk, 2026-12-20 09:33 UTC

Paper only. Trading switch: ON.

## Analyst

Signal for the daily bar of 2026-12-19 (UTC): target 7% invested.
- BTC: score 0.06. 1/9 breakout models are long; momentum vote is flat (1 of 4 lookbacks up: 14d +9.4%, 28d -21.7%, 56d -41.8%, 112d -39.9%). Target 2.4% of the bot's money.
  - 5d model is long; it switches off on a daily close below 45513.8.
- ETH: score 0.11. 2/9 breakout models are long; momentum vote is flat (1 of 4 lookbacks up: 14d +17.7%, 28d -7.1%, 56d -33.6%, 112d -36.4%). Target 4.5% of the bot's money.
  - 5d model is long; it switches off on a daily close below 1460.89.
  - 10d model is long; it switches off on a daily close below 1460.89.

## Risk officer

- GO: 0 order(s) checked (0 buy, 0 sell); paper mode, crypto ACTIVE, within caps
- BTC: no trade: target 2.3% vs 2.3% is inside the trading band; score 0.06 (breakout 1/9 models long, momentum vote flat)
- ETH: no trade: target 4.5% vs 4.5% is inside the trading band; score 0.11 (breakout 2/9 models long, momentum vote flat)

## Trader

Ran `trade` once (exit 0):
```
already executed for bar 2026-12-19 at 2026-12-20T04:45:16.216136+00:00; use --force to rerun
Bar 2026-12-19 | mode paper | account $99,759.37 | bot equity $99,759.37
Risk: drawdown -0.2%, today +0.0%, buys allowed
  BTC   no trade: target 2.3% vs 2.3% is inside the trading band; score 0.06 (breakout 1/9 models long, momentum vote flat)
  ETH   no trade: target 4.5% vs 4.5% is inside the trading band; score 0.11 (breakout 2/9 models long, momentum vote flat)
Orders: none
```

## Reporter

Account (status):
    Mode paper | equity $99,759.37 | cash $92,913.63 | crypto status ACTIVE
      BTCUSD   qty 0.05013929  value $2,330.97  P&L $4.64
      ETHUSD   qty 2.91086906  value $4,514.77  P&L $-15.84
    Risk state: peak $100,000.00, day start $99,746.22
    Last run: {"bar_date": "2026-12-19", "executed_at": "2026-12-20T04:45:16.216136+00:00"}
Last executed run: bar 2026-12-19, generated 2026-12-20T04:45:13.346956+00:00
  drawdown -0.3%, change today +0.0%, buys allowed
  buy BTC: filled filled 0.05026495 @ 46397.21

Paper fills are more generous than real ones; a paper profit is not proof the strategy works.
