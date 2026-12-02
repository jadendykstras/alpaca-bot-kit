import numpy as np
import pandas as pd
import pytest

from alpacacrypto.backtest import buy_and_hold, run_backtest
from alpacacrypto.config import Config, with_overrides
from alpacacrypto.metrics import summarize
from alpacacrypto.portfolio import apply_band, target_weights
from alpacacrypto.signals import combined_scores
from conftest import make_long, panel_from
from alpacacrypto.data import build_panel


def test_band_rules():
    cur = np.array([0.0, 0.10, 0.10, 0.10, 0.0])
    tgt = np.array([0.004, 0.0, 0.12, 0.20, 0.02])
    out = apply_band(cur, tgt, band_abs=0.01, band_rel=0.25, min_weight=0.005)
    assert out[0] == 0.0          # below min weight: no entry
    assert out[1] == 0.0          # zero target: full exit
    assert out[2] == 0.10         # 0.02 change < max(0.01, 0.25*0.12=0.03): no trade
    assert out[3] == 0.20         # 0.10 change >= 0.05: resize
    assert out[4] == 0.02         # entry above band


def test_weights_respect_caps(real_panel):
    for ov in [{}, {"sizing": {"target_vol": 1.0}}, {"universe": {"core_risk_share": 0.5, "top_k": 8}}]:
        cfg = with_overrides(Config(), ov)
        w = target_weights(combined_scores(real_panel, cfg), real_panel, cfg)
        assert (w.sum(axis=1) <= cfg.sizing.max_gross + 1e-9).all()
        assert (w <= cfg.sizing.max_weight + 1e-9).all().all()
        assert (w >= 0).all().all()


def test_btc_gate_blocks_satellite(real_panel):
    cfg = with_overrides(Config(), {"universe": {"core_risk_share": 0.5, "top_k": 8, "btc_gate": True}})
    sc = combined_scores(real_panel, cfg)
    w = target_weights(sc, real_panel, cfg)
    off = sc["BTC"] < 0.5
    sat = [c for c in w.columns if c not in ("BTC", "ETH")]
    assert (w.loc[off, sat].sum(axis=1) == 0).all()


def test_fee_is_charged_once_on_entry_and_fill_is_next_open():
    n = 10
    prices = {"BTC": [100.0] * n}
    opens = {"BTC": [100.0] * 3 + [110.0] + [100.0] * (n - 4)}   # day-3 open differs from day-2 close
    p = build_panel(make_long(prices, opens=opens))
    cfg = with_overrides(Config(), {"universe": {"candidates": ["BTC"], "core": ["BTC"]}})
    tg = pd.DataFrame(0.0, index=p.dates, columns=["BTC"])
    tg.iloc[2:] = 0.5                               # decided at close of day 2
    r = run_backtest(p, tg, cfg)
    rate = cfg.costs.rate("BTC")
    assert r.equity.iloc[2] == pytest.approx(1.0)
    tr = r.trades.iloc[0]
    assert tr["date"] == p.dates[3]                 # filled the next day...
    units = 0.5 / 110.0                             # ...at the next day's open (110)
    exp_cash = 1.0 - 0.5 - 0.5 * rate
    assert r.equity.iloc[3] == pytest.approx(exp_cash + units * 100.0)
    assert len(r.trades) == 1                       # constant target, no churn


def test_cash_never_negative_and_no_leverage(real_panel):
    cfg = with_overrides(Config(), {"sizing": {"target_vol": 1.0}})
    w = target_weights(combined_scores(real_panel, cfg), real_panel, cfg)
    r = run_backtest(real_panel, w, cfg, start="2016-07-20")
    assert (r.weights.sum(axis=1) <= 1.0 + 1e-6).all()
    assert r.equity.min() > 0


def test_no_edge_on_random_walks():
    """On fair-game random prices (expected price change zero) there is nothing to find.
    Before costs the strategy's average return must be statistically indistinguishable from
    zero (a look-ahead bug would show up here as a large positive number), and costs must
    make it worse. Plain zero-drift log walks would not do: their expected price change is
    positive (exp(sigma^2/2) > 1)."""
    rng = np.random.default_rng(42)
    pre, post = [], []
    for k in range(30):
        n = 1200
        btc = 100 * np.exp(np.cumsum(rng.normal(-0.035 ** 2 / 2, 0.035, n)))
        eth = 50 * np.exp(np.cumsum(rng.normal(-0.045 ** 2 / 2, 0.045, n)))
        p = panel_from({"BTC": list(btc), "ETH": list(eth)})
        cfg = Config()
        w = target_weights(combined_scores(p, cfg), p, cfg)
        free = with_overrides(cfg, {"costs": {"fee_rate": 0.0, "slippage_rate": 0.0}})
        r0 = run_backtest(p, w, free, start=p.dates[400])
        r1 = run_backtest(p, w, cfg, start=p.dates[400])
        pre.append(r0.returns.mean() * 365)
        post.append(r1.returns.mean() * 365)
    pre, post = np.array(pre), np.array(post)
    se = pre.std(ddof=1) / np.sqrt(len(pre))
    assert abs(pre.mean()) < 3 * se, (pre.mean(), se)
    assert post.mean() < pre.mean()


def test_look_ahead_would_be_caught():
    """Sanity check of the test above: cheating by one day produces a huge 'edge'."""
    rng = np.random.default_rng(3)
    n = 1200
    btc = 100 * np.exp(np.cumsum(rng.normal(-0.035 ** 2 / 2, 0.035, n)))
    p = panel_from({"BTC": list(btc)})
    cfg = with_overrides(Config(), {"universe": {"core": ["BTC"]}})
    cheat = (p.close["BTC"].shift(-1) > p.close["BTC"]).astype(float).to_frame("BTC") * 0.5
    r = run_backtest(p, cheat, cfg, start=p.dates[10])
    assert r.returns.mean() * 365 > 1.0


def test_buy_and_hold_benchmark_matches_price(real_panel):
    cfg = Config()
    r = buy_and_hold(real_panel, ["BTC"], cfg, start="2020-01-01", end="2020-12-31")
    px = real_panel.close["BTC"]
    expect = px.loc["2020-12-31"] / real_panel.open["BTC"].loc["2020-01-02"]
    rate = cfg.costs.rate("BTC")
    assert r.equity.iloc[-1] == pytest.approx(expect * (1 - rate) / (1), rel=2e-3)
