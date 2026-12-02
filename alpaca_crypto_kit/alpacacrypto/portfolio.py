"""From trend scores to target weights.

  1. Eligible coins: on Alpaca's list, a year of trading history, and enough liquidity
     (30-day median daily dollar volume above a floor).
  2. Two sleeves. CORE = BTC and ETH. SATELLITE = the top_k most liquid other eligible
     coins, re-picked at each month start (a coin that loses eligibility drops out at once).
  3. Risk budget: the core shares core_risk_share (default 2/3) of the budget, the
     satellite shares the rest, equally per coin inside each sleeve.
  4. Size inside a budget: weight = budget x trend score x (target_vol / realized vol),
     with target_vol / vol capped at 2x. A coin twice as volatile gets half the money;
     a coin with half the trend score gets half the size.
  5. BTC gate: satellite coins are held only while BTC's own score is >= 0.5.
  6. Caps: per-coin max weight, and total exposure never above 100% (no margin on Alpaca).
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from .config import Config
from .data import Panel

PERIODS_PER_YEAR = 365.0


def realized_vol(panel: Panel, window: int) -> pd.DataFrame:
    """Annualized standard deviation of daily log returns over `window` days."""
    lr = np.log(panel.close).diff()
    return lr.rolling(window, min_periods=max(20, int(window * 2 / 3))).std() * np.sqrt(PERIODS_PER_YEAR)


def eligibility(panel: Panel, cfg: Config) -> tuple[pd.DataFrame, pd.DataFrame]:
    """(eligible bool frame, 30-day median dollar volume frame)."""
    u, s = cfg.universe, cfg.signal
    days = panel.tradable.astype(float).rolling(365, min_periods=1).sum()
    hist_ok = days >= s.min_tradable_days_365
    med_dv = panel.dollar_volume.rolling(u.liquidity_window, min_periods=u.liquidity_window).median()
    liq_ok = med_dv >= u.min_dollar_volume
    cand = pd.Series([c in set(u.candidates) for c in panel.symbols], index=panel.symbols)
    elig = hist_ok & liq_ok & cand
    return elig.fillna(False), med_dv


def universe_membership(elig: pd.DataFrame, med_dv: pd.DataFrame, top_k: int, refresh: str) -> pd.DataFrame:
    """Bool frame: is the coin in the traded universe that day."""
    dates = elig.index
    if refresh == "daily":
        starts = np.ones(len(dates), dtype=bool)
    else:
        starts = np.r_[True, dates.month[1:] != dates.month[:-1]]
    picks = pd.DataFrame(np.nan, index=dates, columns=elig.columns)
    for i in np.flatnonzero(starts):
        row_e = elig.iloc[i]
        ranked = med_dv.iloc[i][row_e.values].sort_values(ascending=False)
        chosen = set(ranked.index[:top_k])
        picks.iloc[i] = [1.0 if c in chosen else 0.0 for c in elig.columns]
    member = picks.ffill().fillna(0.0).astype(bool)
    return member & elig


def sleeves(panel: Panel, cfg: Config) -> tuple[pd.DataFrame, pd.DataFrame]:
    """(core membership, satellite membership) as bool frames over all symbols."""
    u = cfg.universe
    elig, med_dv = eligibility(panel, cfg)
    core_cols = [c for c in u.core if c in panel.symbols]
    sat_cols = [c for c in panel.symbols if c not in core_cols]
    core = pd.DataFrame(False, index=panel.dates, columns=panel.symbols)
    sat = pd.DataFrame(False, index=panel.dates, columns=panel.symbols)
    if core_cols:
        core[core_cols] = elig[core_cols]
    if sat_cols and u.top_k > 0:
        sat[sat_cols] = universe_membership(elig[sat_cols], med_dv[sat_cols], u.top_k, u.refresh)
    return core, sat


def risk_budgets(core: pd.DataFrame, sat: pd.DataFrame, cfg: Config) -> pd.DataFrame:
    """Risk budget per coin per day (0 for coins outside both sleeves)."""
    u, z = cfg.universe, cfg.sizing
    core_share = u.core_risk_share if len([c for c in u.core if c in core.columns]) else 0.0
    n_core = core.sum(axis=1).clip(lower=z.min_slots)
    n_sat = sat.sum(axis=1).clip(lower=z.min_slots)
    b = core.astype(float).mul(core_share / n_core, axis=0)
    b = b + sat.astype(float).mul((1.0 - core_share) / n_sat, axis=0)
    return b


def target_weights(scores: pd.DataFrame, panel: Panel, cfg: Config,
                   vol: pd.DataFrame | None = None, budgets: pd.DataFrame | None = None) -> pd.DataFrame:
    """Target fraction of equity per coin, decided at each day's close."""
    z, u = cfg.sizing, cfg.universe
    if vol is None:
        vol = realized_vol(panel, z.vol_window)
    if budgets is None:
        core, sat = sleeves(panel, cfg)
        budgets = risk_budgets(core, sat, cfg)
    scale = (z.target_vol / vol).clip(upper=z.max_position_multiplier).fillna(0.0)
    w = (budgets * scores.fillna(0.0) * scale).fillna(0.0).clip(lower=0.0, upper=z.max_weight)
    if u.btc_gate and "BTC" in w.columns:
        btc_on = scores["BTC"].fillna(0.0) >= u.btc_gate_level
        sat_cols = [c for c in w.columns if c not in u.core]
        w.loc[~btc_on, sat_cols] = 0.0
    gross = w.sum(axis=1)
    over = gross > z.max_gross
    if over.any():
        w.loc[over] = w.loc[over].mul(z.max_gross / gross[over], axis=0)
    return w


def apply_band(current: np.ndarray, target: np.ndarray, band_abs: float, band_rel: float,
               min_weight: float) -> np.ndarray:
    """Decide which weights actually change today (cost control).

    * targets below min_weight count as zero; a zero target always exits fully
    * a new entry happens only if the target is at least band_abs
    * an existing position is resized only if the change exceeds
      max(band_abs, band_rel * target)
    """
    tgt = np.where(target < min_weight, 0.0, target)
    out = current.copy()
    exit_ = (tgt == 0) & (current > 0)
    out[exit_] = 0.0
    enter = (current <= 0) & (tgt >= max(band_abs, min_weight))
    out[enter] = tgt[enter]
    held = (current > 0) & (tgt > 0)
    thr = np.maximum(band_abs, band_rel * tgt)
    resize = held & (np.abs(tgt - current) >= thr)
    out[resize] = tgt[resize]
    return out
