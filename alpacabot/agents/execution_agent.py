"""Step 6 - Execution agent.

plan cycle  : turn approved weights into an order plan (state/order_plan.json).
submit cycle: after the open, re-check the plan (age, vetoes, price gaps,
              market clock) and submit it to the PAPER broker exactly once.
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from ..execution import plan_orders
from ..journal import read_json, write_json
from .base import HALT, OK, WARN, Agent, Cycle, StepResult

VETO_FILE = "VETO"


def _plan_path(cfg: dict) -> Path:
    return Path(cfg["paths"]["state_dir"]) / "order_plan.json"


class ExecutionAgent(Agent):
    name = "execution"

    def run(self, cyc: Cycle) -> StepResult:
        if not getattr(cyc.broker, "is_paper", False):
            return StepResult(self.name, HALT, "broker is not a paper broker: refusing", reasons=["paper only"])
        return self._plan(cyc) if cyc.kind == "plan" else self._submit(cyc)

    # ---------------------------------------------------------------- plan
    def _plan(self, cyc: Cycle) -> StepResult:
        rk = cyc.get("risk").data
        prices = cyc.feat.close.iloc[cyc.t].to_dict()
        acct = cyc.broker.account()
        pos = cyc.broker.positions()
        frac = cyc.broker.fractionable(sorted(set(rk["approved"]) | set(pos)))
        plan = plan_orders(rk["approved"], pos, prices, float(acct["equity"]), float(acct["cash"]),
                           cyc.cfg, cyc.cycle_id, fractionable=frac, force_flatten=rk["flags"]["flatten"])
        expected = dict(pos)
        for o in plan["orders"]:
            q = o["qty"] if o["side"] == "buy" else -o["qty"]
            expected[o["symbol"]] = round(expected.get(o["symbol"], 0.0) + q, 6)
        doc = {"cycle_id": cyc.cycle_id, "as_of": str(cyc.as_of.date()),
               "decision_bar": str(cyc.feat.dates[cyc.t].date()),
               "created_at": datetime.now(timezone.utc).isoformat(), "orders": plan["orders"],
               "skipped": plan["skipped"], "expected_positions": {s: q for s, q in expected.items() if q},
               "submitted_at": None}
        write_json(_plan_path(cyc.cfg), doc)
        n = len(plan["orders"])
        return StepResult(self.name, OK, f"planned {n} order(s) for the next session", data=doc,
                          reasons=[f"{o['side']} {o['qty']} {o['symbol']} (~${o['notional_est']:.0f}): {o['reason']}"
                                   for o in plan["orders"]] + [f"skip {s['symbol']}: {s['reason']}" for s in plan["skipped"]])

    # -------------------------------------------------------------- submit
    def _submit(self, cyc: Cycle) -> StepResult:
        cfg = cyc.cfg
        plan = read_json(_plan_path(cfg))
        if not plan:
            return StepResult(self.name, HALT, "no order plan found", reasons=["run the plan cycle first"])
        if plan.get("submitted_at"):
            return StepResult(self.name, WARN, "plan already submitted; not resubmitting",
                              data={"plan_cycle": plan["cycle_id"]}, reasons=["idempotency guard"])
        veto = Path(cfg["paths"]["state_dir"]) / "cycles" / plan["cycle_id"] / VETO_FILE
        if veto.exists():
            return StepResult(self.name, HALT, "plan was vetoed by an agent or the human",
                              reasons=[veto.read_text().strip()[:500]])
        age = (cyc.as_of.normalize() - pd.Timestamp(plan["decision_bar"])).days
        if age > 4:
            return StepResult(self.name, HALT, f"plan is {age} days old: stale, not submitting",
                              reasons=["re-run the plan cycle after the latest close"])
        if hasattr(cyc.broker, "market_open"):
            style = cfg["execution"]["order_style"]
            is_open = cyc.broker.market_open()
            if style == "day_market" and not is_open:
                return StepResult(self.name, HALT, "market is closed: day orders wait for the open",
                                  reasons=["submit after 09:35 ET on a trading day"])
            if style == "moo" and is_open:
                return StepResult(self.name, HALT, "market already open: too late for opening-auction orders",
                                  reasons=["opg orders must be in before 09:28 ET"])
        orders, reasons = [], []
        gap = cfg["execution"]["gap_guard"]
        for o in plan["orders"]:
            lp = (cyc.latest_prices or {}).get(o["symbol"])
            if lp and o["side"] == "buy" and abs(lp / o["ref_price"] - 1) > gap:
                reasons.append(f"skip buy {o['symbol']}: price moved {lp / o['ref_price'] - 1:+.1%} since the plan (> {gap:.0%})")
                continue
            orders.append(o)
        if not cyc.latest_prices:
            reasons.append("no latest prices supplied: gap guard not applied")
        acks = cyc.broker.submit(orders)
        plan["submitted_at"] = datetime.now(timezone.utc).isoformat()
        write_json(_plan_path(cfg), plan)
        bad = [a for a in acks if a.get("status") in ("error", "rejected")]
        status = WARN if (bad or reasons) else OK
        return StepResult(self.name, status, f"submitted {len(orders)} order(s) to the paper broker",
                          data={"plan_cycle": plan["cycle_id"], "acks": acks}, reasons=reasons)
