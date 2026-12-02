"""The bots written down in daytrade_track/IDEAS.md: U2 (opening range breakout), N1 (overnight drift),
N2 (Asia reaction). Each returns one row per trade. Long only, one trade per symbol per day or night.

Signals use completed 1-minute bars; entries fill at the next bar's open; a bar that touches the stop exits at the
stop (or at its open if it opened below the stop); a stop touched on the entry bar counts as hit (worse case).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

RTH_COST, NIGHT_COST, SELL_FEE = 0.0002, 0.0005, 0.00003
SESSION_OPEN = 9 * 60 + 30
CLOSE_EXIT = 385          # 15:55, minutes after 9:30
LAST_ENTRY = 330          # 15:00
NIGHT_START = 20 * 60     # 20:00 New York time
NIGHT_LEN = 8 * 60        # to 04:00
COLS = ["date", "symbol", "entry", "exit", "gross", "net", "reason"]


def net_return(entry: float, exit_: float, cost: float) -> float:
    return exit_ * (1 - cost - SELL_FEE) / (entry * (1 + cost)) - 1


def _minutes(idx: pd.DatetimeIndex) -> np.ndarray:
    return np.asarray(idx.hour * 60 + idx.minute)


# ------------------------------------------------------------------ U2: opening range breakout
def orb_trades(df: pd.DataFrame, symbol: str, range_min: int = 30, stop: str = "low",
               cost_mult: float = 1.0) -> pd.DataFrame:
    cost = RTH_COST * cost_mult
    m_all = _minutes(df.index) - SESSION_OPEN
    days = df.index.tz_localize(None).normalize()
    out = []
    for day, pos in pd.Series(np.arange(len(df)), index=days).groupby(level=0):
        ix = pos.to_numpy()
        m = m_all[ix]
        o, h, l, c = (df[k].to_numpy()[ix] for k in ("open", "high", "low", "close"))
        rng = m < range_min
        if rng.sum() < range_min * 0.8:
            continue
        hi, lo = h[rng].max(), l[rng].min()
        stop_px = lo if stop == "low" else (hi + lo) / 2
        sig = np.where((m >= range_min) & (m < LAST_ENTRY) & (c > hi))[0]
        if len(sig) == 0 or sig[0] + 1 >= len(m) or m[sig[0] + 1] >= CLOSE_EXIT:
            continue
        e = sig[0] + 1
        entry = o[e]
        if entry <= stop_px:
            continue
        exit_, reason = c[-1], "close"
        for j in range(e, len(m)):
            if m[j] >= CLOSE_EXIT:
                exit_, reason = o[j], "close"
                break
            if l[j] <= stop_px:
                exit_, reason = (stop_px if j == e else min(o[j], stop_px)), "stop"
                break
        out.append((day, symbol, entry, exit_, exit_ / entry - 1, net_return(entry, exit_, cost), reason))
    return pd.DataFrame(out, columns=COLS)


# ------------------------------------------------------------------ overnight helpers
def nights(df: pd.DataFrame):
    """Yield (night date, minutes since 20:00, open, close) for each overnight session (20:00-04:00 New York)."""
    naive = df.index.tz_localize(None)
    nm = (_minutes(df.index) - NIGHT_START) % 1440
    keep = nm < NIGHT_LEN
    key = (naive - pd.Timedelta(hours=20)).normalize()
    o, c = df["open"].to_numpy(), df["close"].to_numpy()
    for day, pos in pd.Series(np.arange(len(df))[keep], index=key[keep]).groupby(level=0):
        ix = pos.to_numpy()
        order = np.argsort(nm[ix], kind="stable")
        ix = ix[order]
        yield day, nm[ix], o[ix], c[ix]


def _first_at_or_after(nm, t):
    k = np.where(nm >= t)[0]
    return int(k[0]) if len(k) else None


def _last_before(nm, t):
    k = np.where(nm < t)[0]
    return int(k[-1]) if len(k) else None


# ------------------------------------------------------------------ N1: overnight drift
def drift_trades(df: pd.DataFrame, symbol: str, entry_min: int = 0, exit_min: int = 475,
                 cost_mult: float = 1.0) -> pd.DataFrame:
    cost = NIGHT_COST * cost_mult
    out = []
    for day, nm, o, c in nights(df):
        a, b = _first_at_or_after(nm, entry_min), _last_before(nm, exit_min)
        if a is None or b is None or b <= a:
            continue
        out.append((day, symbol, o[a], c[b], c[b] / o[a] - 1, net_return(o[a], c[b], cost), "time"))
    return pd.DataFrame(out, columns=COLS)


# ------------------------------------------------------------------ N2: Asia reaction
def asia_trades(df: pd.DataFrame, symbol: str, threshold: float = 0.002, window_end: int = 120,
                cost_mult: float = 1.0) -> pd.DataFrame:
    cost = NIGHT_COST * cost_mult
    out = []
    for day, nm, o, c in nights(df):
        s0, s1 = _first_at_or_after(nm, 0), _last_before(nm, window_end)
        if s0 is None or s1 is None or s1 < s0 or nm[s0] >= window_end:
            continue
        if c[s1] / o[s0] - 1 < threshold:
            continue
        a, b = _first_at_or_after(nm, window_end), _last_before(nm, 475)
        if a is None or b is None or b <= a:
            continue
        out.append((day, symbol, o[a], c[b], c[b] / o[a] - 1, net_return(o[a], c[b], cost), "time"))
    return pd.DataFrame(out, columns=COLS)
