import pytest

from alpacabot.brokers import LiveTradingRefused, PaperBroker
from alpacabot.brokers.alpaca_paper import AlpacaPaperBroker
from alpacabot.brokers.base import LiveBrokerStub


def test_paper_broker_costs_and_long_only(cfg):
    b = PaperBroker(10000, cfg)
    f = b.execute([{"symbol": "SPY", "side": "buy", "qty": 10, "client_order_id": "x"}], {"SPY": 100.0})[0]
    assert f["status"] == "filled" and f["fill_price"] > 100.0
    s = b.execute([{"symbol": "SPY", "side": "sell", "qty": 50, "client_order_id": "y"}], {"SPY": 100.0})[0]
    assert s["filled_qty"] == 10  # cannot sell more than held
    assert b.positions() == {}
    assert b.cash < 10000  # paid slippage + fees round trip
    r = b.execute([{"symbol": "GLD", "side": "sell", "qty": 1, "client_order_id": "z"}], {"GLD": 50.0})[0]
    assert r["status"] == "rejected"


def test_alpaca_adapter_refuses_live(monkeypatch):
    with pytest.raises(LiveTradingRefused):
        AlpacaPaperBroker(paper=False)
    monkeypatch.setenv("ALPACA_PAPER_TRADE", "false")
    with pytest.raises(LiveTradingRefused):
        AlpacaPaperBroker()
    monkeypatch.setenv("ALPACA_PAPER_TRADE", "true")
    monkeypatch.setenv("APCA_API_BASE_URL", "https://api.alpaca.markets")
    with pytest.raises(LiveTradingRefused):
        AlpacaPaperBroker()


def test_live_stub_is_unusable():
    with pytest.raises(LiveTradingRefused):
        LiveBrokerStub()
