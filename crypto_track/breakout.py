"""Jax's crypto breakout rule ("rule F" in the old bot), daily bars, as a standalone backtest.

The rule is copied from the old bot (archive-2026-12-01/code/bot/agents.py, _crypto_breakout) and is NOT tuned here:
  universe  BTC, ETH, SOL, XRP, AVAX, LINK, LTC (USD pairs; the old bot left ADA out)
  entry     daily close above the highest high of the previous 20 days, only while BTC's close is above its
            100-day average; strongest breakouts first; at most 4 positions, each sized at 1/4 of equity
  exit      daily close below the lowest low of the previous 10 days, or 60 days held
  stop      half a 14-day ATR under the 10-day low (never tighter than 2%, never wider than 45%), checked intraday
Signals use the completed daily bar; orders fill at the NEXT day's open (no look-ahead). Costs: Alpaca's 0.25%
crypto fee per side plus 0.05% slippage per side. Missing days stay missing: nothing is forward-filled.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

MAJORS = ["BTC/USD", "ETH/USD", "SOL/USD", "XRP/USD", "AVAX/USD", "LINK/USD", "LTC/USD"]
BTC = "BTC/USD"


@dataclass(frozen=True)
class Params:
    entry_lookback: int = 20
    exit_lookback: int = 10
    btc_sma: int = 100
    max_positions: int = 4
    atr_period: int = 14
    stop_atr_mult: float = 0.5
    min_stop: float = 0.02
    max_stop: float = 0.45
    max_hold_days: int = 60
    fee: float = 0.0025
    slippage: float = 0.0005
    initial_equity: float = 10_000.0


@dataclass
class Result:
    returns: pd.Series      # daily returns from the first day every indicator exists
    equity: pd.Series
    exposure: pd.Series     # invested value / equity, at each close
    n_positions: pd.Series
    trades: pd.DataFrame    # symbol, entry_date, exit_date, entry_px, exit_px, stop, ret (net), reason


def align(bars: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    idx = pd.DatetimeIndex(sorted(set().union(*[df.index for df in bars.values()])))
    return {s: df.reindex(idx)[["open", "high", "low", "close"]].astype(float) for s, df in bars.items()}


def simulate(bars: dict[str, pd.DataFrame], p: Params = Params(), cost_mult: float = 1.0) -> Result:
    data = align(bars)
    syms = list(data)
    idx = data[syms[0]].index
    O, H, L, C = (np.column_stack([data[s][k].to_numpy() for s in syms]) for k in ("open", "high", "low", "close"))
    T, N = C.shape
    Hd, Ld, Cd = (pd.DataFrame(a, index=idx, columns=syms) for a in (H, L, C))

    prior_high = Hd.shift(1).rolling(p.entry_lookback, min_periods=p.entry_lookback).max().to_numpy()
    prior_low = Ld.shift(1).rolling(p.exit_lookback, min_periods=p.exit_lookback).min().to_numpy()
    low_incl = Ld.rolling(p.exit_lookback, min_periods=p.exit_lookback).min().to_numpy()
    pc = Cd.shift(1)
    tr = np.fmax(np.fmax((Hd - Ld).to_numpy(), (Hd - pc).abs().to_numpy()), (Ld - pc).abs().to_numpy())
    tr[np.isnan(pc.to_numpy())] = np.nan
    atr = pd.DataFrame(tr, index=idx).rolling(p.atr_period, min_periods=p.atr_period).mean().to_numpy()
    btc_sma = Cd[BTC].rolling(p.btc_sma, min_periods=p.btc_sma).mean().to_numpy()
    with np.errstate(invalid="ignore"):
        btc_ok = C[:, syms.index(BTC)] > btc_sma

    fee, slip = p.fee * cost_mult, p.slippage * cost_mult
    cash, prev_eq = p.initial_equity, p.initial_equity
    pos: dict[int, dict] = {}
    last_mark = np.full(N, np.nan)
    pending_exit: set[int] = set()
    pending_entry: list[tuple[int, float]] = []
    eq, expo, npos = np.empty(T), np.zeros(T), np.zeros(T, dtype=int)
    trades = []

    def close(j: int, px: float, i: int, reason: str) -> None:
        nonlocal cash
        q = pos.pop(j)
        proceeds = q["qty"] * px * (1 - fee)
        cash += proceeds
        trades.append({"symbol": syms[j], "entry_date": idx[q["day"]], "exit_date": idx[i], "entry_px": q["px"],
                       "exit_px": px, "stop": q["stop"], "ret": proceeds / q["cost"] - 1, "reason": reason})

    for i in range(T):
        o, h, l, c = O[i], H[i], L[i], C[i]
        closed_today: set[int] = set()
        # 1) at the open: exits decided last close, then entries
        for j in sorted(pending_exit):
            if j in pos and np.isfinite(o[j]):
                close(j, o[j] * (1 - slip), i, pos[j]["exit_why"])
                closed_today.add(j)
        pending_exit = {j for j in pending_exit if j in pos}
        for j, stop in pending_entry:
            if j in pos or len(pos) >= p.max_positions or not np.isfinite(o[j]) or o[j] <= stop:
                continue
            px = o[j] * (1 + slip)
            notional = min(prev_eq / p.max_positions, cash / (1 + fee))
            if notional <= 0:
                continue
            cash -= notional * (1 + fee)
            pos[j] = {"qty": notional / px, "px": px, "cost": notional * (1 + fee), "stop": stop, "day": i,
                      "exit_why": ""}
        # 2) during the day: hard stops
        for j in list(pos):
            if np.isfinite(l[j]) and l[j] <= pos[j]["stop"]:
                level = pos[j]["stop"] if pos[j]["day"] == i else min(o[j], pos[j]["stop"])
                close(j, level * (1 - slip), i, "stop")
                closed_today.add(j)
                pending_exit.discard(j)
        # 3) at the close: mark to market
        value = 0.0
        for j, q in pos.items():
            if np.isfinite(c[j]):
                last_mark[j] = c[j]
            value += q["qty"] * (last_mark[j] if np.isfinite(last_mark[j]) else q["px"])
        eq[i] = cash + value
        expo[i] = value / eq[i] if eq[i] > 0 else 0.0
        npos[i] = len(pos)
        # 4) signals on the completed bar, filled at the next open
        for j, q in pos.items():
            if j in pending_exit or not np.isfinite(c[j]):
                continue
            if np.isfinite(prior_low[i, j]) and c[j] < prior_low[i, j]:
                q["exit_why"] = "exit signal"
                pending_exit.add(j)
            elif i - q["day"] >= p.max_hold_days:
                q["exit_why"] = "max hold"
                pending_exit.add(j)
        pending_entry = []
        slots = p.max_positions - (len(pos) - len(pending_exit))
        if btc_ok[i] and slots > 0:
            cands = []
            for j in range(N):
                if j in pos or j in closed_today:
                    continue
                ph, a, lo = prior_high[i, j], atr[i, j], low_incl[i, j]
                if not (np.isfinite(c[j]) and np.isfinite(ph) and np.isfinite(a) and np.isfinite(lo)) or c[j] <= ph:
                    continue
                stop = min(lo - p.stop_atr_mult * a, c[j] * (1 - p.min_stop))
                stop = max(stop, c[j] * (1 - p.max_stop))
                cands.append((c[j] / ph, j, stop))
            cands.sort(reverse=True)
            pending_entry = [(j, stop) for _, j, stop in cands[:slots]]
        prev_eq = eq[i]

    start = int(max(p.btc_sma, p.entry_lookback + 1, p.atr_period + 1))
    equity = pd.Series(eq, index=idx).iloc[start:]
    rets = equity.pct_change()
    rets.iloc[0] = equity.iloc[0] / eq[start - 1] - 1 if start > 0 else 0.0
    cols = ["symbol", "entry_date", "exit_date", "entry_px", "exit_px", "stop", "ret", "reason"]
    return Result(returns=rets, equity=equity, exposure=pd.Series(expo, index=idx).iloc[start:],
                  n_positions=pd.Series(npos, index=idx).iloc[start:], trades=pd.DataFrame(trades, columns=cols))


def benchmarks(bars: dict[str, pd.DataFrame]) -> dict[str, pd.Series]:
    """Daily close-to-close returns: BTC buy-and-hold, and an equal-weight basket of the coins trading that day."""
    data = align(bars)
    rets = pd.DataFrame({s: d["close"] / d["close"].shift(1) - 1 for s, d in data.items()})  # gaps stay NaN
    return {"BTC buy & hold": rets[BTC], "Equal-weight 7 coins (daily rebalanced)": rets.mean(axis=1, skipna=True)}
