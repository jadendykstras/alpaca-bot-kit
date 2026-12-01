import copy

import numpy as np
import pandas as pd

from alpacabot.data import load_bars, save_bars, validate_bars, validate_symbol


def _one(bars):
    return bars["SPY"].copy()


def test_clean_data_passes(cfg, bars):
    as_of = bars["SPY"].index[-1]
    h = validate_bars(bars, as_of, cfg)
    assert h.ok, h.to_dict()


def test_roundtrip_csv(cfg, bars_on_disk):
    back = load_bars(cfg["data"]["dir"], ["SPY"])
    np.testing.assert_allclose(back["SPY"]["close"].values, bars_on_disk["SPY"]["close"].values)


def test_stale_data_is_error(cfg, bars):
    df = _one(bars)
    as_of = df.index[-1] + pd.Timedelta(days=10)
    codes = {i.code for i in validate_symbol("SPY", df, as_of, cfg)}
    assert "stale" in codes


def test_nan_and_nonpositive(cfg, bars):
    df = _one(bars)
    df.iloc[50, df.columns.get_loc("close")] = np.nan
    df.iloc[60, df.columns.get_loc("low")] = -1
    codes = {i.code for i in validate_symbol("SPY", df, df.index[-1], cfg)}
    assert {"nan", "nonpositive"} <= codes


def test_gap_is_error(cfg, bars):
    df = _one(bars).drop(_one(bars).index[100:106])
    codes = {(i.code, i.severity) for i in validate_symbol("SPY", df, df.index[-1], cfg)}
    assert ("gap", "error") in codes


def test_jumps(cfg, bars):
    df = _one(bars)
    df.iloc[300:, :4] *= 1.3
    sev = {i.severity for i in validate_symbol("SPY", df, df.index[-1], cfg) if i.code == "jump"}
    assert sev == {"warn"}
    df2 = _one(bars)
    df2.iloc[300:, :4] *= 0.5
    sev2 = {i.severity for i in validate_symbol("SPY", df2, df2.index[-1], cfg) if i.code == "jump"}
    assert sev2 == {"error"}


def test_iex_feed_warns(cfg, bars):
    c = copy.deepcopy(cfg)
    c["data"]["feed"] = "iex"
    h = validate_bars(bars, bars["SPY"].index[-1], c)
    assert any(i.code == "feed" for i in h.issues)
