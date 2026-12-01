"""Configuration: defaults, strict loading and validation.

The config is a plain nested dict so agents can log it verbatim. Unknown keys
are rejected so a typo can't silently disable a risk limit.
"""

from __future__ import annotations

import copy
from pathlib import Path
from typing import Any

import yaml

DEFAULTS: dict[str, Any] = {
    "mode": "paper",
    "universe": {
        "core": ["SPY", "QQQ", "IWM", "EFA", "EEM", "VNQ", "IEF", "TLT", "GLD", "DBC"],
        "groups": {
            "equity": ["SPY", "QQQ", "IWM", "EFA", "EEM", "VNQ"],
            "bonds": ["IEF", "TLT"],
            "real_assets": ["GLD", "DBC"],
        },
        "benchmark": "SPY",
    },
    "data": {
        "dir": "data/daily",
        "intraday_dir": "data/intraday",
        "feed": "sip",
        "adjustment": "all",
        "max_staleness_days": 4,
        "max_gap_weekdays": 3,
        "max_abs_daily_return_warn": 0.25,
        "max_abs_daily_return_error": 0.40,
    },
    "regime": {
        "sma": 200,
        "vol_window": 20,
        "vol_stressed": 0.30,
    },
    "strategies": {
        "trend_core": {
            "enabled": True,
            "lookbacks": [63, 126, 252],
            "sma_filter": 200,
            "vol_window": 63,
            "rebalance": "weekly",
        },
        "rsi2": {
            "enabled": False,
            "symbols": ["SPY", "QQQ"],
            "allocation": 0.20,
            "max_positions": 2,
            "entry_rsi": 5.0,
            "trend_sma": 200,
            "exit_sma": 5,
            "max_hold_days": 10,
            "disaster_atr_mult": 3.0,
            "atr_window": 14,
        },
        "intraday_momentum": {
            "enabled": False,
            "symbol": "SPY",
            "allocation": 0.20,
            "median_window": 60,
            "allow_short": False,
        },
    },
    "risk": {
        "max_gross": 1.0,
        "max_weight_per_symbol": 0.25,
        "group_caps": {"equity": 0.60, "bonds": 0.50, "real_assets": 0.30},
        "target_vol": 0.10,
        "cov_window": 63,
        "drawdown_throttle": 0.10,
        "throttle_mult": 0.5,
        "drawdown_kill": 0.20,
        "daily_loss_limit": 0.02,
        "allow_short": False,
    },
    "execution": {
        "order_style": "day_market",
        "fractional": True,
        "rebalance_band": 0.02,
        "min_trade_notional": 10.0,
        "gap_guard": 0.03,
    },
    "costs": {
        "slippage_bps": 5.0,
        "sec_fee_per_million": 30.0,
        "taf_per_share": 0.000166,
        "taf_cap": 8.30,
        "cat_per_share": 0.000046,
    },
    "backtest": {
        "initial_equity": 10000.0,
        "oos_fraction": 0.30,
        "warmup_days": 260,
    },
    "paths": {
        "state_dir": "state",
        "reports_dir": "reports",
    },
}

# Keys whose values are free-form mappings (user-defined names inside).
_FREEFORM = {("universe", "groups"), ("risk", "group_caps")}

# Alpaca does not offer futures. These are common CME futures roots; they are
# rejected so futures instruments can't slip into this Alpaca kit by mistake.
FUTURES_ROOTS = {
    "ES", "MES", "NQ", "MNQ", "YM", "MYM", "RTY", "M2K", "CL", "MCL", "NG", "GC", "MGC", "SI",
    "SIL", "HG", "ZB", "ZN", "ZF", "ZT", "UB", "ZC", "ZS", "ZW", "LE", "HE", "BTC", "MBT", "ETH", "MET",
}


class ConfigError(ValueError):
    pass


def _merge(base: dict, override: dict, path: tuple = ()) -> dict:
    out = copy.deepcopy(base)
    for key, val in (override or {}).items():
        here = path + (key,)
        if key not in base:
            raise ConfigError(f"unknown config key: {'.'.join(here)}")
        if isinstance(base[key], dict) and here not in _FREEFORM:
            if not isinstance(val, dict):
                raise ConfigError(f"{'.'.join(here)} must be a mapping")
            out[key] = _merge(base[key], val, here)
        else:
            out[key] = copy.deepcopy(val)
    return out


def validate(cfg: dict) -> dict:
    if cfg["mode"] != "paper":
        raise ConfigError("mode must be 'paper'. Live trading is not implemented in this kit.")
    r = cfg["risk"]
    if not 0 < r["max_gross"] <= 1.0:
        raise ConfigError("risk.max_gross must be in (0, 1]. This kit never uses margin.")
    if not 0 < r["max_weight_per_symbol"] <= 1.0:
        raise ConfigError("risk.max_weight_per_symbol must be in (0, 1]")
    if not 0 < r["drawdown_throttle"] < r["drawdown_kill"] < 1:
        raise ConfigError("need 0 < drawdown_throttle < drawdown_kill < 1")
    if not 0 < r["target_vol"] < 1:
        raise ConfigError("risk.target_vol must be in (0, 1)")
    if r["allow_short"]:
        raise ConfigError("risk.allow_short must stay false (fractional orders cannot short on Alpaca).")
    ex = cfg["execution"]
    if ex["order_style"] not in ("day_market", "moo"):
        raise ConfigError("execution.order_style must be 'day_market' or 'moo'")
    if ex["order_style"] == "moo" and ex["fractional"]:
        raise ConfigError("Alpaca only accepts fractional orders with time_in_force=day; "
                          "use order_style=day_market or set fractional=false")
    tc = cfg["strategies"]["trend_core"]
    if tc["rebalance"] not in ("weekly", "monthly"):
        raise ConfigError("strategies.trend_core.rebalance must be weekly or monthly")
    sat = sum(cfg["strategies"][s]["allocation"] for s in ("rsi2", "intraday_momentum")
              if cfg["strategies"][s]["enabled"])
    if sat >= 1.0:
        raise ConfigError("satellite allocations must sum to less than 1")
    all_syms = set(cfg["universe"]["core"]) | set(cfg["strategies"]["rsi2"]["symbols"])
    all_syms.add(cfg["strategies"]["intraday_momentum"]["symbol"])
    for s in all_syms:
        if s in FUTURES_ROOTS:
            raise ConfigError(f"{s} is a futures contract. Alpaca can't trade futures; use an ETF "
                              "(for example QQQ for Nasdaq-100, SPY for S&P 500).")
        if not s.isalpha() or not s.isupper():
            raise ConfigError(f"symbol {s!r} does not look like a US stock/ETF ticker")
    return cfg


def load_config(path: str | Path | None = None, overrides: dict | None = None) -> dict:
    user: dict = {}
    if path is not None:
        with open(path) as fh:
            user = yaml.safe_load(fh) or {}
    cfg = _merge(DEFAULTS, user)
    if overrides:
        cfg = _merge(cfg, overrides)
    return validate(cfg)


def symbol_group(cfg: dict) -> dict[str, str]:
    out = {}
    for g, syms in cfg["universe"]["groups"].items():
        for s in syms:
            out[s] = g
    return out


def all_symbols(cfg: dict) -> list[str]:
    syms = list(cfg["universe"]["core"])
    for s in cfg["strategies"]["rsi2"]["symbols"]:
        if s not in syms:
            syms.append(s)
    b = cfg["universe"]["benchmark"]
    if b not in syms:
        syms.append(b)
    return syms
