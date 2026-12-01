"""Satellite sleeve (experimental, off by default, backtest-only in v0.1):
market intraday momentum on SPY.

Gao, Han, Li & Zhou (JFE 2018) found that SPY's return from the prior close to
10:00 ET predicts the return over the last half hour (1993-2013). Baltussen, Da,
Lammers & Martens (2021) report the pattern across many markets and link it to
hedging flows.

Rule (long-only by default):
  at 15:30 ET, if r_first = p_10:00 / prev_close - 1 is positive AND |r_first|
  is above its trailing median (prior `median_window` days), buy; exit at the
  close. Otherwise stay flat.

Why it suits Alpaca's free data plan: the 10:00 bar is hours old at 15:30, so
historical SIP minute bars can be queried for it (the free plan only blocks the
most recent 15 minutes), and SPY's IEX quote is close to the national best quote
for the entry itself.
"""

from __future__ import annotations

import numpy as np
import pandas as pd


def session_table_from_minutes(minutes: pd.DataFrame, first_time: str = "10:00",
                               entry_time: str = "15:30") -> pd.DataFrame:
    """Build the per-day table from 1-minute bars indexed by ET timestamps.

    p_first = close of the bar ending at first_time, p_entry = close of the bar
    ending at entry_time, p_exit = last regular-session close (<= 16:00).
    """
    m = minutes.copy()
    if m.index.tz is not None:
        m.index = m.index.tz_convert("America/New_York").tz_localize(None)
    m = m.between_time("09:30", "15:59")
    rows = {}
    for day, g in m.groupby(m.index.normalize()):
        t_first = g.index[g.index.strftime("%H:%M") < first_time]
        t_entry = g.index[g.index.strftime("%H:%M") < entry_time]
        if len(t_first) == 0 or len(t_entry) == 0:
            continue
        rows[day] = {"p_first": g.loc[t_first[-1], "close"],
                     "p_entry": g.loc[t_entry[-1], "close"],
                     "p_exit": g["close"].iloc[-1]}
    tab = pd.DataFrame.from_dict(rows, orient="index").sort_index()
    daily_close = m["close"].groupby(m.index.normalize()).last()
    tab["prev_close"] = daily_close.shift(1).reindex(tab.index)
    return tab.dropna()


def signals(tab: pd.DataFrame, cfg: dict) -> pd.Series:
    """Position for each day (+1 long, -1 short, 0 flat). Causal: the median uses
    prior days only and r_first is known at 10:00, before the 15:30 entry."""
    im = cfg["strategies"]["intraday_momentum"]
    r_first = tab["p_first"] / tab["prev_close"] - 1
    thresh = r_first.abs().rolling(im["median_window"], min_periods=im["median_window"]).median().shift(1)
    pos = pd.Series(0.0, index=tab.index)
    pos[(r_first > thresh) & thresh.notna()] = 1.0
    if im["allow_short"]:
        pos[(r_first < -thresh) & thresh.notna()] = -1.0
    return pos


def backtest(tab: pd.DataFrame, cfg: dict, cost_mult: float = 1.0) -> pd.DataFrame:
    """Daily returns of the sleeve (as a fraction of sleeve capital)."""
    pos = signals(tab, cfg)
    gross = pos * (tab["p_exit"] / tab["p_entry"] - 1)
    slip = 2 * cfg["costs"]["slippage_bps"] * cost_mult / 1e4  # in and out
    fees = cfg["costs"]["sec_fee_per_million"] / 1e6 * cost_mult  # sell side, approx
    net = gross - pos.abs() * (slip + fees)
    return pd.DataFrame({"position": pos, "gross": gross, "net": net})


def summary(bt: pd.DataFrame) -> dict:
    act = bt[bt["position"] != 0]
    active = act["net"]
    n = len(active)
    mean = float(active.mean()) if n else 0.0
    sd = float(active.std(ddof=1)) if n > 1 else 0.0
    t = mean / (sd / np.sqrt(n)) if sd > 0 else 0.0
    return {"signal_days": n, "mean_net_per_trade": mean, "t_stat": float(t),
            "mean_gross_per_trade": float(act["gross"].mean()) if n else 0.0,
            "hit_rate": float((active > 0).mean()) if n else 0.0,
            "total_net_return": float((1 + bt["net"]).prod() - 1)}
