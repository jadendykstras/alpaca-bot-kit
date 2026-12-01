"""Adapter for Alpaca's PAPER trading API (alpaca-py).

Hard guarantees:
  * constructs TradingClient(paper=True) only; any attempt at live raises
  * refuses to start if ALPACA_PAPER_TRADE is set to anything but true
  * keys come from environment variables, never from config files or chat

alpaca-py is imported lazily so the rest of the kit runs without it.
Verify method names against your installed alpaca-py version (see
CLAUDE_CODE_PROMPT.md, step 3); this file was written without network access.
"""

from __future__ import annotations

import os

from .base import Broker, LiveTradingRefused


def _check_paper_env() -> None:
    flag = os.environ.get("ALPACA_PAPER_TRADE", "true").strip().lower()
    if flag not in ("true", "1", "yes"):
        raise LiveTradingRefused(f"ALPACA_PAPER_TRADE={flag!r}: this kit only runs against paper.")
    base = os.environ.get("APCA_API_BASE_URL", "")
    if base and "paper-api" not in base:
        raise LiveTradingRefused(f"APCA_API_BASE_URL={base!r} is not the paper endpoint.")


class AlpacaPaperBroker(Broker):
    is_paper = True

    def __init__(self, paper: bool = True, api_key: str | None = None, secret_key: str | None = None):
        if paper is not True:
            raise LiveTradingRefused("AlpacaPaperBroker only supports paper=True.")
        _check_paper_env()
        key = api_key or os.environ.get("ALPACA_API_KEY") or os.environ.get("APCA_API_KEY_ID")
        secret = secret_key or os.environ.get("ALPACA_SECRET_KEY") or os.environ.get("APCA_API_SECRET_KEY")
        if not key or not secret:
            raise RuntimeError("Set ALPACA_API_KEY and ALPACA_SECRET_KEY (paper keys) in the environment.")
        from alpaca.trading.client import TradingClient  # lazy import

        self._client = TradingClient(key, secret, paper=True)

    def account(self) -> dict:
        a = self._client.get_account()
        return {"equity": float(a.equity), "cash": float(a.cash), "last_equity": float(a.last_equity)}

    def positions(self) -> dict[str, float]:
        return {p.symbol: float(p.qty) for p in self._client.get_all_positions()}

    def fractionable(self, symbols: list[str]) -> dict[str, bool]:
        out = {}
        for s in symbols:
            a = self._client.get_asset(s)
            out[s] = bool(getattr(a, "fractionable", False)) and bool(getattr(a, "tradable", False))
        return out

    def market_open(self) -> bool:
        return bool(self._client.get_clock().is_open)

    def submit(self, orders: list[dict]) -> list[dict]:
        from alpaca.trading.enums import OrderSide, TimeInForce
        from alpaca.trading.requests import MarketOrderRequest

        acks = []
        for o in orders:
            req = MarketOrderRequest(
                symbol=o["symbol"],
                qty=o["qty"],
                side=OrderSide.BUY if o["side"] == "buy" else OrderSide.SELL,
                time_in_force=TimeInForce.OPG if o["time_in_force"] == "opg" else TimeInForce.DAY,
                client_order_id=o["client_order_id"],
            )
            try:
                r = self._client.submit_order(order_data=req)
                acks.append({**o, "status": str(r.status), "broker_order_id": str(r.id)})
            except Exception as e:  # duplicate client_order_id => already submitted
                acks.append({**o, "status": "error", "error": str(e)})
        return acks

    def order_status(self, client_order_ids: list[str]) -> list[dict]:
        out = []
        for cid in client_order_ids:
            try:
                o = self._client.get_order_by_client_id(cid)
                out.append({"client_order_id": cid, "status": str(o.status),
                            "filled_qty": float(o.filled_qty or 0),
                            "filled_avg_price": float(o.filled_avg_price) if o.filled_avg_price else None})
            except Exception as e:
                out.append({"client_order_id": cid, "status": "unknown", "error": str(e)})
        return out
