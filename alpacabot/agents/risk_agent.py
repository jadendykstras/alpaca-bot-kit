"""Step 5 - Risk agent: caps, volatility target, drawdown throttle, kill switch."""

from __future__ import annotations

from .. import risk
from .base import HALT, OK, WARN, Agent, Cycle, StepResult


class RiskAgent(Agent):
    name = "risk"

    def run(self, cyc: Cycle) -> StepResult:
        cfg = cyc.cfg
        acct = cyc.broker.account()
        eq = float(acct["equity"])
        last_eq = float(acct.get("last_equity") or eq)
        prices = cyc.feat.close.iloc[cyc.t].to_dict()
        current = {s: q * prices.get(s, 0.0) / eq for s, q in cyc.broker.positions().items()} if eq > 0 else {}
        book = cyc.pending_book or cyc.book
        data_ok = cyc.get("data") is not None and cyc.get("data").status != HALT
        cov_w = cfg["risk"]["cov_window"]
        res = risk.apply(cyc.get("signal").data["sleeves"], current, equity=eq,
                         peak_equity=float(book.get("peak_equity", eq)),
                         day_pnl_frac=eq / last_eq - 1 if last_eq > 0 else 0.0, data_ok=data_ok,
                         recent_returns=cyc.feat.daily_ret.iloc[max(1, cyc.t - cov_w + 1): cyc.t + 1],
                         cfg=cfg, kill_active=risk.kill_switch_active(cfg))
        if res["flags"]["trip_kill"]:
            risk.trip_kill_switch(cfg, "; ".join(res["adjustments"]))
        status = HALT if res["flags"]["halt"] and not res["flags"]["flatten"] else \
            (WARN if (res["flags"]["flatten"] or res["flags"]["no_new_risk"] or res["adjustments"]) else OK)
        gross = sum(res["weights"].values())
        summary = ("FLATTEN: " if res["flags"]["flatten"] else "") + f"approved gross exposure {gross:.1%}"
        return StepResult(self.name, status, summary,
                          data={"approved": res["weights"], "by_sleeve": res["by_sleeve"],
                                "flags": res["flags"], "current": current, "equity": eq},
                          reasons=res["adjustments"])
