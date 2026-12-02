import numpy as np
import pandas as pd
import pytest

from alpacacrypto.config import Config, load_config, to_dict, with_overrides
from alpacacrypto.data import build_panel, load_long_csv, splice_migrations
from conftest import DATA, make_long


def test_real_data_shape(real_panel):
    assert real_panel.dates[0] == pd.Timestamp("2015-07-20")
    assert real_panel.dates[-1] >= pd.Timestamp("2026-11-30")
    assert {"BTC", "ETH", "SOL", "POL", "RENDER", "SKY"} <= set(real_panel.symbols)
    assert not {"USDC", "USDT", "PAXG"} & set(real_panel.symbols)


def test_xrp_suspension_is_not_tradable(real_panel):
    t = real_panel.tradable["XRP"]
    assert not t.loc["2021-02-01":"2023-07-01"].any()
    assert t.loc["2023-08-01":"2023-09-01"].all()


def test_token_migrations_are_spliced_continuously():
    raw = splice_migrations(load_long_csv(DATA))
    assert not raw.symbol.isin(["MATIC", "RNDR", "MKR"]).any()
    for sym, first_new in [("POL", "2024-09-04"), ("RENDER", "2024-02-15"), ("SKY", "2025-07-10")]:
        s = raw[(raw.symbol == sym) & (raw.volume > 0)].set_index("date")["close"]
        assert s.index.min() < pd.Timestamp("2023-01-01")          # history now goes back years
        d = pd.Timestamp(first_new)
        jump = s.loc[d] / s.loc[:d - pd.Timedelta(days=1)].iloc[-1] - 1
        assert abs(jump) < 0.15, (sym, jump)                       # no artificial jump at the splice


def test_zero_volume_rows_are_not_tradable():
    df = make_long({"AAA": [1.0, 2.0, np.nan, 3.0]})
    p = build_panel(df)
    assert p.tradable["AAA"].tolist() == [True, True, False, True]
    assert p.close["AAA"].iloc[2] == 2.0      # valuation carries the last real close
    assert np.isnan(p.open["AAA"].iloc[2])    # but nothing can trade that day


def test_yaml_matches_code_defaults():
    assert to_dict(load_config("config/default.yaml")) == to_dict(Config())


@pytest.mark.parametrize("ov", [
    {"sizing": {"max_gross": 1.5}},
    {"sizing": {"target_vol": 0}},
    {"universe": {"candidates": ["BTC", "USDT"]}},
    {"rebalance": {"fill": "same_close"}},
    {"live": {"mode": "yolo"}},
    {"signal": {"momentum_entry": 0.0, "momentum_exit": 0.5}},
])
def test_bad_configs_are_rejected(ov):
    with pytest.raises(ValueError):
        with_overrides(Config(), ov)


def test_unknown_keys_are_rejected():
    with pytest.raises(ValueError):
        with_overrides(Config(), {"sizing": {"leverage": 3}})
