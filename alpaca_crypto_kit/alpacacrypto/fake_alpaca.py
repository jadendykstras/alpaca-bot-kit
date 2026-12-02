"""An in-memory stand-in for Alpaca, for the demo command and the tests.

Fills every order immediately at the quote (or not at all if the limit is not
marketable), charges the configured fee, and remembers client_order_ids. It cannot
place real orders and never touches the network.
"""

from __future__ import annotations

import uuid

from .alpaca_client import Quote, base_symbol


class FakeAlpaca:
    is_paper = True

    def __init__(self, cash: float = 100_000.0, prices: dict[str, float] | None = None,
                 spread_bps: float = 4.0, fee_rate: float = 0.0025):
        self.cash = cash
        self.qty: dict[str, float] = {}
        self.prices = dict(prices or {})
        self.spread_bps = spread_bps
        self.fee_rate = fee_rate
        self.orders: dict[str, dict] = {}
        self.sent: list[dict] = []

    def quote(self, sym: str) -> Quote | None:
        p = self.prices.get(sym)
        if not p:
            return None
        h = p * self.spread_bps / 2e4
        return Quote(bid=p - h, ask=p + h)

    def equity(self) -> float:
        return self.cash + sum(q * self.prices.get(s, 0.0) for s, q in self.qty.items())

    def account(self) -> dict:
        return {"equity": f"{self.equity():.2f}", "cash": f"{self.cash:.2f}",
                "non_marginable_buying_power": f"{max(self.cash, 0.0):.2f}", "crypto_status": "ACTIVE"}

    def positions(self) -> list[dict]:
        return [{"symbol": f"{s}USD", "qty": str(q), "market_value": str(q * self.prices.get(s, 0.0)),
                 "asset_class": "crypto"} for s, q in self.qty.items() if q > 0]

    def latest_quotes(self, syms):
        return {s: q for s in syms if (q := self.quote(s)) is not None}

    def order_by_client_id(self, cid: str):
        return self.orders.get(cid)

    def submit_order(self, sym, side, *, qty=None, notional=None, order_type="limit", limit_price=None,
                     time_in_force="ioc", client_order_id=None):
        sym = base_symbol(sym)
        if client_order_id in self.orders:
            raise RuntimeError("duplicate client_order_id")
        q = self.quote(sym)
        px = q.ask if side == "buy" else q.bid
        filled = 0.0
        marketable = order_type == "market" or (side == "buy" and limit_price >= px) or (side == "sell" and limit_price <= px)
        if marketable:
            if side == "buy":
                amount = notional if notional is not None else qty * px
                amount = min(amount, self.cash / (1 + self.fee_rate))
                filled = amount / px
                self.cash -= amount * (1 + self.fee_rate)
                self.qty[sym] = self.qty.get(sym, 0.0) + filled
            else:
                filled = min(qty if qty is not None else notional / px, self.qty.get(sym, 0.0))
                self.qty[sym] = self.qty.get(sym, 0.0) - filled
                self.cash += filled * px * (1 - self.fee_rate)
        o = {"id": str(uuid.uuid4()), "client_order_id": client_order_id, "symbol": f"{sym}/USD", "side": side,
             "status": "filled" if filled > 0 else "canceled", "filled_qty": str(filled),
             "filled_avg_price": str(px) if filled > 0 else None}
        self.orders[client_order_id] = o
        self.sent.append(o)
        return o
