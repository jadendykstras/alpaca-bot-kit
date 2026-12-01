import copy

import pandas as pd

from alpacabot.config import all_symbols
from alpacabot.data import synthetic_bars, synthetic_sessions
from alpacabot.features import build_features
from alpacabot.strategies import intraday_momentum as im
from alpacabot.strategies import rsi2, trend_core


def test_trend_core_follows_trends(cfg):
    syms = all_symbols(cfg)
    drift = {s: 0.0 for s in syms}
    drift.update({"GLD": 0.6, "TLT": -0.6})
    bars = synthetic_bars(syms, n_days=600, seed=3, drift=drift, vol=0.12)
    feat = build_features(bars, cfg)
    w, det = trend_core.targets(feat, len(feat.dates) - 1, cfg)
    assert w["GLD"] > 0
    assert w["TLT"] == 0
    assert 0 <= sum(w.values()) <= 1 + 1e-9
    assert det["TLT"]["score"] == 0


def test_trend_core_warmup_is_flat(cfg, bars):
    feat = build_features(bars, cfg)
    w, det = trend_core.targets(feat, 10, cfg)
    assert sum(w.values()) == 0
    assert "warm-up" in det["SPY"]["reason"]


def test_rebalance_calendar():
    dates = pd.bdate_range("2026-01-05", "2026-02-06")
    fri = dates.get_loc(pd.Timestamp("2026-01-09"))
    thu = dates.get_loc(pd.Timestamp("2026-01-08"))
    assert trend_core.is_rebalance_day(dates, fri, "weekly")
    assert not trend_core.is_rebalance_day(dates, thu, "weekly")
    eom = dates.get_loc(pd.Timestamp("2026-01-30"))
    assert trend_core.is_rebalance_day(dates, eom, "monthly")
    assert not trend_core.is_rebalance_day(dates, fri, "monthly")


def _rsi_feat(cfg, closes_tail):
    """Long uptrend, then a custom tail of closes for SPY/QQQ."""
    syms = all_symbols(cfg)
    bars = synthetic_bars(syms, n_days=400, seed=5, drift=0.3, vol=0.05)
    for s in ("SPY", "QQQ"):
        df = bars[s]
        base = float(df["close"].iloc[-len(closes_tail) - 1])
        for i, mult in enumerate(closes_tail):
            j = len(df) - len(closes_tail) + i
            px = base * mult
            df.iloc[j] = [px, px * 1.002, px * 0.998, px, 1e6]
    return build_features(bars, cfg)


def test_rsi2_entry_and_exit(cfg):
    c = copy.deepcopy(cfg)
    c["strategies"]["rsi2"]["enabled"] = True
    feat = _rsi_feat(c, [0.99, 0.98, 0.97])  # three down closes -> RSI(2) very low
    st = rsi2.new_state()
    regime = {"label": "risk_on", "satellite_mult": 1.0}
    t = len(feat.dates) - 1
    w, ev = rsi2.step(feat, t, st, regime, c)
    assert {"SPY", "QQQ"} <= set(st["open"])
    assert w["SPY"] == c["strategies"]["rsi2"]["allocation"] / c["strategies"]["rsi2"]["max_positions"]
    assert all(e["action"] == "entry" for e in ev)
    # time stop
    st["open"]["SPY"]["days_held"] = c["strategies"]["rsi2"]["max_hold_days"] - 1
    st["open"]["SPY"]["entry_price"] = 1.0  # far below: no disaster stop
    st["open"]["SPY"]["atr_at_signal"] = 0.0
    w2, ev2 = rsi2.step(feat, t, st, regime, c)
    assert "SPY" not in st["open"] and w2["SPY"] == 0.0
    assert any("time stop" in e["reason"] for e in ev2)


def test_rsi2_respects_risk_off(cfg):
    c = copy.deepcopy(cfg)
    feat = _rsi_feat(c, [0.99, 0.98, 0.97])
    st = rsi2.new_state()
    w, ev = rsi2.step(feat, len(feat.dates) - 1, st, {"label": "risk_off", "satellite_mult": 0.0}, c)
    assert not st["open"] and not w
    assert all(e["action"] == "skip" for e in ev)


def test_intraday_threshold_is_causal(cfg):
    tab = synthetic_sessions(300, seed=1)
    pos1 = im.signals(tab, cfg)
    tab2 = tab.copy()
    k = 200
    tab2.iloc[k:, tab2.columns.get_loc("p_first")] *= 1.05  # change today and later
    pos2 = im.signals(tab2, cfg)
    pd.testing.assert_series_equal(pos1.iloc[:k], pos2.iloc[:k])
    assert set(pos1.unique()) <= {0.0, 1.0}  # long-only by default


def test_intraday_planted_effect_detected(cfg):
    none = im.summary(im.backtest(synthetic_sessions(1500, seed=2, momentum=0.0), cfg, cost_mult=0.0))
    planted = im.summary(im.backtest(synthetic_sessions(1500, seed=2, momentum=0.3), cfg, cost_mult=0.0))
    assert abs(none["t_stat"]) < 3
    assert planted["t_stat"] > 3
