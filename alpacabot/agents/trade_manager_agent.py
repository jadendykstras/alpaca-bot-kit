"""Step 2 (plan cycle) and last trading step (submit cycle) - Trade manager agent.

plan cycle  : reconcile broker positions with what the book expects; update the
              equity peak; fill in RSI(2) entry prices; halt on big mismatches.
submit cycle: check the status of the orders just submitted and record the
              positions the book should expect next time.
"""

from __future__ import annotations

from ..journal import read_json
from .base import HALT, OK, WARN, Agent, Cycle, StepResult


def reconcile(expected: dict[str, float], actual: dict[str, float], prices: dict[str, float],
              equity: float, rel_tol: float = 0.005) -> dict:
    breaks = []
    for s in sorted(set(expected) | set(actual)):
        e, a = expected.get(s, 0.0), actual.get(s, 0.0)
        tol = max(1e-6, rel_tol * max(abs(e), abs(a)))
        if abs(e - a) > tol:
            value = abs(e - a) * prices.get(s, 0.0)
            breaks.append({"symbol": s, "expected": e, "actual": a, "value": round(value, 2),
                           "pct_equity": round(value / equity, 4) if equity > 0 else None})
    return {"breaks": breaks, "max_break_pct": max([b["pct_equity"] or 0 for b in breaks], default=0.0)}


class TradeManagerAgent(Agent):
    name = "trade_manager"

    def run(self, cyc: Cycle) -> StepResult:
        return self._plan(cyc) if cyc.kind == "plan" else self._submit(cyc)

    def _plan(self, cyc: Cycle) -> StepResult:
        acct = cyc.broker.account()
        actual = cyc.broker.positions()
        prices = cyc.feat.close.iloc[cyc.t].to_dict() if cyc.feat is not None else {}
        book = cyc.pending_book if cyc.pending_book is not None else dict(cyc.book)
        expected = book.get("expected_positions")
        reasons, status = [], OK
        rec = {"breaks": [], "max_break_pct": 0.0}
        if expected is None:
            reasons.append("first cycle: no expected positions yet; adopting broker positions")
        else:
            rec = reconcile(expected, actual, prices, acct["equity"])
            if rec["breaks"]:
                status = WARN
                reasons += [f"{b['symbol']}: expected {b['expected']}, broker has {b['actual']}" for b in rec["breaks"]]
            if rec["max_break_pct"] > 0.01:
                status = HALT
                reasons.append("position mismatch above 1% of equity: investigate before trading")
        book["peak_equity"] = max(float(book.get("peak_equity", 0.0)), float(acct["equity"]))
        r2 = book.setdefault("rsi2", {"open": {}})
        for s, p in r2["open"].items():
            if p.get("entry_price") is None and actual.get(s, 0) > 0:
                p["entry_price"] = prices.get(s, p["signal_price"])
                reasons.append(f"RSI(2) {s}: entry price recorded as {p['entry_price']:.2f} (approx.)")
        cyc.pending_book = book
        return StepResult(self.name, status,
                          f"equity {acct['equity']:.2f}, {len(actual)} positions, {len(rec['breaks'])} breaks",
                          data={"account": acct, "positions": actual, "reconciliation": rec,
                                "peak_equity": book["peak_equity"]}, reasons=reasons)

    def _submit(self, cyc: Cycle) -> StepResult:
        ex = cyc.get("execution")
        acks = (ex.data.get("acks") if ex else None) or []
        status_check = []
        if hasattr(cyc.broker, "order_status") and acks:
            status_check = cyc.broker.order_status([a["client_order_id"] for a in acks])
        problems = [a for a in acks if a.get("status") in ("error", "rejected")]
        plan = read_json(f"{cyc.cfg['paths']['state_dir']}/order_plan.json", {}) or {}
        book = cyc.pending_book if cyc.pending_book is not None else dict(cyc.book)
        if plan.get("expected_positions") is not None:
            book["expected_positions"] = plan["expected_positions"]
        cyc.pending_book = book
        status = WARN if problems else OK
        return StepResult(self.name, status, f"{len(acks)} orders acknowledged, {len(problems)} problems",
                          data={"acks": acks, "order_status": status_check},
                          reasons=[f"{p['symbol']} {p['side']}: {p.get('error') or p.get('reason')}" for p in problems])
