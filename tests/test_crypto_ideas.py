"""Offline tests of the weekly crypto ideas backtest (synthetic data, no network)."""

import numpy as np
import pandas as pd

from crypto_track.breakout import BTC, MAJORS
from crypto_track.ideas import (ETH, MomentumParams, TrendParams, panel, run, targets_momentum,
                                targets_trend)


def make(n=400, seed=0, drift=None, sd=0.03):
    rng = np.random.default_rng(seed)
    idx = pd.date_range("2022-01-02", periods=n, freq="D")  # a Sunday
    out = {}
    for s in MAJORS:
        c = 100 * np.exp(np.cumsum(rng.normal((drift or {}).get(s, 0.0), sd, n)))
        o = np.r_[100.0, c[:-1]] * np.exp(rng.normal(0, sd / 6, n))
        out[s] = pd.DataFrame({"open": o, "high": np.maximum(o, c), "low": np.minimum(o, c), "close": c}, index=idx)
    return out


def test_no_lookahead_both_ideas():
    bars = make(seed=1, drift={s: 0.003 for s in MAJORS})
    cut = bars[BTC].index[250]
    changed = {s: d.copy() for s, d in bars.items()}
    rng = np.random.default_rng(3)
    for d in changed.values():
        later = d.index > cut
        d.loc[later, :] = d.loc[later, :].to_numpy() * rng.uniform(0.5, 1.5, size=(int(later.sum()), 1))
    for make_targets in (targets_trend, targets_momentum):
        O, C = panel(bars)
        O2, C2 = panel(changed)
        a, b = run(O, C, make_targets(C)), run(O2, C2, make_targets(C2))
        assert a.turnover.sum() > 0
        pd.testing.assert_series_equal(a.returns.loc[:cut], b.returns.loc[:cut])


def test_trades_only_after_sundays():
    O, C = panel(make(seed=2, drift={s: 0.003 for s in MAJORS}))
    res = run(O, C, targets_momentum(C))
    traded = res.turnover[res.turnover > 1e-12].index
    assert len(traded) > 0 and set(traded.day_of_week) == {0}  # Monday opens


def test_weights_are_long_only_and_never_levered():
    O, C = panel(make(600, seed=4))
    for res in (run(O, C, targets_trend(C)), run(O, C, targets_momentum(C, MomentumParams(top_n=3)))):
        assert (res.weights >= -1e-12).all().all()
        assert (res.exposure <= 1 + 1e-9).all()


def test_trend_holds_only_btc_and_eth_and_respects_the_vol_cap():
    O, C = panel(make(seed=5, drift={s: 0.004 for s in MAJORS}, sd=0.06))
    t = targets_trend(C, TrendParams(target_vol=0.40)).dropna()
    others = [s for s in MAJORS if s not in (BTC, ETH)]
    assert (t[others] == 0).all().all()
    assert (t[[BTC, ETH]] <= 0.5 + 1e-12).all().all()
    assert t[[BTC, ETH]].max().max() < 0.5  # ~115% annual vol > 40% target, so weights are cut


def test_falling_market_stays_in_cash():
    O, C = panel(make(seed=6, drift={s: -0.01 for s in MAJORS}, sd=0.01))
    for res in (run(O, C, targets_trend(C)), run(O, C, targets_momentum(C))):
        assert res.exposure.max() == 0.0 and (res.returns == 0).all()


def test_costs_reduce_returns():
    O, C = panel(make(seed=7, drift={s: 0.003 for s in MAJORS}))
    t = targets_momentum(C)
    net, gross = run(O, C, t).returns, run(O, C, t, cost_mult=0.0).returns
    assert (1 + net).prod() < (1 + gross).prod()


def test_missing_day_sells_and_blocks_buys():
    bars = make(seed=8, drift={s: 0.004 for s in MAJORS}, sd=0.01)
    eth = bars[ETH]
    gap = eth.index[200:214]
    bars[ETH] = eth.drop(gap)
    O, C = panel(bars)
    res = run(O, C, targets_trend(C))
    assert (res.weights.loc[gap, ETH] == 0).all()
