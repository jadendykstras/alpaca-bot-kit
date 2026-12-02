"""The daily cycle on Alpaca: refresh data -> signal -> targets -> risk -> orders.

Run once a day shortly after 00:00 UTC (7 pm New York time in winter, 8 pm in summer),
when the daily bar has closed. Running more often does nothing new: the plan for a given
bar date is executed once (state/last_run.json), unless --force.

Order handling
  * Only coins in this strategy's universe are touched, and only crypto. Stocks are never touched.
  * Sells go first (marketable limit IOC at bid - 0.40%), then the account is re-read and
    buys are sized to the cash actually available (marketable limit IOC at ask + 0.40%).
    IOC means an unfilled remainder is cancelled; tomorrow's run picks up any gap.
  * Every order carries a client_order_id of the form ack-YYYYMMDD-SYM-side, so a crashed
    and restarted run cannot send the same order twice.
"""

from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from .config import Config
from .data import Panel, fetch_coinbase_daily, latest_complete_day, load_panel
from .portfolio import apply_band, realized_vol, target_weights
from .risk import RiskManager
from .signals import combined_scores, model_positions, momentum_positions, signal_snapshot


def strategy_symbols(cfg: Config) -> list[str]:
    u = cfg.universe
    syms = list(u.core)
    if u.top_k > 0 and u.core_risk_share < 1.0:
        syms += [c for c in u.candidates if c not in syms]
    return syms


def refresh_history(path: str | Path, symbols: list[str], log=print) -> None:
    """Append the newest Coinbase candles to the history file (run on your machine)."""
    path = Path(path)
    old = pd.read_csv(path) if path.exists() else pd.DataFrame(
        columns=["symbol", "time", "open", "high", "low", "close", "volume"])
    frames = [old]
    for sym in symbols:
        have = old[old.symbol == sym]
        start = "2015-01-01" if have.empty else str(pd.to_datetime(int(have.time.max()) - 3 * 86400, unit="s").date())
        frames.append(fetch_coinbase_daily([sym], start=start, log=lambda *_: None))
    df = pd.concat(frames, ignore_index=True)
    df = df.drop_duplicates(["symbol", "time"], keep="last").sort_values(["symbol", "time"])
    tmp = path.with_suffix(".tmp.gz")
    df.to_csv(tmp, index=False, compression="gzip")
    tmp.replace(path)
    log(f"history refreshed: {len(df)} rows, newest {pd.to_datetime(df.time.max(), unit='s').date()}")


def compute_signal(cfg: Config, panel: Panel) -> dict:
    """Scores, volatility and target weights for the last bar in `panel`."""
    models = model_positions(panel, cfg.signal.lookbacks)
    mom = momentum_positions(panel, cfg.signal.momentum_lookbacks, cfg.signal.momentum_entry, cfg.signal.momentum_exit)
    scores = combined_scores(panel, cfg, models=models, momentum=mom)
    vol = realized_vol(panel, cfg.sizing.vol_window)
    w = target_weights(scores, panel, cfg, vol=vol)
    last = panel.dates[-1]
    lr = np.log(panel.close).diff()
    return {
        "bar_date": last,
        "scores": scores.loc[last].fillna(0.0),
        "vol": vol.loc[last],
        "targets": w.loc[last].fillna(0.0),
        "last_log_return": lr.loc[last].fillna(0.0),
        "snapshot": signal_snapshot(panel, cfg),
    }


@dataclass
class Order:
    symbol: str
    side: str
    notional: float | None
    qty: float | None
    limit_price: float | None
    client_order_id: str
    reason: str
    result: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {k: v for k, v in self.__dict__.items()}


def _why(sym: str, score: float, cur: float, new: float, tgt: float, snap: dict) -> str:
    b, m = snap["breakout"], snap["momentum"]
    base = f"score {score:.2f} (breakout {b['models_long']} models long, momentum vote {m['state']})"
    if new == cur:
        if tgt == cur:
            return f"hold at {cur:.1%}: {base}"
        return f"no trade: target {tgt:.1%} vs {cur:.1%} is inside the trading band; {base}"
    if new == 0:
        return f"exit {cur:.1%} -> 0: {base}"
    if cur == 0:
        return f"enter 0 -> {new:.1%}: {base}"
    return f"resize {cur:.1%} -> {new:.1%}: {base}"


def build_plan(cfg: Config, client, panel: Panel, now: datetime | None = None,
               risk: RiskManager | None = None) -> dict:
    """Everything the bot intends to do this run, with reasons. Sends nothing."""
    now = now or datetime.now(timezone.utc)
    lv, rk = cfg.live, cfg.risk
    risk = risk or RiskManager(rk, lv.state_dir)
    sig = compute_signal(cfg, panel)
    syms = strategy_symbols(cfg)

    acct = client.account()
    acct_equity = float(acct["equity"])
    equity = acct_equity * lv.capital_fraction
    buying_power = float(acct.get("non_marginable_buying_power") or acct.get("cash") or 0.0)
    pos = {}
    for p in client.positions():
        sym = p["symbol"].replace("/", "")
        sym = sym[:-3] if sym.endswith("USD") else sym
        pos[sym] = {"qty": float(p["qty"]), "value": float(p["market_value"])}
    managed = [s for s in syms] + [s for s in pos if s not in syms and s in cfg.universe.candidates]
    quotes = client.latest_quotes(managed)

    expected = latest_complete_day(now)
    verdict = risk.check(equity, now, sig["bar_date"], expected,
                         {s: float(sig["last_log_return"].get(s, 0.0)) for s in managed})
    snap = {s["symbol"]: s for s in sig["snapshot"]}
    cur = np.array([pos.get(s, {}).get("value", 0.0) / equity if equity > 0 else 0.0 for s in managed])
    tgt = np.array([float(sig["targets"].get(s, 0.0)) for s in managed])
    if verdict.flatten:
        tgt = np.zeros_like(tgt)
    new = apply_band(cur, tgt, cfg.rebalance.band_abs, cfg.rebalance.band_rel, cfg.rebalance.min_weight)

    coins, orders, notes = [], [], list(verdict.notes)
    stamp = pd.Timestamp(sig["bar_date"]).strftime("%Y%m%d")
    infos = []
    for i, s in enumerate(managed):
        q = quotes.get(s)
        info = {"symbol": s, "score": float(sig["scores"].get(s, 0.0)),
                "vol": None if pd.isna(sig["vol"].get(s, np.nan)) else float(sig["vol"][s]),
                "target_weight": float(tgt[i]), "current_weight": float(cur[i]), "new_weight": float(new[i]),
                "bid": q.bid if q else None, "ask": q.ask if q else None}
        s_snap = snap.get(s, {"breakout": {"models_long": "n/a"}, "momentum": {"state": "n/a"}})
        info["why"] = _why(s, info["score"], cur[i], new[i], tgt[i], s_snap)
        info["detail"] = s_snap
        infos.append((i, s, q, info, (new[i] - cur[i]) * equity))
        coins.append(info)

    def tradeable(s, q, info, delta) -> bool:
        if abs(delta) < lv.min_order_usd:
            if delta != 0:
                info["why"] += f" (skipped: ${abs(delta):.2f} is below the ${lv.min_order_usd:.0f} minimum)"
            return False
        if q is None:
            notes.append(f"{s}: no Alpaca quote, skipped today")
            return False
        if q.spread_bps > lv.max_spread_bps and not verdict.flatten:
            notes.append(f"{s}: spread {q.spread_bps:.0f} bps is above {lv.max_spread_bps:.0f}, skipped today")
            return False
        return True

    turnover_left = rk.max_daily_turnover * equity
    # Pass 1: sells (exits are never capped by the turnover limit).
    for i, s, q, info, delta in infos:
        if delta >= 0 or not tradeable(s, q, info, delta):
            continue
        held_qty = pos.get(s, {}).get("qty", 0.0)
        qty = held_qty if new[i] == 0 else min(held_qty, -delta / q.bid)
        if not verdict.flatten:
            qty = min(qty, rk.max_order_usd / q.bid)
        limit = q.bid * (1 - lv.limit_slippage_bps / 1e4)
        orders.append(Order(s, "sell", None, float(qty), limit if lv.order_style == "marketable_limit" else None,
                            f"ack-{stamp}-{s}-sell", info["why"]))
        turnover_left -= qty * q.bid
    # Pass 2: buys, within risk permissions and what is left of the turnover limit.
    for i, s, q, info, delta in infos:
        if delta <= 0 or not tradeable(s, q, info, delta):
            continue
        if not verdict.buys_allowed:
            info["why"] += " (buy blocked by risk rules)"
            continue
        if s in verdict.blocked_buys:
            info["why"] += f" (buy blocked: {verdict.blocked_buys[s]})"
            continue
        notional = min(delta, rk.max_order_usd, max(turnover_left, 0.0))
        if notional < lv.min_order_usd:
            info["why"] += " (buy skipped: daily turnover limit reached)"
            continue
        limit = q.ask * (1 + lv.limit_slippage_bps / 1e4)
        orders.append(Order(s, "buy", round(notional, 2), None,
                            limit if lv.order_style == "marketable_limit" else None,
                            f"ack-{stamp}-{s}-buy", info["why"]))
        turnover_left -= notional
    orders.sort(key=lambda o: 0 if o.side == "sell" else 1)
    return {
        "bar_date": str(pd.Timestamp(sig["bar_date"]).date()),
        "generated_at": now.isoformat(),
        "mode": "paper" if getattr(client, "is_paper", True) else "LIVE",
        "account": {"equity": acct_equity, "bot_equity": equity, "buying_power": buying_power,
                    "crypto_status": acct.get("crypto_status")},
        "risk": verdict.to_dict(),
        "coins": coins,
        "orders": [o.to_dict() for o in orders],
        "notes": notes,
    }


def execute_plan(plan: dict, client, cfg: Config, force: bool = False, log=print, wait_s: float = 2.0) -> dict:
    """Send the plan's orders (sells first). Refuses to run the same bar date twice."""
    state = Path(cfg.live.state_dir)
    state.mkdir(parents=True, exist_ok=True)
    lock = state / "last_run.json"
    if lock.exists() and not force:
        last = json.loads(lock.read_text())
        if last.get("bar_date") == plan["bar_date"]:
            log(f"already executed for bar {plan['bar_date']} at {last.get('executed_at')}; use --force to rerun")
            plan["skipped"] = "already executed for this bar"
            return plan
    suffix = f"-r{int(time.time()) % 100000}" if force else ""
    sells = [o for o in plan["orders"] if o["side"] == "sell"]
    buys = [o for o in plan["orders"] if o["side"] == "buy"]
    for o in sells + buys:
        if o["side"] == "buy" and o is buys[0] and sells:
            time.sleep(wait_s)   # let sells settle into buying power
        if o["side"] == "buy":
            acct = client.account()
            avail = float(acct.get("non_marginable_buying_power") or acct.get("cash") or 0.0)
            room = avail * 0.995 / (1 + cfg.costs.fee_rate)
            if room < cfg.live.min_order_usd:
                o["result"] = {"status": "skipped", "reason": f"only ${avail:,.2f} buying power left"}
                continue
            o["notional"] = round(min(o["notional"], room), 2)
        cid = o["client_order_id"] + suffix
        if client.order_by_client_id(cid):
            o["result"] = {"status": "skipped", "reason": "an order with this client_order_id already exists"}
            continue
        try:
            res = client.submit_order(o["symbol"], o["side"], qty=o["qty"], notional=o["notional"],
                                      order_type="limit" if o["limit_price"] else "market",
                                      limit_price=o["limit_price"],
                                      time_in_force="ioc" if o["limit_price"] else "gtc",
                                      client_order_id=cid)
            o["result"] = {"status": res.get("status"), "id": res.get("id")}
            log(f"{o['side']} {o['symbol']}: sent ({res.get('status')})")
        except Exception as e:   # one bad order must not stop the exits
            o["result"] = {"status": "error", "reason": str(e)[:300]}
            log(f"{o['side']} {o['symbol']}: ERROR {e}")
    time.sleep(wait_s)
    for o in plan["orders"]:
        if o.get("result", {}).get("id"):
            final = client.order_by_client_id(o["client_order_id"] + suffix) or {}
            o["result"].update({k: final.get(k) for k in ("status", "filled_qty", "filled_avg_price")})
    lock.write_text(json.dumps({"bar_date": plan["bar_date"], "executed_at": datetime.now(timezone.utc).isoformat()}))
    with open(state / "journal.jsonl", "a") as f:
        f.write(json.dumps(plan, default=str) + "\n")
    return plan


def load_live_panel(cfg: Config, refresh: bool | None = None, log=print) -> Panel:
    """History for this strategy's coins, refreshed from Coinbase first (needs internet)."""
    syms = strategy_symbols(cfg)
    path = cfg.live.history_csv
    if cfg.live.refresh_history if refresh is None else refresh:
        refresh_history(path, syms, log=log)
    return load_panel(path, symbols=syms)
