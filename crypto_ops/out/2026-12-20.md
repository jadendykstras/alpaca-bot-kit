# Crypto desk, 2026-12-20 04:45 UTC

Paper only. Trading switch: ON.

## Analyst

Signal for the daily bar of 2026-12-19 (UTC): target 7% invested.
- BTC: score 0.06. 1/9 breakout models are long; momentum vote is flat (1 of 4 lookbacks up: 14d +9.4%, 28d -21.7%, 56d -41.8%, 112d -39.9%). Target 2.4% of the bot's money.
  - 5d model is long; it switches off on a daily close below 45513.8.
- ETH: score 0.11. 2/9 breakout models are long; momentum vote is flat (1 of 4 lookbacks up: 14d +17.7%, 28d -7.1%, 56d -33.6%, 112d -36.4%). Target 4.5% of the bot's money.
  - 5d model is long; it switches off on a daily close below 1460.89.
  - 10d model is long; it switches off on a daily close below 1460.89.

## Risk officer

- GO: 1 order(s) checked (1 buy, 0 sell); paper mode, crypto ACTIVE, within caps
- BTC: enter 0 -> 2.3%: score 0.06 (breakout 1/9 models long, momentum vote flat)
- ETH: no trade: target 4.5% vs 4.5% is inside the trading band; score 0.11 (breakout 2/9 models long, momentum vote flat)

## Trader

Ran `trade` once (exit 0):
```
buy BTC: sent (pending_new)
Bar 2026-12-19 | mode paper | account $99,746.22 | bot equity $99,746.22
Risk: drawdown -0.3%, today +0.0%, buys allowed
  BTC   enter 0 -> 2.3%: score 0.06 (breakout 1/9 models long, momentum vote flat)
  ETH   no trade: target 4.5% vs 4.5% is inside the trading band; score 0.11 (breakout 2/9 models long, momentum vote flat)
Order: buy BTC $2,340.79 limit 46569  id ack-20261219-BTC-buy  filled
```

## Reporter

Account (status):
    Mode paper | equity $99,739.72 | cash $92,913.63 | crypto status ACTIVE
      BTCUSD   qty 0.05013929  value $2,325.66  P&L $-0.67
      ETHUSD   qty 2.91086906  value $4,500.44  P&L $-30.17
    Risk state: peak $100,000.00, day start $99,746.22
    Last run: {"bar_date": "2026-12-19", "executed_at": "2026-12-20T04:45:16.216136+00:00"}
Last executed run: bar 2026-12-19, generated 2026-12-20T04:45:13.346956+00:00
  drawdown -0.3%, change today +0.0%, buys allowed
  buy BTC: filled filled 0.05026495 @ 46397.21

Paper fills are more generous than real ones; a paper profit is not proof the strategy works.
