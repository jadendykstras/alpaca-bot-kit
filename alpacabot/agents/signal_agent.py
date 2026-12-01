"""Step 4 - Signal agent: run each enabled strategy and propose sleeve targets."""

from __future__ import annotations

import copy

from ..strategies import rsi2, trend_core
from .base import OK, Agent, Cycle, StepResult


class SignalAgent(Agent):
    name = "signal"

    def run(self, cyc: Cycle) -> StepResult:
        cfg = cyc.cfg
        book = cyc.pending_book if cyc.pending_book is not None else copy.deepcopy(cyc.book)
        reg = cyc.get("regime").data
        sleeves, details, events, reasons = {}, {}, [], []
        date = str(cyc.feat.dates[cyc.t].date())

        tc = cfg["strategies"]["trend_core"]
        if tc["enabled"]:
            due = trend_core.is_rebalance_day(cyc.feat.dates, cyc.t, tc["rebalance"])
            have = bool(book.get("core_targets"))
            if due or not have:
                w, det = trend_core.targets(cyc.feat, cyc.t, cfg)
                book["core_targets"], book["core_last_rebalance"] = w, date
                details["trend_core"] = det
                reasons.append(f"trend core recomputed ({'scheduled ' + tc['rebalance'] if due else 'no prior targets'})")
            else:
                reasons.append(f"trend core held from {book.get('core_last_rebalance')} (next {tc['rebalance']} rebalance pending)")
            sleeves["trend_core"] = book["core_targets"]

        if cfg["strategies"]["rsi2"]["enabled"]:
            state = book.setdefault("rsi2", rsi2.new_state())
            w, ev = rsi2.step(cyc.feat, cyc.t, state, reg, cfg)
            sleeves["rsi2"] = w
            events += ev
            reasons += [f"RSI(2) {e['symbol']} {e['action']}: {e['reason']}" for e in ev]

        if cfg["strategies"]["intraday_momentum"]["enabled"]:
            reasons.append("intraday momentum is backtest-only in v0.1; no live intraday orders are generated")

        cyc.pending_book = book
        return StepResult(self.name, OK, f"{len(sleeves)} sleeve(s) proposed",
                          data={"sleeves": sleeves, "details": details, "events": events}, reasons=reasons)
