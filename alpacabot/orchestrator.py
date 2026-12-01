"""Runs one cycle: each agent owns one step, in a fixed order.

  plan cycle   (after the close, e.g. 16:30 ET):
      data -> trade_manager -> regime -> signal -> risk -> execution(plan) -> review
  submit cycle (after the open, e.g. 09:35 ET; or before 09:28 for opg orders):
      execution(submit) -> trade_manager -> review

Every step's output is written to state/cycles/<cycle_id>/<n>_<step>.json so the
LLM agent that owns the step can read it, explain it, and veto. A veto is a
file named VETO in the plan cycle's folder; the submit step refuses to send a
vetoed plan. After any HALT the remaining steps are skipped, except review.
"""

from __future__ import annotations

import copy
import uuid
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from .agents import PLAN_STEPS, SUBMIT_STEPS, Cycle, ReviewAgent, StepResult
from .brokers.paper import PaperBroker
from .journal import read_json, write_json


def load_book(cfg: dict) -> dict:
    return read_json(Path(cfg["paths"]["state_dir"]) / "book.json", {}) or {}


def load_local_broker(cfg: dict) -> PaperBroker:
    """Local paper broker whose state persists in state/local_paper_broker.json."""
    st = read_json(Path(cfg["paths"]["state_dir"]) / "local_paper_broker.json")
    b = PaperBroker(cfg["backtest"]["initial_equity"], cfg)
    if st:
        b.cash = st["cash"]
        b._pos = {k: float(v) for k, v in st["positions"].items()}
        b.last_prices = st["last_prices"]
        b.last_equity = st["last_equity"]
    return b


def save_local_broker(cfg: dict, b: PaperBroker) -> None:
    write_json(Path(cfg["paths"]["state_dir"]) / "local_paper_broker.json",
               {"cash": b.cash, "positions": b._pos, "last_prices": b.last_prices,
                "last_equity": b.equity()})


def run_cycle(kind: str, cfg: dict, broker, as_of=None, bars: dict | None = None,
              latest_prices: dict | None = None) -> Cycle:
    if kind not in ("plan", "submit"):
        raise ValueError("kind must be 'plan' or 'submit'")
    as_of = pd.Timestamp(as_of or datetime.now(timezone.utc).date())
    stamp = datetime.now(timezone.utc).strftime("%H%M%S") + "-" + uuid.uuid4().hex[:6]
    cyc = Cycle(cfg=cfg, kind=kind, as_of=as_of, cycle_id=f"{as_of.date()}-{kind}-{stamp}",
                broker=broker, book=load_book(cfg), bars=bars, latest_prices=latest_prices)
    cyc.pending_book = copy.deepcopy(cyc.book)
    out_dir = Path(cfg["paths"]["state_dir"]) / "cycles" / cyc.cycle_id
    steps = PLAN_STEPS if kind == "plan" else SUBMIT_STEPS
    n = 0
    for agent_cls in steps:
        agent = agent_cls()
        if cyc.halted:
            res = StepResult(agent.name, "skipped", "skipped: an earlier step halted")
        else:
            try:
                res = agent.run(cyc)
            except Exception as e:  # a crash is a halt, never a silent pass
                res = StepResult(agent.name, "halt", f"crashed: {type(e).__name__}: {e}", reasons=[repr(e)])
        if agent.name == "data" and isinstance(broker, PaperBroker) and cyc.feat is not None:
            broker.mark(cyc.feat.close.iloc[cyc.t].to_dict())
        key = agent.name if agent.name not in cyc.results else f"{agent.name}_{n}"
        cyc.results[key] = res
        n += 1
        write_json(out_dir / f"{n:02d}_{agent.name}.json", res.to_dict())
    review = ReviewAgent().run(cyc)
    cyc.results["review"] = review
    write_json(out_dir / f"{n + 1:02d}_review.json", review.to_dict())
    return cyc
