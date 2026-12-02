"""Risk manager: the part of the bot that is allowed to say no.

Hard rules (no agent can override these from inside a run):
  * KILL SWITCH. If equity falls kill_switch_drawdown (30%) below its peak, or if the
    file state/KILL_SWITCH exists, the bot sells everything and places no buys until a
    human deletes that file. Creating the file by hand is the emergency stop.
  * DAILY LOSS HALT. After a 6% drop in equity within one UTC day, no new buys that day.
  * STALE OR ODD DATA. If the newest daily bar is missing or too old, no buys. If a coin's
    last bar moved more than 60% in a day, no buys of that coin (likely a bad print).
  * SIZE LIMITS. No margin (total exposure <= 100%), no order above max_order_usd, no
    more than max_daily_turnover of equity traded per run.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from .config import RiskConfig


@dataclass
class RiskState:
    peak_equity: float = 0.0
    day: str = ""
    day_start_equity: float = 0.0
    kill_reason: str = ""
    history: list = field(default_factory=list)   # last few (time, equity) points


@dataclass
class RiskVerdict:
    buys_allowed: bool
    flatten: bool
    blocked_buys: dict[str, str]      # symbol -> reason
    notes: list[str]
    drawdown: float
    day_change: float

    def to_dict(self) -> dict:
        return asdict(self)


class RiskManager:
    def __init__(self, cfg: RiskConfig, state_dir: str | Path):
        self.cfg = cfg
        self.dir = Path(state_dir)
        self.dir.mkdir(parents=True, exist_ok=True)
        self.path = self.dir / "risk_state.json"
        self.kill_file = self.dir / "KILL_SWITCH"
        self.state = self._load()

    def _load(self) -> RiskState:
        if self.path.exists():
            return RiskState(**json.loads(self.path.read_text()))
        return RiskState()

    def save(self) -> None:
        self.path.write_text(json.dumps(asdict(self.state), indent=2))

    @property
    def killed(self) -> bool:
        return self.kill_file.exists()

    def trip(self, reason: str, now: datetime) -> None:
        self.kill_file.write_text(json.dumps({"tripped_at": now.isoformat(), "reason": reason}, indent=2)
                                  + "\nDelete this file (human only) to let the bot buy again.\n")
        self.state.kill_reason = reason

    def update_equity(self, equity: float, now: datetime) -> tuple[float, float]:
        """Track peak and start-of-day equity. Returns (drawdown, change since day start)."""
        st = self.state
        day = now.astimezone(timezone.utc).date().isoformat()
        if st.day != day or st.day_start_equity <= 0:
            st.day, st.day_start_equity = day, equity
        st.peak_equity = max(st.peak_equity, equity)
        st.history = (st.history + [[now.isoformat(), equity]])[-60:]
        dd = equity / st.peak_equity - 1.0 if st.peak_equity > 0 else 0.0
        chg = equity / st.day_start_equity - 1.0 if st.day_start_equity > 0 else 0.0
        return dd, chg

    def check(self, equity: float, now: datetime, last_bar: pd.Timestamp | None,
              expected_bar: pd.Timestamp, last_returns: dict[str, float]) -> RiskVerdict:
        c = self.cfg
        notes: list[str] = []
        dd, chg = self.update_equity(equity, now)
        if dd <= -c.kill_switch_drawdown and not self.killed:
            self.trip(f"drawdown {dd:.1%} reached the {c.kill_switch_drawdown:.0%} limit", now)
            notes.append(f"KILL SWITCH TRIPPED: drawdown {dd:.1%} from peak ${self.state.peak_equity:,.2f}")
        flatten = self.killed
        if flatten:
            notes.append("Kill switch is active (state/KILL_SWITCH exists): selling everything, no buys.")
        buys_ok = not flatten
        if chg <= -c.daily_loss_halt:
            buys_ok = False
            notes.append(f"Daily loss halt: equity {chg:.1%} since the start of the UTC day.")
        if last_bar is None or last_bar < expected_bar:
            buys_ok = False
            notes.append(f"Stale data: newest bar {last_bar.date() if last_bar is not None else 'none'}, "
                         f"expected {expected_bar.date()}. No buys.")
        else:
            age_h = (now - (last_bar + pd.Timedelta(days=1)).tz_localize("UTC").to_pydatetime()).total_seconds() / 3600
            if age_h > c.stale_data_hours:
                buys_ok = False
                notes.append(f"Stale data: newest bar closed {age_h:.0f}h ago. No buys.")
        blocked = {s: f"last daily move {r:+.0%} looks like a bad print" for s, r in last_returns.items()
                   if np.isfinite(r) and abs(r) > c.max_single_day_move}
        self.save()
        return RiskVerdict(buys_allowed=buys_ok, flatten=flatten, blocked_buys=blocked, notes=notes,
                           drawdown=dd, day_change=chg)
