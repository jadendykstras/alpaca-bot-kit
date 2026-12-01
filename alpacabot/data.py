"""Bar storage, validation and synthetic data.

Daily bars live as one CSV per symbol: date,open,high,low,close,volume
(split- and dividend-adjusted, SIP feed; see scripts/fetch_data.py).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

REQUIRED = ["open", "high", "low", "close", "volume"]


# --------------------------------------------------------------------------- io
def load_symbol(path: str | Path) -> pd.DataFrame:
    df = pd.read_csv(path)
    date_col = "date" if "date" in df.columns else "timestamp"
    idx = pd.to_datetime(df[date_col], utc=False)
    if getattr(idx.dt, "tz", None) is not None:
        idx = idx.dt.tz_convert("America/New_York").dt.tz_localize(None)
    df.index = pd.DatetimeIndex(idx.dt.normalize(), name="date")
    df = df.drop(columns=[date_col])
    df.columns = [c.lower() for c in df.columns]
    return df[[c for c in REQUIRED if c in df.columns]]


def load_bars(data_dir: str | Path, symbols: list[str]) -> dict[str, pd.DataFrame]:
    out = {}
    for s in symbols:
        p = Path(data_dir) / f"{s}.csv"
        if not p.exists():
            raise FileNotFoundError(f"no data for {s}: expected {p}")
        out[s] = load_symbol(p)
    return out


def save_bars(bars: dict[str, pd.DataFrame], data_dir: str | Path) -> None:
    d = Path(data_dir)
    d.mkdir(parents=True, exist_ok=True)
    for s, df in bars.items():
        df.rename_axis("date").to_csv(d / f"{s}.csv", date_format="%Y-%m-%d")


def panel(bars: dict[str, pd.DataFrame], field_: str, symbols: list[str] | None = None) -> pd.DataFrame:
    symbols = symbols or list(bars)
    return pd.DataFrame({s: bars[s][field_] for s in symbols}).sort_index()


# --------------------------------------------------------------------- validate
@dataclass
class DataIssue:
    symbol: str
    severity: str  # "error" | "warn"
    code: str
    detail: str


@dataclass
class DataHealth:
    ok: bool
    issues: list[DataIssue] = field(default_factory=list)
    last_dates: dict[str, str] = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "ok": self.ok,
            "issues": [i.__dict__ for i in self.issues],
            "last_dates": self.last_dates,
        }


def validate_symbol(sym: str, df: pd.DataFrame, as_of: pd.Timestamp, cfg: dict) -> list[DataIssue]:
    dcfg = cfg["data"]
    issues: list[DataIssue] = []
    missing = [c for c in REQUIRED if c not in df.columns]
    if missing:
        return [DataIssue(sym, "error", "missing_columns", f"{missing}")]
    df = df.loc[:as_of]
    if len(df) == 0:
        return [DataIssue(sym, "error", "empty", "no bars on or before as_of")]
    if not df.index.is_monotonic_increasing or df.index.has_duplicates:
        issues.append(DataIssue(sym, "error", "bad_index", "dates not strictly increasing"))
    ohlc = df[["open", "high", "low", "close"]]
    if ohlc.isna().any().any():
        issues.append(DataIssue(sym, "error", "nan", f"{int(ohlc.isna().sum().sum())} NaN prices"))
    if (ohlc <= 0).any().any():
        issues.append(DataIssue(sym, "error", "nonpositive", "price <= 0"))
    hi_bad = df["high"] < df[["open", "close"]].max(axis=1) - 1e-9
    lo_bad = df["low"] > df[["open", "close"]].min(axis=1) + 1e-9
    if hi_bad.any() or lo_bad.any():
        issues.append(DataIssue(sym, "error", "ohlc_inconsistent",
                                f"{int(hi_bad.sum() + lo_bad.sum())} bars with high/low outside open/close"))
    stale_days = (as_of.normalize() - df.index[-1]).days
    if stale_days > dcfg["max_staleness_days"]:
        issues.append(DataIssue(sym, "error", "stale",
                                f"last bar {df.index[-1].date()} is {stale_days} days before {as_of.date()}"))
    wk = pd.bdate_range(df.index[0], df.index[-1])
    missing_wk = wk.difference(df.index)
    if len(missing_wk):
        pos = wk.get_indexer(missing_wk)
        longest = cur = 1
        for a, b in zip(pos[:-1], pos[1:]):
            cur = cur + 1 if b == a + 1 else 1
            longest = max(longest, cur)
        if longest > dcfg["max_gap_weekdays"]:
            issues.append(DataIssue(sym, "error", "gap", f"{longest} consecutive weekdays missing"))
    r = df["close"].pct_change(fill_method=None).abs()
    big = r[r > dcfg["max_abs_daily_return_warn"]]
    if len(big):
        sev = "error" if (big > dcfg["max_abs_daily_return_error"]).any() else "warn"
        issues.append(DataIssue(sym, sev, "jump",
                                f"{len(big)} daily moves above {dcfg['max_abs_daily_return_warn']:.0%} "
                                f"(max {big.max():.1%} on {big.idxmax().date()}); unadjusted split?"))
    return issues


def validate_bars(bars: dict[str, pd.DataFrame], as_of: pd.Timestamp, cfg: dict) -> DataHealth:
    issues: list[DataIssue] = []
    last = {}
    if cfg["data"]["feed"] != "sip":
        issues.append(DataIssue("*", "warn", "feed",
                                "data.feed is not 'sip'. IEX-only bars cover a small slice of volume; "
                                "highs/lows and volume can be wrong. Use SIP history for decisions."))
    for s, df in bars.items():
        issues += validate_symbol(s, df, as_of, cfg)
        sub = df.loc[:as_of]
        last[s] = str(sub.index[-1].date()) if len(sub) else "none"
    ok = not any(i.severity == "error" for i in issues)
    return DataHealth(ok=ok, issues=issues, last_dates=last)


# -------------------------------------------------------------------- synthetic
def synthetic_bars(symbols: list[str], n_days: int = 1500, seed: int = 0,
                   drift: dict[str, float] | float = 0.0,
                   vol: dict[str, float] | float = 0.16,
                   corr: float = 0.3, start: str = "2015-01-02") -> dict[str, pd.DataFrame]:
    """Correlated geometric random walks with realistic OHLC. Annualized drift/vol.

    With drift=0 there is no edge to find: any strategy should lose about its costs.
    """
    rng = np.random.default_rng(seed)
    n = len(symbols)
    dates = pd.bdate_range(start, periods=n_days)
    mu = np.array([drift.get(s, 0.0) if isinstance(drift, dict) else drift for s in symbols])
    sig = np.array([vol.get(s, 0.16) if isinstance(vol, dict) else vol for s in symbols])
    c = np.full((n, n), corr)
    np.fill_diagonal(c, 1.0)
    L = np.linalg.cholesky(c)
    z = rng.standard_normal((n_days, n)) @ L.T
    dt = 1 / 252
    log_r = (mu - 0.5 * sig**2) * dt + sig * np.sqrt(dt) * z
    close = 100 * np.exp(np.cumsum(log_r, axis=0))
    out = {}
    for j, s in enumerate(symbols):
        cl = close[:, j]
        prev = np.concatenate([[cl[0]], cl[:-1]])
        gap = 1 + 0.25 * sig[j] * np.sqrt(dt) * rng.standard_normal(n_days)
        op = prev * gap
        span = np.abs(rng.standard_normal(n_days)) * sig[j] * np.sqrt(dt) * cl * 0.6
        hi = np.maximum(op, cl) + span
        lo = np.maximum(np.minimum(op, cl) - span, 0.01)
        vol_ = rng.integers(1_000_000, 5_000_000, n_days).astype(float)
        out[s] = pd.DataFrame({"open": op, "high": hi, "low": lo, "close": cl, "volume": vol_},
                              index=pd.DatetimeIndex(dates, name="date"))
    return out


def synthetic_sessions(n_days: int = 1500, seed: int = 0, momentum: float = 0.0,
                       start: str = "2015-01-02") -> pd.DataFrame:
    """Synthetic intraday session table for the intraday-momentum sleeve.

    Columns: prev_close, p_first (10:00 ET), p_entry (15:30), p_exit (close).
    `momentum` > 0 injects a link between the first-half-hour and last-half-hour
    returns; 0 means none.
    """
    rng = np.random.default_rng(seed)
    dates = pd.bdate_range(start, periods=n_days)
    r_first = rng.normal(0, 0.006, n_days)
    r_mid = rng.normal(0, 0.007, n_days)
    r_last = momentum * r_first + rng.normal(0, 0.003, n_days)
    prev = 100 * np.exp(np.concatenate([[0], np.cumsum(r_first + r_mid + r_last)[:-1]]))
    p_first = prev * (1 + r_first)
    p_entry = p_first * (1 + r_mid)
    p_exit = p_entry * (1 + r_last)
    return pd.DataFrame({"prev_close": prev, "p_first": p_first, "p_entry": p_entry, "p_exit": p_exit},
                        index=pd.DatetimeIndex(dates, name="date"))
