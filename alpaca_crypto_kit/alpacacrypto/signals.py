"""The two trend engines and the combined trend score.

ENGINE 1, BREAKOUT (Zarattini, Pagani & Barbon 2025). For each lookback n
(5, 10, 20, 30, 60, 90, 150, 250, 360 days), one model:
  * ENTER long when today's close is the highest close of the last n days.
  * TRAILING STOP = the higher of yesterday's stop and today's channel midpoint,
    where midpoint = (highest close + lowest close over the same n days) / 2.
  * EXIT when the close falls below the stop.
The breakout score is the average of the nine 0/1 models (steps of 1/9).

ENGINE 2, MOMENTUM VOTE (the trend core of crypto_bot_kit). Each of the 14, 28, 56 and
112-day returns votes +1 if positive, -1 if negative. Go long when the average vote is
at least +0.5 (3 of 4 up); stay long until it falls to 0 or below (2 of 4 or fewer up).

COMBINED SCORE = breakout_share x breakout + (1 - breakout_share) x momentum, 0..1.

Everything at day t uses closes up to and including day t only. The decision made at
the close of day t is traded on day t+1 (see backtest.py), so there is no look-ahead.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from .data import Panel


def donchian_model(close: np.ndarray, tradable: np.ndarray, n: int) -> tuple[np.ndarray, np.ndarray]:
    """One breakout model. Returns (position 0/1, stop level or NaN) for every day.

    close: valuation closes (NaN before listing, carried through halts).
    tradable: True when the coin actually traded that day. On non-trading days the
    model keeps its state and does not update (no new information arrived).
    """
    s = pd.Series(close)
    hi = s.rolling(n, min_periods=n).max().to_numpy()
    lo = s.rolling(n, min_periods=n).min().to_numpy()
    T = len(close)
    pos = np.zeros(T)
    stops = np.full(T, np.nan)
    inpos, stop = False, np.nan
    for t in range(T):
        if np.isnan(hi[t]):
            inpos, stop = False, np.nan
            continue
        if tradable[t]:
            mid = 0.5 * (hi[t] + lo[t])
            if inpos:
                stop = max(stop, mid)
                if close[t] < stop:
                    inpos, stop = False, np.nan
            elif close[t] >= hi[t]:
                inpos, stop = True, mid
        if inpos:
            pos[t] = 1.0
            stops[t] = stop
    return pos, stops


def model_positions(panel: Panel, lookbacks: list[int]) -> dict[int, pd.DataFrame]:
    """{lookback: DataFrame of 0/1 positions} for every coin."""
    out: dict[int, pd.DataFrame] = {}
    for n in lookbacks:
        cols = {}
        for sym in panel.symbols:
            p, _ = donchian_model(panel.close[sym].to_numpy(float), panel.tradable[sym].to_numpy(bool), int(n))
            cols[sym] = p
        out[int(n)] = pd.DataFrame(cols, index=panel.dates)
    return out


def ensemble(models: dict[int, pd.DataFrame], lookbacks: list[int] | None = None) -> pd.DataFrame:
    """Equal-weight average of the chosen models: a 0..1 trend score per coin per day."""
    keys = lookbacks if lookbacks is not None else sorted(models)
    frames = [models[int(n)] for n in keys]
    return sum(frames) / float(len(frames))


def signal_snapshot(panel: Panel, cfg, day: pd.Timestamp | None = None) -> list[dict]:
    """Agent-readable explanation of both engines for every coin on one day (default: last).

    For each coin: the combined score, how many breakout models are long (with each
    model's trailing stop, i.e. the close that would switch it off), and the momentum
    vote (each horizon's return and the engine's state).
    """
    s = cfg.signal
    day = panel.dates[-1] if day is None else pd.Timestamp(day)
    i = panel.dates.get_loc(day)
    out = []
    for sym in panel.symbols:
        c = panel.close[sym].to_numpy(float)[: i + 1]
        tr = panel.tradable[sym].to_numpy(bool)[: i + 1]
        models, longs = {}, 0
        for n in s.lookbacks:
            p, st = donchian_model(c, tr, int(n))
            if p[-1] > 0:
                longs += 1
                models[f"{n}d"] = {"state": "long", "stop": float(st[-1])}
            else:
                models[f"{n}d"] = {"state": "flat"}
        breakout = longs / len(s.lookbacks)
        mstate = float(momentum_state(c, tr, s.momentum_lookbacks, s.momentum_entry, s.momentum_exit)[-1])
        rets = {f"{n}d": (float(c[-1] / c[-1 - int(n)] - 1.0) if len(c) > int(n) and np.isfinite(c[-1 - int(n)]) else None)
                for n in s.momentum_lookbacks}
        score = s.breakout_share * breakout + (1.0 - s.breakout_share) * mstate
        out.append({
            "symbol": sym, "date": str(day.date()), "close": float(c[-1]) if np.isfinite(c[-1]) else None,
            "score": round(score, 4),
            "breakout": {"models_long": f"{longs}/{len(s.lookbacks)}", "score": round(breakout, 4), "models": models},
            "momentum": {"state": "long" if mstate > 0 else "flat", "returns": rets},
        })
    return out


def momentum_state(close: np.ndarray, tradable: np.ndarray, lookbacks: list[int],
                   entry: float = 0.5, exit_: float = 0.0) -> np.ndarray:
    """Engine 2 for one coin: 0/1 long state with hysteresis (enter >= entry, exit <= exit_)."""
    s = pd.Series(close)
    votes = [np.sign(s / s.shift(int(n)) - 1.0).to_numpy() for n in lookbacks]
    stack = np.vstack(votes)
    valid = ~np.isnan(stack).any(axis=0)
    score = np.where(valid, np.nanmean(np.where(np.isnan(stack), 0.0, stack), axis=0), np.nan)
    out = np.zeros(len(close))
    pos = 0
    for t in range(len(close)):
        v = score[t]
        if np.isnan(v):
            pos = 0
        elif tradable[t]:
            if pos == 1 and v <= exit_:
                pos = 0
            elif pos == 0 and v >= entry:
                pos = 1
        out[t] = pos
    return out


def momentum_positions(panel: Panel, lookbacks: list[int], entry: float = 0.5, exit_: float = 0.0) -> pd.DataFrame:
    cols = {sym: momentum_state(panel.close[sym].to_numpy(float), panel.tradable[sym].to_numpy(bool),
                                lookbacks, entry, exit_) for sym in panel.symbols}
    return pd.DataFrame(cols, index=panel.dates)


def combined_scores(panel: Panel, cfg, models: dict[int, pd.DataFrame] | None = None,
                    momentum: pd.DataFrame | None = None) -> pd.DataFrame:
    """The trend score (0..1) per coin per day that sizing uses."""
    s = cfg.signal
    if models is None:
        models = model_positions(panel, s.lookbacks)
    breakout = ensemble(models, s.lookbacks)
    if s.breakout_share >= 1.0:
        return breakout
    if momentum is None:
        momentum = momentum_positions(panel, s.momentum_lookbacks, s.momentum_entry, s.momentum_exit)
    return s.breakout_share * breakout + (1.0 - s.breakout_share) * momentum
