import copy
from pathlib import Path

import pandas as pd

from alpacabot.agents import VETO_FILE
from alpacabot.journal import read_json
from alpacabot.orchestrator import load_local_broker, run_cycle, save_local_broker


def _plan(cfg, as_of):
    broker = load_local_broker(cfg)
    cyc = run_cycle("plan", cfg, broker, as_of=as_of)
    save_local_broker(cfg, broker)
    return cyc, broker


def test_plan_then_submit_then_idempotent(cfg, bars_on_disk):
    as_of = bars_on_disk["SPY"].index[-1]
    cyc, _ = _plan(cfg, as_of)
    statuses = {k: r.status for k, r in cyc.results.items()}
    assert "halt" not in statuses.values(), {k: (r.status, r.summary, r.reasons) for k, r in cyc.results.items()}
    plan = read_json(Path(cfg["paths"]["state_dir"]) / "order_plan.json")
    assert plan["orders"], "uptrending synthetic data should produce buys"
    assert read_json(Path(cfg["paths"]["state_dir"]) / "book.json")["cycles_run"] == 1
    # every step wrote its own JSON for the agent that owns it
    files = sorted(p.name for p in (Path(cfg["paths"]["state_dir"]) / "cycles" / cyc.cycle_id).iterdir())
    assert [f.split("_", 1)[1] for f in files] == [
        "data.json", "trade_manager.json", "regime.json", "signal.json", "risk.json", "execution.json", "review.json"]

    broker = load_local_broker(cfg)
    sub = run_cycle("submit", cfg, broker, as_of=as_of + pd.Timedelta(days=1))
    save_local_broker(cfg, broker)
    assert sub.results["execution"].status in ("ok", "warn")
    assert broker.positions(), "orders should have filled in the local paper broker"
    again = run_cycle("submit", cfg, load_local_broker(cfg), as_of=as_of + pd.Timedelta(days=1))
    assert "already submitted" in again.results["execution"].summary

    # next plan cycle reconciles cleanly against the expected positions
    cyc2, _ = _plan(cfg, as_of)
    tm = cyc2.results["trade_manager"]
    assert tm.data["reconciliation"]["breaks"] == []


def test_stale_data_halts_without_orders(cfg, bars_on_disk):
    as_of = bars_on_disk["SPY"].index[-1] + pd.Timedelta(days=15)
    cyc, _ = _plan(cfg, as_of)
    assert cyc.results["data"].status == "halt"
    assert all(cyc.results[k].status == "skipped" for k in ["trade_manager", "regime", "signal", "risk", "execution"])
    assert cyc.results["review"].data["book_committed"] is False
    assert not (Path(cfg["paths"]["state_dir"]) / "order_plan.json").exists()
    assert (Path(cfg["paths"]["state_dir"]) / "decisions.jsonl").exists()


def test_veto_blocks_submit(cfg, bars_on_disk):
    as_of = bars_on_disk["SPY"].index[-1]
    cyc, _ = _plan(cfg, as_of)
    (Path(cfg["paths"]["state_dir"]) / "cycles" / cyc.cycle_id / VETO_FILE).write_text("risk agent: test veto")
    sub = run_cycle("submit", cfg, load_local_broker(cfg), as_of=as_of)
    assert sub.results["execution"].status == "halt"
    assert "veto" in sub.results["execution"].summary


def _submit(cfg, as_of):
    broker = load_local_broker(cfg)
    cyc = run_cycle("submit", cfg, broker, as_of=as_of)
    save_local_broker(cfg, broker)
    return cyc


def test_reconciliation_break_halts(cfg, bars_on_disk):
    as_of = bars_on_disk["SPY"].index[-1]
    _plan(cfg, as_of)
    _submit(cfg, as_of)
    clean, _ = _plan(cfg, as_of)
    assert clean.results["trade_manager"].status == "ok"
    _submit(cfg, as_of)
    broker = load_local_broker(cfg)
    broker._pos["SPY"] = broker._pos.get("SPY", 0.0) + 40.0  # someone traded outside the bot
    save_local_broker(cfg, broker)
    cyc, _ = _plan(cfg, as_of)
    assert cyc.results["trade_manager"].status == "halt"
    assert cyc.results["execution"].status == "skipped"


def test_rejects_non_paper_broker(cfg, bars_on_disk):
    broker = load_local_broker(cfg)
    broker.is_paper = False
    cyc = run_cycle("plan", cfg, broker, as_of=bars_on_disk["SPY"].index[-1])
    assert cyc.results["execution"].status == "halt"


def test_kill_switch_flattens(cfg, bars_on_disk):
    from alpacabot import risk
    as_of = bars_on_disk["SPY"].index[-1]
    _plan(cfg, as_of)
    _submit(cfg, as_of)
    risk.trip_kill_switch(cfg, "human test")
    c = copy.deepcopy(cfg)
    cyc, _ = _plan(c, as_of)
    plan = read_json(Path(cfg["paths"]["state_dir"]) / "order_plan.json")
    assert cyc.results["risk"].data["flags"]["flatten"]
    assert plan["orders"] and all(o["side"] == "sell" for o in plan["orders"])
