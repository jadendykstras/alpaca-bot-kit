"""Things to compare the strategy against.

  * buy_and_hold (in backtest.py): BTC alone, or the same coins always fully invested.
  * morning_kit_trend_core: the trend core from crypto_bot_kit (built 1 Dec 2026),
    re-implemented from its default config so both strategies run on the same real data
    and the same Alpaca costs: BTC + ETH, sign of the 14/28/56/112-day returns, enter at
    3 of 4 up (scheduled every 5 days), exit at 2 of 4 or fewer (any day), sized to a
    30% portfolio volatility target. Its funding-rate filter (which only ever shrinks
    positions) is left out: it needs perpetual-futures data.
  * random_timing_runs: the same coins and the same amount of time in the market, but
    with the timing scrambled. If the real strategy does not beat most of these, its
    timing adds nothing and its returns come from simply owning crypto some of the time.
"""

from __future__ import annotations

import math

import numpy as np
import pandas as pd

from .backtest import run_backtest
from .config import Config, with_overrides
from .data import Panel
from .portfolio import target_weights


def morning_kit_trend_core(panel: Panel, cfg: Config, symbols=("BTC", "ETH"),
                           lookbacks=(14, 28, 56, 112), entry=0.5, exit_=0.0, rebalance_days=5,
                           target_vol=0.30, halflife=20, cov_lookback=60, max_w=0.6,
                           max_gross=1.0, min_trade=0.02) -> pd.DataFrame:
    """Target weights (NaN = hold) for the morning kit's trend core."""
    syms = [s for s in symbols if s in panel.symbols]
    close = panel.close[syms]
    votes = [np.sign(close / close.shift(lb) - 1.0) for lb in lookbacks]
    score = sum(votes) / len(votes)
    score = score.where(sum(v.notna() for v in votes) == len(votes))
    dates = panel.dates
    sched = np.zeros(len(dates), dtype=bool)
    sched[::rebalance_days] = True
    pos = pd.DataFrame(0.0, index=dates, columns=syms)
    for s in syms:
        p, out = 0, np.zeros(len(dates))
        sc = score[s].to_numpy()
        for i, v in enumerate(sc):
            if np.isnan(v):
                p = 0
            else:
                if p == 1 and v <= exit_:
                    p = 0
                if p == 0 and v >= entry and sched[i]:
                    p = 1
            out[i] = p
        pos[s] = out
    rets = np.log(close).diff()
    lam = 1 - math.log(2) / halflife
    ewvol = np.sqrt((rets ** 2).ewm(alpha=1 - lam, adjust=False).mean() * 365.0)
    raw = (pos / ewvol).replace([np.inf, -np.inf], np.nan).fillna(0.0)
    tg = pd.DataFrame(np.nan, index=dates, columns=panel.symbols)
    vals = rets.to_numpy()
    for i in range(len(dates)):
        exits = [j for j, s in enumerate(syms) if pos[s].iat[i] == 0]
        if sched[i] and i >= cov_lookback:
            w = raw.iloc[i].to_numpy()
            win = vals[i - cov_lookback + 1: i + 1]
            if np.any(w) and not np.isnan(win).any():
                cov = np.cov(win, rowvar=False) * 365.0
                pv = math.sqrt(max(float(w @ cov @ w), 0.0))
                if pv > 0:
                    w = np.clip(w * target_vol / pv, -max_w, max_w)
                    g = np.abs(w).sum()
                    if g > max_gross:
                        w = w * max_gross / g
            tg.loc[dates[i], :] = 0.0
            tg.loc[dates[i], syms] = w
        elif exits:
            for j in exits:
                tg.iat[i, tg.columns.get_loc(syms[j])] = 0.0
    return tg


def run_morning_kit(panel: Panel, cfg: Config, start=None, end=None):
    tg = morning_kit_trend_core(panel, cfg)
    c = with_overrides(cfg, {"rebalance": {"band_abs": 0.02, "band_rel": 0.0, "min_weight": 0.0}})
    return run_backtest(panel, tg, c, start=start, end=end)


def random_timing_runs(scores: pd.DataFrame, panel: Panel, cfg: Config, n_runs: int = 200,
                       seed: int = 7, start=None, end=None) -> list:
    """Backtests where each coin's score series is circularly shifted by a random amount
    within its own trading history. Keeps how often and how strongly each coin is held,
    destroys when it is held."""
    rng = np.random.default_rng(seed)
    first_valid = {c: scores[c].ne(0).idxmax() if scores[c].ne(0).any() else None for c in scores.columns}
    out = []
    for _ in range(n_runs):
        sh = scores.copy()
        for c in scores.columns:
            fv = first_valid[c]
            if fv is None:
                continue
            seg = sh.loc[fv:, c].to_numpy()
            if len(seg) > 30:
                k = int(rng.integers(30, len(seg) - 1))
                sh.loc[fv:, c] = np.roll(seg, k)
        w = target_weights(sh, panel, cfg)
        out.append(run_backtest(panel, w, cfg, start=start, end=end))
    return out
