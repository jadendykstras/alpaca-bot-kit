"""Price data: loading, cleaning, token-migration splicing and the daily panel.

Data conventions
  * One row per coin per UTC day (crypto trades 24/7, so a daily bar closes at 00:00 UTC).
  * A day with zero volume means the coin did not trade on that venue (exchange halt,
    delisting, suspension). Coinbase fills those days with flat candles; we mark them
    not tradable instead of pretending a price existed.
  * Renamed tokens are spliced so today's Alpaca symbol carries its full history:
    MATIC -> POL (1:1), RNDR -> RENDER (1:1), MKR -> SKY (1 MKR = 24,000 SKY; we use
    the market ratio on the first day both traded so the price series is continuous).
"""

from __future__ import annotations

import time
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import pandas as pd

MIGRATIONS = [("MATIC", "POL"), ("RNDR", "RENDER"), ("MKR", "SKY")]

COINBASE_URL = "https://api.exchange.coinbase.com"


@dataclass
class Panel:
    """Wide daily data, index = UTC dates, columns = symbols."""

    close: pd.DataFrame        # last traded close, carried through non-trading days (valuation price)
    open: pd.DataFrame         # daily open, NaN when not tradable
    tradable: pd.DataFrame     # bool: the coin traded that day
    dollar_volume: pd.DataFrame  # close * volume, 0 when not tradable

    @property
    def dates(self) -> pd.DatetimeIndex:
        return self.close.index

    @property
    def symbols(self) -> list[str]:
        return list(self.close.columns)

    def slice(self, end: pd.Timestamp | str | None = None, symbols: list[str] | None = None) -> "Panel":
        """Data up to and including `end` (no future rows), optionally a symbol subset."""
        cols = symbols if symbols is not None else self.symbols
        idx = self.dates if end is None else self.dates[self.dates <= pd.Timestamp(end)]
        return Panel(
            close=self.close.loc[idx, cols],
            open=self.open.loc[idx, cols],
            tradable=self.tradable.loc[idx, cols],
            dollar_volume=self.dollar_volume.loc[idx, cols],
        )


def load_long_csv(path: str | Path) -> pd.DataFrame:
    """Read symbol,time,open,high,low,close,volume (time = unix seconds, UTC day start)."""
    df = pd.read_csv(path)
    need = {"symbol", "time", "open", "high", "low", "close", "volume"}
    missing = need - set(df.columns)
    if missing:
        raise ValueError(f"{path}: missing columns {sorted(missing)}")
    df["date"] = pd.to_datetime(df["time"], unit="s").dt.normalize()
    df = df.drop_duplicates(["symbol", "date"], keep="last")
    return df.sort_values(["symbol", "date"]).reset_index(drop=True)


def splice_migrations(df: pd.DataFrame, migrations=MIGRATIONS) -> pd.DataFrame:
    """Prepend the old ticker's history to the new ticker, scaled to be continuous."""
    out = df.copy()
    for old, new in migrations:
        o = out[(out.symbol == old) & (out.volume > 0)].set_index("date")
        n = out[(out.symbol == new) & (out.volume > 0)].set_index("date")
        if o.empty or n.empty:
            out = out[out.symbol != old]
            continue
        first_new = n.index.min()
        overlap = o.index.intersection(n.index)
        overlap = overlap[overlap >= first_new][:10]
        ratio = float((n.loc[overlap, "close"] / o.loc[overlap, "close"]).median()) if len(overlap) else 1.0
        hist = out[(out.symbol == old) & (out.date < first_new)].copy()
        for c in ("open", "high", "low", "close"):
            hist[c] = hist[c] * ratio
        hist["volume"] = hist["volume"] / ratio
        hist["symbol"] = new
        out = pd.concat([out[out.symbol != old], hist], ignore_index=True)
    return out.sort_values(["symbol", "date"]).reset_index(drop=True)


def build_panel(df: pd.DataFrame, symbols: list[str] | None = None, end: str | None = None) -> Panel:
    """Long rows -> wide daily Panel on a continuous calendar."""
    if symbols is not None:
        df = df[df.symbol.isin(symbols)]
    if df.empty:
        raise ValueError("no rows for the requested symbols")
    if end is not None:
        df = df[df.date <= pd.Timestamp(end)]
    idx = pd.date_range(df.date.min(), df.date.max(), freq="D")

    def wide(col: str) -> pd.DataFrame:
        return df.pivot(index="date", columns="symbol", values=col).reindex(idx)

    close_raw, open_raw, vol = wide("close"), wide("open"), wide("volume").fillna(0.0)
    tradable = (vol > 0) & close_raw.gt(0)
    close_t = close_raw.where(tradable)
    close = close_t.ffill()                     # valuation price through halts; NaN before listing
    open_ = open_raw.where(tradable & open_raw.gt(0))
    dollar_volume = (close_t * vol).fillna(0.0)
    cols = sorted(close.columns)
    if symbols is not None:
        cols = [s for s in symbols if s in close.columns]
    return Panel(close=close[cols], open=open_[cols], tradable=tradable[cols], dollar_volume=dollar_volume[cols])


def load_panel(path: str | Path, symbols: list[str] | None = None, end: str | None = None) -> Panel:
    return build_panel(splice_migrations(load_long_csv(path)), symbols=symbols, end=end)


# ----------------------------------------------------------------------------- downloads
# These run on your machine (they need internet). Coinbase's public candles need no key.

def fetch_coinbase_daily(symbols: list[str], start: str = "2015-01-01", session=None,
                         pause: float = 0.15, log=print) -> pd.DataFrame:
    """Daily candles from Coinbase Exchange's public API (300 candles per request)."""
    import requests

    s = session or requests.Session()
    s.headers.setdefault("User-Agent", "alpaca-crypto-kit/1.0")
    day = 86400
    now = int(datetime.now(timezone.utc).timestamp()) // day * day   # only completed UTC days
    floor = int(pd.Timestamp(start, tz="UTC").timestamp())
    rows = []
    for sym in symbols:
        end, got = now, 0
        while end > floor:
            begin = end - 299 * day
            params = {
                "granularity": 86400,
                "start": datetime.fromtimestamp(begin, timezone.utc).isoformat(),
                "end": datetime.fromtimestamp(end - 1, timezone.utc).isoformat(),
            }
            for attempt in range(6):
                r = s.get(f"{COINBASE_URL}/products/{sym}-USD/candles", params=params, timeout=30)
                if r.status_code == 429:
                    time.sleep(1.0 + attempt)
                    continue
                break
            if r.status_code == 404:
                log(f"{sym}: no {sym}-USD product on Coinbase")
                break
            r.raise_for_status()
            candles = r.json()
            time.sleep(pause)
            if not candles:
                break
            for t, lo, hi, op, cl, vo in candles:
                if t < now:
                    rows.append((sym, int(t), op, hi, lo, cl, vo))
                    got += 1
            end = begin
        log(f"{sym}: {got} daily candles")
    df = pd.DataFrame(rows, columns=["symbol", "time", "open", "high", "low", "close", "volume"])
    return df.drop_duplicates(["symbol", "time"]).sort_values(["symbol", "time"]).reset_index(drop=True)


def fetch_alpaca_daily(symbols: list[str], start: str, key: str | None, secret: str | None,
                       data_url: str = "https://data.alpaca.markets", loc: str = "us",
                       session=None) -> pd.DataFrame:
    """Daily bars from Alpaca's crypto data API (Alpaca's own exchange prices)."""
    import requests

    s = session or requests.Session()
    headers = {}
    if key and secret:
        headers = {"APCA-API-KEY-ID": key, "APCA-API-SECRET-KEY": secret}
    pairs = ",".join(f"{x}/USD" for x in symbols)
    params = {"symbols": pairs, "timeframe": "1Day", "start": start, "limit": 10000, "sort": "asc"}
    rows, token = [], None
    while True:
        if token:
            params["page_token"] = token
        r = s.get(f"{data_url}/v1beta3/crypto/{loc}/bars", params=params, headers=headers, timeout=30)
        r.raise_for_status()
        body = r.json()
        for pair, bars in (body.get("bars") or {}).items():
            sym = pair.split("/")[0]
            for b in bars:
                t = int(pd.Timestamp(b["t"]).timestamp())
                rows.append((sym, t, b["o"], b["h"], b["l"], b["c"], b["v"]))
        token = body.get("next_page_token")
        if not token:
            break
    df = pd.DataFrame(rows, columns=["symbol", "time", "open", "high", "low", "close", "volume"])
    today = int(datetime.now(timezone.utc).timestamp()) // 86400 * 86400
    return df[df.time < today].drop_duplicates(["symbol", "time"]).sort_values(["symbol", "time"])


def latest_complete_day(now: datetime | None = None) -> pd.Timestamp:
    """The most recent UTC day whose daily bar has closed."""
    now = now or datetime.now(timezone.utc)
    return pd.Timestamp((now - timedelta(days=1)).date())
