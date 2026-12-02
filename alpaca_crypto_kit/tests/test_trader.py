import json
from pathlib import Path

import pandas as pd
import pytest

from alpacacrypto.alpaca_client import AlpacaClient, LiveTradingBlocked, _fmt_price
from alpacacrypto.config import Config, with_overrides
from alpacacrypto.fake_alpaca import FakeAlpaca
from alpacacrypto.risk import RiskManager
from alpacacrypto.trader import build_plan, execute_plan


def setup(real_panel, day, tmp_state, cash=100_000.0, holdings=None, cfg=None):
    cfg = cfg or Config()
    cfg.live.state_dir = tmp_state
    p = real_panel.slice(end=day, symbols=["BTC", "ETH"])
    prices = {s: float(p.close[s].iloc[-1]) for s in ["BTC", "ETH"]}
    fake = FakeAlpaca(cash=cash, prices=prices)
    for s, q in (holdings or {}).items():
        fake.qty[s] = q
        fake.cash -= q * prices[s]
    now = (pd.Timestamp(day) + pd.Timedelta(days=1, minutes=5)).tz_localize("UTC").to_pydatetime()
    return cfg, p, fake, now


def test_uptrend_buys_with_ids_and_limits(real_panel, tmp_state):
    cfg, p, fake, now = setup(real_panel, "2024-03-01", tmp_state)
    plan = build_plan(cfg, fake, p, now=now, risk=RiskManager(cfg.risk, tmp_state))
    sides = [o["side"] for o in plan["orders"]]
    assert sides == ["buy", "buy"]
    for o in plan["orders"]:
        assert o["client_order_id"] == f"ack-20240301-{o['symbol']}-buy"
        assert o["notional"] <= cfg.risk.max_order_usd
        assert o["limit_price"] > fake.prices[o["symbol"]]          # marketable limit above the ask
    plan = execute_plan(plan, fake, cfg, log=lambda *_: None, wait_s=0)
    assert all(o["result"]["status"] == "filled" for o in plan["orders"])
    assert fake.cash >= 0


def test_same_bar_is_not_traded_twice(real_panel, tmp_state):
    cfg, p, fake, now = setup(real_panel, "2024-03-01", tmp_state)
    rm = RiskManager(cfg.risk, tmp_state)
    execute_plan(build_plan(cfg, fake, p, now=now, risk=rm), fake, cfg, log=lambda *_: None, wait_s=0)
    n = len(fake.sent)
    again = execute_plan(build_plan(cfg, fake, p, now=now, risk=rm), fake, cfg, log=lambda *_: None, wait_s=0)
    assert again.get("skipped") and len(fake.sent) == n


def test_downtrend_sells_everything_held(real_panel, tmp_state):
    cfg, p, fake, now = setup(real_panel, "2026-12-01", tmp_state, holdings={"BTC": 0.5, "ETH": 5.0})
    plan = build_plan(cfg, fake, p, now=now, risk=RiskManager(cfg.risk, tmp_state))
    assert [(o["side"], o["symbol"]) for o in plan["orders"]] == [("sell", "BTC"), ("sell", "ETH")]
    execute_plan(plan, fake, cfg, log=lambda *_: None, wait_s=0)
    assert fake.qty["BTC"] == 0 and fake.qty["ETH"] == 0


def test_kill_switch_file_flattens_and_blocks_buys(real_panel, tmp_state):
    cfg, p, fake, now = setup(real_panel, "2024-03-01", tmp_state, holdings={"BTC": 0.3})
    rm = RiskManager(cfg.risk, tmp_state)
    rm.kill_file.write_text("manual stop")
    plan = build_plan(cfg, fake, p, now=now, risk=rm)
    assert plan["risk"]["flatten"] and not plan["risk"]["buys_allowed"]
    assert [o["side"] for o in plan["orders"]] == ["sell"]


def test_drawdown_trips_kill_switch(real_panel, tmp_state):
    cfg, p, fake, now = setup(real_panel, "2024-03-01", tmp_state)
    rm = RiskManager(cfg.risk, tmp_state)
    rm.state.peak_equity = 200_000.0          # equity 100k = -50% from peak
    plan = build_plan(cfg, fake, p, now=now, risk=rm)
    assert Path(tmp_state, "KILL_SWITCH").exists()
    assert plan["risk"]["flatten"] and plan["orders"] == []


def test_stale_data_blocks_buys(real_panel, tmp_state):
    cfg, p, fake, _ = setup(real_panel, "2024-03-01", tmp_state)
    late = (pd.Timestamp("2024-03-05")).tz_localize("UTC").to_pydatetime()
    plan = build_plan(cfg, fake, p, now=late, risk=RiskManager(cfg.risk, tmp_state))
    assert not plan["risk"]["buys_allowed"] and plan["orders"] == []


def test_daily_loss_halt_blocks_buys(real_panel, tmp_state):
    cfg, p, fake, now = setup(real_panel, "2024-03-01", tmp_state)
    rm = RiskManager(cfg.risk, tmp_state)
    rm.state.day = now.date().isoformat()
    rm.state.day_start_equity = 120_000.0      # down 16.7% today
    rm.state.peak_equity = 120_000.0
    plan = build_plan(cfg, fake, p, now=now, risk=rm)
    assert not plan["risk"]["buys_allowed"] and plan["orders"] == []


def test_capital_fraction_limits_the_bot(real_panel, tmp_state):
    cfg = with_overrides(Config(), {"live": {"capital_fraction": 0.2}})
    cfg, p, fake, now = setup(real_panel, "2024-03-01", tmp_state, cfg=cfg)
    plan = build_plan(cfg, fake, p, now=now, risk=RiskManager(cfg.risk, tmp_state))
    assert plan["account"]["bot_equity"] == pytest.approx(20_000.0)
    assert sum(o["notional"] for o in plan["orders"]) <= 20_000.0


def test_tiny_orders_are_skipped(real_panel, tmp_state):
    cfg, p, fake, now = setup(real_panel, "2024-03-01", tmp_state, cash=15.0)
    plan = build_plan(cfg, fake, p, now=now, risk=RiskManager(cfg.risk, tmp_state))
    assert plan["orders"] == []


def test_live_needs_env_var(monkeypatch):
    monkeypatch.delenv("ALLOW_LIVE_TRADING", raising=False)
    cfg = with_overrides(Config(), {"live": {"mode": "live"}})
    with pytest.raises(LiveTradingBlocked):
        AlpacaClient(cfg.live, key="k", secret="s")
    paper = AlpacaClient(Config().live, key="k", secret="s")
    assert paper.is_paper and "paper-api" in paper.base


def test_price_formatting():
    assert _fmt_price(64123.456) == "64123.46"
    assert _fmt_price(2.345678) == "2.3457"
    assert float(_fmt_price(0.0000123456)) == pytest.approx(0.0000123456, rel=1e-4)
