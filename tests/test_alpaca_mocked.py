"""Offline tests of the alpaca-py adapters (CLAUDE_CODE_PROMPT.md step 2.3).

alpaca-py is replaced by small fakes injected into sys.modules, so these tests make no network calls and
pass whether or not alpaca-py is installed. scripts/remote_checks.py separately checks the real names exist.
"""

import importlib.util
import sys
import types
from enum import Enum
from pathlib import Path
from types import SimpleNamespace

import pandas as pd
import pytest

from alpacabot.brokers import LiveTradingRefused
from alpacabot.brokers.alpaca_paper import AlpacaPaperBroker

KIT = Path(__file__).resolve().parents[1]


# ------------------------------------------------------------------ fakes
class OrderSide(Enum):
    BUY = "buy"
    SELL = "sell"


class TimeInForce(Enum):
    DAY = "day"
    OPG = "opg"


class MarketOrderRequest:
    def __init__(self, **kw):
        self.__dict__.update(kw)


class FakeTradingClient:
    instances: list = []

    def __init__(self, key, secret, paper=None):
        self.key, self.secret, self.paper = key, secret, paper
        self.submitted: list = []
        self.orders: dict = {}
        FakeTradingClient.instances.append(self)

    def get_account(self):
        return SimpleNamespace(equity="1000.50", cash="250.25", last_equity="990")

    def get_all_positions(self):
        return [SimpleNamespace(symbol="SPY", qty="3.5"), SimpleNamespace(symbol="GLD", qty="2")]

    def get_asset(self, symbol):
        return {"SPY": SimpleNamespace(fractionable=True, tradable=True),
                "DBC": SimpleNamespace(fractionable=False, tradable=True),
                "XXX": SimpleNamespace(fractionable=True, tradable=False)}[symbol]

    def get_clock(self):
        return SimpleNamespace(is_open=True)

    def submit_order(self, order_data):
        if order_data.client_order_id in self.orders:
            raise RuntimeError("client_order_id must be unique")
        self.submitted.append(order_data)
        self.orders[order_data.client_order_id] = order_data
        return SimpleNamespace(status="accepted", id=f"broker-{len(self.submitted)}")

    def get_order_by_client_id(self, cid):
        if cid not in self.orders:
            raise RuntimeError("order not found")
        return SimpleNamespace(status="filled", filled_qty="3", filled_avg_price="101.25")


class StockBarsRequest:
    def __init__(self, **kw):
        self.__dict__.update(kw)


class Adjustment(Enum):
    ALL = "all"


class DataFeed(Enum):
    SIP = "sip"


class TimeFrame:
    Day = "1Day"
    Minute = "1Min"


class FakeDataClient:
    instances: list = []
    frame: pd.DataFrame | None = None

    def __init__(self, key, secret):
        self.requests: list = []
        FakeDataClient.instances.append(self)

    def get_stock_bars(self, req):
        self.requests.append(req)
        return SimpleNamespace(df=FakeDataClient.frame)


@pytest.fixture
def fake_alpaca(monkeypatch):
    FakeTradingClient.instances.clear()
    FakeDataClient.instances.clear()
    mods = {
        "alpaca": {},
        "alpaca.trading": {},
        "alpaca.trading.client": {"TradingClient": FakeTradingClient},
        "alpaca.trading.enums": {"OrderSide": OrderSide, "TimeInForce": TimeInForce},
        "alpaca.trading.requests": {"MarketOrderRequest": MarketOrderRequest},
        "alpaca.data": {},
        "alpaca.data.historical": {"StockHistoricalDataClient": FakeDataClient},
        "alpaca.data.enums": {"Adjustment": Adjustment, "DataFeed": DataFeed},
        "alpaca.data.requests": {"StockBarsRequest": StockBarsRequest},
        "alpaca.data.timeframe": {"TimeFrame": TimeFrame},
    }
    for name, attrs in mods.items():
        m = types.ModuleType(name)
        m.__dict__.update(attrs)
        monkeypatch.setitem(sys.modules, name, m)
    for k in ("ALPACA_PAPER_TRADE", "APCA_API_BASE_URL", "APCA_API_KEY_ID", "APCA_API_SECRET_KEY"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("ALPACA_API_KEY", "test-key")
    monkeypatch.setenv("ALPACA_SECRET_KEY", "test-secret")


# ------------------------------------------------------------------ trading adapter
def test_builds_paper_client_from_env(fake_alpaca):
    AlpacaPaperBroker()
    c = FakeTradingClient.instances[-1]
    assert c.paper is True and c.key == "test-key" and c.secret == "test-secret"


def test_missing_keys_raise_before_any_client(fake_alpaca, monkeypatch):
    monkeypatch.delenv("ALPACA_API_KEY")
    with pytest.raises(RuntimeError, match="ALPACA_API_KEY"):
        AlpacaPaperBroker()
    assert FakeTradingClient.instances == []


def test_live_guards_refuse_before_any_client(fake_alpaca, monkeypatch):
    with pytest.raises(LiveTradingRefused):
        AlpacaPaperBroker(paper=False)
    monkeypatch.setenv("ALPACA_PAPER_TRADE", "false")
    with pytest.raises(LiveTradingRefused):
        AlpacaPaperBroker()
    monkeypatch.setenv("ALPACA_PAPER_TRADE", "true")
    monkeypatch.setenv("APCA_API_BASE_URL", "https://api.alpaca.markets")
    with pytest.raises(LiveTradingRefused):
        AlpacaPaperBroker()
    assert FakeTradingClient.instances == []


def test_account_positions_clock_and_fractionable(fake_alpaca):
    b = AlpacaPaperBroker()
    assert b.account() == {"equity": 1000.5, "cash": 250.25, "last_equity": 990.0}
    assert b.positions() == {"SPY": 3.5, "GLD": 2.0}
    assert b.market_open() is True
    assert b.fractionable(["SPY", "DBC", "XXX"]) == {"SPY": True, "DBC": False, "XXX": False}


def test_submit_maps_fields_and_reports_duplicates(fake_alpaca):
    b = AlpacaPaperBroker()
    orders = [
        {"symbol": "SPY", "side": "buy", "qty": 3, "time_in_force": "opg", "client_order_id": "c1"},
        {"symbol": "GLD", "side": "sell", "qty": 2, "time_in_force": "day", "client_order_id": "c2"},
    ]
    acks = b.submit(orders)
    sent = FakeTradingClient.instances[-1].submitted
    assert [(r.symbol, r.qty, r.side, r.time_in_force, r.client_order_id) for r in sent] == [
        ("SPY", 3, OrderSide.BUY, TimeInForce.OPG, "c1"),
        ("GLD", 2, OrderSide.SELL, TimeInForce.DAY, "c2"),
    ]
    assert [a["status"] for a in acks] == ["accepted", "accepted"]
    assert acks[0]["broker_order_id"] == "broker-1"

    again = b.submit(orders[:1])  # same client_order_id: the broker rejects, the adapter reports it
    assert again[0]["status"] == "error" and "unique" in again[0]["error"]
    assert len(sent) == 2


def test_order_status_found_and_missing(fake_alpaca):
    b = AlpacaPaperBroker()
    b.submit([{"symbol": "SPY", "side": "buy", "qty": 3, "time_in_force": "day", "client_order_id": "c1"}])
    found, missing = b.order_status(["c1", "nope"])
    assert found == {"client_order_id": "c1", "status": "filled", "filled_qty": 3.0, "filled_avg_price": 101.25}
    assert missing["status"] == "unknown" and "not found" in missing["error"]


# ------------------------------------------------------------------ data script
def _load_fetch_data():
    spec = importlib.util.spec_from_file_location("fetch_data_under_test", KIT / "scripts" / "fetch_data.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _bars_frame(symbols):
    ts = pd.to_datetime(["2026-11-27 05:00", "2026-11-28 05:00", "2026-12-01 05:00"], utc=True)
    rows = []
    for i, s in enumerate(symbols):
        for j, t in enumerate(ts):
            p = 100.0 + i + j
            rows.append({"symbol": s, "timestamp": t, "open": p, "high": p + 1, "low": p - 1, "close": p + 0.5,
                         "volume": 1000 + j, "trade_count": 10, "vwap": p})
    return pd.DataFrame(rows).set_index(["symbol", "timestamp"])


def test_bars_request_uses_adjusted_sip(fake_alpaca):
    fd = _load_fetch_data()
    FakeDataClient.frame = _bars_frame(["SPY"])
    client = fd._client()
    df = fd._bars(client, ["SPY"], TimeFrame.Day, "start", "end")
    req = client.requests[-1]
    assert req.symbol_or_symbols == ["SPY"] and req.timeframe == TimeFrame.Day
    assert req.adjustment is Adjustment.ALL and req.feed is DataFeed.SIP
    assert req.start == "start" and req.end == "end"
    assert df is FakeDataClient.frame


def test_fetch_main_writes_one_csv_per_symbol(fake_alpaca, monkeypatch, cfg):
    from alpacabot.config import all_symbols

    fd = _load_fetch_data()
    syms = all_symbols(cfg)
    FakeDataClient.frame = _bars_frame(syms)
    monkeypatch.setattr(fd, "load_config", lambda path=None: cfg)
    monkeypatch.setattr(sys, "argv", ["fetch_data.py"])
    fd.main()
    out = Path(cfg["data"]["dir"])
    for s in syms:
        d = pd.read_csv(out / f"{s}.csv")
        assert list(d.columns) == ["date", "open", "high", "low", "close", "volume"]
        assert list(d["date"]) == ["2026-11-27", "2026-11-28", "2026-12-01"]  # UTC bar times -> NY dates
    assert FakeDataClient.instances[-1].requests[-1].timeframe == TimeFrame.Day
