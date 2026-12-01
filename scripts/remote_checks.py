"""Run steps 1-4 of CLAUDE_CODE_PROMPT.md on a machine where pandas works, and save everything to results/.

    cd alpaca_bot_kit
    python -m venv .venv && .venv/bin/python scripts/remote_checks.py        (Windows: .venv\\Scripts\\python)
    # paper keys, for the data steps only, set in the environment (never in a file):
    #   ALPACA_API_KEY=...  ALPACA_SECRET_KEY=...
    python scripts/remote_checks.py --intraday     # also builds the intraday table (slow, optional)

It reports and never tunes: no parameter is changed, rsi2 / intraday_momentum stay as configured.
Keys are read from the environment by the kit itself; this script never prints or stores them.
"""
from __future__ import annotations

import argparse
import inspect
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path

KIT = Path(__file__).resolve().parents[1]
OUT = KIT / "results"
PY = sys.executable
summary: list[tuple[str, str, str]] = []


def run(name: str, args: list[str], env_extra: dict | None = None) -> int:
    env = dict(os.environ)
    env.update(env_extra or {})
    p = subprocess.run(args, cwd=KIT, env=env, capture_output=True, text=True)
    (OUT / f"{name}.txt").write_text(f"$ {' '.join(args)}\n\n{p.stdout}\n{p.stderr}", encoding="utf-8")
    status = "ok" if p.returncode == 0 else f"FAILED (exit {p.returncode})"
    summary.append((name, status, (p.stdout.strip().splitlines() or [""])[-1][:140]))
    print(f"{name}: {status}")
    return p.returncode


def check_alpaca_py() -> None:
    """Step 2: every alpaca-py name the kit uses, without any network call."""
    lines, bad = [], []

    def ok(label, cond, note=""):
        lines.append(f"{'OK  ' if cond else 'FAIL'} {label} {note}".rstrip())
        if not cond:
            bad.append(label)

    import importlib.metadata as md

    lines.append(f"alpaca-py version: {md.version('alpaca-py')}")
    from alpaca.data.enums import Adjustment, DataFeed
    from alpaca.data.historical import StockHistoricalDataClient
    from alpaca.data.models.bars import BarSet
    from alpaca.data.requests import StockBarsRequest
    from alpaca.data.timeframe import TimeFrame
    from alpaca.trading.client import TradingClient
    from alpaca.trading.enums import OrderSide, TimeInForce
    from alpaca.trading.requests import MarketOrderRequest

    ok("TradingClient(paper=...) parameter", "paper" in inspect.signature(TradingClient.__init__).parameters)
    for m in ("get_account", "get_all_positions", "get_asset", "get_clock", "submit_order", "get_order_by_client_id"):
        ok(f"TradingClient.{m}", hasattr(TradingClient, m))
    sig = inspect.signature(TradingClient.submit_order).parameters
    ok("submit_order(order_data=...)", "order_data" in sig)
    ok("OrderSide.BUY/SELL", hasattr(OrderSide, "BUY") and hasattr(OrderSide, "SELL"))
    ok("TimeInForce.DAY/OPG", hasattr(TimeInForce, "DAY") and hasattr(TimeInForce, "OPG"))
    fields = getattr(MarketOrderRequest, "model_fields", {})
    for f in ("symbol", "qty", "side", "time_in_force", "client_order_id"):
        ok(f"MarketOrderRequest.{f}", f in fields)
    ok("StockHistoricalDataClient.get_stock_bars", hasattr(StockHistoricalDataClient, "get_stock_bars"))
    sf = getattr(StockBarsRequest, "model_fields", {})
    for f in ("symbol_or_symbols", "timeframe", "start", "end", "adjustment", "feed"):
        ok(f"StockBarsRequest.{f}", f in sf)
    ok("TimeFrame.Day/Minute", hasattr(TimeFrame, "Day") and hasattr(TimeFrame, "Minute"))
    ok("Adjustment.ALL", hasattr(Adjustment, "ALL"))
    ok("DataFeed.SIP", hasattr(DataFeed, "SIP"))
    ok("BarSet.df", hasattr(BarSet, "df"))

    # The paper-only guards (no network needed: they refuse before any client is built)
    sys.path.insert(0, str(KIT))
    from alpacabot.brokers.alpaca_paper import AlpacaPaperBroker
    from alpacabot.brokers.base import LiveTradingRefused

    try:
        AlpacaPaperBroker(paper=False)
        ok("AlpacaPaperBroker(paper=False) refuses", False)
    except LiveTradingRefused:
        ok("AlpacaPaperBroker(paper=False) refuses", True)
    old = os.environ.get("ALPACA_PAPER_TRADE")
    os.environ["ALPACA_PAPER_TRADE"] = "false"
    try:
        AlpacaPaperBroker()
        ok("ALPACA_PAPER_TRADE=false refuses", False)
    except LiveTradingRefused:
        ok("ALPACA_PAPER_TRADE=false refuses", True)
    finally:
        if old is None:
            os.environ.pop("ALPACA_PAPER_TRADE")
        else:
            os.environ["ALPACA_PAPER_TRADE"] = old

    (OUT / "03_alpaca_py_names.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    summary.append(("03_alpaca_py_names", "ok" if not bad else f"{len(bad)} MISMATCH(ES)", "; ".join(bad)[:140]))
    print("03_alpaca_py_names:", "ok" if not bad else f"{len(bad)} mismatch(es): {bad}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--intraday", action="store_true", help="also build the SPY intraday session table (slow)")
    a = ap.parse_args()
    OUT.mkdir(exist_ok=True)

    run("00_install", [PY, "-m", "pip", "install", "-r", "requirements.txt"])
    run("01_pytest", [PY, "-m", "pytest", "-q"])
    run("02_demo", [PY, "-m", "alpacabot.cli", "demo"])
    if run("02b_install_alpaca_py", [PY, "-m", "pip", "install", "alpaca-py"]) == 0:
        try:
            check_alpaca_py()
        except Exception as e:  # report, do not hide
            (OUT / "03_alpaca_py_names.txt").write_text(f"check crashed: {e!r}\n", encoding="utf-8")
            summary.append(("03_alpaca_py_names", "CRASHED", repr(e)[:140]))

    have_keys = bool((os.environ.get("ALPACA_API_KEY") or os.environ.get("APCA_API_KEY_ID"))
                     and (os.environ.get("ALPACA_SECRET_KEY") or os.environ.get("APCA_API_SECRET_KEY")))
    if have_keys:
        fetch = [PY, "scripts/fetch_data.py"] + (["--intraday"] if a.intraday else [])
        if run("04_fetch_data", fetch) == 0:
            run("05_validate_data", [PY, "-m", "alpacabot.cli", "validate-data"])
            run("06_backtest", [PY, "-m", "alpacabot.cli", "backtest"])
            gates = [PY, "-m", "alpacabot.cli", "gates"]
            tab = KIT / "data" / "intraday" / "SPY_sessions.csv"
            if a.intraday and tab.exists():
                gates += ["--intraday-table", str(tab)]
            run("07_gates", gates)
    else:
        summary.append(("04-07 data, backtest, gates", "SKIPPED", "no ALPACA_API_KEY / ALPACA_SECRET_KEY in the environment"))
        print("Data steps skipped: set ALPACA_API_KEY and ALPACA_SECRET_KEY (paper) in the environment and re-run.")

    # keep the produced reports next to the logs
    for f in (KIT / "reports").glob("*.md") if (KIT / "reports").exists() else []:
        (OUT / f"report_{f.name}").write_text(f.read_text(encoding="utf-8"), encoding="utf-8")

    md = [f"# Remote checks, {datetime.now():%Y-%m-%d %H:%M}", "", "| step | status | last line |", "|---|---|---|"]
    md += [f"| {n} | {s} | {l} |" for n, s, l in summary]
    (OUT / "SUMMARY.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))
    print(f"\nEverything is in {OUT}. Send the whole results/ folder back.")


if __name__ == "__main__":
    main()
