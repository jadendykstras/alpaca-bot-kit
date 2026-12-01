"""Core sleeve: multi-asset ETF trend following (time-series momentum).

For each ETF in the universe:
  score  = share of lookbacks (default 3, 6, 12 months) with a positive return,
           set to 0 if the price is below its trend SMA (default 200 days)
  weight = score * inverse-volatility weight, where the inverse-volatility
           weights across the whole universe sum to 1

So all-trends-up means fully invested in a risk-balanced mix; weak or negative
trends leave that slice in cash. The risk agent then applies caps and the
portfolio volatility target. Long-only, no leverage.

Evidence: time-series momentum across asset classes (Moskowitz, Ooi & Pedersen
2012; Hurst, Ooi & Pedersen 2017) and moving-average timing across asset classes
(Faber 2007/2013). Treat all parameters as priors; the curriculum gates decide.
"""

from __future__ import annotations

import math

import numpy as np
import pandas as pd

from ..features import Features


def is_rebalance_day(dates: pd.DatetimeIndex, t: int, freq: str) -> bool:
    """Last trading day of the week (or month), judged from the calendar only.

    Uses the next weekday's date (not the next bar) so the decision never needs
    future data: if tomorrow is in a new week/month, today is the last day.
    """
    d = dates[t]
    nxt = d + pd.offsets.BDay(1)
    if freq == "weekly":
        return tuple(nxt.isocalendar()[:2]) != tuple(d.isocalendar()[:2])
    return nxt.month != d.month


def targets(feat: Features, t: int, cfg: dict) -> tuple[dict[str, float], dict[str, dict]]:
    tc = cfg["strategies"]["trend_core"]
    syms = cfg["universe"]["core"]
    details: dict[str, dict] = {}
    scores, inv_vol = {}, {}
    for s in syms:
        rets = {k: float(feat.lb_ret[k][s].iloc[t]) for k in tc["lookbacks"]}
        vol = float(feat.vol[s].iloc[t])
        px = float(feat.close[s].iloc[t])
        sma = float(feat.trend_sma[s].iloc[t]) if feat.trend_sma is not None else float("nan")
        ready = all(not math.isnan(v) for v in rets.values()) and not math.isnan(vol) and vol > 0
        if feat.trend_sma is not None:
            ready = ready and not math.isnan(sma)
        if not ready:
            details[s] = {"score": 0.0, "reason": "warm-up: not enough history"}
            scores[s], inv_vol[s] = 0.0, 0.0
            continue
        score = float(np.mean([1.0 if r > 0 else 0.0 for r in rets.values()]))
        below = feat.trend_sma is not None and px < sma
        if below:
            score = 0.0
        scores[s], inv_vol[s] = score, 1.0 / vol
        details[s] = {
            "score": round(score, 4),
            "lookback_returns": {str(k): round(v, 4) for k, v in rets.items()},
            "vol": round(vol, 4),
            "price": round(px, 4),
            "trend_sma": None if math.isnan(sma) else round(sma, 4),
            "reason": ("below trend SMA -> flat" if below else
                       f"{int(round(score * len(rets)))}/{len(rets)} lookbacks positive"),
        }
    total_iv = sum(inv_vol.values())
    weights = {}
    for s in syms:
        base = inv_vol[s] / total_iv if total_iv > 0 else 0.0
        weights[s] = scores[s] * base
        details[s]["base_weight"] = round(base, 4)
        details[s]["weight"] = round(weights[s], 4)
    return weights, details
