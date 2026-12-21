# Crypto desk, 2026-12-21 10:52 UTC

Paper only. Trading switch: ON.

## Analyst

Signal for the daily bar of 2026-12-20 (UTC): target 7% invested.
- BTC: score 0.06. 1/9 breakout models are long; momentum vote is flat (1 of 4 lookbacks up: 14d +0.0%, 28d -24.1%, 56d -42.0%, 112d -40.3%). Target 2.4% of the bot's money.
  - 5d model is long; it switches off on a daily close below 45513.8.
- ETH: score 0.11. 2/9 breakout models are long; momentum vote is flat (1 of 4 lookbacks up: 14d +7.6%, 28d -10.5%, 56d -33.8%, 112d -36.3%). Target 4.6% of the bot's money.
  - 5d model is long; it switches off on a daily close below 1460.89.
  - 10d model is long; it switches off on a daily close below 1460.89.

## Risk officer

- GO: 0 order(s) checked (0 buy, 0 sell); paper mode, crypto ACTIVE, within caps
- BTC: no trade: target 2.4% vs 2.3% is inside the trading band; score 0.06 (breakout 1/9 models long, momentum vote flat)
- ETH: no trade: target 4.6% vs 4.4% is inside the trading band; score 0.11 (breakout 2/9 models long, momentum vote flat)

## Trader

Ran `trade` once (exit 0):
```
already executed for bar 2026-12-20 at 2026-12-21T05:16:25.764086+00:00; use --force to rerun
Bar 2026-12-20 | mode paper | account $99,517.46 | bot equity $99,517.46
Risk: drawdown -0.5%, today -0.1%, buys allowed
  BTC   no trade: target 2.4% vs 2.3% is inside the trading band; score 0.06 (breakout 1/9 models long, momentum vote flat)
  ETH   no trade: target 4.6% vs 4.4% is inside the trading band; score 0.11 (breakout 2/9 models long, momentum vote flat)
Orders: none
```

## Reporter

Account (status):
    Mode paper | equity $99,517.46 | cash $92,913.63 | crypto status ACTIVE
      BTCUSD   qty 0.05013929  value $2,266.34  P&L $-59.98
      ETHUSD   qty 2.91086906  value $4,337.49  P&L $-193.12
    Risk state: peak $100,000.00, day start $99,586.06
    Last run: {"bar_date": "2026-12-20", "executed_at": "2026-12-21T05:16:25.764086+00:00"}
Last executed run: bar 2026-12-20, generated 2026-12-21T05:16:23.315370+00:00
  drawdown -0.4%, change today +0.0%, buys allowed
  no orders that day

Paper fills are more generous than real ones; a paper profit is not proof the strategy works.
