import json

import numpy as np
import pandas as pd
import pytest

from alpacabot import risk


def _rets(syms, vol=0.10, n=80, seed=0):
    rng = np.random.default_rng(seed)
    return pd.DataFrame(rng.normal(0, vol / np.sqrt(252), (n, len(syms))), columns=syms)


def _apply(cfg, sleeves, current=None, **kw):
    syms = sorted({s for w in sleeves.values() for s in w} | set(current or {}))
    args = dict(equity=100.0, peak_equity=100.0, day_pnl_frac=0.0, data_ok=True,
                recent_returns=_rets(syms, vol=kw.pop("vol", 0.05)), cfg=cfg)
    args.update(kw)
    return risk.apply(sleeves, current or {}, **args)


def test_symbol_cap_and_gross(cfg):
    res = _apply(cfg, {"trend_core": {"SPY": 0.9, "GLD": 0.9}})
    w = res["weights"]
    assert w["SPY"] <= cfg["risk"]["max_weight_per_symbol"] + 1e-9
    assert sum(w.values()) <= cfg["risk"]["max_gross"] + 1e-9


def test_group_cap(cfg):
    sleeves = {"trend_core": {s: 0.2 for s in ["SPY", "QQQ", "IWM", "EFA", "EEM"]}}
    res = _apply(cfg, sleeves)
    eq = sum(res["weights"][s] for s in ["SPY", "QQQ", "IWM", "EFA", "EEM"])
    assert eq <= cfg["risk"]["group_caps"]["equity"] + 1e-9


def test_vol_target_scales_down_never_up(cfg):
    high = _apply(cfg, {"trend_core": {"SPY": 0.2, "QQQ": 0.2}}, vol=0.6)
    assert sum(high["weights"].values()) < 0.4
    low = _apply(cfg, {"trend_core": {"SPY": 0.2, "QQQ": 0.2}}, vol=0.01)
    assert sum(low["weights"].values()) == pytest.approx(0.4)


def test_long_only(cfg):
    res = _apply(cfg, {"trend_core": {"SPY": -0.2}})
    assert res["weights"]["SPY"] == 0


def test_drawdown_throttle_and_kill(cfg):
    base = _apply(cfg, {"trend_core": {"SPY": 0.2}})["weights"]["SPY"]
    thr = _apply(cfg, {"trend_core": {"SPY": 0.2}}, equity=88, peak_equity=100)
    assert thr["weights"]["SPY"] == pytest.approx(base * cfg["risk"]["throttle_mult"])
    kill = _apply(cfg, {"trend_core": {"SPY": 0.2}}, current={"SPY": 0.2}, equity=79, peak_equity=100)
    assert kill["flags"]["trip_kill"] and kill["flags"]["flatten"]
    assert all(v == 0 for v in kill["weights"].values())


def test_kill_switch_file(cfg):
    assert not risk.kill_switch_active(cfg)
    risk.trip_kill_switch(cfg, "test")
    assert risk.kill_switch_active(cfg)
    assert json.loads(risk.kill_switch_path(cfg).read_text())["reason"] == "test"
    res = _apply(cfg, {"trend_core": {"SPY": 0.2}}, current={"SPY": 0.1}, kill_active=True)
    assert res["flags"]["flatten"] and res["weights"]["SPY"] == 0


def test_no_new_risk_when_data_bad_or_daily_loss(cfg):
    res = _apply(cfg, {"trend_core": {"SPY": 0.2, "GLD": 0.2}}, current={"SPY": 0.05}, data_ok=False)
    assert res["weights"]["SPY"] <= 0.05 + 1e-12 and res["weights"]["GLD"] == 0
    res2 = _apply(cfg, {"trend_core": {"SPY": 0.2}}, current={"SPY": 0.05}, day_pnl_frac=-0.03)
    assert res2["flags"]["no_new_risk"] and res2["weights"]["SPY"] <= 0.05 + 1e-12


def test_satellites_shrink_core(cfg):
    cfg["strategies"]["rsi2"]["enabled"] = True
    res = _apply(cfg, {"trend_core": {"GLD": 0.2}, "rsi2": {"SPY": 0.1}})
    assert res["weights"]["GLD"] == pytest.approx(0.2 * (1 - cfg["strategies"]["rsi2"]["allocation"]))
    assert res["weights"]["SPY"] == pytest.approx(0.1)
