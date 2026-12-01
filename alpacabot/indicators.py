"""Causal indicators. Each value at row t uses only rows <= t."""

from __future__ import annotations

import numpy as np
import pandas as pd

TRADING_DAYS = 252


def sma(s: pd.Series | pd.DataFrame, n: int):
    return s.rolling(n, min_periods=n).mean()


def ema(s: pd.Series | pd.DataFrame, n: int):
    return s.ewm(span=n, adjust=False, min_periods=n).mean()


def rsi(close: pd.Series | pd.DataFrame, n: int):
    """Wilder's RSI (the version Connors' RSI(2) uses)."""
    delta = close.diff()
    gain = delta.clip(lower=0.0)
    loss = (-delta).clip(lower=0.0)
    avg_gain = gain.ewm(alpha=1.0 / n, adjust=False, min_periods=n).mean()
    avg_loss = loss.ewm(alpha=1.0 / n, adjust=False, min_periods=n).mean()
    rs = avg_gain / avg_loss
    out = 100.0 - 100.0 / (1.0 + rs)
    # No losses in the window -> RSI 100; no gains -> 0.
    out = out.where(avg_loss != 0, 100.0)
    out = out.where(~((avg_gain == 0) & (avg_loss == 0)), 50.0)
    return out.where(avg_gain.notna())


def true_range(high: pd.Series, low: pd.Series, close: pd.Series) -> pd.Series:
    prev = close.shift(1)
    tr = pd.concat([high - low, (high - prev).abs(), (low - prev).abs()], axis=1).max(axis=1)
    tr.iloc[0] = high.iloc[0] - low.iloc[0]
    return tr


def atr(high: pd.Series, low: pd.Series, close: pd.Series, n: int) -> pd.Series:
    return true_range(high, low, close).ewm(alpha=1.0 / n, adjust=False, min_periods=n).mean()


def pct_return(close, n: int):
    return close / close.shift(n) - 1.0


def realized_vol(close, n: int, annualize: int = TRADING_DAYS):
    r = close.pct_change(fill_method=None)
    return r.rolling(n, min_periods=n).std() * np.sqrt(annualize)
