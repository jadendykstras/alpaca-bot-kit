"""Trading cost model for US stocks/ETFs on Alpaca.

Alpaca charges no commission on stocks/ETFs, but sells carry pass-through
regulatory fees (SEC fee on principal, FINRA TAF per share, capped) and the CAT
fee applies per share on both sides. Rates change; the defaults in config are
deliberately conservative placeholders. Check https://alpaca.markets/disclosures.

Slippage is the larger cost in practice. Alpaca's paper engine fills at the
quote with no market impact, so the backtest must charge it explicitly.
"""

from __future__ import annotations


def fill_price(ref_price: float, side: str, cfg: dict, cost_mult: float = 1.0) -> float:
    slip = cfg["costs"]["slippage_bps"] * cost_mult / 1e4
    return ref_price * (1 + slip) if side == "buy" else ref_price * (1 - slip)


def regulatory_fees(side: str, qty: float, price: float, cfg: dict, cost_mult: float = 1.0) -> float:
    c = cfg["costs"]
    qty = abs(qty)
    fee = qty * c["cat_per_share"]
    if side == "sell":
        fee += qty * price * c["sec_fee_per_million"] / 1e6
        fee += min(qty * c["taf_per_share"], c["taf_cap"])
    return fee * cost_mult
