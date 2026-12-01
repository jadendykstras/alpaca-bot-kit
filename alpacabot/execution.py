"""Turn approved target weights into Alpaca-compatible market orders.

Alpaca rules this respects (see curriculum M1):
  * fractional / notional orders: market (or limit/stop) with time_in_force=day only
  * opg ("market on open") orders: whole shares; submit before 09:28 ET or after 19:00 ET
  * no shorting with fractional orders; this kit is long-only anyway
"""

from __future__ import annotations

import math


def _round_qty(qty: float, fractional: bool) -> float:
    if fractional:
        return math.floor(abs(qty) * 1e6) / 1e6 * (1 if qty >= 0 else -1)
    return float(int(qty))  # toward zero


def plan_orders(targets: dict[str, float], positions: dict[str, float], prices: dict[str, float],
                equity: float, cash: float, cfg: dict, cycle_id: str,
                fractionable: dict[str, bool] | None = None, force_flatten: bool = False) -> dict:
    """Returns {"orders": [...], "skipped": [...]}. Sells are listed before buys."""
    ex = cfg["execution"]
    fractionable = fractionable or {}
    tif = "opg" if ex["order_style"] == "moo" else "day"
    sells, buys, skipped = [], [], []
    syms = sorted(set(targets) | {s for s, q in positions.items() if q != 0})
    for s in syms:
        px = prices.get(s)
        if not px or px <= 0 or equity <= 0:
            skipped.append({"symbol": s, "reason": "no price"})
            continue
        qty_now = positions.get(s, 0.0)
        w_now = qty_now * px / equity
        w_tgt = 0.0 if force_flatten else max(0.0, targets.get(s, 0.0))
        frac_ok = ex["fractional"] and fractionable.get(s, True)
        if w_tgt <= 1e-9 and qty_now > 0:  # full exit always allowed
            sells.append(_order(s, "sell", qty_now, px, tif if not _is_frac(qty_now) else "day",
                                cycle_id, f"exit: target 0 from {w_now:.1%}"))
            continue
        diff = w_tgt - w_now
        if abs(diff) < ex["rebalance_band"]:
            if abs(diff) >= 0.0025:  # don't list rounding/slippage noise
                skipped.append({"symbol": s, "reason": f"inside rebalance band ({diff:+.2%})"})
            continue
        qty = _round_qty(diff * equity / px, frac_ok)
        if qty == 0 or abs(qty) * px < ex["min_trade_notional"]:
            skipped.append({"symbol": s, "reason": f"order too small ({abs(qty) * px:.2f} USD)"})
            continue
        side = "buy" if qty > 0 else "sell"
        o = _order(s, side, abs(qty), px, "day" if _is_frac(qty) else tif, cycle_id,
                   f"rebalance {w_now:.1%} -> {w_tgt:.1%}")
        (buys if side == "buy" else sells).append(o)

    # Cash check (cash account, no margin): buys funded by cash + sell proceeds.
    available = cash + sum(o["qty"] * o["ref_price"] for o in sells) - 0.005 * equity
    need = sum(o["qty"] * o["ref_price"] for o in buys)
    if need > available > 0:
        k = available / need
        scaled = []
        for o in buys:
            q = _round_qty(o["qty"] * k, ex["fractional"] and fractionable.get(o["symbol"], True))
            if q <= 0 or q * o["ref_price"] < ex["min_trade_notional"]:
                skipped.append({"symbol": o["symbol"], "reason": "dropped: not enough cash"})
                continue
            o = dict(o, qty=q, notional_est=round(q * o["ref_price"], 2),
                     reason=o["reason"] + f" (scaled x{k:.2f} for cash)")
            scaled.append(o)
        buys = scaled
    elif need > 0 and available <= 0:
        skipped += [{"symbol": o["symbol"], "reason": "dropped: no cash"} for o in buys]
        buys = []
    return {"orders": sells + buys, "skipped": skipped}


def _is_frac(q: float) -> bool:
    return abs(q - round(q)) > 1e-9


def _order(sym: str, side: str, qty: float, px: float, tif: str, cycle_id: str, reason: str) -> dict:
    return {"symbol": sym, "side": side, "type": "market", "qty": round(qty, 6),
            "time_in_force": tif, "ref_price": round(px, 4), "notional_est": round(qty * px, 2),
            "client_order_id": f"ab-{cycle_id}-{sym}-{side}"[:48], "reason": reason}
