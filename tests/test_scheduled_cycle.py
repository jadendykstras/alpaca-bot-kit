"""Offline tests of the schedule wrapper's clock and once-per-day logic (no network, no subprocess)."""

import importlib.util
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

KIT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("scheduled_cycle", KIT / "scripts" / "scheduled_cycle.py")
sc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sc)
NY = ZoneInfo("America/New_York")


def ny(h, m, day=(2026, 12, 2)):
    return datetime(*day, h, m, tzinfo=NY)


def test_due_job_windows():
    assert sc.due_job(ny(9, 35)) == "submit"
    assert sc.due_job(ny(10, 40)) == "submit"     # late GitHub start still submits
    assert sc.due_job(ny(12, 0)) is None
    assert sc.due_job(ny(8, 35)) is None          # EDT cron time seen in winter: too early, skip
    assert sc.due_job(ny(15, 30)) is None         # EDT evening cron seen in winter: before the close
    assert sc.due_job(ny(16, 30)) == "plan"
    assert sc.due_job(ny(17, 30)) == "plan"       # second trigger; once-per-day guard handles it


def test_both_utc_triggers_map_to_one_job_per_season():
    utc = ZoneInfo("UTC")
    for month in (1, 7):  # winter (EST) and summer (EDT)
        evening = [sc.due_job(datetime(2026, month, 6, h, 30, tzinfo=utc).astimezone(NY)) for h in (20, 21)]
        morning = [sc.due_job(datetime(2026, month, 6, h, 35, tzinfo=utc).astimezone(NY)) for h in (13, 14)]
        assert "plan" in evening and set(evening) <= {"plan", None}
        assert "submit" in morning and set(morning) <= {"submit", None}


def test_once_per_day_guard():
    log = {"last_plan": "2026-12-02"}
    assert sc.already_done(log, "plan", "2026-12-02")
    assert not sc.already_done(log, "plan", "2026-12-03")
    assert not sc.already_done(log, "submit", "2026-12-02")
