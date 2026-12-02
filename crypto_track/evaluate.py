"""Test Jax's crypto breakout rule on real daily data and write reports/crypto_breakout_report.md.

  python -m crypto_track.fetch && python -m crypto_track.evaluate

Reports, never tunes: the rule runs with its original numbers. The parameter grid is there only to see whether the
result depends on lucky settings. The gates copy the kit's M3 rules so the result is judged like the stock core.
Suggested results only: whether this track goes to paper trading is the owner's decision.
"""
from __future__ import annotations

import itertools
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd

from alpacabot.metrics import deflated_sharpe, max_drawdown, summarize

from .breakout import Params, benchmarks, simulate
from .fetch import load

REPORT = Path(__file__).resolve().parents[1] / "reports" / "crypto_breakout_report.md"
PERIODS = 365            # crypto trades every day
OOS_FRACTION = 0.30      # same split as the kit
OLD_RULES_TRIED = 5      # rule F was picked from 6 rules in the old bot's replay: the other 5 count as trials
GRID = {"entry_lookback": (10, 20, 30, 55), "exit_lookback": (5, 10, 20), "btc_sma": (50, 100, 200)}


def _row(name: str, r: pd.Series) -> str:
    s = summarize(r.dropna(), PERIODS)
    return f"| {name} | {s['cagr']:.1%} | {s['vol']:.1%} | {s['sharpe']:.2f} | {s['max_dd']:.1%} | {s['calmar']:.2f} |"


def _table(rows: list[str]) -> list[str]:
    return ["| | CAGR | Vol | Sharpe | Max DD | Calmar |", "|---|---|---|---|---|---|", *rows, ""]


def _crit(name, value, op, rule):
    ok = value >= rule if op == ">=" else value <= rule
    return name, value, f"{op} {rule}", ok


def main() -> None:
    bars = load()
    if "BTC/USD" not in bars:
        raise SystemExit("no BTC/USD data: run python -m crypto_track.fetch first")
    p = Params()
    base = simulate(bars, p)
    r = base.returns
    start, end = r.index[0], r.index[-1]
    oos = r.index[int(len(r) * (1 - OOS_FRACTION))]
    bench = {k: v.loc[start:end] for k, v in benchmarks(bars).items()}
    doubled = simulate(bars, p, cost_mult=2.0).returns
    zero = simulate(bars, p, cost_mult=0.0).returns

    grid_sr, grid_daily, grid_rows = [], [], []
    for e, x, b in itertools.product(*GRID.values()):
        g = simulate(bars, replace(p, entry_lookback=e, exit_lookback=x, btc_sma=b)).returns.loc[oos:]
        s = summarize(g, PERIODS)["sharpe"]
        grid_sr.append(s)
        grid_daily.append(float(g.mean() / g.std(ddof=1)) if g.std(ddof=1) > 0 else 0.0)
        grid_rows.append(f"| {e} | {x} | {b} | {s:.2f} |")
    n_trials = len(grid_sr) + OLD_RULES_TRIED
    dsr = deflated_sharpe(r.loc[oos:], n_trials, float(np.var(grid_daily)))

    s_oos = summarize(r.loc[oos:], PERIODS)
    ew_oos_dd = max_drawdown((1 + bench["Equal-weight 7 coins (daily rebalanced)"].loc[oos:].fillna(0)).cumprod())
    criteria = [
        _crit("OOS Sharpe", s_oos["sharpe"], ">=", 0.4),
        _crit("OOS max drawdown / equal-weight buy-and-hold max drawdown", s_oos["max_dd"] / ew_oos_dd if ew_oos_dd else 9.9, "<=", 0.75),
        _crit("share of parameter grid with OOS Sharpe > 0", float(np.mean(np.array(grid_sr) > 0)), ">=", 0.7),
        _crit("OOS Sharpe with doubled costs", summarize(doubled.loc[oos:], PERIODS)["sharpe"], ">=", 0.3),
        _crit(f"deflated Sharpe probability ({n_trials} trials)", dsr, ">=", 0.9),
    ]
    passed = all(c[3] for c in criteria)

    t = base.trades
    tr = t["ret"].to_numpy()
    tstat = float(tr.mean() / tr.std(ddof=1) * np.sqrt(len(tr))) if len(tr) > 2 and tr.std(ddof=1) > 0 else 0.0
    mid = r.index[len(r) // 2]
    first_days = {s: d.index.min().date() for s, d in bars.items()}

    md = ["# Crypto track: Jax's breakout rule (rule F), real daily data", "",
          f"Period {start.date()} to {end.date()}; out-of-sample (OOS) from {oos.date()} (last 30%).",
          "First day of data per coin: " + ", ".join(f"{s} {d}" for s, d in first_days.items()), "",
          "**Caveat:** rule F was picked in Nov 2026 after a replay over 2021-2026, so none of this history is truly "
          "unseen. Only forward paper trading is. The deflated Sharpe counts the other 5 rules tried then.", "",
          "## Full period", *_table([_row("Strategy (net of 0.30% per side)", r), _row("Strategy, no costs", zero),
                                       *[_row(k, v) for k, v in bench.items()]]),
          "## Out-of-sample only", *_table([_row("Strategy", r.loc[oos:]),
                                            *[_row(k, v.loc[oos:]) for k, v in bench.items()]]),
          "## Halves (does it hold up in both?)", *_table([_row(f"Strategy {start.date()} to {mid.date()}", r.loc[:mid]),
                                                           _row(f"Strategy {mid.date()} to {end.date()}", r.loc[mid:])]),
          "## Trades", "",
          f"- Closed trades: {len(t)}; winners {int((tr > 0).sum())}; average net {tr.mean() if len(tr) else 0:+.2%}; "
          f"median {np.median(tr) if len(tr) else 0:+.2%}; t-stat {tstat:.2f}",
          f"- Exits: " + ", ".join(f"{k} {v}" for k, v in t["reason"].value_counts().items()),
          f"- Average exposure {base.exposure.mean():.0%}; average open positions {base.n_positions.mean():.1f}", "",
          "| Coin | Trades | Avg net | Total (sum) |", "|---|---|---|---|",
          *[f"| {s} | {len(g)} | {g['ret'].mean():+.2%} | {g['ret'].sum():+.1%} |" for s, g in t.groupby("symbol")], "",
          f"## Gate (same rules as the kit's M3): suggested {'PASS' if passed else 'FAIL'}", "",
          "| Criterion | Value | Rule | Suggested |", "|---|---|---|---|",
          *[f"| {n} | {v:.4f} | {rule} | {'pass' if ok else 'FAIL'} |" for n, v, rule, ok in criteria], "",
          "## Parameter grid (OOS Sharpe; for robustness only, nothing is picked from it)", "",
          "| Entry lookback | Exit lookback | BTC filter SMA | OOS Sharpe |", "|---|---|---|---|", *grid_rows, "",
          "Backtests are simulations with assumed costs, not forecasts. Paper trading only. Not financial advice."]
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"OOS from {oos.date()}: CAGR {s_oos['cagr']:.1%}, Sharpe {s_oos['sharpe']:.2f}, max DD {s_oos['max_dd']:.1%}; "
          f"gate suggested {'PASS' if passed else 'FAIL'}")
    print(f"report: {REPORT}")


if __name__ == "__main__":
    main()
