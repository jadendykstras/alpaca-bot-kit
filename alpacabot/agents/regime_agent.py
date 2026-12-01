"""Step 3 - Regime agent: classify the market context."""

from __future__ import annotations

from ..regime import classify
from .base import OK, WARN, Agent, Cycle, StepResult


class RegimeAgent(Agent):
    name = "regime"

    def run(self, cyc: Cycle) -> StepResult:
        reg = classify(cyc.feat, cyc.t, cyc.cfg)
        status = WARN if reg["label"] in ("unknown", "risk_off") else OK
        return StepResult(self.name, status, f"regime: {reg['label']}", data=reg, reasons=reg["reasons"])
