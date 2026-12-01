"""In-process paper broker used by the backtester and dry runs.

Fills market orders at a reference price adjusted for slippage and charges the
regulatory fee model, so results are more conservative than Alpaca's own paper
engine (which fills at the quote with no impact).
"""

from __future__ import annotations

from ..costs import fill_price, regulatory_fees
from .base import Broker


class PaperBroker(Broker):
    is_paper = True

    def __init__(self, cash: float, cfg: dict, cost_mult: float = 1.0):
        self.cash = float(cash)
        self.cfg = cfg
        self.cost_mult = cost_mult
        self._pos: dict[str, float] = {}
        self.last_prices: dict[str, float] = {}
        self.last_equity = float(cash)
        self.fills: list[dict] = []
        self.fees_paid = 0.0
        self.turnover = 0.0

    # -- state -------------------------------------------------------------
    def positions(self) -> dict[str, float]:
        return {s: q for s, q in self._pos.items() if abs(q) > 1e-12}

    def mark(self, prices: dict[str, float]) -> float:
        self.last_prices.update({s: p for s, p in prices.items() if p == p})
        return self.equity()

    def equity(self) -> float:
        return self.cash + sum(q * self.last_prices.get(s, 0.0) for s, q in self._pos.items())

    def account(self) -> dict:
        return {"equity": self.equity(), "cash": self.cash, "last_equity": self.last_equity}

    # -- trading -----------------------------------------------------------
    def execute(self, orders: list[dict], prices: dict[str, float], date: str = "") -> list[dict]:
        """Fill each order at prices[symbol] (e.g. the next open) with costs."""
        out = []
        for o in orders:
            s, side, qty = o["symbol"], o["side"], float(o["qty"])
            ref = prices.get(s)
            if ref is None or ref != ref or ref <= 0:
                out.append({**o, "status": "rejected", "reason": "no fill price"})
                continue
            if side == "sell":
                qty = min(qty, self._pos.get(s, 0.0))
                if qty <= 0:
                    out.append({**o, "status": "rejected", "reason": "nothing to sell (long-only)"})
                    continue
            px = fill_price(ref, side, self.cfg, self.cost_mult)
            fee = regulatory_fees(side, qty, px, self.cfg, self.cost_mult)
            if side == "buy":
                cost = qty * px + fee
                if cost > self.cash + 1e-6:
                    qty = max(0.0, (self.cash - fee) / px)
                    cost = qty * px + fee
                    if qty <= 0:
                        out.append({**o, "status": "rejected", "reason": "insufficient cash"})
                        continue
                self.cash -= cost
                self._pos[s] = self._pos.get(s, 0.0) + qty
            else:
                self.cash += qty * px - fee
                self._pos[s] = self._pos.get(s, 0.0) - qty
            self.fees_paid += fee
            self.turnover += qty * px
            self.last_prices[s] = ref
            fill = {**o, "status": "filled", "filled_qty": qty, "fill_price": px, "fee": fee,
                    "slippage_bps": (px / ref - 1) * 1e4 * (1 if side == "buy" else -1), "date": date}
            self.fills.append(fill)
            out.append(fill)
        return out

    def submit(self, orders: list[dict]) -> list[dict]:
        """Dry-run submission: fill immediately at each order's reference price."""
        return self.execute(orders, {o["symbol"]: o["ref_price"] for o in orders})
