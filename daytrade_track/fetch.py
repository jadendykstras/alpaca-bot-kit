"""Download 1-minute bars for SPY and QQQ: regular hours (SIP, 2016+) and the overnight session (BOATS, 2025+).

  python -m daytrade_track.fetch

Uses Alpaca's REST data API with the paper keys from the environment (never printed). Saves gzip CSVs to
data/minute/. Timestamps are stored in New York time. Missing minutes stay missing.
"""
from __future__ import annotations

import json
import os
import time
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pandas as pd

SYMBOLS = ("SPY", "QQQ")
DATA = Path(__file__).resolve().parents[1] / "data" / "minute"
NY = "America/New_York"
URL = "https://data.alpaca.markets/v2/stocks/bars"


def _headers() -> dict:
    key = os.environ.get("ALPACA_API_KEY") or os.environ.get("APCA_API_KEY_ID")
    sec = os.environ.get("ALPACA_SECRET_KEY") or os.environ.get("APCA_API_SECRET_KEY")
    if not key or not sec:
        raise SystemExit("Set ALPACA_API_KEY and ALPACA_SECRET_KEY (paper keys) in the environment.")
    return {"APCA-API-KEY-ID": key, "APCA-API-SECRET-KEY": sec}


def _get(params: dict, headers: dict) -> dict:
    for attempt in range(5):
        try:
            req = urllib.request.Request(URL + "?" + urllib.parse.urlencode(params), headers=headers)
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.loads(r.read())
        except Exception:  # rate limit or network hiccup: back off and retry, then give up loudly
            if attempt == 4:
                raise
            time.sleep(2 ** attempt * 3)
    return {}


COLS = ["open", "high", "low", "close", "volume"]


def _page_frame(rows: list[dict], regular_only: bool) -> pd.DataFrame:
    df = pd.DataFrame(rows).rename(columns={"o": "open", "h": "high", "l": "low", "c": "close", "v": "volume"})
    df.index = pd.DatetimeIndex(pd.to_datetime(df["t"], utc=True)).tz_convert(NY)
    df = df[COLS]
    if regular_only:
        t = df.index.hour * 60 + df.index.minute
        df = df[(t >= 9 * 60 + 30) & (t < 16 * 60)]
    return df


def download(symbol: str, feed: str, start: datetime, end: datetime, regular_only: bool = False) -> pd.DataFrame:
    """Pages are converted (and trimmed to regular hours if asked) as they arrive, to keep memory small."""
    h, parts, token = _headers(), [], None
    while True:
        p = {"symbols": symbol, "timeframe": "1Min", "start": start.isoformat().replace("+00:00", "Z"),
             "end": end.isoformat().replace("+00:00", "Z"), "feed": feed, "limit": 10000, "adjustment": "all"}
        if token:
            p["page_token"] = token
        x = _get(p, h)
        rows = (x.get("bars") or {}).get(symbol) or []
        if rows:
            parts.append(_page_frame(rows, regular_only))
        token = x.get("next_page_token")
        if not token:
            break
    return pd.concat(parts) if parts else pd.DataFrame(columns=COLS)


def path(symbol: str, session: str) -> Path:
    return DATA / f"{symbol}_{session}.csv.gz"


def main() -> None:
    DATA.mkdir(parents=True, exist_ok=True)
    end = datetime.now(timezone.utc) - timedelta(minutes=20)
    for s in SYMBOLS:
        rth = download(s, "sip", datetime(2016, 1, 1, tzinfo=timezone.utc), end, regular_only=True)
        rth.to_csv(path(s, "rth"), compression="gzip")
        print(f"{s} regular hours: {len(rth):,} minute bars, {rth.index.normalize().nunique()} days, "
              f"{rth.index.min()} to {rth.index.max()}")
        night = download(s, "boats", datetime(2024, 10, 1, tzinfo=timezone.utc), end)
        night.to_csv(path(s, "overnight"), compression="gzip")
        print(f"{s} overnight: {len(night):,} minute bars"
              + (f", {night.index.min()} to {night.index.max()}" if len(night) else ""))


def load(symbol: str, session: str) -> pd.DataFrame:
    df = pd.read_csv(path(symbol, session), index_col=0)
    df.index = pd.to_datetime(df.index, utc=True).tz_convert(NY)
    return df


if __name__ == "__main__":
    main()
