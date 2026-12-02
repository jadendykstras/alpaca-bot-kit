"""Daily backtest with realistic Alpaca costs.

Timing (no look-ahead):
  * Targets are decided at the close of day t from data up to day t.
  * Trades fill on day t+1: at the open (default) or at the close (a full-day delay test).
  * Every trade pays fee + slippage on its notional (Alpaca tier-1 taker 0.25% + 0.05%).
  * A coin that is not trading on the fill day (halt, suspension) cannot be traded;
    it stays marked at its last price.
  * Sells happen before buys, and buys never use more cash than is there (no margin).
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from .config import Config
from .data import Panel
from .portfolio import apply_band


@dataclass
class BacktestResult:
    equity: pd.Series            # account value at each close, starts at 1.0
    weights: pd.DataFrame        # end-of-day holdings as a fraction of equity
    turnover: pd.Series          # traded notional / equity per day
    costs: pd.Series             # fees + slippage / equity per day
    trades: pd.DataFrame         # one row per fill: date, symbol, side, weight_change, cost
    meta: dict = field(default_factory=dict)

    @property
    def returns(self) -> pd.Series:
        return self.equity.pct_change().dropna()


def run_backtest(panel: Panel, targets: pd.DataFrame, cfg: Config,
                 start: str | pd.Timestamp | None = None, end: str | pd.Timestamp | None = None,
                 band: bool = True) -> BacktestResult:
    r = cfg.rebalance
    # Missing coins = target 0. A NaN inside the frame means "hold whatever is there".
    targets = targets.reindex(index=panel.dates)
    for c in panel.symbols:
        if c not in targets.columns:
            targets[c] = 0.0
    targets = targets[panel.symbols]
    dates = panel.dates
    if end is not None:
        dates = dates[dates <= pd.Timestamp(end)]
    T = len(dates)
    close = panel.close.loc[dates].to_numpy(float)
    fill_px = (panel.open if r.fill == "next_open" else panel.close.where(panel.tradable)).loc[dates].to_numpy(float)
    trad = panel.tradable.loc[dates].to_numpy(bool)
    tgt_all = targets.loc[dates].to_numpy(float)
    syms = panel.symbols
    rates = np.array([cfg.costs.rate(s) for s in syms])

    s0 = 0 if start is None else int(np.searchsorted(dates.values, np.datetime64(pd.Timestamp(start))))
    if s0 >= T - 1:
        raise ValueError("backtest window too short")

    N = len(syms)
    units = np.zeros(N)
    cash = 1.0
    eq = np.full(T, np.nan)
    wts = np.zeros((T, N))
    tov = np.zeros(T)
    cst = np.zeros(T)
    eq[s0] = 1.0
    trade_rows = []

    for t in range(s0, T - 1):
        px = fill_px[t + 1]
        ok = trad[t + 1] & np.isfinite(px) & (px > 0)
        val_px = np.where(ok, px, np.nan_to_num(close[t]))
        pos_val = units * val_px
        equity = cash + pos_val.sum()
        if equity <= 0:
            raise RuntimeError(f"equity non-positive on {dates[t + 1]}")
        cur_w = pos_val / equity
        tgt = tgt_all[t]
        hold = np.isnan(tgt)
        tgt = np.nan_to_num(tgt)
        new_w = apply_band(cur_w, tgt, r.band_abs, r.band_rel, r.min_weight) if band else np.where(tgt < r.min_weight, 0.0, tgt)
        new_w = np.where(ok & ~hold, new_w, cur_w)
        delta = (new_w - cur_w) * equity              # notional to trade, + buy / - sell
        delta[np.abs(delta) < 1e-12] = 0.0

        sells = delta < 0
        if sells.any():
            proceeds = -delta[sells]
            fees = proceeds * rates[sells]
            cash += proceeds.sum() - fees.sum()
            units[sells] += delta[sells] / px[sells]
            units[sells] = np.where(new_w[sells] <= 0, 0.0, units[sells])   # full exits leave no dust
            cst[t + 1] += fees.sum() / equity
        buys = delta > 0
        if buys.any():
            need = delta[buys] * (1.0 + rates[buys])
            if need.sum() > cash:
                k = max(cash, 0.0) / need.sum()
                delta[buys] *= k
            fees = delta[buys] * rates[buys]
            cash -= delta[buys].sum() + fees.sum()
            units[buys] += delta[buys] / px[buys]
            cst[t + 1] += fees.sum() / equity
        traded = np.flatnonzero(delta != 0)
        tov[t + 1] = np.abs(delta).sum() / equity
        for j in traded:
            trade_rows.append((dates[t + 1], syms[j], "buy" if delta[j] > 0 else "sell",
                               delta[j] / equity, abs(delta[j]) * rates[j] / equity))

        mark = np.nan_to_num(close[t + 1])
        pos_close = units * mark
        eq[t + 1] = cash + pos_close.sum()
        wts[t + 1] = pos_close / eq[t + 1]

    idx = dates[s0:]
    res = BacktestResult(
        equity=pd.Series(eq[s0:], index=idx, name="equity"),
        weights=pd.DataFrame(wts[s0:], index=idx, columns=syms),
        turnover=pd.Series(tov[s0:], index=idx),
        costs=pd.Series(cst[s0:], index=idx),
        trades=pd.DataFrame(trade_rows, columns=["date", "symbol", "side", "weight_change", "cost"]),
        meta={"fill": r.fill, "band": band},
    )
    return res


def buy_and_hold(panel: Panel, symbols: list[str], cfg: Config, start=None, end=None,
                 membership: pd.DataFrame | None = None) -> BacktestResult:
    """Benchmark: hold `symbols` equally weighted, rebalanced on the first day of each month.

    If `membership` is given (bool frame), each month holds only that month's members,
    which makes it the same coin list as the strategy, just always fully invested.
    """
    dates = panel.dates
    member = panel.close[symbols].notna() if membership is None else membership[symbols].astype(bool)
    month_start = np.r_[True, dates.month[1:] != dates.month[:-1]]
    if start is not None:
        month_start = month_start | (dates == dates[dates >= pd.Timestamp(start)][0])
    w = member.astype(float).div(member.sum(axis=1).replace(0, np.nan), axis=0).fillna(0.0)
    tg = pd.DataFrame(np.nan, index=dates, columns=panel.symbols)
    tg.loc[month_start, :] = 0.0
    tg.loc[month_start, symbols] = w.loc[month_start].values
    return run_backtest(panel, tg, cfg, start=start, end=end, band=False)
