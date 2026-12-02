"""Command line. Run `python -m alpacacrypto.cli --help`.

  fetch-data   download / refresh Coinbase daily history (needs internet)
  research     full backtest report with charts (reports/BACKTEST_REPORT.md)
  backtest     quick metrics, optionally with --set overrides
  signal       today's scores, targets and the reason for each (no Alpaca keys needed)
  demo         a full plan + fills against a fake $100k account (no keys, no network)
  plan         what the bot would send to your Alpaca paper account right now (sends nothing)
  trade        build the plan and send it (paper by default)
  status       account, crypto positions, risk state
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone

import pandas as pd

from .config import load_config, to_dict


def _parse_sets(items: list[str] | None) -> dict:
    out: dict = {}
    for it in items or []:
        key, _, raw = it.partition("=")
        try:
            val = json.loads(raw)
        except json.JSONDecodeError:
            val = raw
        node = out
        parts = key.split(".")
        for p in parts[:-1]:
            node = node.setdefault(p, {})
        node[parts[-1]] = val
    return out


def _cfg(args):
    return load_config(args.config, _parse_sets(getattr(args, "set", None)))


def _print_plan(plan: dict, as_json: bool) -> None:
    if as_json:
        print(json.dumps(plan, indent=2, default=str))
        return
    a, r = plan["account"], plan["risk"]
    print(f"Bar {plan['bar_date']} | mode {plan['mode']} | account ${a['equity']:,.2f} | bot equity ${a['bot_equity']:,.2f}")
    print(f"Risk: drawdown {r['drawdown']:.1%}, today {r['day_change']:+.1%}, buys {'allowed' if r['buys_allowed'] else 'BLOCKED'}"
          + (", FLATTEN" if r["flatten"] else ""))
    for n in r["notes"] + [n for n in plan["notes"] if n not in r["notes"]]:
        print(f"  ! {n}")
    for c in plan["coins"]:
        print(f"  {c['symbol']:5s} {c['why']}")
    if not plan["orders"]:
        print("Orders: none")
    for o in plan["orders"]:
        size = f"${o['notional']:,.2f}" if o["notional"] is not None else f"{o['qty']:.8f} units"
        lim = f" limit {o['limit_price']:.6g}" if o["limit_price"] else " market"
        res = o.get("result") or {}
        print(f"Order: {o['side']} {o['symbol']} {size}{lim}  id {o['client_order_id']}  {res.get('status', '')}")


def cmd_fetch(args):
    from .data import fetch_coinbase_daily
    from .trader import refresh_history

    cfg = _cfg(args)
    syms = args.symbols or (cfg.universe.candidates + ["MATIC", "RNDR", "MKR"])
    if args.full:
        df = fetch_coinbase_daily(syms, start="2015-01-01")
        df.to_csv(cfg.live.history_csv, index=False, compression="gzip")
        print(f"wrote {len(df)} rows to {cfg.live.history_csv}")
    else:
        refresh_history(cfg.live.history_csv, syms)


def cmd_research(args):
    from .research import run_all

    run_all(_cfg(args), args.data or _cfg(args).live.history_csv, out_dir=args.out, n_random=args.n_random)


def cmd_backtest(args):
    from .research import load_study
    from .metrics import summarize

    cfg = _cfg(args)
    st = load_study(cfg, args.data or cfg.live.history_csv, start=args.start)
    r = st.run(end=args.end)
    s = summarize(r.equity, r.turnover, r.costs, r.weights, benchmark=st.panel.close.get("BTC"))
    print(json.dumps({k: (round(v, 4) if isinstance(v, float) else v) for k, v in s.items()}, indent=2, default=str))


def cmd_signal(args):
    from .data import load_panel
    from .trader import compute_signal, load_live_panel, strategy_symbols

    cfg = _cfg(args)
    if args.as_of:
        panel = load_panel(cfg.live.history_csv, symbols=strategy_symbols(cfg), end=args.as_of)
    else:
        panel = load_live_panel(cfg, refresh=not args.no_refresh)
    sig = compute_signal(cfg, panel)
    out = {"bar_date": str(sig["bar_date"].date()),
           "targets": {k: round(float(v), 4) for k, v in sig["targets"].items()},
           "invested": round(float(sig["targets"].sum()), 4),
           "coins": sig["snapshot"]}
    if args.json:
        print(json.dumps(out, indent=2, default=str))
        return
    print(f"Signal for the daily bar of {out['bar_date']} (UTC). Target: {out['invested']:.1%} invested.")
    for c in out["coins"]:
        b, m = c["breakout"], c["momentum"]
        rets = ", ".join(f"{k} {v:+.1%}" for k, v in m["returns"].items() if v is not None)
        print(f"  {c['symbol']:5s} target {out['targets'].get(c['symbol'], 0):.1%} | score {c['score']:.2f} | "
              f"breakout {b['models_long']} long | momentum {m['state']} ({rets})")
        for name, st in b["models"].items():
            if st["state"] == "long":
                print(f"        {name:>5s} model long, exits below {st['stop']:.6g}")


def cmd_demo(args):
    from .data import load_panel
    from .fake_alpaca import FakeAlpaca
    from .risk import RiskManager
    from .trader import build_plan, execute_plan, strategy_symbols
    import tempfile

    cfg = _cfg(args)
    tmp = tempfile.mkdtemp(prefix="acb-demo-")
    cfg.live.state_dir = tmp
    syms = strategy_symbols(cfg)
    full = load_panel(cfg.live.history_csv, symbols=syms)
    as_of = pd.Timestamp(args.as_of) if args.as_of else full.dates[-1]
    panel = full.slice(end=as_of)
    prices = {s: float(panel.close[s].iloc[-1]) for s in syms if pd.notna(panel.close[s].iloc[-1])}
    fake = FakeAlpaca(cash=100_000.0, prices=prices, fee_rate=cfg.costs.fee_rate)
    now = (as_of + pd.Timedelta(days=1, minutes=5)).tz_localize("UTC").to_pydatetime()
    plan = build_plan(cfg, fake, panel, now=now, risk=RiskManager(cfg.risk, tmp))
    plan = execute_plan(plan, fake, cfg, log=lambda *_: None, wait_s=0)
    print(f"DEMO on a fake $100,000 account, decision for bar {as_of.date()} (no network, nothing real is sent)")
    _print_plan(plan, args.json)
    print(f"After fills: cash ${fake.cash:,.2f}; " + ", ".join(f"{s} {q:.6f}" for s, q in fake.qty.items() if q > 0))


def _client(cfg, live_flag: bool):
    from .alpaca_client import AlpacaClient

    if cfg.live.mode == "live" and not live_flag:
        sys.exit("config says live mode; add --live as well (and ALLOW_LIVE_TRADING=yes) if you really mean it")
    return AlpacaClient(cfg.live)


def cmd_plan(args):
    from .trader import build_plan, load_live_panel

    cfg = _cfg(args)
    client = _client(cfg, args.live)
    plan = build_plan(cfg, client, load_live_panel(cfg, refresh=not args.no_refresh))
    _print_plan(plan, args.json)


def cmd_trade(args):
    from .trader import build_plan, execute_plan, load_live_panel

    cfg = _cfg(args)
    client = _client(cfg, args.live)
    plan = build_plan(cfg, client, load_live_panel(cfg, refresh=not args.no_refresh))
    plan = execute_plan(plan, client, cfg, force=args.force)
    _print_plan(plan, args.json)


def cmd_status(args):
    from pathlib import Path

    cfg = _cfg(args)
    client = _client(cfg, args.live)
    acct = client.account()
    print(f"Mode {'paper' if client.is_paper else 'LIVE'} | equity ${float(acct['equity']):,.2f} | "
          f"cash ${float(acct['cash']):,.2f} | crypto status {acct.get('crypto_status')}")
    for p in client.positions():
        print(f"  {p['symbol']:8s} qty {float(p['qty']):.8f}  value ${float(p['market_value']):,.2f}  "
              f"P&L ${float(p.get('unrealized_pl') or 0):,.2f}")
    state = Path(cfg.live.state_dir)
    if (state / "KILL_SWITCH").exists():
        print("KILL SWITCH ACTIVE: " + (state / "KILL_SWITCH").read_text().splitlines()[0])
    if (state / "risk_state.json").exists():
        rs = json.loads((state / "risk_state.json").read_text())
        print(f"Risk state: peak ${rs.get('peak_equity', 0):,.2f}, day start ${rs.get('day_start_equity', 0):,.2f}")
    if (state / "last_run.json").exists():
        print("Last run: " + (state / "last_run.json").read_text())


def main(argv=None):
    ap = argparse.ArgumentParser(prog="alpacacrypto", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default="config/default.yaml")
    ap.add_argument("--set", action="append", help="override, e.g. --set sizing.target_vol=0.4")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("fetch-data"); p.add_argument("--symbols", nargs="*"); p.add_argument("--full", action="store_true")
    p.set_defaults(fn=cmd_fetch)
    p = sub.add_parser("research"); p.add_argument("--data"); p.add_argument("--out", default="reports")
    p.add_argument("--n-random", type=int, default=200); p.set_defaults(fn=cmd_research)
    p = sub.add_parser("backtest"); p.add_argument("--data"); p.add_argument("--start", default="2016-07-20")
    p.add_argument("--end"); p.set_defaults(fn=cmd_backtest)
    p = sub.add_parser("signal"); p.add_argument("--no-refresh", action="store_true"); p.add_argument("--as-of")
    p.add_argument("--json", action="store_true"); p.set_defaults(fn=cmd_signal)
    p = sub.add_parser("demo"); p.add_argument("--as-of"); p.add_argument("--json", action="store_true"); p.set_defaults(fn=cmd_demo)
    for name, fn in (("plan", cmd_plan), ("trade", cmd_trade)):
        p = sub.add_parser(name); p.add_argument("--no-refresh", action="store_true"); p.add_argument("--json", action="store_true")
        p.add_argument("--live", action="store_true")
        if name == "trade":
            p.add_argument("--force", action="store_true", help="run again for a bar that was already traded")
        p.set_defaults(fn=fn)
    p = sub.add_parser("status"); p.add_argument("--live", action="store_true"); p.set_defaults(fn=cmd_status)

    for sp in sub.choices.values():   # allow --config/--set after the subcommand too
        sp.add_argument("--config", default=argparse.SUPPRESS)
        sp.add_argument("--set", action="append", default=argparse.SUPPRESS)
    args = ap.parse_args(argv)
    args.fn(args)


if __name__ == "__main__":
    main()
