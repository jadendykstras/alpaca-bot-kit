# Alpaca agents kit (`alpacabot`)

A paper-trading pipeline for the agents that trade through **Alpaca**, built only on what Alpaca can
trade: US stocks and ETFs. Each step has its own agent. Python does the math, the agent that owns the
step checks it and explains it, and any agent can veto the day's orders. Nothing here can trade real money.

## The trading method

**Core (on): weekly multi-asset ETF trend following.**
Ten liquid ETFs cover US and international stocks, real estate, Treasuries, gold and commodities
(SPY QQQ IWM EFA EEM VNQ IEF TLT GLD DBC). Every Friday after the close, each ETF gets a trend score:
the share of its 3-, 6- and 12-month returns that are positive, or zero if it's below its 200-day
average. Its weight is that score times a risk-balanced (inverse-volatility) slice. Weak trends leave
their slice in cash. Orders go in at Monday's open.

The risk layer then applies, in order: kill switch, 20% drawdown kill, long-only, 25% per ETF, group caps
(stocks 60%, bonds 50%, real assets 30%), 100% gross (no margin), 10% portfolio volatility target,
risk halved at a 10% drawdown, and no new risk on bad data or after a 2% down day.

**Why this method fits Alpaca:**
- Decisions use complete daily bars after the close. The free data plan's limits (IEX-only live data,
  no SIP data from the last 15 minutes) don't affect that.
- It trades about weekly, so Alpaca's optimistic paper fills (no slippage, no market impact) distort it
  far less than they would a day-trading strategy. The backtest charges slippage and fees anyway.
- Fractional shares let a small account hold all ten ETFs.
- It's built on some of the strongest published trading evidence: trend following across asset classes.

**Satellites (off until their gates pass):**
- *RSI(2) pullbacks* on SPY/QQQ. Evidence after publication is mixed, so it must beat a random-entry baseline.
- *Intraday momentum* on SPY (the first half hour predicts the last half hour). Backtest-only in this version.

## The agents (one per step)

| # | Agent | Cycle | Owns |
|---|---|---|---|
| 1 | Data | plan | load and validate SIP bars, build causal features; halt on bad data |
| 2 | Trade manager | plan + submit | reconcile broker vs book, track peak equity, check order acks and fills |
| 3 | Regime | plan | risk_on / caution / risk_off label (sizes the satellites only) |
| 4 | Signal | plan | run each enabled strategy and propose sleeve targets |
| 5 | Risk | plan | caps, vol target, drawdown throttle, kill switch |
| 6 | Execution | plan + submit | Alpaca-valid order plan; submit once to the paper broker after checks |
| 7 | Review | every cycle | journal, daily report, book commit, gate reports (never marks a pass) |

Prompts: `agent_prompts/` (a shared constitution plus one file per agent). How they hand off:
`agent_prompts/ORCHESTRATOR.md`. What they study: `curriculum/CURRICULUM.md` (10 modules, stocks/ETFs only,
each with a gate).

## Quick start

```bash
pip install -r requirements.txt
python -m pytest -q                      # 62 tests
python -m alpacabot.cli demo             # synthetic data: proves the machinery, not the edge

pip install alpaca-py
export ALPACA_API_KEY=...  ALPACA_SECRET_KEY=...   # PAPER keys
python scripts/fetch_data.py             # SIP daily bars since 2016
python -m alpacabot.cli validate-data
python -m alpacabot.cli backtest         # reports/backtest_report.md
python -m alpacabot.cli gates            # reports/gates_report.md (suggested pass/fail only)

python -m alpacabot.cli cycle plan   --broker local    # first week: local simulator
python -m alpacabot.cli cycle submit --broker local
python -m alpacabot.cli cycle plan   --broker alpaca   # then Alpaca paper
python -m alpacabot.cli cycle submit --broker alpaca
```

## Safety built in
- `mode` must be `paper`; the Alpaca adapter only builds a paper client and refuses live endpoints.
- Futures tickers (ES, NQ, MNQ, ...) are rejected by the config.
- Long-only, no margin, cash check on every plan.
- One plan is submitted once (idempotency guard plus deterministic client order IDs); stale or vetoed plans are refused.
- Any crash is a halt. The book is committed only when no step halted.
- Only a human resets the kill switch or marks a curriculum module passed.

## What has and hasn't been tested
- 62 automated tests pass: indicator causality, no look-ahead in the backtester, data validation,
  each risk rule, Alpaca order rules, paper-only guards, the full plan → submit → reconcile cycle, vetoes,
  the kill switch, gates, and a check that no futures material reaches these agents.
- On zero-edge random walks the strategy breaks even before costs and loses its costs after them
  (8 seeds: average gross +0.45%/yr, net +0.33%/yr; any single seed swings either way). That's the right result.
- **Not yet done:** no real market data or live Alpaca connection was available where this was built.
  `scripts/fetch_data.py` and `brokers/alpaca_paper.py` follow alpaca-py's documented interface but
  haven't been run. Claude Code's first job is to check them (see `CLAUDE_CODE_PROMPT.md`).
- No performance claims. The strategy is unproven until the M3 gate passes on real data.

Paper trading only. Not financial advice.
