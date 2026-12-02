"""All settings in one place. Defaults follow the published strategy unless an
Alpaca rule forces a change (each change is marked ALPACA).

Source for the base rules: Zarattini, Pagani & Barbon (2025), "Catching Crypto
Trends; A Tactical Approach for Bitcoin and Altcoins", Swiss Finance Institute
Research Paper 25-80.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field, fields, is_dataclass, replace
from pathlib import Path
from typing import Any

import yaml

# Every coin with a USD pair on Alpaca (Alpaca support page, March 2026), minus
# stablecoins (USDC, USDT, USDG) and PAXG (a gold token, not crypto risk).
ALPACA_CRYPTO_USD = [
    "AAVE", "ADA", "ARB", "AVAX", "BAT", "BCH", "BONK", "BTC", "CRV", "DOGE",
    "DOT", "ETH", "FIL", "GRT", "HYPE", "LDO", "LINK", "LTC", "ONDO", "PEPE",
    "POL", "RENDER", "SHIB", "SKY", "SOL", "SUSHI", "TRUMP", "UNI", "WIF",
    "XRP", "XTZ", "YFI",
]
EXCLUDED = ["USDC", "USDT", "USDG", "PAXG"]


@dataclass
class SignalConfig:
    # Engine 1, breakout: nine Donchian models, equal weight (the paper's "Combo").
    lookbacks: list[int] = field(default_factory=lambda: [5, 10, 20, 30, 60, 90, 150, 250, 360])
    # Engine 2, momentum vote: sign of the 14/28/56/112-day returns, the trend core of
    # crypto_bot_kit. Long from 3 of 4 up until 2 of 4 or fewer are up.
    momentum_lookbacks: list[int] = field(default_factory=lambda: [14, 28, 56, 112])
    momentum_entry: float = 0.5       # vote score in [-1, 1]; 0.5 = 3 of 4 up
    momentum_exit: float = 0.0        # 0.0 = 2 of 4 or fewer up
    # Share of the combined score that comes from the breakout engine (rest = momentum vote).
    breakout_share: float = 0.5
    # A coin needs this many tradable days in the last 365 to be eligible
    # (paper: listed at least one year). Also makes a coin that was suspended
    # for a long time (XRP on Coinbase 2021-2023) wait a year after relisting.
    min_tradable_days_365: int = 350


@dataclass
class SizingConfig:
    # Risk dial. Per-position annualized vol target. The paper used 25%, which ran the
    # whole account at about 11% volatility; 50% runs it near 20% (about like stocks).
    target_vol: float = 0.50
    vol_window: int = 90              # days of returns for realized vol (paper: 90)
    max_position_multiplier: float = 2.0  # cap on target_vol / vol (paper: 200%)
    max_weight: float = 0.50          # hard cap per coin, fraction of equity
    max_gross: float = 1.0            # ALPACA: crypto is non-marginable, so never > 100%
    min_slots: int = 1                # risk budget per coin = 1 / max(universe size, min_slots)


@dataclass
class UniverseConfig:
    candidates: list[str] = field(default_factory=lambda: list(ALPACA_CRYPTO_USD))
    # Core coins share core_risk_share of the risk budget; the most liquid other coins
    # (the satellite, at most top_k of them) share the rest. The satellite is OFF by
    # default: on 2016-2026 data it lowered returns overall and in three of four
    # sub-periods, and altcoin books on Alpaca are thinner than BTC/ETH.
    # To try it: core_risk_share 0.67, top_k 8.
    core: list[str] = field(default_factory=lambda: ["BTC", "ETH"])
    core_risk_share: float = 1.0
    top_k: int = 0                    # satellite size (paper used 20 coins in total)
    min_dollar_volume: float = 1_000_000.0  # 30-day median daily USD volume (Coinbase USD book as proxy)
    liquidity_window: int = 30
    refresh: str = "monthly"          # "monthly" or "daily" satellite refresh
    # Satellite coins are only held while Bitcoin itself is trending (BTC score >= level).
    btc_gate: bool = True
    btc_gate_level: float = 0.5


@dataclass
class CostConfig:
    fee_rate: float = 0.0025          # ALPACA tier 1 taker fee (maker is 0.15%)
    slippage_rate: float = 0.0005     # half-spread + impact, per side
    # Per-symbol extra slippage for thin books (added to slippage_rate).
    extra_slippage: dict[str, float] = field(default_factory=dict)

    def rate(self, symbol: str) -> float:
        return self.fee_rate + self.slippage_rate + self.extra_slippage.get(symbol, 0.0)


@dataclass
class RebalanceConfig:
    # ALPACA: fees are 2.5x the paper's base case, so small adjustments are skipped.
    band_abs: float = 0.01            # skip changes smaller than 1% of equity...
    band_rel: float = 0.25            # ...or 25% of the target weight, whichever is larger
    min_weight: float = 0.005         # targets below 0.5% of equity count as zero
    fill: str = "next_open"           # backtest fill: "next_open" or "next_close" (1-day delay test)


@dataclass
class RiskConfig:
    kill_switch_drawdown: float = 0.30   # flatten and halt until a human resets it
    daily_loss_halt: float = 0.06        # no new buys for the rest of the UTC day after a 6% equity drop
    stale_data_hours: float = 30.0       # newest daily bar older than this = no new buys
    max_order_usd: float = 50_000.0      # per order (Alpaca's own cap is $200k)
    max_daily_turnover: float = 1.0      # sum of |orders| / equity per run
    max_single_day_move: float = 0.60    # |log return| above this = suspicious bar, block buys of that coin


@dataclass
class LiveConfig:
    mode: str = "paper"                  # "paper" or "live"; live also needs ALLOW_LIVE_TRADING=yes
    paper_url: str = "https://paper-api.alpaca.markets"
    live_url: str = "https://api.alpaca.markets"
    data_url: str = "https://data.alpaca.markets"
    crypto_loc: str = "us"
    order_style: str = "marketable_limit"  # or "market"
    limit_slippage_bps: float = 40.0     # marketable limit = ask * (1 + this) for buys, bid * (1 - this) for sells
    max_spread_bps: float = 80.0         # skip a coin today if its book is wider than this
    min_order_usd: float = 10.0          # Alpaca minimum is about $10 for USD pairs
    # Share of the Alpaca account's equity this bot may use. Keep 1.0 on a paper account
    # used only for crypto (recommended). If your stock bots share the account, set e.g. 0.2.
    capital_fraction: float = 1.0
    state_dir: str = "state"
    # Signals are computed from the same Coinbase daily candles the backtest used, refreshed
    # at each run, so live decisions match the tested rules. Orders go to Alpaca.
    history_csv: str = "data/coinbase_daily.csv.gz"
    refresh_history: bool = True


@dataclass
class Config:
    signal: SignalConfig = field(default_factory=SignalConfig)
    sizing: SizingConfig = field(default_factory=SizingConfig)
    universe: UniverseConfig = field(default_factory=UniverseConfig)
    costs: CostConfig = field(default_factory=CostConfig)
    rebalance: RebalanceConfig = field(default_factory=RebalanceConfig)
    risk: RiskConfig = field(default_factory=RiskConfig)
    live: LiveConfig = field(default_factory=LiveConfig)

    def problems(self) -> list[str]:
        p: list[str] = []
        s, z, u, r, k, lv = self.signal, self.sizing, self.universe, self.rebalance, self.risk, self.live
        if not s.lookbacks or any(int(n) < 2 for n in s.lookbacks):
            p.append("signal.lookbacks must be integers >= 2")
        if not s.momentum_lookbacks or any(int(n) < 2 for n in s.momentum_lookbacks):
            p.append("signal.momentum_lookbacks must be integers >= 2")
        if not 0 <= s.breakout_share <= 1:
            p.append("signal.breakout_share must be in [0, 1]")
        if not -1 <= s.momentum_exit < s.momentum_entry <= 1:
            p.append("signal.momentum_exit must be below momentum_entry, both in [-1, 1]")
        if not 0 < s.min_tradable_days_365 <= 365:
            p.append("signal.min_tradable_days_365 must be in (0, 365]")
        if not 0 < z.target_vol <= 1.0:
            p.append("sizing.target_vol must be in (0, 1]")
        if z.vol_window < 20:
            p.append("sizing.vol_window must be >= 20")
        if not 0 < z.max_gross <= 1.0:
            p.append("sizing.max_gross must be in (0, 1]: Alpaca crypto cannot use margin")
        if not 0 < z.max_weight <= 1.0:
            p.append("sizing.max_weight must be in (0, 1]")
        if u.top_k < 0:
            p.append("universe.top_k must be >= 0")
        if not 0 <= u.core_risk_share <= 1:
            p.append("universe.core_risk_share must be in [0, 1]")
        if set(u.core) - set(u.candidates):
            p.append("universe.core coins must also be in universe.candidates")
        if u.refresh not in ("monthly", "daily"):
            p.append("universe.refresh must be 'monthly' or 'daily'")
        bad = sorted(set(u.candidates) & set(EXCLUDED))
        if bad:
            p.append(f"universe.candidates contains non-crypto/stable assets: {bad}")
        if r.fill not in ("next_open", "next_close"):
            p.append("rebalance.fill must be 'next_open' or 'next_close'")
        if not 0 <= r.band_abs < 0.5 or not 0 <= r.band_rel < 1:
            p.append("rebalance bands out of range")
        if not 0 < k.kill_switch_drawdown < 1:
            p.append("risk.kill_switch_drawdown must be in (0, 1)")
        if lv.mode not in ("paper", "live"):
            p.append("live.mode must be 'paper' or 'live'")
        if lv.order_style not in ("marketable_limit", "market"):
            p.append("live.order_style must be 'marketable_limit' or 'market'")
        if not 0 < lv.capital_fraction <= 1:
            p.append("live.capital_fraction must be in (0, 1]")
        return p


def _merge(dc: Any, data: dict[str, Any]) -> Any:
    kwargs = {}
    names = {f.name: f for f in fields(dc)}
    for key, val in (data or {}).items():
        if key not in names:
            raise ValueError(f"unknown config key: {type(dc).__name__}.{key}")
        cur = getattr(dc, key)
        kwargs[key] = _merge(cur, val) if is_dataclass(cur) and isinstance(val, dict) else val
    return replace(dc, **kwargs)


def load_config(path: str | Path | None = None, overrides: dict[str, Any] | None = None) -> Config:
    cfg = Config()
    if path:
        with open(path) as f:
            cfg = _merge(cfg, yaml.safe_load(f) or {})
    if overrides:
        cfg = _merge(cfg, overrides)
    probs = cfg.problems()
    if probs:
        raise ValueError("invalid config:\n  " + "\n  ".join(probs))
    return cfg


def with_overrides(cfg: Config, overrides: dict[str, Any]) -> Config:
    """Copy of cfg with nested overrides, e.g. {"sizing": {"target_vol": 0.4}}."""
    out = _merge(cfg, overrides)
    probs = out.problems()
    if probs:
        raise ValueError("invalid config:\n  " + "\n  ".join(probs))
    return out


def to_dict(cfg: Config) -> dict[str, Any]:
    return asdict(cfg)
