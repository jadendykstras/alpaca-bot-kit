"""Step 1 - Data agent: load bars, validate them, build causal features."""

from __future__ import annotations

from ..config import all_symbols
from ..data import load_bars, validate_bars
from ..features import build_features
from .base import HALT, OK, WARN, Agent, Cycle, StepResult


class DataAgent(Agent):
    name = "data"

    def run(self, cyc: Cycle) -> StepResult:
        syms = all_symbols(cyc.cfg)
        try:
            bars = cyc.bars if cyc.bars is not None else load_bars(cyc.cfg["data"]["dir"], syms)
        except FileNotFoundError as e:
            return StepResult(self.name, HALT, f"missing data: {e}", reasons=[str(e)])
        health = validate_bars({s: bars[s] for s in syms}, cyc.as_of, cyc.cfg)
        data = health.to_dict()
        if not health.ok:
            errs = [f"{i.symbol}: {i.code} ({i.detail})" for i in health.issues if i.severity == "error"]
            return StepResult(self.name, HALT, "data failed validation: no new risk, alert the human",
                              data=data, reasons=errs)
        sub = {s: bars[s].loc[: cyc.as_of] for s in syms}
        cyc.bars = sub
        cyc.feat = build_features(sub, cyc.cfg)
        cyc.t = len(cyc.feat.dates) - 1
        last = cyc.feat.dates[cyc.t]
        data["decision_bar"] = str(last.date())
        data["n_aligned_days"] = len(cyc.feat.dates)
        warns = [f"{i.symbol}: {i.code} ({i.detail})" for i in health.issues if i.severity == "warn"]
        status = WARN if warns else OK
        return StepResult(self.name, status, f"{len(syms)} symbols valid through {last.date()}",
                          data=data, reasons=warns)
