"""Command line entry points.

  python -m alpacabot.cli demo
  python -m alpacabot.cli validate-data [--config config/default.yaml] [--as-of 2026-11-30]
  python -m alpacabot.cli backtest [--config ...]
  python -m alpacabot.cli gates [--config ...] [--intraday-table data/intraday/SPY_sessions.csv]
  python -m alpacabot.cli cycle plan|submit --broker local|alpaca [--as-of ...]
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

from . import gates
from .backtest import run_backtest
from .config import all_symbols, load_config
from .data import load_bars, synthetic_bars, synthetic_sessions, validate_bars
from .orchestrator import load_local_broker, run_cycle, save_local_broker
from .report import backtest_report
from .strategies import intraday_momentum as im


def _reports(cfg) -> Path:
    p = Path(cfg["paths"]["reports_dir"])
    p.mkdir(parents=True, exist_ok=True)
    return p


def cmd_demo(cfg) -> None:
    syms = all_symbols(cfg)
    out = _reports(cfg)
    # 1) No edge: zero-drift random walks. Any single path can trend by chance, so
    #    average over several seeds: gross should be near zero and net = gross - costs.
    rows = []
    for seed in range(1, 9):
        rw = synthetic_bars(syms, n_days=2000, seed=seed, drift=0.0)
        g = run_backtest(rw, cfg, cost_mult=0.0).stats()
        res_rw = run_backtest(rw, cfg)
        n = res_rw.stats()
        rows.append((seed, g["mean_annual"], n["mean_annual"], n["annual_turnover"]))
    avg_g = sum(r[1] for r in rows) / len(rows)
    avg_n = sum(r[2] for r in rows) / len(rows)
    rw_table = "\n".join(["| Seed | Gross mean annual | Net mean annual | Turnover |", "|---|---|---|---|"]
                         + [f"| {s} | {g:+.2%} | {n:+.2%} | {t:.1f}x |" for s, g, n, t in rows]
                         + [f"| **Average** | **{avg_g:+.2%}** | **{avg_n:+.2%}** | |"])
    # 2) Persistent trends: half the assets drift up, half down.
    drift = {s: (0.12 if i % 2 == 0 else -0.08) for i, s in enumerate(syms)}
    tr = synthetic_bars(syms, n_days=2000, seed=2, drift=drift)
    res_tr = run_backtest(tr, cfg)
    # 3) Intraday sleeve on synthetic sessions with and without an injected effect.
    flat = im.summary(im.backtest(synthetic_sessions(2000, seed=3, momentum=0.0), cfg))
    planted = im.summary(im.backtest(synthetic_sessions(2000, seed=3, momentum=0.3), cfg))
    text = "\n\n".join([
        "# Demo report (synthetic data only)\n\nThis proves the machinery works. It says nothing "
        "about real markets. On random walks the strategy should lose about its costs; if it "
        "shows a real profit there, something is leaking future data.",
        "# A. Random walks (no edge exists), 8 seeds\n\nGross should average near zero "
        "(any one seed can trend by chance) and net should sit below gross by the costs.\n\n" + rw_table,
        backtest_report(res_tr, "B. Persistent trends (trend core should profit)"),
        "# C. Intraday momentum sleeve (synthetic sessions)\n\n"
        f"- No effect planted: {json.dumps({k: round(v, 5) for k, v in flat.items()})}\n"
        f"- Effect planted:    {json.dumps({k: round(v, 5) for k, v in planted.items()})}",
    ])
    (out / "demo_report.md").write_text(text)
    b = res_tr.stats()
    print(f"A random walks: avg gross {avg_g:+.2%}/yr, avg net {avg_n:+.2%}/yr over {len(rows)} seeds")
    print(f"B trends      : mean annual return {b['mean_annual']:+.2%}, Sharpe {b['sharpe']:.2f}")
    print(f"C intraday    : no effect gross/trade {flat['mean_gross_per_trade']:+.5f} net t={flat['t_stat']:.2f}; "
          f"planted effect net t={planted['t_stat']:.2f}")
    print(f"report: {out / 'demo_report.md'}")


def cmd_validate(cfg, as_of) -> int:
    bars = load_bars(cfg["data"]["dir"], all_symbols(cfg))
    as_of = pd.Timestamp(as_of) if as_of else max(df.index[-1] for df in bars.values())
    h = validate_bars(bars, as_of, cfg)
    for i in h.issues:
        print(f"[{i.severity}] {i.symbol}: {i.code} - {i.detail}")
    print("OK" if h.ok else "FAILED", "| last bars:", h.last_dates)
    return 0 if h.ok else 1


def cmd_backtest(cfg) -> None:
    bars = load_bars(cfg["data"]["dir"], all_symbols(cfg))
    res = run_backtest(bars, cfg)
    path = _reports(cfg) / "backtest_report.md"
    path.write_text(backtest_report(res, "Backtest (real data)"))
    s = res.stats("oos")
    print(f"OOS from {res.oos_start.date()}: CAGR {s['cagr']:.1%}, Sharpe {s['sharpe']:.2f}, max DD {s['max_dd']:.1%}")
    print(f"report: {path}")


def cmd_gates(cfg, intraday_table) -> None:
    bars = load_bars(cfg["data"]["dir"], all_symbols(cfg))
    trials = _reports(cfg) / "trials_log.csv"
    results = [gates.gate_trend_core(bars, cfg, trials_log=trials), gates.gate_rsi2(bars, cfg)]
    if intraday_table:
        tab = pd.read_csv(intraday_table, index_col=0, parse_dates=True)
        results.append(gates.gate_intraday(tab, cfg))
    path = _reports(cfg) / "gates_report.md"
    path.write_text(gates.render(results))
    for r in results:
        print(f"{r['module']} {r['title']}: suggested {'PASS' if r['suggested_pass'] else 'FAIL'}")
    print(f"report: {path}  (only a human can mark a module passed)")


def cmd_cycle(cfg, kind, broker_name, as_of) -> None:
    if broker_name == "alpaca":
        from .brokers.alpaca_paper import AlpacaPaperBroker
        broker = AlpacaPaperBroker(paper=True)
    else:
        broker = load_local_broker(cfg)
    cyc = run_cycle(kind, cfg, broker, as_of=as_of)
    if broker_name == "local":
        save_local_broker(cfg, broker)
    for name, r in cyc.results.items():
        print(f"[{r.status:>7}] {name}: {r.summary}")


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="alpacabot")
    p.add_argument("--config", default=None)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("demo")
    v = sub.add_parser("validate-data")
    v.add_argument("--as-of", default=None)
    sub.add_parser("backtest")
    g = sub.add_parser("gates")
    g.add_argument("--intraday-table", default=None)
    c = sub.add_parser("cycle")
    c.add_argument("kind", choices=["plan", "submit"])
    c.add_argument("--broker", choices=["local", "alpaca"], default="local")
    c.add_argument("--as-of", default=None)
    a = p.parse_args(argv)
    cfg = load_config(a.config)
    if a.cmd == "demo":
        cmd_demo(cfg)
    elif a.cmd == "validate-data":
        return cmd_validate(cfg, a.as_of)
    elif a.cmd == "backtest":
        cmd_backtest(cfg)
    elif a.cmd == "gates":
        cmd_gates(cfg, a.intraday_table)
    elif a.cmd == "cycle":
        cmd_cycle(cfg, a.kind, a.broker, a.as_of)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
