"""Curriculum gate evaluation. Computes the numbers and a suggested pass/fail.

It NEVER marks a module passed: only a human edits state/curriculum_progress.json.
"""

from __future__ import annotations

import copy
import csv
import itertools
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

from .backtest import run_backtest
from .config import validate
from .features import build_features
from .metrics import deflated_sharpe, summarize
from .strategies import intraday_momentum as im

TRIALS_COLUMNS = ["date", "module", "strategy_version", "params_json", "data_range", "sharpe", "notes"]


def log_trial(path: str | Path, module: str, params: dict, data_range: str, sharpe: float, notes: str = "") -> None:
    p = Path(path)
    new = not p.exists()
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "a", newline="") as fh:
        w = csv.writer(fh)
        if new:
            w.writerow(TRIALS_COLUMNS)
        w.writerow([date.today().isoformat(), module, "alpacabot-0.1", repr(params), data_range,
                    f"{sharpe:.4f}", notes])


def _crit(name: str, value, op: str, threshold) -> dict:
    ok = {">=": value >= threshold, "<=": value <= threshold, ">": value > threshold, "<": value < threshold}[op]
    return {"criterion": name, "value": round(float(value), 4), "rule": f"{op} {threshold}", "suggested_pass": bool(ok)}


# ---------------------------------------------------------------- M3 trend core
TREND_GRID = {
    "lookbacks": [[21, 63, 126], [63, 126, 252], [126, 252]],
    "sma_filter": [None, 150, 200],
    "target_vol": [0.08, 0.10, 0.12],
}


def _with(cfg: dict, lookbacks=None, sma_filter="keep", target_vol=None, rsi2=None) -> dict:
    c = copy.deepcopy(cfg)
    if lookbacks is not None:
        c["strategies"]["trend_core"]["lookbacks"] = lookbacks
    if sma_filter != "keep":
        c["strategies"]["trend_core"]["sma_filter"] = sma_filter
    if target_vol is not None:
        c["risk"]["target_vol"] = target_vol
    if rsi2 is not None:
        c["strategies"]["rsi2"]["enabled"] = rsi2
    return validate(c)


def gate_trend_core(bars: dict, cfg: dict, trials_log: str | Path | None = None) -> dict:
    base_cfg = _with(cfg, rsi2=False)
    feat = build_features(bars, base_cfg)
    base = run_backtest(None, base_cfg, feat=feat)
    oos = base.stats("oos")
    bench = base.bench_stats("oos")
    doubled = run_backtest(None, base_cfg, cost_mult=2.0, feat=feat).stats("oos")

    grid_sr, grid_daily_sr = [], []
    for lb, sf, tv in itertools.product(*TREND_GRID.values()):
        c = _with(base_cfg, lookbacks=lb, sma_filter=sf, target_vol=tv)
        f = build_features(bars, c)
        res = run_backtest(None, c, feat=f)
        s = res.stats("oos")
        grid_sr.append(s["sharpe"])
        r = res.returns.loc[res.oos_start:]
        grid_daily_sr.append(float(r.mean() / r.std(ddof=1)) if r.std(ddof=1) > 0 else 0.0)
        if trials_log:
            log_trial(trials_log, "M3", {"lookbacks": lb, "sma_filter": sf, "target_vol": tv},
                      f"{res.oos_start.date()}..{res.equity.index[-1].date()}", s["sharpe"], "grid")
    n_trials = len(grid_sr) + 1
    dsr = deflated_sharpe(base.returns.loc[base.oos_start:], n_trials, float(np.var(grid_daily_sr)))
    ew_dd = bench["equal_weight_buy_hold"]["max_dd"]
    criteria = [
        _crit("OOS Sharpe", oos["sharpe"], ">=", 0.4),
        _crit("OOS max drawdown / equal-weight buy-and-hold max drawdown",
              oos["max_dd"] / ew_dd if ew_dd > 0 else 1.0, "<=", 0.75),
        _crit("share of parameter grid with OOS Sharpe > 0", float(np.mean(np.array(grid_sr) > 0)), ">=", 0.7),
        _crit("OOS Sharpe with doubled costs", doubled["sharpe"], ">=", 0.3),
        _crit("deflated Sharpe probability", dsr, ">=", 0.90),
    ]
    return {"module": "M3", "title": "Trend core", "oos": oos, "benchmarks_oos": bench,
            "oos_start": str(base.oos_start.date()), "kill_date": base.kill_date,
            "grid_oos_sharpes": [round(x, 3) for x in grid_sr], "criteria": criteria,
            "suggested_pass": all(c["suggested_pass"] for c in criteria)}


# ------------------------------------------------------------------ M6 RSI(2)
def _random_baseline_p(feat, trades: list[dict], cfg: dict, oos_start, n_sims: int = 500, seed: int = 7) -> float:
    """Share of random-timing simulations whose mean trade return >= the strategy's.

    Same symbols, same holding periods, same trend filter (close > trend SMA),
    entries at random OOS dates, open-to-open with the same slippage.
    """
    if not trades:
        return 1.0
    rng = np.random.default_rng(seed)
    slip = cfg["costs"]["slippage_bps"] / 1e4
    dates = feat.dates
    actual = float(np.mean([t["ret"] for t in trades]))
    pools, holds = {}, []
    for t in trades:
        e, x = dates.get_loc(pd.Timestamp(t["entry_date"])), dates.get_loc(pd.Timestamp(t["exit_date"]))
        holds.append((t["symbol"], max(1, x - e)))
    for s in {h[0] for h in holds}:
        ok = (feat.close[s] > feat.rsi_trend_sma[s]) & (feat.dates >= oos_start)
        pools[s] = np.flatnonzero(ok.values[:-1])
    opens = feat.open
    beats = 0
    for _ in range(n_sims):
        rs = []
        for s, h in holds:
            pool = pools[s][pools[s] + 1 + h < len(dates)]
            if len(pool) == 0:
                continue
            i = int(rng.choice(pool))
            rs.append(opens[s].iloc[i + 1 + h] * (1 - slip) / (opens[s].iloc[i + 1] * (1 + slip)) - 1)
        if rs and np.mean(rs) >= actual:
            beats += 1
    return beats / n_sims


def gate_rsi2(bars: dict, cfg: dict) -> dict:
    core_cfg = _with(cfg, rsi2=False)
    both_cfg = _with(cfg, rsi2=True)
    feat = build_features(bars, both_cfg)
    core = run_backtest(None, core_cfg, feat=feat)
    both = run_backtest(None, both_cfg, feat=feat)
    oos_trades = [t for t in both.rsi2_trades if pd.Timestamp(t["entry_date"]) >= both.oos_start]
    mean_ret = float(np.mean([t["ret"] for t in oos_trades])) if oos_trades else 0.0
    p = _random_baseline_p(feat, oos_trades, both_cfg, both.oos_start)
    c_s, b_s = core.stats("oos"), both.stats("oos")
    improves = (b_s["sharpe"] - c_s["sharpe"] > 0) or \
               (b_s["max_dd"] < c_s["max_dd"] and b_s["sharpe"] >= c_s["sharpe"] - 0.05)
    criteria = [
        _crit("OOS trades", len(oos_trades), ">=", 60),
        _crit("mean OOS trade return net of slippage", mean_ret, ">", 0.0),
        _crit("random-entry baseline p-value", p, "<", 0.10),
        _crit("core+RSI(2) improves OOS Sharpe or drawdown (1=yes)", 1.0 if improves else 0.0, ">=", 1.0),
    ]
    return {"module": "M6", "title": "RSI(2) satellite", "oos_trades": len(oos_trades),
            "core_oos": c_s, "combined_oos": b_s, "criteria": criteria,
            "suggested_pass": all(c["suggested_pass"] for c in criteria)}


# ------------------------------------------------------------ M7 intraday mom.
def gate_intraday(table: pd.DataFrame, cfg: dict) -> dict:
    n = len(table)
    split = table.index[int(n * (1 - cfg["backtest"]["oos_fraction"]))]
    bt = im.backtest(table, cfg)
    s = im.summary(bt.loc[split:])
    stable = []
    for w in (20, 40, 60, 90, 120):
        c = copy.deepcopy(cfg)
        c["strategies"]["intraday_momentum"]["median_window"] = w
        stable.append(im.summary(im.backtest(table, c).loc[split:])["mean_net_per_trade"] > 0)
    criteria = [
        _crit("OOS signal days", s["signal_days"], ">=", 250),
        _crit("OOS mean net return per trade", s["mean_net_per_trade"], ">", 0.0),
        _crit("OOS t-stat", s["t_stat"], ">=", 2.0),
        _crit("share of median windows with positive OOS mean", float(np.mean(stable)), ">=", 0.6),
    ]
    return {"module": "M7", "title": "Intraday momentum satellite", "oos": s, "oos_start": str(split.date()),
            "criteria": criteria, "suggested_pass": all(c["suggested_pass"] for c in criteria)}


def render(results: list[dict]) -> str:
    lines = ["# Gate report", "",
             "Suggested results only. A module is passed only when a human sets",
             "`passed: true` in state/curriculum_progress.json.", ""]
    for r in results:
        lines += [f"## {r['module']}: {r['title']} — suggested: {'PASS' if r['suggested_pass'] else 'FAIL'}", "",
                  "| Criterion | Value | Rule | Suggested |", "|---|---|---|---|"]
        for c in r["criteria"]:
            lines.append(f"| {c['criterion']} | {c['value']} | {c['rule']} | {'pass' if c['suggested_pass'] else 'FAIL'} |")
        lines.append("")
    return "\n".join(lines)


def summarize_returns(r: pd.Series) -> dict:  # convenience re-export for agents
    return summarize(r)
