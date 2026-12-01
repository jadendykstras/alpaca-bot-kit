import copy

from alpacabot.execution import plan_orders


def test_band_skip_and_full_exit(cfg):
    prices = {"SPY": 100.0, "GLD": 50.0}
    plan = plan_orders({"SPY": 0.105, "GLD": 0.0}, {"SPY": 10.0, "GLD": 1.0}, prices,
                       equity=10000, cash=8950, cfg=cfg, cycle_id="c1")
    syms = {(o["symbol"], o["side"]) for o in plan["orders"]}
    assert ("GLD", "sell") in syms  # full exit is always allowed (tiny position)
    assert not any(o["symbol"] == "SPY" for o in plan["orders"])  # 10% -> 10.5% inside band
    assert any(s["symbol"] == "SPY" for s in plan["skipped"])


def test_sells_before_buys_and_ids_are_deterministic(cfg):
    prices = {"SPY": 100.0, "GLD": 50.0}
    a = plan_orders({"SPY": 0.0, "GLD": 0.3}, {"SPY": 20.0}, prices, equity=10000, cash=8000,
                    cfg=cfg, cycle_id="c2")
    b = plan_orders({"SPY": 0.0, "GLD": 0.3}, {"SPY": 20.0}, prices, equity=10000, cash=8000,
                    cfg=cfg, cycle_id="c2")
    assert [o["side"] for o in a["orders"]] == ["sell", "buy"]
    assert [o["client_order_id"] for o in a["orders"]] == [o["client_order_id"] for o in b["orders"]]


def test_whole_shares_and_opg(cfg):
    c = copy.deepcopy(cfg)
    c["execution"]["fractional"] = False
    c["execution"]["order_style"] = "moo"
    plan = plan_orders({"SPY": 0.255}, {}, {"SPY": 100.0}, equity=10000, cash=10000, cfg=c, cycle_id="c3")
    o = plan["orders"][0]
    assert o["qty"] == 25 and o["time_in_force"] == "opg"


def test_fractional_orders_use_day(cfg):
    plan = plan_orders({"SPY": 0.0123 + 0.02}, {}, {"SPY": 333.0}, equity=10000, cash=10000,
                       cfg=cfg, cycle_id="c4")
    o = plan["orders"][0]
    assert o["qty"] != int(o["qty"]) and o["time_in_force"] == "day"


def test_buys_scaled_to_cash(cfg):
    plan = plan_orders({"SPY": 0.5, "GLD": 0.5}, {}, {"SPY": 100.0, "GLD": 100.0}, equity=10000,
                       cash=3000, cfg=cfg, cycle_id="c5")
    spend = sum(o["qty"] * o["ref_price"] for o in plan["orders"])
    assert spend <= 3000
    assert all("scaled" in o["reason"] for o in plan["orders"])


def test_force_flatten(cfg):
    plan = plan_orders({"SPY": 0.5}, {"SPY": 3.0, "GLD": 2.0}, {"SPY": 100.0, "GLD": 100.0},
                       equity=10000, cash=9500, cfg=cfg, cycle_id="c6", force_flatten=True)
    assert {(o["symbol"], o["side"], o["qty"]) for o in plan["orders"]} == {("SPY", "sell", 3.0), ("GLD", "sell", 2.0)}
