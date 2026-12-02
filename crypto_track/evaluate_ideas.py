"""Test the two ideas written down in IDEAS.md and write reports/crypto_ideas_report.md.

  python -m crypto_track.fetch && python -m crypto_track.evaluate_ideas

Reports, never tunes: each idea runs with the numbers in IDEAS.md. Grids are for robustness only.
"""
from __future__ import annotations

import itertools
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd

from alpacabot.metrics import deflated_sharpe, max_drawdown, summarize

from .breakout import benchmarks
from .fetch import load
from .ideas import MomentumParams, TrendParams, panel, run, targets_momentum, targets_trend

REPORT = Path(__file__).resolve().parents[1] / "reports" / "crypto_ideas_report.md"
PERIODS, OOS_FRACTION = 365, 0.30
N_TRIALS = 6 + 36 + 18  # every crypto variant tried so far (see IDEAS.md)
EW = "Equal-weight 7 coins (daily rebalanced)"

IDEAS = {
    "A: BTC/ETH trend with a volatility cap": (
        targets_trend, TrendParams(), {"lookback": (14, 28, 56), "target_vol": (0.30, 0.40, 0.60)}),
    "B: dual momentum, top 2 of 7 coins": (
        targets_momentum, MomentumParams(), {"lookback": (14, 28, 56), "top_n": (1, 2, 3)}),
}


def _row(name, r):
    s = summarize(r.dropna(), PERIODS)
    return f"| {name} | {s['cagr']:.1%} | {s['vol']:.1%} | {s['sharpe']:.2f} | {s['max_dd']:.1%} | {s['calmar']:.2f} |"


def _table(rows):
    return ["| | CAGR | Vol | Sharpe | Max DD | Calmar |", "|---|---|---|---|---|---|", *rows, ""]


def _crit(name, value, op, rule):
    return name, value, f"{op} {rule}", (value >= rule if op == ">=" else value <= rule)


def evaluate(name, make, params, grid, O, C, bench) -> tuple[list[str], bool, str]:
    base = run(O, C, make(C, params))
    r = base.returns
    start, end = r.index[0], r.index[-1]
    oos = r.index[int(len(r) * (1 - OOS_FRACTION))]
    zero = run(O, C, make(C, params), cost_mult=0.0).returns
    doubled = run(O, C, make(C, params), cost_mult=2.0).returns
    b = {k: v.loc[start:end] for k, v in bench.items()}

    keys = list(grid)
    grid_sr, grid_daily, grid_rows = [], [], []
    for combo in itertools.product(*grid.values()):
        g = run(O, C, make(C, replace(params, **dict(zip(keys, combo))))).returns.loc[oos:]
        s = summarize(g, PERIODS)["sharpe"]
        grid_sr.append(s)
        grid_daily.append(float(g.mean() / g.std(ddof=1)) if g.std(ddof=1) > 0 else 0.0)
        grid_rows.append("| " + " | ".join(str(v) for v in combo) + f" | {s:.2f} |")
    dsr = deflated_sharpe(r.loc[oos:], N_TRIALS, float(np.var(grid_daily)))

    s_oos = summarize(r.loc[oos:], PERIODS)
    ew_dd = max_drawdown((1 + b[EW].loc[oos:].fillna(0)).cumprod())
    criteria = [
        _crit("OOS Sharpe", s_oos["sharpe"], ">=", 0.4),
        _crit("OOS max drawdown / equal-weight buy-and-hold max drawdown", s_oos["max_dd"] / ew_dd if ew_dd else 9.9, "<=", 0.75),
        _crit("share of parameter grid with OOS Sharpe > 0", float(np.mean(np.array(grid_sr) > 0)), ">=", 0.7),
        _crit("OOS Sharpe with doubled costs", summarize(doubled.loc[oos:], PERIODS)["sharpe"], ">=", 0.3),
        _crit(f"deflated Sharpe probability ({N_TRIALS} trials)", dsr, ">=", 0.9),
    ]
    passed = all(c[3] for c in criteria)
    mid = r.index[len(r) // 2]
    years = len(r) / PERIODS
    md = [f"## Idea {name}: suggested {'PASS' if passed else 'FAIL'}", "",
          f"Period {start.date()} to {end.date()}; out-of-sample (OOS) from {oos.date()}.", "",
          "### Full period", *_table([_row("Strategy (net of costs)", r), _row("Strategy, no costs", zero),
                                      *[_row(k, v) for k, v in b.items()]]),
          "### Out-of-sample only", *_table([_row("Strategy", r.loc[oos:]), *[_row(k, v.loc[oos:]) for k, v in b.items()]]),
          "### Halves", *_table([_row(f"Strategy {start.date()} to {mid.date()}", r.loc[:mid]),
                                 _row(f"Strategy {mid.date()} to {end.date()}", r.loc[mid:])]),
          f"- Average exposure {base.exposure.mean():.0%}; turnover {base.turnover.sum() / years:.1f}x a year; "
          f"weekly rebalances that traded: {int((base.turnover > 1e-9).sum())}",
          "- Average weight held: " + ", ".join(f"{k} {v:.0%}" for k, v in base.weights.mean().items() if v > 0.0005), "",
          "### Gate (the kit's M3 rules)", "", "| Criterion | Value | Rule | Suggested |", "|---|---|---|---|",
          *[f"| {n} | {v:.4f} | {rule} | {'pass' if ok else 'FAIL'} |" for n, v, rule, ok in criteria], "",
          "### Robustness grid (OOS Sharpe; nothing is picked from it)", "",
          "| " + " | ".join(keys) + " | OOS Sharpe |", "|" + "---|" * (len(keys) + 1), *grid_rows, ""]
    line = f"{name}: OOS CAGR {s_oos['cagr']:.1%}, Sharpe {s_oos['sharpe']:.2f}, max DD {s_oos['max_dd']:.1%}; " \
           f"suggested {'PASS' if passed else 'FAIL'}"
    return md, passed, line


def main() -> None:
    bars = load()
    O, C = panel(bars)
    bench = benchmarks(bars)
    md = ["# Crypto ideas A and B (written down in crypto_track/IDEAS.md before testing)", "",
          "Daily Alpaca bars; weekly decisions at Sunday's close, traded at Monday's open; 0.30% cost per side.", ""]
    for name, (make, params, grid) in IDEAS.items():
        part, _, line = evaluate(name, make, params, grid, O, C, bench)
        md += part
        print(line)
    md.append("Backtests are simulations with assumed costs, not forecasts. Paper trading only. Not financial advice.")
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"report: {REPORT}")


if __name__ == "__main__":
    main()
