# Task: Add the Alpaca agents kit (`alpacabot`) to my trading agents

I've unzipped `alpaca_bot_kit/` next to this repo (or inside it). It's a tested Python package for my
agents that trade on **Alpaca**: one agent per pipeline step, a weekly ETF trend-following core, a
stocks/ETFs-only curriculum, and 62 tests. Read `alpaca_bot_kit/README.md` and
`alpaca_bot_kit/agent_prompts/ORCHESTRATOR.md` first.

Before writing any code, explore this repo and tell me:
- How my existing agents are structured (base classes, how they get instructions/"lessons", how they hand off work)
- What Alpaca code already exists (clients, keys handling, order code, data fetching)
- Which agents were trained on the NQ/ES futures (ICT session sweep) material, and where that material lives
- Whether there's an existing scheduler, journal/logging, risk manager or paper-trading mode

## Rules
- PAPER ONLY. Keep `mode: paper`. Don't implement `LiveBrokerStub` or point anything at a live endpoint.
- Keep `alpacabot/` as its own package. Adapt my agents to it with thin wrappers; don't rewrite its logic.
- Ask me before touching shared code (risk managers, order execution, base classes, anything other agents use).
- Don't delete the futures material. It moves to a separate futures track (see step 6).
- Keys come from environment variables only. Never write keys into files, logs or chat.
- Every existing test and all kit tests must pass at the end.

## Step 1: Install and verify the kit as-is
1. `pip install -r alpaca_bot_kit/requirements.txt` in the project's environment.
2. `cd alpaca_bot_kit && python -m pytest -q`. Expect 62 passing.
3. `python -m alpacabot.cli demo` and show me the summary. On random walks the average gross should be
   near zero and net slightly below it. If random walks show a clear profit, stop and tell me: that's a bug.

## Step 2: Verify the alpaca-py interface (the kit was written without network access)
1. `pip install alpaca-py` and print its version.
2. Check every alpaca-py name used in `alpacabot/brokers/alpaca_paper.py` and `scripts/fetch_data.py`:
   `TradingClient(paper=True)`, `get_account`, `get_all_positions`, `get_asset` (fields `fractionable`,
   `tradable`), `get_clock().is_open`, `submit_order(order_data=MarketOrderRequest(...))`,
   `TimeInForce.DAY/OPG`, `get_order_by_client_id`, `StockHistoricalDataClient`, `StockBarsRequest`,
   `TimeFrame.Day/Minute`, `Adjustment.ALL`, `DataFeed.SIP`, and `.df` on the bars response.
3. Fix any mismatch with the smallest change, and add tests that mock the alpaca-py client (no network in tests).
4. Confirm `AlpacaPaperBroker(paper=False)` and `ALPACA_PAPER_TRADE=false` still raise `LiveTradingRefused`.

## Step 3: Real data
1. With my paper keys in the environment, run `python scripts/fetch_data.py` (daily SIP bars since 2016).
2. Run `python -m alpacabot.cli validate-data` and explain every warning. Fix data problems at the source;
   never forward-fill or drop a symbol to make validation pass.
3. Optional: `python scripts/fetch_data.py --intraday` to build `data/intraday/SPY_sessions.csv`.

## Step 4: Backtest and gates (report, don't tune)
1. `python -m alpacabot.cli backtest` and `python -m alpacabot.cli gates` (add `--intraday-table` if step 3.3 ran).
2. Give me a short report: full-period and out-of-sample results versus SPY and the equal-weight benchmark,
   and pass/fail for every M3, M6 (and M7) criterion.
3. Don't change parameters to make a gate pass. A failed gate is reported as failed. Leave
   `rsi2.enabled` and `intraday_momentum.enabled` false whatever the results; enabling them is my call.

## Step 5: Wire my Alpaca agents to the pipeline
1. Map each of my Alpaca agents to one step: data, trade_manager, regime, signal, risk, execution, review.
   If I have fewer agents, one agent can own several steps. Tell me the mapping before building it.
2. Load `agent_prompts/00_SHARED_CONSTITUTION.md` plus the matching role prompt into each agent's standing instructions.
3. Make `curriculum/curriculum.yaml` available to them the way this repo provides knowledge.
   Create `state/curriculum_progress.json` from `curriculum/progress_template.json`. Agents can read it but
   must not be able to set `passed: true`.
4. After each cycle, give each agent its step file (`state/cycles/<cycle_id>/NN_<step>.json`) and let it write
   `notes/<step>.md` and, if needed, a `VETO` file, as the constitution describes.
5. Schedule with the repo's existing scheduler (America/New_York): `fetch_data.py --update` at 16:30 on trading days,
   `cycle plan` at 16:35, `cycle submit` at 09:35 the next session. Use `--broker local` for the first week,
   then `--broker alpaca` (paper).

## Step 6: Separate the futures track
1. Make sure the agents wired in step 5 do NOT load the NQ/ES ICT futures curriculum or strategy.
   Alpaca can't trade futures, and `alpacabot`'s config rejects futures symbols.
2. Keep the futures material in its own folder/track (for QuantConnect backtests later). Don't delete it.
   Show me the before/after layout.

## Step 7: Report back
- Test results (repo + kit), the alpaca-py fixes from step 2, the data check, the backtest and gate table,
  the agent mapping, the schedule, and anything ambiguous you had to decide.
