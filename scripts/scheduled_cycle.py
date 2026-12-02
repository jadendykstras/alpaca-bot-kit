"""Daily schedule wrapper (CLAUDE_CODE_PROMPT.md step 5.5), run by .github/workflows/daily-cycle.yml.

  python scripts/scheduled_cycle.py                 # auto: picks the job from the New York clock
  python scripts/scheduled_cycle.py --job plan      # manual: evening job (fetch_data --update, cycle plan)
  python scripts/scheduled_cycle.py --job submit    # manual: morning job (cycle submit)

Jobs (America/New_York):
  evening, from 16:20: fetch_data.py --update, then `cycle plan`, only if today's daily bar exists (a trading day)
  morning, 09:30-12:00: `cycle submit`, only if Alpaca's market clock says the market is open

GitHub's clock is UTC and its scheduled runs can start late, so the workflow fires at both possible UTC times
(EST and EDT) and this script works out what is due. Each job runs at most once per New York date
(state/schedule_log.json), so a second trigger on the same day is skipped.

The broker comes from --broker or SCHEDULE_BROKER (default `local`: the kit's own simulated paper broker, which
never contacts Alpaca for orders). The Alpaca clock is a read-only call. This script never changes kit logic or
parameters and never handles keys itself: the kit reads them from the environment.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from datetime import datetime, time
from pathlib import Path
from zoneinfo import ZoneInfo

KIT = Path(__file__).resolve().parents[1]
NY = ZoneInfo("America/New_York")
EVENING_FROM = time(16, 20)
MORNING_FROM, MORNING_UNTIL = time(9, 30), time(12, 0)


def due_job(now_ny: datetime) -> str | None:
    """Which job the New York time calls for, or None outside both windows."""
    t = now_ny.time()
    if t >= EVENING_FROM:
        return "plan"
    if MORNING_FROM <= t < MORNING_UNTIL:
        return "submit"
    return None


def already_done(log: dict, job: str, day: str) -> bool:
    return log.get(f"last_{job}") == day


def _state_dir() -> Path:
    sys.path.insert(0, str(KIT))
    from alpacabot.config import load_config

    return Path(load_config()["paths"]["state_dir"])


def _data_dir() -> Path:
    sys.path.insert(0, str(KIT))
    from alpacabot.config import load_config

    return Path(load_config()["data"]["dir"])


def _read_log(path: Path) -> dict:
    return json.loads(path.read_text()) if path.exists() else {}


def _run(args: list[str]) -> int:
    print("$", " ".join(args), flush=True)
    return subprocess.run(args, cwd=KIT).returncode


def _last_bar_date(symbol: str = "SPY") -> str | None:
    f = KIT / _data_dir() / f"{symbol}.csv"
    if not f.exists():
        return None
    lines = f.read_text().strip().splitlines()
    return lines[-1].split(",")[0] if len(lines) > 1 else None


def _market_open() -> bool:
    sys.path.insert(0, str(KIT))
    from alpacabot.brokers.alpaca_paper import AlpacaPaperBroker  # paper-only adapter; clock is read-only

    return AlpacaPaperBroker(paper=True).market_open()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--job", choices=["auto", "plan", "submit"], default="auto")
    ap.add_argument("--broker", choices=["local", "alpaca"], default=os.environ.get("SCHEDULE_BROKER") or "local")
    a = ap.parse_args()

    now = datetime.now(NY)
    day = now.date().isoformat()
    job = due_job(now) if a.job == "auto" else a.job
    print(f"New York time {now:%Y-%m-%d %H:%M}, job: {job or 'none due'}, broker: {a.broker}")
    if job is None:
        return 0

    log_path = KIT / _state_dir() / "schedule_log.json"
    log = _read_log(log_path)
    if already_done(log, job, day):
        print(f"{job} already ran for {day}; skipping.")
        return 0

    py = sys.executable
    if job == "plan":
        rc = _run([py, "scripts/fetch_data.py", "--update"])
        if rc != 0:
            print("data download failed; no plan made.")
            return rc
        last = _last_bar_date()
        if last != day:
            print(f"no daily bar for {day} (last is {last}): not a trading day, or the bar isn't final yet. No plan.")
            return 0
    else:
        if not _market_open():
            print("Alpaca's clock says the market is closed (weekend or holiday). Nothing submitted.")
            return 0

    rc = _run([py, "-m", "alpacabot.cli", "cycle", job, "--broker", a.broker, "--as-of", day])
    if rc == 0:
        log[f"last_{job}"] = day
        log.setdefault("runs", []).append({"date": day, "job": job, "broker": a.broker, "at": now.isoformat()})
        log_path.parent.mkdir(parents=True, exist_ok=True)
        log_path.write_text(json.dumps(log, indent=2))
    return rc


if __name__ == "__main__":
    sys.exit(main())
