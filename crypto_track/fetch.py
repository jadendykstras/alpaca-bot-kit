"""Download daily crypto bars from Alpaca (crypto market data needs no keys) into data/crypto/.

  python -m crypto_track.fetch [--start 2018-01-01]

Only completed UTC days are kept. Problems (missing days, bad prices, duplicate days) are REPORTED, never filled
or dropped quietly: the backtest leaves missing days missing.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pandas as pd

from .breakout import MAJORS

DATA = Path(__file__).resolve().parents[1] / "data" / "crypto"


def path_for(symbol: str) -> Path:
    return DATA / f"{symbol.replace('/', '_')}.csv"


def quality(d: pd.DataFrame) -> dict:
    full = pd.date_range(d.index.min(), d.index.max(), freq="D")
    bad = (d[["open", "high", "low", "close"]] <= 0).any(axis=1) | (d["high"] < d["low"]) \
        | (d["close"] > d["high"] * 1.0001) | (d["close"] < d["low"] * 0.9999)
    return {"missing_days": int(len(full.difference(d.index))), "bad_rows": int(bad.sum()),
            "duplicate_days": int(d.index.duplicated().sum())}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", default="2018-01-01")
    a = ap.parse_args()
    from alpaca.data.historical import CryptoHistoricalDataClient
    from alpaca.data.requests import CryptoBarsRequest
    from alpaca.data.timeframe import TimeFrame

    now = datetime.now(timezone.utc)
    req = CryptoBarsRequest(symbol_or_symbols=MAJORS, timeframe=TimeFrame.Day,
                            start=datetime.fromisoformat(a.start).replace(tzinfo=timezone.utc), end=now)
    df = CryptoHistoricalDataClient().get_crypto_bars(req).df
    DATA.mkdir(parents=True, exist_ok=True)
    have = set(df.index.get_level_values(0))
    for s in MAJORS:
        if s not in have:
            print(f"{s}: NO DATA returned")
            continue
        d = df.loc[s].copy()
        d = d[d.index + timedelta(days=1) <= now]  # drop today's unfinished bar
        d.index = d.index.tz_convert("UTC").normalize().tz_localize(None)
        d = d[["open", "high", "low", "close", "volume"]]
        q = quality(d)
        d.rename_axis("date").to_csv(path_for(s), date_format="%Y-%m-%d")
        print(f"{s}: {len(d)} days, {d.index.min().date()} to {d.index.max().date()}, "
              f"missing days {q['missing_days']}, bad rows {q['bad_rows']}, duplicate days {q['duplicate_days']}")


def load() -> dict[str, pd.DataFrame]:
    out = {}
    for s in MAJORS:
        f = path_for(s)
        if f.exists():
            d = pd.read_csv(f, index_col=0, parse_dates=True)
            out[s] = d[~d.index.duplicated(keep="last")] if d.index.duplicated().any() else d
    return out


if __name__ == "__main__":
    main()
