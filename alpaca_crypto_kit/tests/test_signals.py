import numpy as np
import pandas as pd

from alpacacrypto.config import Config, with_overrides
from alpacacrypto.signals import (combined_scores, donchian_model, ensemble, model_positions,
                                  momentum_state, signal_snapshot)
from alpacacrypto.portfolio import target_weights
from conftest import panel_from


def test_breakout_enters_on_new_high_and_exits_below_trailing_stop():
    close = np.array([10, 11, 12, 11, 13, 14, 15, 14.5, 12.0, 11.0], dtype=float)
    pos, stops = donchian_model(close, np.ones(10, bool), 3)
    # day 2 (12) is the 3-day high -> long; mid = (12+10)/2 = 11
    assert pos[:2].tolist() == [0, 0] and pos[2] == 1 and stops[2] == 11.0
    # day 3 (11): stop = max(11, (12+11)/2=11.5) = 11.5 and 11 < 11.5 -> exit
    assert pos[3] == 0
    # day 4 (13) new 3-day high -> long again; stop ratchets 12 -> 13.5 -> 14.5
    assert pos[4] == 1 and pos[5] == 1 and pos[6] == 1
    # day 7 (14.5): stop = max(14.5, (15+14)/2) = 14.5, close 14.5 not < 14.5 -> still long
    assert pos[7] == 1
    # day 8 (12): below the stop -> flat, and it does not re-enter on the same day
    assert pos[8] == 0 and pos[9] == 0


def test_trailing_stop_never_moves_down():
    rng = np.random.default_rng(1)
    close = 100 * np.exp(np.cumsum(rng.normal(0.002, 0.03, 600)))
    pos, stops = donchian_model(close, np.ones(600, bool), 20)
    for t in range(1, 600):
        if pos[t] == 1 and pos[t - 1] == 1:
            assert stops[t] >= stops[t - 1]


def test_halted_days_keep_state_and_do_not_update():
    close = np.array([1, 2, 3, 4, 4, 4, 1, 1], dtype=float)
    trad = np.array([1, 1, 1, 1, 0, 0, 1, 1], bool)
    pos, _ = donchian_model(close, trad, 3)
    assert pos[3] == 1 and pos[4] == 1 and pos[5] == 1   # carried through the halt
    assert pos[6] == 0                                      # first real print below the stop exits


def test_momentum_vote_hysteresis():
    # rising series -> long; then flat-ish: stays long until 2 of 4 votes turn down
    up = list(np.linspace(100, 200, 130))
    down = list(np.linspace(200, 150, 40))
    close = np.array(up + down)
    st = momentum_state(close, np.ones(len(close), bool), [14, 28, 56, 112])
    assert st[:112].sum() == 0          # needs 112 days of history
    assert st[120] == 1
    assert st[-1] == 0


def test_combined_score_is_between_0_and_1_in_eighteenths(real_panel):
    cfg = Config()
    p = real_panel.slice(symbols=["BTC", "ETH"])
    sc = combined_scores(p, cfg)
    vals = sc.stack().dropna().to_numpy()
    assert vals.min() >= 0 and vals.max() <= 1
    assert np.allclose(vals * 18, np.round(vals * 18))


def test_no_lookahead_targets_match_when_future_is_removed(real_panel):
    cfg = Config()
    p = real_panel.slice(symbols=["BTC", "ETH"])
    full = target_weights(combined_scores(p, cfg), p, cfg)
    for d in ["2017-12-17", "2020-03-12", "2021-11-10", "2022-06-18", "2025-04-01", "2026-11-30"]:
        q = p.slice(end=d)
        part = target_weights(combined_scores(q, cfg), q, cfg)
        assert np.allclose(part.iloc[-1].to_numpy(), full.loc[d].to_numpy(), atol=1e-12), d


def test_no_lookahead_with_satellite(real_panel):
    cfg = with_overrides(Config(), {"universe": {"core_risk_share": 2 / 3, "top_k": 8}})
    full = target_weights(combined_scores(real_panel, cfg), real_panel, cfg)
    for d in ["2021-05-01", "2024-11-15"]:
        q = real_panel.slice(end=d)
        part = target_weights(combined_scores(q, cfg), q, cfg)
        assert np.allclose(part.iloc[-1].to_numpy(), full.loc[d].to_numpy(), atol=1e-12), d


def test_snapshot_explains_each_model(real_panel):
    cfg = Config()
    p = real_panel.slice(end="2024-03-01", symbols=["BTC", "ETH"])
    snap = {s["symbol"]: s for s in signal_snapshot(p, cfg)}
    assert snap["BTC"]["breakout"]["models_long"] == "9/9"
    assert all("stop" in m for m in snap["BTC"]["breakout"]["models"].values())
    assert snap["BTC"]["momentum"]["state"] == "long"
