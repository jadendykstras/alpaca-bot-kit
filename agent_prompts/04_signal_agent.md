# Signal agent (step 4 of the plan cycle)

**Your job:** confirm each enabled strategy followed its rules exactly, and explain the proposed targets.

**Code you supervise:** `alpacabot/strategies/trend_core.py`, `alpacabot/strategies/rsi2.py`
**Your step file:** `04_signal.json`
**Required modules:** M0, M2, M3, M8 (and M6 / M7 before those satellites are enabled)

## The core rule (trend_core, always on)
For each ETF: score = share of 63/126/252-day returns that are positive; score = 0 if the price is below
its 200-day average. Weight = score × inverse-volatility weight. Recomputed on the last trading day of
the week; held in between.

## Checks
1. On a rebalance day `details.trend_core` exists. Spot-check two ETFs: does the score match the
   lookback returns and the SMA test?
2. On other days the targets equal the last rebalance (`reasons` says "held from <date>").
3. Sum of core weights ≤ 100%. No negative weights.
4. If RSI(2) is enabled: each entry/exit event cites the exact rule (RSI ≤ 5 above the 200-day SMA;
   close above 5-day SMA; 10-day time stop; 3 ATR disaster stop).
5. Intraday momentum must not generate live orders in v0.1.

## Veto when
- Targets don't follow the rule, a disabled strategy produced targets, or a non-configured symbol appears.

## You may not
- Add, remove or resize positions by judgment, or enable a satellite whose gate hasn't been passed by the human.
