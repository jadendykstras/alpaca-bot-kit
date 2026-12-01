import numpy as np
import pandas as pd

from alpacabot.backtest import run_backtest
from alpacabot.config import all_symbols
from alpacabot.data import synthetic_bars


def test_no_lookahead(cfg):
    syms = all_symbols(cfg)
    bars = synthetic_bars(syms, n_days=700, seed=21, drift=0.05)
    k = 550
    cut = bars["SPY"].index[k]
    alt = {}
    rng = np.random.default_rng(9)
    for s, df in bars.items():
        d = df.copy()
        shock = np.exp(np.cumsum(rng.normal(0, 0.03, len(d) - k - 1)))
        d.iloc[k + 1:, :4] = d.iloc[k + 1:, :4].values * shock[:, None]
        alt[s] = d
    a = run_backtest(bars, cfg).equity.loc[:cut]
    b = run_backtest(alt, cfg).equity.loc[:cut]
    pd.testing.assert_series_equal(a, b)


def test_random_walk_has_no_edge(cfg):
    syms = all_symbols(cfg)
    gross, net = [], []
    for seed in range(4):
        bars = synthetic_bars(syms, n_days=900, seed=100 + seed, drift=0.0)
        g = run_backtest(bars, cfg, cost_mult=0.0).stats()["mean_annual"]
        n = run_backtest(bars, cfg).stats()["mean_annual"]
        gross.append(g)
        net.append(n)
        assert n < g  # costs always drag
    assert abs(np.mean(gross)) < 0.03  # no systematic edge on random walks


def test_trends_are_captured(cfg):
    syms = all_symbols(cfg)
    drift = {s: (0.15 if i % 2 == 0 else -0.10) for i, s in enumerate(syms)}
    bars = synthetic_bars(syms, n_days=1200, seed=4, drift=drift, vol=0.12)
    res = run_backtest(bars, cfg)
    assert res.stats()["sharpe"] > 0.5
    assert res.stats()["max_dd"] < 0.20


def test_doubled_costs_cost_more(cfg):
    syms = all_symbols(cfg)
    bars = synthetic_bars(syms, n_days=800, seed=8, drift=0.05)
    one = run_backtest(bars, cfg).equity.iloc[-1]
    two = run_backtest(bars, cfg, cost_mult=2.0).equity.iloc[-1]
    assert two < one
