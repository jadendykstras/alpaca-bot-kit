import numpy as np
import pandas as pd

from alpacabot import indicators as ind


def test_sma_values():
    s = pd.Series([1, 2, 3, 4, 5], dtype=float)
    out = ind.sma(s, 3)
    assert np.isnan(out.iloc[1])
    assert out.iloc[2] == 2 and out.iloc[4] == 4


def test_rsi_extremes():
    up = pd.Series(np.arange(1, 30, dtype=float))
    down = up[::-1].reset_index(drop=True)
    assert ind.rsi(up, 2).iloc[-1] == 100
    assert ind.rsi(down, 2).iloc[-1] < 1e-9


def test_true_range_uses_gaps():
    high = pd.Series([10.0, 12.0])
    low = pd.Series([9.0, 11.5])
    close = pd.Series([9.5, 12.0])
    tr = ind.true_range(high, low, close)
    assert tr.iloc[1] == 2.5  # gap up: high - previous close


def test_indicators_are_causal():
    rng = np.random.default_rng(0)
    n = 300
    c = pd.Series(100 * np.exp(np.cumsum(rng.normal(0, 0.01, n))))
    h, lo = c * 1.01, c * 0.99
    c2, h2, lo2 = c.copy(), h.copy(), lo.copy()
    c2.iloc[200:] *= 1.7
    h2.iloc[200:] *= 1.7
    lo2.iloc[200:] *= 1.7
    pairs = [
        (ind.sma(c, 20), ind.sma(c2, 20)),
        (ind.rsi(c, 2), ind.rsi(c2, 2)),
        (ind.atr(h, lo, c, 14), ind.atr(h2, lo2, c2, 14)),
        (ind.realized_vol(c, 63), ind.realized_vol(c2, 63)),
        (ind.pct_return(c, 63), ind.pct_return(c2, 63)),
    ]
    for a, b in pairs:
        pd.testing.assert_series_equal(a.iloc[:200], b.iloc[:200])
