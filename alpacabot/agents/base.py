"""Shared types for the step agents.

Every agent owns exactly one step. The Python code does the math; the LLM agent
that owns the step reads the StepResult, checks it against its rules, explains
it in plain language, and can veto the cycle (see orchestrator.VETO_FILE).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import pandas as pd

OK, WARN, HALT = "ok", "warn", "halt"


@dataclass
class StepResult:
    step: str
    status: str
    summary: str
    data: dict = field(default_factory=dict)
    reasons: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {"step": self.step, "status": self.status, "summary": self.summary,
                "data": self.data, "reasons": self.reasons}


@dataclass
class Cycle:
    """Everything one run of the pipeline shares between steps."""

    cfg: dict
    kind: str  # "plan" (after the close) or "submit" (after the open)
    as_of: pd.Timestamp
    cycle_id: str
    broker: Any
    book: dict
    bars: dict | None = None
    feat: Any = None
    t: int | None = None
    latest_prices: dict | None = None
    results: dict[str, StepResult] = field(default_factory=dict)
    pending_book: dict | None = None

    def get(self, step: str) -> StepResult | None:
        return self.results.get(step)

    @property
    def halted(self) -> bool:
        return any(r.status == HALT for r in self.results.values())


class Agent:
    name = "agent"

    def run(self, cyc: Cycle) -> StepResult:  # pragma: no cover
        raise NotImplementedError
