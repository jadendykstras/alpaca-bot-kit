"""Performance statistics. Crypto trades every day, so daily figures annualize with 365."""

from __future__ import annotations

import numpy as np
import pandas as pd

PPY = 365.0


def max_drawdown(equity: pd.Series) -> float:
    return float((equity / equity.cummax() - 1.0).min())


def longest_drawdown_days(equity: pd.Series) -> int:
    peak = equity.cummax()
    under = equity < peak
    best = run = 0
    for u in under.to_numpy():
        run = run + 1 if u else 0
        best = max(best, run)
    return int(best)


def summarize(equity: pd.Series, turnover: pd.Series | None = None, costs: pd.Series | None = None,
              weights: pd.DataFrame | None = None, benchmark: pd.Series | None = None) -> dict:
    equity = equity.dropna()
    rets = equity.pct_change().dropna()
    years = len(rets) / PPY
    out: dict = {}
    out["start"] = str(equity.index[0].date())
    out["end"] = str(equity.index[-1].date())
    out["years"] = round(years, 2)
    total = equity.iloc[-1] / equity.iloc[0]
    out["total_return"] = total - 1.0
    out["cagr"] = total ** (1.0 / years) - 1.0 if years > 0 and total > 0 else np.nan
    sd = rets.std()
    out["vol"] = sd * np.sqrt(PPY)
    out["sharpe"] = rets.mean() / sd * np.sqrt(PPY) if sd > 0 else np.nan
    down = rets[rets < 0]
    dsd = np.sqrt((down ** 2).sum() / len(rets)) if len(rets) else np.nan
    out["sortino"] = rets.mean() / dsd * np.sqrt(PPY) if dsd and dsd > 0 else np.nan
    out["max_drawdown"] = max_drawdown(equity)
    out["calmar"] = out["cagr"] / abs(out["max_drawdown"]) if out["max_drawdown"] < 0 else np.nan
    out["longest_dd_days"] = longest_drawdown_days(equity)
    monthly = equity.resample("ME").last().pct_change().dropna()
    out["pct_months_up"] = float((monthly > 0).mean()) if len(monthly) else np.nan
    if weights is not None:
        gross = weights.sum(axis=1)
        out["avg_exposure"] = float(gross.mean())
        out["time_in_market"] = float((gross > 0.001).mean())
    if turnover is not None:
        out["turnover_per_year"] = float(turnover.sum() / years) if years > 0 else np.nan
    if costs is not None:
        out["cost_per_year"] = float(costs.sum() / years) if years > 0 else np.nan
    if benchmark is not None:
        b = benchmark.reindex(equity.index).pct_change()
        j = pd.concat([rets, b], axis=1).dropna()
        if len(j) > 30:
            out["corr_to_btc"] = float(j.iloc[:, 0].corr(j.iloc[:, 1]))
            beta = j.iloc[:, 0].cov(j.iloc[:, 1]) / j.iloc[:, 1].var()
            out["beta_to_btc"] = float(beta)
            alpha_d = j.iloc[:, 0].mean() - beta * j.iloc[:, 1].mean()
            out["alpha_vs_btc"] = float(alpha_d * PPY)
    return out


def yearly_returns(equity: pd.Series) -> pd.Series:
    e = equity.dropna()
    ye = e.resample("YE").last()
    first = e.iloc[0]
    prev = pd.concat([pd.Series([first], index=[e.index[0]]), ye.iloc[:-1]])
    r = ye.values / prev.values - 1.0
    return pd.Series(r, index=ye.index.year)


def fmt_pct(x, digits=1) -> str:
    return "n/a" if x is None or (isinstance(x, float) and np.isnan(x)) else f"{x * 100:.{digits}f}%"


def fmt_num(x, digits=2) -> str:
    return "n/a" if x is None or (isinstance(x, float) and np.isnan(x)) else f"{x:.{digits}f}"
