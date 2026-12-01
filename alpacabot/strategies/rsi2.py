"""Satellite sleeve (experimental, off by default): Connors RSI(2) pullback.

Long-only on broad index ETFs (default SPY, QQQ):
  entry : close > 200-day SMA and RSI(2) <= 5, regime not risk_off, slot free
  exit  : close > 5-day SMA, or held max_hold_days, or close <= entry - 3 x ATR(14)
Decisions are made on the close; orders fill at the next open.

Evidence is mixed out of sample (see curriculum M6), so this sleeve stays off
until it beats a random-entry baseline on data it was not tuned on.
"""

from __future__ import annotations

import math

from ..features import Features


def new_state() -> dict:
    return {"open": {}}  # sym -> {signal_date, entry_price, atr_at_signal, days_held}


def step(feat: Features, t: int, state: dict, regime: dict, cfg: dict) -> tuple[dict[str, float], list[dict]]:
    """Advance the sleeve one day. Returns target weights and a list of events.

    `state` is mutated: entries are added on signal, removed on exit. The caller
    fills `entry_price` once the order is executed.
    """
    r = cfg["strategies"]["rsi2"]
    slot_w = r["allocation"] / r["max_positions"]
    date = str(feat.dates[t].date())
    events: list[dict] = []
    targets: dict[str, float] = {}

    # 1) manage open positions
    for s in list(state["open"]):
        pos = state["open"][s]
        pos["days_held"] += 1
        px = float(feat.close[s].iloc[t])
        exit_sma = float(feat.rsi_exit_sma[s].iloc[t])
        entry = pos.get("entry_price") or pos["signal_price"]
        stop = entry - r["disaster_atr_mult"] * pos["atr_at_signal"]
        reason = None
        if px <= stop:
            reason = f"disaster stop: close {px:.2f} <= {stop:.2f}"
        elif not math.isnan(exit_sma) and px > exit_sma:
            reason = f"exit: close {px:.2f} > {r['exit_sma']}-day SMA {exit_sma:.2f}"
        elif pos["days_held"] >= r["max_hold_days"]:
            reason = f"time stop: held {pos['days_held']} days"
        if reason:
            events.append({"date": date, "symbol": s, "action": "exit", "reason": reason})
            del state["open"][s]
            targets[s] = 0.0
        else:
            targets[s] = slot_w * pos.get("size_mult", 1.0)

    # 2) look for new entries
    mult = regime.get("satellite_mult", 0.0)
    for s in r["symbols"]:
        if s in state["open"] or s in targets:
            continue
        if len(state["open"]) >= r["max_positions"]:
            break
        px = float(feat.close[s].iloc[t])
        sma = float(feat.rsi_trend_sma[s].iloc[t])
        rv = float(feat.rsi2[s].iloc[t])
        atr = float(feat.atr[s].iloc[t])
        if any(math.isnan(v) for v in (sma, rv, atr)):
            continue
        if px > sma and rv <= r["entry_rsi"]:
            if mult <= 0:
                events.append({"date": date, "symbol": s, "action": "skip",
                               "reason": f"RSI(2)={rv:.1f} signal ignored: regime {regime.get('label')}"})
                continue
            state["open"][s] = {"signal_date": date, "signal_price": px, "entry_price": None,
                                "atr_at_signal": atr, "days_held": 0, "size_mult": mult}
            targets[s] = slot_w * mult
            events.append({"date": date, "symbol": s, "action": "entry",
                           "reason": f"close {px:.2f} > {r['trend_sma']}-day SMA {sma:.2f} and RSI(2)={rv:.1f} <= {r['entry_rsi']}"})
    return targets, events
