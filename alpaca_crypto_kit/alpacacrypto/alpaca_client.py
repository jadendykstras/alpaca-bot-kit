"""Minimal Alpaca REST client for crypto spot (trading + market data).

Plain `requests`, no SDK, so every call the bot makes is visible here.
Keys come from environment variables ALPACA_API_KEY_ID / ALPACA_API_SECRET_KEY
(never from config files, never from an agent's message).

Paper is the default. The live endpoint is only used when BOTH config live.mode is
"live" AND the environment variable ALLOW_LIVE_TRADING is exactly "yes".
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Any

from .config import LiveConfig


class LiveTradingBlocked(RuntimeError):
    pass


def pair(sym: str) -> str:
    """BTC -> BTC/USD (order symbol)."""
    return sym if "/" in sym else f"{sym}/USD"


def base_symbol(alpaca_symbol: str) -> str:
    """BTC/USD or BTCUSD (position symbol) -> BTC."""
    s = alpaca_symbol.replace("/", "")
    return s[:-3] if s.endswith("USD") else s


@dataclass
class Quote:
    bid: float
    ask: float

    @property
    def mid(self) -> float:
        return 0.5 * (self.bid + self.ask)

    @property
    def spread_bps(self) -> float:
        return (self.ask - self.bid) / self.mid * 1e4 if self.mid > 0 else float("inf")


class AlpacaClient:
    def __init__(self, live: LiveConfig, key: str | None = None, secret: str | None = None, session=None):
        import requests

        self.cfg = live
        self.key = key or os.environ.get("ALPACA_API_KEY_ID") or os.environ.get("APCA_API_KEY_ID")
        self.secret = secret or os.environ.get("ALPACA_API_SECRET_KEY") or os.environ.get("APCA_API_SECRET_KEY")
        if not self.key or not self.secret:
            raise RuntimeError("Set ALPACA_API_KEY_ID and ALPACA_API_SECRET_KEY (paper keys) in the environment.")
        if live.mode == "live":
            if os.environ.get("ALLOW_LIVE_TRADING") != "yes":
                raise LiveTradingBlocked("config says live, but ALLOW_LIVE_TRADING=yes is not set. Refusing.")
            self.base = live.live_url
        else:
            self.base = live.paper_url
        self.data = live.data_url
        self.s = session or requests.Session()
        self.s.headers.update({"APCA-API-KEY-ID": self.key, "APCA-API-SECRET-KEY": self.secret,
                               "Content-Type": "application/json"})

    @property
    def is_paper(self) -> bool:
        return self.base == self.cfg.paper_url

    # ------------------------------------------------------------------ trading API
    def _get(self, url: str, **params) -> Any:
        r = self.s.get(url, params=params or None, timeout=30)
        if r.status_code == 404:
            return None
        r.raise_for_status()
        return r.json()

    def account(self) -> dict:
        return self._get(f"{self.base}/v2/account")

    def positions(self) -> list[dict]:
        out = self._get(f"{self.base}/v2/positions") or []
        return [p for p in out if p.get("asset_class") == "crypto"]

    def asset(self, sym: str) -> dict | None:
        return self._get(f"{self.base}/v2/assets/{pair(sym).replace('/', '%2F')}")

    def order_by_client_id(self, client_order_id: str) -> dict | None:
        return self._get(f"{self.base}/v2/orders:by_client_order_id", client_order_id=client_order_id)

    def open_orders(self) -> list[dict]:
        return self._get(f"{self.base}/v2/orders", status="open", limit=500) or []

    def submit_order(self, sym: str, side: str, *, qty: float | None = None, notional: float | None = None,
                     order_type: str = "limit", limit_price: float | None = None,
                     time_in_force: str = "ioc", client_order_id: str | None = None) -> dict:
        if (qty is None) == (notional is None):
            raise ValueError("give exactly one of qty or notional")
        body: dict[str, Any] = {"symbol": pair(sym), "side": side, "type": order_type, "time_in_force": time_in_force}
        if qty is not None:
            body["qty"] = f"{qty:.9f}".rstrip("0").rstrip(".")
        else:
            body["notional"] = f"{notional:.2f}"
        if order_type == "limit":
            if limit_price is None:
                raise ValueError("limit order needs limit_price")
            body["limit_price"] = _fmt_price(limit_price)
        if client_order_id:
            body["client_order_id"] = client_order_id
        r = self.s.post(f"{self.base}/v2/orders", json=body, timeout=30)
        if r.status_code >= 400:
            raise RuntimeError(f"order rejected ({r.status_code}): {r.text[:300]}")
        return r.json()

    # ------------------------------------------------------------------ market data
    def latest_quotes(self, syms: list[str]) -> dict[str, Quote]:
        loc = self.cfg.crypto_loc
        body = self._get(f"{self.data}/v1beta3/crypto/{loc}/latest/quotes", symbols=",".join(pair(s) for s in syms)) or {}
        out = {}
        for p, q in (body.get("quotes") or {}).items():
            bid, ask = float(q.get("bp") or 0), float(q.get("ap") or 0)
            if bid > 0 and ask > 0 and ask >= bid:
                out[base_symbol(p)] = Quote(bid=bid, ask=ask)
        return out


def _fmt_price(p: float) -> str:
    """Limit prices: at most 9 decimals and about 6 significant digits (works for BTC and SHIB alike)."""
    if p >= 1000:
        return f"{p:.2f}"
    if p >= 1:
        return f"{p:.4f}"
    from math import floor, log10

    digits = min(9, max(2, 5 - int(floor(log10(p)))))
    return f"{p:.{digits}f}"
