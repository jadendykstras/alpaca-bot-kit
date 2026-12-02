"""Test U2, N1 and N2 exactly as written in daytrade_track/IDEAS.md; write reports/daytrade_report.md.

  python -m daytrade_track.fetch && python -m daytrade_track.evaluate

Reports, never tunes. Grids are for robustness only. (U1 is the kit's own M7 gate, run separately.)
"""
from __future__ import annotations

import itertools
from pathlib import Path

import numpy as np
import pandas as pd

from alpacabot.metrics import summarize

from .fetch import SYMBOLS, load
from .rules import asia_trades, drift_trades, nights, orb_trades

REPORT = Path(__file__).resolve().parents[1] / "reports" / "daytrade_report.md"
OOS_FRACTION = 0.30

BOTS = {
    "U2: 30-minute opening range breakout (regular hours)": (
        "rth", orb_trades, {"range_min": 30, "stop": "low"},
        {"range_min": (15, 30, 60), "stop": ("low", "mid")}),
    "N1: overnight drift": (
        "overnight", drift_trades, {"entry_min": 0, "exit_min": 475},
        {"entry_min": (0, 60, 120), "exit_min": (300, 475)}),
    "N2: Asia reaction": (
        "overnight", asia_trades, {"threshold": 0.002, "window_end": 120},
        {"threshold": (0.001, 0.002, 0.004), "window_end": (60, 120, 180)}),
}


def _trades(data, fn, params, cost_mult=1.0) -> pd.DataFrame:
    parts = [fn(data[s], s, cost_mult=cost_mult, **params) for s in SYMBOLS]
    return pd.concat(parts, ignore_index=True)


def _stats(t: pd.DataFrame) -> dict:
    r = t["net"].to_numpy()
    n = len(r)
    sd = r.std(ddof=1) if n > 2 else 0.0
    return {"n": n, "mean": float(r.mean()) if n else 0.0, "t": float(r.mean() / sd * np.sqrt(n)) if sd > 0 else 0.0,
            "win": float((r > 0).mean()) if n else 0.0, "gross": float(t["gross"].mean()) if n else 0.0}


def _daily(t: pd.DataFrame, days: pd.DatetimeIndex) -> pd.Series:
    """Account return per day: each symbol has half the money; a day with no trade earns 0."""
    if t.empty:
        return pd.Series(0.0, index=days)
    per = t.groupby(["date", "symbol"])["net"].sum().unstack().reindex(columns=list(SYMBOLS)).fillna(0.0)
    per.index = pd.DatetimeIndex(per.index)
    return per.mean(axis=1).reindex(days, fill_value=0.0)  # mean over the two halves


def _session_days(data, session) -> pd.DatetimeIndex:
    if session == "rth":
        d = set()
        for s in SYMBOLS:
            d |= set(data[s].index.tz_localize(None).normalize())
        return pd.DatetimeIndex(sorted(d))
    d = set()
    for s in SYMBOLS:
        d |= {day for day, *_ in nights(data[s])}
    return pd.DatetimeIndex(sorted(d))


def evaluate(name, session, fn, base, grid, data) -> tuple[list[str], str]:
    days = _session_days(data, session)
    split = days[int(len(days) * (1 - OOS_FRACTION))]
    t = _trades(data, fn, base)
    t2 = _trades(data, fn, base, cost_mult=2.0)
    oos, oos2 = t[t.date >= split], t2[t2.date >= split]
    s_all, s_oos, s_oos2 = _stats(t), _stats(oos), _stats(oos2)

    keys = list(grid)
    grid_rows, grid_pos = [], []
    for combo in itertools.product(*grid.values()):
        g = _trades(data, fn, dict(zip(keys, combo)))
        gs = _stats(g[g.date >= split])
        grid_pos.append(gs["mean"] > 0)
        grid_rows.append("| " + " | ".join(str(v) for v in combo) + f" | {gs['n']} | {gs['mean']:+.4%} | {gs['t']:.2f} |")

    criteria = [
        ("OOS trades (SPY + QQQ)", s_oos["n"], ">= 60", s_oos["n"] >= 60),
        ("OOS mean net return per trade", s_oos["mean"], "> 0", s_oos["mean"] > 0),
        ("OOS t-stat of net trade returns", s_oos["t"], ">= 2.0", s_oos["t"] >= 2.0),
        ("OOS mean net per trade, doubled costs", s_oos2["mean"], "> 0", s_oos2["mean"] > 0),
        ("share of grid with positive OOS mean", float(np.mean(grid_pos)), ">= 0.6", float(np.mean(grid_pos)) >= 0.6),
    ]
    passed = all(c[3] for c in criteria)

    daily = _daily(t, days)
    acc = summarize(daily, 252)
    acc_oos = summarize(daily.loc[split:], 252)
    by_year = t.assign(year=pd.DatetimeIndex(t.date).year).groupby("year")["net"].agg(["count", "mean"]) if len(t) else None
    md = [f"## {name}: suggested {'PASS' if passed else 'FAIL'}", "",
          f"{days[0].date()} to {days[-1].date()} ({len(days)} sessions); OOS from {split.date()}.", "",
          "| | Trades | Win rate | Avg gross | Avg net | t-stat |", "|---|---|---|---|---|---|",
          f"| Full period | {s_all['n']} | {s_all['win']:.0%} | {s_all['gross']:+.4%} | {s_all['mean']:+.4%} | {s_all['t']:.2f} |",
          f"| OOS | {s_oos['n']} | {s_oos['win']:.0%} | {s_oos['gross']:+.4%} | {s_oos['mean']:+.4%} | {s_oos['t']:.2f} |",
          f"| OOS, doubled costs | {s_oos2['n']} | {s_oos2['win']:.0%} | | {s_oos2['mean']:+.4%} | {s_oos2['t']:.2f} |", "",
          f"Whole account (half SPY, half QQQ): full period CAGR {acc['cagr']:.1%}, Sharpe {acc['sharpe']:.2f}, "
          f"max DD {acc['max_dd']:.1%}; OOS CAGR {acc_oos['cagr']:.1%}, Sharpe {acc_oos['sharpe']:.2f}, "
          f"max DD {acc_oos['max_dd']:.1%}.", ""]
    if by_year is not None:
        md += ["| Year | Trades | Avg net |", "|---|---|---|",
               *[f"| {y} | {int(r['count'])} | {r['mean']:+.4%} |" for y, r in by_year.iterrows()], ""]
    md += ["### Gate", "", "| Criterion | Value | Rule | Suggested |", "|---|---|---|---|",
           *[f"| {n} | {v:.4f} | {rule} | {'pass' if ok else 'FAIL'} |" for n, v, rule, ok in criteria], "",
           "### Robustness grid (OOS; nothing is picked from it)", "",
           "| " + " | ".join(keys) + " | OOS trades | OOS avg net | t-stat |", "|" + "---|" * (len(keys) + 3),
           *grid_rows, ""]
    line = (f"{name}: OOS {s_oos['n']} trades, avg net {s_oos['mean']:+.4%}, t {s_oos['t']:.2f}; "
            f"suggested {'PASS' if passed else 'FAIL'}")
    return md, line


def main() -> None:
    data = {sess: {s: load(s, sess) for s in SYMBOLS} for sess in ("rth", "overnight")}
    md = ["# All-day and overnight bots (designs in daytrade_track/IDEAS.md, written before testing)", "",
          "Costs per side: 0.02% regular hours, 0.05% overnight, plus 0.003% sell fees. Long only.", ""]
    for name, (session, fn, base, grid) in BOTS.items():
        part, line = evaluate(name, session, fn, base, grid, data[session])
        md += part
        print(line, flush=True)
    md.append("Backtests are simulations with assumed costs, not forecasts. Paper trading only. Not financial advice.")
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"report: {REPORT}")


if __name__ == "__main__":
    main()
