"""Daily event-driven backtester that calls the SAME functions the live agents call.

Each day t (after the close):
  regime.classify -> trend_core.targets (on rebalance days) / rsi2.step
  -> risk.apply -> execution.plan_orders
then orders fill at the OPEN of day t+1 with slippage and fees, and the book is
marked at each close. No decision ever reads a bar later than t.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import pandas as pd

from . import regime as regime_mod
from . import risk
from .brokers.paper import PaperBroker
from .execution import plan_orders
from .features import Features, build_features
from .metrics import summarize
from .strategies import rsi2, trend_core


@dataclass
class BacktestResult:
    equity: pd.Series
    returns: pd.Series
    exposure: pd.Series
    fills: list[dict]
    events: list[dict]
    rsi2_trades: list[dict]
    fees: float
    turnover: float
    kill_date: str | None
    oos_start: pd.Timestamp
    benchmark_returns: pd.Series
    equal_weight_returns: pd.Series
    notes: list[str] = field(default_factory=list)

    def stats(self, which: str = "all") -> dict:
        r = self._slice(self.returns, which)
        s = summarize(r)
        eq = self._slice(self.exposure, which)
        s["avg_exposure"] = float(eq.mean()) if len(eq) else 0.0
        years = max(len(r) / 252, 1e-9)
        s["annual_turnover"] = self.turnover / float(self.equity.mean()) / (len(self.returns) / 252) \
            if len(self.returns) else 0.0
        s["fees_paid"] = self.fees
        s["years"] = years
        return s

    def bench_stats(self, which: str = "all") -> dict:
        return {"spy_buy_hold": summarize(self._slice(self.benchmark_returns, which)),
                "equal_weight_buy_hold": summarize(self._slice(self.equal_weight_returns, which))}

    def _slice(self, s: pd.Series, which: str) -> pd.Series:
        if which == "oos":
            return s.loc[self.oos_start:]
        if which == "is":
            return s.loc[: self.oos_start - pd.Timedelta(days=1)]
        return s


def run_backtest(bars: dict[str, pd.DataFrame] | None, cfg: dict, cost_mult: float = 1.0,
                 feat: Features | None = None) -> BacktestResult:
    feat = feat or build_features(bars, cfg)
    dates = feat.dates
    warm = cfg["backtest"]["warmup_days"]
    if len(dates) <= warm + 20:
        raise ValueError(f"need more than {warm + 20} aligned days of data, have {len(dates)}")
    tc_cfg = cfg["strategies"]["trend_core"]
    r2_cfg = cfg["strategies"]["rsi2"]
    cov_w = cfg["risk"]["cov_window"]

    broker = PaperBroker(cfg["backtest"]["initial_equity"], cfg, cost_mult)
    rsi_state = rsi2.new_state()
    core_targets: dict[str, float] = {}
    peak = prev_eq = broker.equity()
    killed = False
    kill_date = None
    eq_hist, exp_hist, events, trades = {}, {}, [], []
    entry_px: dict[str, tuple[str, float]] = {}

    for t in range(warm, len(dates) - 1):
        d = dates[t]
        closes = feat.close.iloc[t].to_dict()
        eq = broker.mark(closes)
        peak = max(peak, eq)
        day_pnl = eq / prev_eq - 1 if prev_eq > 0 else 0.0
        eq_hist[d] = eq
        pos = broker.positions()
        exp_hist[d] = sum(q * closes[s] for s, q in pos.items()) / eq if eq > 0 else 0.0

        reg = regime_mod.classify(feat, t, cfg)
        sleeves: dict[str, dict[str, float]] = {}
        if tc_cfg["enabled"]:
            if not core_targets or trend_core.is_rebalance_day(dates, t, tc_cfg["rebalance"]):
                core_targets, _ = trend_core.targets(feat, t, cfg)
            sleeves["trend_core"] = core_targets
        exits_today: list[str] = []
        if r2_cfg["enabled"]:
            w, ev = rsi2.step(feat, t, rsi_state, reg, cfg)
            sleeves["rsi2"] = w
            events += ev
            exits_today = [e["symbol"] for e in ev if e["action"] == "exit"]

        current = {s: q * closes[s] / eq for s, q in pos.items()} if eq > 0 else {}
        res = risk.apply(sleeves, current, equity=eq, peak_equity=peak, day_pnl_frac=day_pnl,
                         data_ok=True, recent_returns=feat.daily_ret.iloc[max(1, t - cov_w + 1): t + 1],
                         cfg=cfg, kill_active=killed)
        if res["flags"]["trip_kill"] and not killed:
            killed, kill_date = True, str(d.date())
        plan = plan_orders(res["weights"], pos, closes, eq, broker.cash, cfg, cycle_id=str(d.date()),
                           force_flatten=res["flags"]["flatten"])

        nd = dates[t + 1]
        opens = feat.open.iloc[t + 1].to_dict()
        broker.execute(plan["orders"], opens, str(nd.date()))

        # RSI(2) trade bookkeeping (open-to-open, net of slippage on both sides)
        slip = cfg["costs"]["slippage_bps"] * cost_mult / 1e4
        for s, p in rsi_state["open"].items():
            if p["entry_price"] is None:
                p["entry_price"] = opens[s] * (1 + slip)
                entry_px[s] = (str(nd.date()), p["entry_price"])
        for s in exits_today:
            if s in entry_px:
                ed, ep = entry_px.pop(s)
                xp = opens[s] * (1 - slip)
                trades.append({"symbol": s, "entry_date": ed, "exit_date": str(nd.date()),
                               "ret": xp / ep - 1})
        prev_eq = eq

    last = dates[-1]
    eq_hist[last] = broker.mark(feat.close.iloc[-1].to_dict())
    equity = pd.Series(eq_hist).sort_index()
    rets = equity.pct_change(fill_method=None).dropna()
    exposure = pd.Series(exp_hist).sort_index()

    n = len(equity)
    oos_start = equity.index[int(n * (1 - cfg["backtest"]["oos_fraction"]))]
    bench = cfg["universe"]["benchmark"]
    window = feat.daily_ret.loc[equity.index[0]:].iloc[1:]
    notes = []
    if kill_date:
        notes.append(f"kill switch tripped on {kill_date}; the book stayed flat afterwards "
                     "(live, a human would review and reset)")
    return BacktestResult(
        equity=equity, returns=rets, exposure=exposure, fills=broker.fills, events=events,
        rsi2_trades=trades, fees=broker.fees_paid, turnover=broker.turnover, kill_date=kill_date,
        oos_start=oos_start, benchmark_returns=window[bench],
        equal_weight_returns=window[cfg["universe"]["core"]].mean(axis=1), notes=notes,
    )
