"""Offline tests of the crypto roles' checks (stdlib unittest, no network, no kit calls).
Run: python -m unittest crypto_ops.test_roles"""
import json
import tempfile
import unittest
from pathlib import Path

from crypto_ops.roles import analyst_note, reporter_note, risk_review


def plan(orders=(), **over):
    p = {"bar_date": "2026-12-01", "mode": "paper",
         "account": {"equity": 100000.0, "bot_equity": 100000.0, "crypto_status": "ACTIVE"},
         "risk": {"buys_allowed": True, "flatten": False, "notes": [], "drawdown": 0.0, "day_change": 0.0},
         "coins": [], "orders": list(orders), "notes": []}
    p.update(over)
    return p


def buy(sym="BTC", usd=20000.0):
    return {"symbol": sym, "side": "buy", "notional": usd, "qty": None, "limit_price": 60000.0,
            "client_order_id": f"ack-20261201-{sym}-buy"}


def sell(sym="ETH", qty=2.0):
    return {"symbol": sym, "side": "sell", "notional": None, "qty": qty, "limit_price": 1600.0,
            "client_order_id": f"ack-20261201-{sym}-sell"}


class RiskOfficer(unittest.TestCase):
    def test_clean_plan_is_go(self):
        go, why = risk_review(plan([sell(), buy()]), kill_switch=False)
        self.assertTrue(go, why)
        self.assertTrue(why[0].startswith("GO"))

    def test_empty_plan_is_go(self):
        self.assertTrue(risk_review(plan(), False)[0])

    def test_live_mode_is_no_go(self):
        self.assertFalse(risk_review(plan(mode="LIVE"), False)[0])

    def test_kill_switch_blocks_buys_but_allows_sells(self):
        self.assertFalse(risk_review(plan([buy()]), True)[0])
        self.assertTrue(risk_review(plan([sell()]), True)[0])

    def test_stale_data_with_buys_is_no_go(self):
        p = plan([buy()], risk={"buys_allowed": False, "flatten": False, "notes": ["Stale data: newest bar ..."]})
        self.assertFalse(risk_review(p, False)[0])

    def test_coin_outside_universe_is_no_go(self):
        self.assertFalse(risk_review(plan([buy("DOGE", 100.0)]), False)[0])

    def test_oversized_order_is_no_go(self):
        self.assertFalse(risk_review(plan([buy(usd=60000.0)]), False)[0])

    def test_buys_above_equity_are_no_go(self):
        p = plan([buy("BTC", 50000.0), buy("ETH", 50001.0)])
        self.assertFalse(risk_review(p, False)[0])

    def test_inactive_crypto_is_no_go(self):
        p = plan(account={"equity": 1.0, "bot_equity": 1.0, "crypto_status": "INACTIVE"})
        self.assertFalse(risk_review(p, False)[0])


class Notes(unittest.TestCase):
    def test_analyst_explains_long_models(self):
        sig = {"bar_date": "2026-12-01", "invested": 0.25, "targets": {"BTC": 0.25},
               "coins": [{"symbol": "BTC", "score": 0.61,
                          "breakout": {"models_long": "5/9", "models": {"20d": {"state": "long", "stop": 58000.0}}},
                          "momentum": {"state": "long", "returns": {"14d": 0.05, "28d": 0.1, "56d": -0.02, "112d": 0.2}}}]}
        text = "\n".join(analyst_note(sig))
        self.assertIn("3 of 4 lookbacks up", text)
        self.assertIn("below 58000", text)

    def test_reporter_reads_last_journal_line(self):
        with tempfile.TemporaryDirectory() as d:
            j = Path(d) / "journal.jsonl"
            j.write_text(json.dumps({"bar_date": "2026-12-01", "risk": {}, "orders": [
                {**buy(), "result": {"status": "filled", "filled_qty": "0.3", "filled_avg_price": "60010"}}]}) + "\n")
            text = "\n".join(reporter_note("Mode paper | equity $100,000.00", j))
            self.assertIn("buy BTC: filled", text)


if __name__ == "__main__":
    unittest.main()
