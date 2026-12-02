"""Reproducible evidence: the main backtest, benchmarks, robustness grid, random-timing
test and the markdown report. Run with:  python -m alpacacrypto.cli research
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from .backtest import BacktestResult, buy_and_hold, run_backtest
from .benchmarks import random_timing_runs, run_morning_kit
from .config import Config, to_dict, with_overrides
from .data import Panel, load_panel
from .metrics import fmt_num, fmt_pct, summarize, yearly_returns
from .portfolio import target_weights
from .signals import combined_scores, model_positions, momentum_positions, signal_snapshot

DEFAULT_START = "2016-07-20"      # first day BTC has a full year of history in the data
POST_PUBLICATION = "2025-04-01"   # the breakout paper's sample ends mid-March 2025
PERIODS = [("2016-07-20", "2018-12-31"), ("2019-01-01", "2021-12-31"),
           ("2022-01-01", "2024-12-31"), ("2025-01-01", None)]


@dataclass
class Study:
    cfg: Config
    panel: Panel
    models: dict
    momentum: pd.DataFrame
    start: str

    def scores(self, cfg: Config) -> pd.DataFrame:
        s, b = cfg.signal, self.cfg.signal
        models = self.models if set(int(n) for n in s.lookbacks) <= set(self.models) else None
        mom = self.momentum if (list(s.momentum_lookbacks), s.momentum_entry, s.momentum_exit) == \
            (list(b.momentum_lookbacks), b.momentum_entry, b.momentum_exit) else None
        if models is None:
            models = model_positions(self.panel, s.lookbacks)
        return combined_scores(self.panel, cfg, models=models, momentum=mom)

    def run(self, overrides: dict | None = None, start: str | None = None, end: str | None = None) -> BacktestResult:
        cfg = with_overrides(self.cfg, overrides or {})
        w = target_weights(self.scores(cfg), self.panel, cfg)
        return run_backtest(self.panel, w, cfg, start=start or self.start, end=end)


def load_study(cfg: Config, data_path: str, start: str = DEFAULT_START) -> Study:
    panel = load_panel(data_path, symbols=cfg.universe.candidates)
    models = model_positions(panel, cfg.signal.lookbacks)
    mom = momentum_positions(panel, cfg.signal.momentum_lookbacks, cfg.signal.momentum_entry, cfg.signal.momentum_exit)
    return Study(cfg=cfg, panel=panel, models=models, momentum=mom, start=start)


def period_return(equity: pd.Series, a: str, b: str | None) -> float:
    e = equity.loc[a:b] if b else equity.loc[a:]
    return float(e.iloc[-1] / e.iloc[0] - 1.0) if len(e) > 1 else np.nan


def annualized(equity: pd.Series, a: str, b: str | None) -> float:
    e = equity.loc[a:b] if b else equity.loc[a:]
    if len(e) < 2:
        return np.nan
    return float((e.iloc[-1] / e.iloc[0]) ** (365.0 / (len(e) - 1)) - 1.0)


def metrics_row(name: str, r: BacktestResult, btc: pd.Series | None = None) -> dict:
    s = summarize(r.equity, r.turnover, r.costs, r.weights, benchmark=btc)
    s["name"] = name
    s["post_pub"] = period_return(r.equity, POST_PUBLICATION, None)
    for a, b in PERIODS:
        s[f"p_{a[:4]}"] = annualized(r.equity, a, b)
    return s


def robustness_grid(st: Study) -> list[tuple[str, str, dict]]:
    """(group, label, overrides). Every row changes ONE thing from the default."""
    sat = {"universe": {"core_risk_share": 2 / 3, "top_k": 8}}
    return [
        ("Risk dial", "target_vol 0.25 (paper)", {"sizing": {"target_vol": 0.25}}),
        ("Risk dial", "target_vol 0.50 (default)", {}),
        ("Risk dial", "target_vol 0.75", {"sizing": {"target_vol": 0.75}}),
        ("Engines", "breakout engine only", {"signal": {"breakout_share": 1.0}}),
        ("Engines", "momentum engine only", {"signal": {"breakout_share": 0.0}}),
        ("Engines", "breakout without 5d and 10d", {"signal": {"lookbacks": [20, 30, 60, 90, 150, 250, 360]}}),
        ("Engines", "breakout without 250d and 360d", {"signal": {"lookbacks": [5, 10, 20, 30, 60, 90, 150]}}),
        ("Engines", "momentum lookbacks halved (7-56d)", {"signal": {"momentum_lookbacks": [7, 14, 28, 56]}}),
        ("Engines", "momentum lookbacks doubled (28-224d)", {"signal": {"momentum_lookbacks": [28, 56, 112, 224]}}),
        ("Coins", "BTC only", {"universe": {"core": ["BTC"]}}),
        ("Coins", "+ altcoin satellite (1/3 risk, 8 coins, BTC gate)", sat),
        ("Coins", "+ satellite without BTC gate", {"universe": {"core_risk_share": 2 / 3, "top_k": 8, "btc_gate": False}}),
        ("Costs", "maker fills (0.15% fee + 0.02%)", {"costs": {"fee_rate": 0.0015, "slippage_rate": 0.0002}}),
        ("Costs", "0.50% per trade", {"costs": {"fee_rate": 0.0025, "slippage_rate": 0.0025}}),
        ("Costs", "1.00% per trade", {"costs": {"fee_rate": 0.005, "slippage_rate": 0.005}}),
        ("Execution", "fills a full day late", {"rebalance": {"fill": "next_close"}}),
        ("Execution", "no trading band", {"rebalance": {"band_abs": 0.0, "band_rel": 0.0}}),
        ("Execution", "wide band (5% / 50%)", {"rebalance": {"band_abs": 0.05, "band_rel": 0.5}}),
        ("Sizing", "vol window 30d", {"sizing": {"vol_window": 30}}),
        ("Sizing", "vol window 180d", {"sizing": {"vol_window": 180}}),
    ]


def random_timing_test(st: Study, n_runs: int = 200) -> dict:
    cfg = st.cfg
    sc = st.scores(cfg)
    real = st.run()
    runs = random_timing_runs(sc, st.panel, cfg, n_runs=n_runs, start=st.start)
    sh = np.array([summarize(r.equity)["sharpe"] for r in runs])
    cg = np.array([summarize(r.equity)["cagr"] for r in runs])
    rs = summarize(real.equity)
    return {
        "n": n_runs, "real_sharpe": rs["sharpe"], "real_cagr": rs["cagr"],
        "median_sharpe": float(np.median(sh)), "p95_sharpe": float(np.percentile(sh, 95)),
        "max_sharpe": float(sh.max()), "median_cagr": float(np.median(cg)),
        "p_value": float((np.sum(sh >= rs["sharpe"]) + 1) / (n_runs + 1)),
    }


def run_all(cfg: Config, data_path: str, out_dir: str = "reports", n_random: int = 200,
            charts: bool = True, log=print) -> dict:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    st = load_study(cfg, data_path)
    btc_px = st.panel.close["BTC"]
    log("main backtest ...")
    main = st.run()
    bench = {
        "Strategy (default)": main,
        "This morning's trend core (BTC+ETH)": run_morning_kit(st.panel, cfg, start=st.start),
        "Buy & hold BTC": buy_and_hold(st.panel, ["BTC"], cfg, start=st.start),
        "Buy & hold BTC+ETH (monthly rebalance)": buy_and_hold(st.panel, ["BTC", "ETH"], cfg, start=st.start),
    }
    rows = [metrics_row(k, v, btc_px) for k, v in bench.items()]
    log("robustness grid ...")
    grid = []
    for group, label, ov in robustness_grid(st):
        r = st.run(ov)
        m = metrics_row(label, r, btc_px)
        m["group"] = group
        grid.append(m)
    log(f"random-timing test ({n_random} runs) ...")
    rt = random_timing_test(st, n_random)
    years = pd.DataFrame({k: yearly_returns(v.equity) for k, v in bench.items()})
    snap = signal_snapshot(st.panel.slice(symbols=cfg.universe.core), cfg)
    w_last = main.weights.iloc[-1]
    res = {"rows": rows, "grid": grid, "random": rt, "years": years, "snapshot": snap,
           "last_weights": w_last[w_last > 0].to_dict(), "bench": bench, "study": st}
    chart_files = []
    if charts:
        from .report import make_charts
        chart_files = make_charts(bench, out)
    from .report import write_report
    write_report(res, cfg, out / "BACKTEST_REPORT.md", chart_files, data_path)
    main.equity.to_csv(out / "equity_default.csv", header=True)
    main.trades.to_csv(out / "trades_default.csv", index=False)
    log(f"report written to {out / 'BACKTEST_REPORT.md'}")
    return res
