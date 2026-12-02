"""The two crypto ideas written down in IDEAS.md before testing, as a weekly weight-based backtest.

Decision at the close of a rebalance day (Sunday, UTC bars), trade at the next open. Weights are fractions of
equity; the rest is cash. Between rebalances weights drift with prices (no trades). Costs are charged on every
weight change. A held coin whose bar is missing is treated as sold at its last close; it can't be bought until its
data returns. Nothing is forward-filled.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from .breakout import BTC, align

ETH = "ETH/USD"
REBALANCE_WEEKDAY = 6  # Sunday
FEE, SLIPPAGE = 0.0025, 0.0005


@dataclass(frozen=True)
class TrendParams:  # idea A
    lookback: int = 28
    target_vol: float = 0.40
    vol_window: int = 30
    coins: tuple = (BTC, ETH)


@dataclass(frozen=True)
class MomentumParams:  # idea B
    lookback: int = 28
    top_n: int = 2


@dataclass
class WeightResult:
    returns: pd.Series
    exposure: pd.Series
    turnover: pd.Series   # sum of |weight change| on each day
    weights: pd.DataFrame  # held weights at each close


def panel(bars: dict[str, pd.DataFrame]) -> tuple[pd.DataFrame, pd.DataFrame]:
    data = align(bars)
    return (pd.DataFrame({s: d["open"] for s, d in data.items()}),
            pd.DataFrame({s: d["close"] for s, d in data.items()}))


def _rebalance_rows(index: pd.DatetimeIndex, ready: pd.Series) -> np.ndarray:
    return (index.day_of_week == REBALANCE_WEEKDAY) & ready.to_numpy()


def targets_trend(C: pd.DataFrame, p: TrendParams = TrendParams()) -> pd.DataFrame:
    """Target weights decided at each rebalance close (NaN rows = no decision)."""
    coins = list(p.coins)
    mom = C[coins] / C[coins].shift(p.lookback) - 1
    vol = (C[coins] / C[coins].shift(1) - 1).rolling(p.vol_window, min_periods=p.vol_window).std() * np.sqrt(365)
    W = pd.DataFrame(0.0, index=C.index, columns=C.columns)
    for k in coins:
        size = (1 / len(coins)) * np.minimum(1.0, p.target_vol / vol[k].replace(0, np.nan)).fillna(1.0)
        W[k] = np.where(mom[k] > 0, size, 0.0)
    ready = mom.notna().all(axis=1) & vol.notna().all(axis=1)
    W.loc[~_rebalance_rows(C.index, ready)] = np.nan
    return W


def targets_momentum(C: pd.DataFrame, p: MomentumParams = MomentumParams()) -> pd.DataFrame:
    mom = C / C.shift(p.lookback) - 1
    rank = mom.where(mom > 0).rank(axis=1, ascending=False, method="first")
    W = (rank <= p.top_n).astype(float) / p.top_n
    ready = pd.Series(np.arange(len(C)) >= p.lookback, index=C.index)
    W.loc[~_rebalance_rows(C.index, ready)] = np.nan
    return W


def run(O: pd.DataFrame, C: pd.DataFrame, targets: pd.DataFrame, cost_mult: float = 1.0) -> WeightResult:
    c = (FEE + SLIPPAGE) * cost_mult
    Ov, Cv, Tv = O.to_numpy(float), C.to_numpy(float), targets.to_numpy(float)
    T, N = Cv.shape
    decided = ~np.isnan(Tv).all(axis=1)
    first = int(np.argmax(decided)) if decided.any() else T
    w = np.zeros(N)
    rets, expo, turn, held = np.zeros(T), np.zeros(T), np.zeros(T), np.zeros((T, N))
    for i in range(first + 1, T):
        avail = np.isfinite(Ov[i]) & np.isfinite(Cv[i]) & np.isfinite(Cv[i - 1])
        cost = 0.0
        gone = (w != 0) & ~avail
        if gone.any():  # sold at its last close
            cost += np.abs(w[gone]).sum() * c
            turn[i] += np.abs(w[gone]).sum()
            w[gone] = 0.0
        on = np.where(avail, Ov[i] / np.where(avail, Cv[i - 1], 1.0) - 1, 0.0)
        r_on = float((w * on).sum())
        w = w * (1 + on) / (1 + r_on)
        if decided[i - 1]:
            tgt = np.where(avail, np.nan_to_num(Tv[i - 1]), 0.0)
            dw = float(np.abs(tgt - w).sum())
            cost += dw * c
            turn[i] += dw
            w = tgt
        day = np.where(avail, Cv[i] / np.where(avail, Ov[i], 1.0) - 1, 0.0)
        r_day = float((w * day).sum())
        rets[i] = (1 + r_on) * (1 + r_day) - 1 - cost
        w = w * (1 + day) / (1 + r_day) if r_day > -1 else np.zeros(N)
        expo[i], held[i] = float(w.sum()), w
    idx = C.index
    s = slice(first + 1, T)
    return WeightResult(pd.Series(rets[s], index=idx[s]), pd.Series(expo[s], index=idx[s]),
                        pd.Series(turn[s], index=idx[s]), pd.DataFrame(held[s], index=idx[s], columns=C.columns))
