# All-day and overnight bots, written down before testing (2026-12-01)

> **Result (2026-12-01): all four FAILED and are shelved.** OOS average net per trade: U1 (kit M7) -0.12% (t -10.4),
> U2 -0.02% (t -1.2), N1 -0.10% (t -4.1), N2 -0.10% (t -2.0). U2 and N1 made a little before costs (+0.02% to
> +0.03% a trade), but costs of 0.04% to 0.10% a round trip took more than that. See the `daytrade-test-results` branch.

The owner wants bots that trade through the US day and bots that trade the overnight hours while Asian and European
markets are open. Every design, number and pass rule below is fixed here BEFORE any result is seen, and nothing
changes after. Paper only, long only (like the kit), and no leverage: each bot uses at most the money it is given.

## What the data allows (checked 2026-12-01, read-only)

- The paper account has overnight trading switched on (`disable_overnight_trading: false`).
- US regular-hours minute bars (SIP feed) go back to 2016.
- Overnight-session minute bars (BOATS feed, 8 pm to 4 am New York time) only go back to January 2025.
- Overnight volume in one week (Nov 16-20, 2026): QQQ 2.39M shares, SPY 616k, FXI 300k, EWJ 9.4k, EWG 100.
  Country funds barely trade at night, so the overnight bots trade **SPY and QQQ only**. Foreign markets reach
  them through the price moves those funds make while Asia and Europe are open.

## Common rules

- Symbols: SPY and QQQ, each tested on its own; the report pools their trades.
- At most one trade per symbol per day (or night). Long only. All money in or all out per trade.
- Signals use completed 1-minute bars only. Orders fill at the next bar's open, or at the stop price if a bar
  touches the stop. A stop-and-exit in the same bar counts as the stop (the worse case).
- Costs per side: 0.02% in regular hours, 0.05% overnight (thin market, limit orders), plus sell-side regulatory
  fees rounded up to 0.003%.
- Out-of-sample (OOS) is the last 30% of each bot's trading days.

## US all-day bots (regular hours, 9:30-16:00 New York time, 2016 to now)

**U1: intraday momentum (the kit's own M7 satellite).** This is SPY only. It uses the kit's code, numbers and
M7 gate unchanged (`fetch_data.py --intraday`, `gates --intraday-table`). It stays switched off in the kit
config whatever the result: enabling it is the owner's call.

**U2: 30-minute opening range breakout.** This follows the old bot's best day-trading rule, orb-30.
- The range is the high and low of the first 30 minutes (9:30-9:59).
- From 10:00 to 15:00, the first 1-minute close above the range high is the signal: buy at the next bar's open.
- The stop is the range low.
- Exit at the 15:55 bar's open if the stop wasn't hit.
- Robustness grid: range length {15, 30, 60} minutes x stop {range low, range midpoint}.

## Overnight bots (8 pm-4 am New York time, January 2025 to now)

Tokyo, Hong Kong and Sydney trade during this window, and Europe opens at its end.

**N1: overnight drift.**
- Buy at the first bar at or after 20:00 and sell at the close of the last bar before 03:55, every night.
- Robustness grid: entry {20:00, 21:00, 22:00} x exit {01:00, 03:55}.

**N2: Asia reaction.**
- Measure the move from the first bar at or after 20:00 to the last bar before 22:00 (Asia's morning).
- If it rose at least 0.20%, buy at the first bar at or after 22:00 and sell at the close of the last bar
  before 03:55.
- Robustness grid: threshold {0.10%, 0.20%, 0.40%} x signal window end {21:00, 22:00, 23:00}.

## Pass rules (U2, N1, N2; U1 uses the kit's own M7 gate)

| Criterion | Rule |
|---|---|
| OOS trades (SPY + QQQ) | >= 60 |
| OOS mean net return per trade | > 0 |
| OOS t-stat of net trade returns | >= 2.0 |
| OOS mean net return per trade with doubled costs | > 0 |
| share of the robustness grid with a positive OOS mean | >= 0.6 |

Trials counted: U1 (1 + its 5 window checks), U2 grid 6, N1 grid 6, N2 grid 9. The old bot's 12 day-trading rules
were also tried before; U2 was picked from them, so its t-stat bar is the minimum, not a comfortable margin.

## What happens next

- A bot that passes goes to a **simulated** forward test first, never straight to the paper account. Running
  minute-by-minute needs a new always-on runner. GitHub's schedule is too coarse for that, so it will be designed
  after the results.
- A bot that fails is shelved, as crypto was.
- The overnight bots have under two years of history, so even a pass is weak evidence. That's another reason
  they'd need months of simulated forward testing.
