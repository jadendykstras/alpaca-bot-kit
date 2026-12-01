"""Precomputed, causal feature panels shared by the backtester and the live agents.

Computing everything once on the full history is safe because every indicator is
causal (tests/test_indicators.py checks this). The live agents build the same
object from the bars they have, so live and backtest decisions use identical code.
"""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from . import indicators as ind
from .config import all_symbols
from .data import panel


@dataclass
class Features:
    symbols: list[str]
    dates: pd.DatetimeIndex
    open: pd.DataFrame
    high: pd.DataFrame
    low: pd.DataFrame
    close: pd.DataFrame
    daily_ret: pd.DataFrame
    lb_ret: dict[int, pd.DataFrame]
    trend_sma: pd.DataFrame | None
    vol: pd.DataFrame
    rsi2: pd.DataFrame
    rsi_trend_sma: pd.DataFrame
    rsi_exit_sma: pd.DataFrame
    atr: pd.DataFrame
    regime_sma: pd.Series
    regime_vol: pd.Series

    def idx(self, date) -> int:
        return int(self.dates.get_loc(pd.Timestamp(date)))


def build_features(bars: dict[str, pd.DataFrame], cfg: dict) -> Features:
    syms = all_symbols(cfg)
    missing = [s for s in syms if s not in bars]
    if missing:
        raise KeyError(f"bars missing for {missing}")
    # Inner join on dates: a day is usable only if every symbol has a bar.
    close = panel(bars, "close", syms).dropna(how="any")
    dates = close.index
    open_ = panel(bars, "open", syms).reindex(dates)
    high = panel(bars, "high", syms).reindex(dates)
    low = panel(bars, "low", syms).reindex(dates)

    tc = cfg["strategies"]["trend_core"]
    r2 = cfg["strategies"]["rsi2"]
    rg = cfg["regime"]
    bench = cfg["universe"]["benchmark"]

    lb_ret = {k: ind.pct_return(close, k) for k in tc["lookbacks"]}
    trend_sma = ind.sma(close, tc["sma_filter"]) if tc["sma_filter"] else None
    atr = pd.DataFrame({s: ind.atr(high[s], low[s], close[s], r2["atr_window"]) for s in syms})

    return Features(
        symbols=syms,
        dates=dates,
        open=open_,
        high=high,
        low=low,
        close=close,
        daily_ret=close.pct_change(fill_method=None),
        lb_ret=lb_ret,
        trend_sma=trend_sma,
        vol=ind.realized_vol(close, tc["vol_window"]),
        rsi2=ind.rsi(close, 2),
        rsi_trend_sma=ind.sma(close, r2["trend_sma"]),
        rsi_exit_sma=ind.sma(close, r2["exit_sma"]),
        atr=atr,
        regime_sma=ind.sma(close[bench], rg["sma"]),
        regime_vol=ind.realized_vol(close[bench], rg["vol_window"]),
    )
