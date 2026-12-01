"""Performance metrics, including the deflated Sharpe ratio.

Deflated Sharpe (Bailey & Lopez de Prado, 2014) asks: given how many variants
were tried, how likely is it that the best one's Sharpe is real and not luck?
"""

from __future__ import annotations

import math
from statistics import NormalDist

import numpy as np
import pandas as pd

_N = NormalDist()
EULER_GAMMA = 0.5772156649


def max_drawdown(equity: pd.Series) -> float:
    if len(equity) == 0:
        return 0.0
    peak = equity.cummax()
    return float((1 - equity / peak).max())


def summarize(returns: pd.Series, periods: int = 252) -> dict:
    r = returns.dropna()
    n = len(r)
    if n < 2:
        return {"n_days": n, "cagr": 0.0, "vol": 0.0, "sharpe": 0.0, "sortino": 0.0,
                "max_dd": 0.0, "calmar": 0.0, "skew": 0.0, "kurt": 3.0, "mean_annual": 0.0}
    eq = (1 + r).cumprod()
    years = n / periods
    cagr = float(eq.iloc[-1] ** (1 / years) - 1) if eq.iloc[-1] > 0 else -1.0
    sd = float(r.std(ddof=1))
    mean = float(r.mean())
    down = r[r < 0]
    dsd = float(np.sqrt((down**2).mean())) if len(down) else 0.0
    mdd = max_drawdown(eq)
    return {
        "n_days": n,
        "cagr": cagr,
        "mean_annual": mean * periods,
        "vol": sd * math.sqrt(periods),
        "sharpe": (mean / sd * math.sqrt(periods)) if sd > 0 else 0.0,
        "sortino": (mean / dsd * math.sqrt(periods)) if dsd > 0 else 0.0,
        "max_dd": mdd,
        "calmar": (cagr / mdd) if mdd > 0 else 0.0,
        "skew": float(r.skew()),
        "kurt": float(r.kurt() + 3.0),  # Pearson (non-excess)
    }


def deflated_sharpe(returns: pd.Series, n_trials: int, sr_var_trials: float | None = None) -> float:
    """Probability that the true (per-period) Sharpe exceeds the best expected by luck.

    returns       : daily returns of the selected strategy
    n_trials      : number of variants tried (log every one in reports/trials_log.csv)
    sr_var_trials : variance of per-period Sharpe across the trials (None -> 1/T)
    """
    r = returns.dropna()
    T = len(r)
    if T < 30 or r.std(ddof=1) == 0:
        return 0.0
    sr = float(r.mean() / r.std(ddof=1))
    skew = float(r.skew())
    kurt = float(r.kurt() + 3.0)
    n = max(1, int(n_trials))
    var = sr_var_trials if sr_var_trials and sr_var_trials > 0 else 1.0 / T
    if n == 1:
        sr0 = 0.0
    else:
        sr0 = math.sqrt(var) * ((1 - EULER_GAMMA) * _N.inv_cdf(1 - 1 / n)
                                + EULER_GAMMA * _N.inv_cdf(1 - 1 / (n * math.e)))
    denom = 1 - skew * sr + (kurt - 1) / 4 * sr**2
    if denom <= 0:
        return 0.0
    z = (sr - sr0) * math.sqrt(T - 1) / math.sqrt(denom)
    return float(_N.cdf(z))


def fmt(d: dict) -> dict:
    """Round floats for reports."""
    out = {}
    for k, v in d.items():
        if isinstance(v, float):
            out[k] = round(v, 4)
        else:
            out[k] = v
    return out
