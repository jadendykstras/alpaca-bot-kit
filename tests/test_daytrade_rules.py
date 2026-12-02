"""Offline tests of the all-day and overnight bots (hand-built minute bars, no network)."""

import numpy as np
import pandas as pd

from daytrade_track.rules import asia_trades, drift_trades, net_return, nights, orb_trades

NY = "America/New_York"


def rth_day(day: str, path: list[float], lows: list[float] | None = None) -> pd.DataFrame:
    """One regular session; path[i] is the close of minute i after 9:30; opens are the previous close."""
    idx = pd.date_range(f"{day} 09:30", periods=len(path), freq="min", tz=NY)
    c = np.array(path, float)
    o = np.r_[c[0], c[:-1]]
    lo = np.minimum(o, c) - 0.01 if lows is None else np.array(lows, float)
    return pd.DataFrame({"open": o, "high": np.maximum(o, c) + 0.01, "low": lo, "close": c, "volume": 1}, index=idx)


def flat_then(after: list[float], n=390, base=100.0):
    path = [base + (0.05 if i % 2 else -0.05) for i in range(30)]  # range 99.95..100.05 (+/-0.01 wicks)
    rest = after + [after[-1]] * (n - 30 - len(after))
    return path + rest


def test_orb_breakout_then_close_exit():
    df = rth_day("2026-03-03", flat_then([100.0] * 10 + [100.2] + [100.5] * 5))
    t = orb_trades(df, "SPY")
    assert len(t) == 1
    r = t.iloc[0]
    assert r.reason == "close" and r.entry == 100.2 and r.exit == 100.5  # entry = next bar's open
    assert abs(r.net - net_return(100.2, 100.5, 0.0002)) < 1e-12


def test_orb_stop_hit():
    path = flat_then([100.0] * 10 + [100.2, 100.3] + [99.0] * 5)
    t = orb_trades(rth_day("2026-03-04", path), "SPY")
    r = t.iloc[0]
    assert r.reason == "stop" and r.exit <= 99.94 + 1e-9  # range low is 99.94


def test_orb_no_breakout_no_trade():
    assert orb_trades(rth_day("2026-03-05", flat_then([100.0] * 20)), "SPY").empty


def test_orb_ignores_the_future():
    a = rth_day("2026-03-06", flat_then([100.0] * 10 + [100.2] + [100.5] * 5))
    b = a.copy()
    b.iloc[200:, :4] = 101.0  # change only bars long after the entry: the entry must not move
    ta, tb = orb_trades(a, "SPY"), orb_trades(b, "SPY")
    assert ta.iloc[0].entry == tb.iloc[0].entry


def night_bars(start: str, closes: list[float]) -> pd.DataFrame:
    idx = pd.date_range(start, periods=len(closes), freq="min", tz=NY)
    c = np.array(closes, float)
    o = np.r_[c[0], c[:-1]]
    return pd.DataFrame({"open": o, "high": np.maximum(o, c), "low": np.minimum(o, c), "close": c, "volume": 1},
                        index=idx)


def test_night_grouping_crosses_midnight():
    df = night_bars("2026-03-03 20:00", [100.0] * 480)  # 20:00 to 03:59
    got = list(nights(df))
    assert len(got) == 1 and got[0][0] == pd.Timestamp("2026-03-03") and got[0][1].max() == 479


def test_drift_buys_evening_sells_before_four():
    closes = list(np.linspace(100, 101, 480))
    t = drift_trades(night_bars("2026-03-03 20:00", closes), "QQQ")
    assert len(t) == 1 and t.iloc[0].exit == closes[474] and t.iloc[0].entry == closes[0]


def test_asia_reaction_needs_an_up_move():
    up = [100.0] * 60 + [100.5] * 420          # +0.5% by 21:00
    down = [100.0] * 60 + [99.5] * 420
    assert len(asia_trades(night_bars("2026-03-03 20:00", up), "SPY")) == 1
    assert asia_trades(night_bars("2026-03-03 20:00", down), "SPY").empty


def test_costs_reduce_returns():
    df = night_bars("2026-03-03 20:00", list(np.linspace(100, 101, 480)))
    assert drift_trades(df, "SPY").iloc[0].net < drift_trades(df, "SPY", cost_mult=0.0).iloc[0].net
