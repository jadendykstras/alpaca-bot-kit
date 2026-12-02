"""Offline tests of the crypto track's breakout backtest (synthetic data, no network)."""

import numpy as np
import pandas as pd

from crypto_track.breakout import BTC, MAJORS, Params, simulate


def make(n=420, seed=0, drift=None, sd=0.03):
    rng = np.random.default_rng(seed)
    idx = pd.date_range("2022-01-01", periods=n, freq="D")
    out = {}
    for s in MAJORS:
        mu = (drift or {}).get(s, 0.0)
        c = 100 * np.exp(np.cumsum(rng.normal(mu, sd, n)))
        o = np.r_[100.0, c[:-1]] * np.exp(rng.normal(0, sd / 6, n))
        h = np.maximum(o, c) * np.exp(np.abs(rng.normal(0, sd / 3, n)))
        lo = np.minimum(o, c) * np.exp(-np.abs(rng.normal(0, sd / 3, n)))
        out[s] = pd.DataFrame({"open": o, "high": h, "low": lo, "close": c}, index=idx)
    return out


UP = {s: 0.004 for s in MAJORS}


def test_no_lookahead():
    bars = make(500, seed=1, drift=UP, sd=0.02)
    a = simulate(bars)
    cut = bars[BTC].index[300]
    changed = {s: d.copy() for s, d in bars.items()}
    rng = np.random.default_rng(9)
    for d in changed.values():
        later = d.index > cut
        d.loc[later, :] = d.loc[later, :].to_numpy() * rng.uniform(0.5, 1.5, size=(int(later.sum()), 1))
    b = simulate(changed)
    assert len(a.trades) > 0
    pd.testing.assert_series_equal(a.equity.loc[:cut], b.equity.loc[:cut])


def test_btc_filter_blocks_every_entry():
    drift = {s: 0.01 for s in MAJORS}
    drift[BTC] = -0.01
    res = simulate(make(seed=2, drift=drift, sd=0.01))
    assert res.trades.empty and (res.n_positions == 0).all()
    assert float(res.equity.iloc[-1]) == Params().initial_equity


def test_smooth_uptrend_makes_money_and_costs_hurt():
    bars = make(seed=3, drift=UP, sd=0.01)
    net, gross = simulate(bars), simulate(bars, cost_mult=0.0)
    assert len(net.trades) > 0
    assert net.equity.iloc[-1] > Params().initial_equity
    assert net.equity.iloc[-1] < gross.equity.iloc[-1]


def test_never_more_than_max_positions():
    res = simulate(make(600, seed=4, drift={s: 0.002 for s in MAJORS}))
    assert res.n_positions.max() <= Params().max_positions
    assert (res.exposure <= 1.0 + 1e-9).all()


def test_crash_triggers_the_stop():
    drift = {BTC: 0.006, "ETH/USD": 0.006}
    bars = make(seed=5, drift=drift, sd=0.005)
    day = bars["ETH/USD"].index[330]
    eth = bars["ETH/USD"]
    eth.loc[day, "low"] = eth.loc[day, "open"] * 0.5
    eth.loc[day, "close"] = eth.loc[day, "open"] * 0.6
    res = simulate(bars)
    hit = res.trades[(res.trades.symbol == "ETH/USD") & (res.trades.exit_date == day)]
    assert len(hit) == 1 and hit.iloc[0]["reason"] == "stop"
    assert hit.iloc[0]["exit_px"] <= hit.iloc[0]["stop"]


def test_missing_days_are_not_filled():
    bars = make(seed=6, drift=UP, sd=0.01)
    sol = bars["SOL/USD"]
    bars["SOL/USD"] = sol.drop(sol.index[200:210])  # a 10-day gap
    res = simulate(bars)
    sol_trades = res.trades[res.trades.symbol == "SOL/USD"]
    gap = sol.index[200:210]
    assert not sol_trades.entry_date.isin(gap).any() and not sol_trades.exit_date.isin(gap).any()
