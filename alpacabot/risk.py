"""Risk layer. Overrides every signal. Pure functions + a small kill-switch file.

Order of checks (each can only reduce risk, never add it):
  1. kill switch active            -> flatten everything, halt
  2. drawdown >= drawdown_kill      -> trip kill switch, flatten, halt
  3. data unhealthy / daily loss    -> no new risk (targets can only shrink)
  4. combine sleeves, long-only
  5. per-symbol cap, group caps, gross cap
  6. portfolio volatility target (scale down only)
  7. drawdown throttle multiplier
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from .config import symbol_group


# ------------------------------------------------------------------ kill switch
def kill_switch_path(cfg: dict) -> Path:
    return Path(cfg["paths"]["state_dir"]) / "kill_switch.json"


def kill_switch_active(cfg: dict) -> bool:
    p = kill_switch_path(cfg)
    if not p.exists():
        return False
    return bool(json.loads(p.read_text()).get("active", False))


def trip_kill_switch(cfg: dict, reason: str) -> None:
    p = kill_switch_path(cfg)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps({"active": True, "reason": reason,
                             "tripped_at": datetime.now(timezone.utc).isoformat(),
                             "note": "Only a human may reset this (set active=false and commit)."},
                            indent=2))


# ------------------------------------------------------------------- core logic
def portfolio_vol(weights: dict[str, float], returns: pd.DataFrame) -> float:
    syms = [s for s, w in weights.items() if w != 0]
    if not syms:
        return 0.0
    r = returns[syms].dropna()
    if len(r) < 20:
        return float("nan")
    cov = np.cov(r.values, rowvar=False) * 252
    w = np.array([weights[s] for s in syms])
    return float(np.sqrt(max(w @ np.atleast_2d(cov) @ w, 0.0)))


def apply(sleeves: dict[str, dict[str, float]], current: dict[str, float], *,
          equity: float, peak_equity: float, day_pnl_frac: float, data_ok: bool,
          recent_returns: pd.DataFrame, cfg: dict, kill_active: bool = False) -> dict:
    """Turn per-sleeve target weights into approved total weights.

    sleeves : {"trend_core": {sym: w}, "rsi2": {sym: w}, ...} (fractions of equity)
    current : current weights {sym: w}
    Returns a dict with approved weights, flags and human-readable adjustments.
    """
    r = cfg["risk"]
    adjustments: list[str] = []
    flags: dict[str, object] = {"halt": False, "flatten": False, "no_new_risk": False, "trip_kill": False}

    dd = 0.0 if peak_equity <= 0 else max(0.0, 1 - equity / peak_equity)
    flags["drawdown"] = round(dd, 4)

    if kill_active:
        flags.update(halt=True, flatten=True)
        adjustments.append("kill switch is active: flatten and wait for a human reset")
        return {"weights": {s: 0.0 for s in set(current) | _all(sleeves)}, "flags": flags,
                "adjustments": adjustments, "by_sleeve": {}}
    if dd >= r["drawdown_kill"]:
        flags.update(halt=True, flatten=True, trip_kill=True)
        adjustments.append(f"drawdown {dd:.1%} >= kill level {r['drawdown_kill']:.0%}: trip kill switch and flatten")
        return {"weights": {s: 0.0 for s in set(current) | _all(sleeves)}, "flags": flags,
                "adjustments": adjustments, "by_sleeve": {}}

    # 4) combine sleeves; satellites are absolute fractions, core fills the rest
    sat_alloc = sum(cfg["strategies"][k]["allocation"] for k in sleeves
                    if k != "trend_core" and cfg["strategies"].get(k, {}).get("enabled"))
    core_scale = 1.0 - sat_alloc
    by_sleeve = {}
    total: dict[str, float] = {}
    for name, ws in sleeves.items():
        scale = core_scale if name == "trend_core" else 1.0
        by_sleeve[name] = {}
        for s, w in ws.items():
            w = max(0.0, float(w)) * scale  # long-only
            by_sleeve[name][s] = w
            total[s] = total.get(s, 0.0) + w
    if core_scale < 1.0 and "trend_core" in sleeves:
        adjustments.append(f"core sleeve scaled to {core_scale:.0%} to leave room for satellites")

    # 5) caps
    cap = r["max_weight_per_symbol"]
    for s, w in total.items():
        if w > cap + 1e-12:
            adjustments.append(f"{s}: {w:.1%} capped at {cap:.0%}")
            total[s] = cap
    groups = symbol_group(cfg)
    for g, gcap in r["group_caps"].items():
        members = [s for s in total if groups.get(s) == g]
        gsum = sum(total[s] for s in members)
        if gsum > gcap + 1e-12:
            k = gcap / gsum
            for s in members:
                total[s] *= k
            adjustments.append(f"group {g}: {gsum:.1%} scaled to cap {gcap:.0%}")
    gross = sum(total.values())
    if gross > r["max_gross"] + 1e-12:
        k = r["max_gross"] / gross
        total = {s: w * k for s, w in total.items()}
        adjustments.append(f"gross {gross:.1%} scaled to {r['max_gross']:.0%} (no margin)")

    # 6) volatility target (scale down only)
    pv = portfolio_vol(total, recent_returns.tail(r["cov_window"]))
    flags["est_portfolio_vol"] = None if pv != pv else round(pv, 4)
    if pv == pv and pv > r["target_vol"]:
        k = r["target_vol"] / pv
        total = {s: w * k for s, w in total.items()}
        adjustments.append(f"estimated vol {pv:.1%} > target {r['target_vol']:.0%}: scaled by {k:.2f}")

    # 7) drawdown throttle
    if dd >= r["drawdown_throttle"]:
        total = {s: w * r["throttle_mult"] for s, w in total.items()}
        adjustments.append(f"drawdown {dd:.1%} >= {r['drawdown_throttle']:.0%}: risk x{r['throttle_mult']}")

    # 3) no-new-risk conditions: weights may shrink but not grow
    reasons = []
    if not data_ok:
        reasons.append("data unhealthy")
    if day_pnl_frac <= -r["daily_loss_limit"]:
        reasons.append(f"daily loss {day_pnl_frac:.1%} hit limit {r['daily_loss_limit']:.0%}")
    if reasons:
        flags["no_new_risk"] = True
        for s in set(total) | set(current):
            total[s] = min(total.get(s, 0.0), max(0.0, current.get(s, 0.0)))
        adjustments.append("no new risk today: " + "; ".join(reasons))

    for s in current:
        total.setdefault(s, 0.0)
    # Report the per-sleeve view after the same proportional adjustments.
    raw = {s: sum(by_sleeve[n].get(s, 0.0) for n in by_sleeve) for s in total}
    for n in by_sleeve:
        for s in by_sleeve[n]:
            by_sleeve[n][s] = by_sleeve[n][s] * (total[s] / raw[s]) if raw.get(s) else 0.0
    return {"weights": total, "flags": flags, "adjustments": adjustments, "by_sleeve": by_sleeve}


def _all(sleeves: dict[str, dict[str, float]]) -> set[str]:
    out: set[str] = set()
    for ws in sleeves.values():
        out |= set(ws)
    return out
