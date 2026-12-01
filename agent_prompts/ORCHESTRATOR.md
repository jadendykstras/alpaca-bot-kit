# Orchestrator: how the agents work together

```
                 PLAN CYCLE (trading days, after 16:15 ET)
 ┌──────┐   ┌───────────────┐   ┌────────┐   ┌────────┐   ┌──────┐   ┌───────────┐   ┌────────┐
 │ data │ → │ trade_manager │ → │ regime │ → │ signal │ → │ risk │ → │ execution │ → │ review │
 └──────┘   └───────────────┘   └────────┘   └────────┘   └──────┘   │  (plan)   │   └────────┘
                                                                     └───────────┘
        agents read their step file and write notes; any agent may write VETO
                 SUBMIT CYCLE (next session, after 09:35 ET)
                 ┌─────────────────────┐   ┌───────────────┐   ┌────────┐
                 │ execution (submit)  │ → │ trade_manager │ → │ review │
                 └─────────────────────┘   └───────────────┘   └────────┘
```

## Schedule (America/New_York)
| When | What | Command |
|---|---|---|
| 16:30 trading days | Fetch the day's SIP bar (free plan needs data older than 15 min) | `python scripts/fetch_data.py --update` |
| 16:35 | Plan cycle | `python -m alpacabot.cli cycle plan --broker alpaca` |
| 16:35-09:00 | Each agent reviews its step file, writes notes, vetoes if needed | (your agent framework) |
| 09:35 next session | Submit cycle | `python -m alpacabot.cli cycle submit --broker alpaca` |
| Friday after submit | Weekly review | review agent |

Use `--broker local` for the first week (an in-process simulator) before using Alpaca paper.

## Rules for the orchestrator
- Steps run in the fixed order above. After a `halt`, later steps are `skipped`; review always runs.
- A crash in any step is a halt, never a silent pass.
- The book (`state/book.json`) is committed only when nothing halted.
- The submit step refuses a vetoed, stale, or already-submitted plan.
- Agents communicate only through the step files, notes and the `VETO` file. They never call the broker.

## Where things live
| Path | What |
|---|---|
| `state/cycles/<cycle_id>/NN_<step>.json` | each step's output |
| `state/cycles/<cycle_id>/notes/<step>.md` | each agent's notes |
| `state/cycles/<cycle_id>/VETO` | blocks the submit step |
| `state/order_plan.json` | the plan waiting for submission |
| `state/book.json` | peak equity, core targets, satellite state, expected positions |
| `state/kill_switch.json` | human-only reset |
| `state/decisions.jsonl` | append-only journal |
| `reports/` | daily reports, backtests, gates, trials log |
