"""Download split/dividend-adjusted SIP bars from Alpaca's market data API.

  python scripts/fetch_data.py                   # daily bars since 2016 for every configured symbol
  python scripts/fetch_data.py --update          # same, re-downloads (cheap) to pick up the latest close
  python scripts/fetch_data.py --intraday        # also builds data/intraday/SPY_sessions.csv (minute bars)

Needs alpaca-py and paper API keys in the environment (ALPACA_API_KEY / ALPACA_SECRET_KEY).
The free data plan can't query the most recent 15 minutes of SIP data, so the request
ends 20 minutes before now. Run it after 16:15 ET to get the day's completed bar.

Written without network access: if a name below differs in your alpaca-py version,
fix it here (CLAUDE_CODE_PROMPT.md step 2 covers this).
"""

from __future__ import annotations

import argparse
import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from alpacabot.config import all_symbols, load_config  # noqa: E402
from alpacabot.strategies.intraday_momentum import session_table_from_minutes  # noqa: E402


def _client():
    from alpaca.data.historical import StockHistoricalDataClient

    key = os.environ.get("ALPACA_API_KEY") or os.environ.get("APCA_API_KEY_ID")
    secret = os.environ.get("ALPACA_SECRET_KEY") or os.environ.get("APCA_API_SECRET_KEY")
    if not key or not secret:
        sys.exit("Set ALPACA_API_KEY and ALPACA_SECRET_KEY (paper keys work for market data).")
    return StockHistoricalDataClient(key, secret)


def _bars(client, symbols, timeframe, start, end):
    from alpaca.data.enums import Adjustment, DataFeed
    from alpaca.data.requests import StockBarsRequest

    req = StockBarsRequest(symbol_or_symbols=symbols, timeframe=timeframe, start=start, end=end,
                           adjustment=Adjustment.ALL, feed=DataFeed.SIP)
    return client.get_stock_bars(req).df  # MultiIndex (symbol, timestamp UTC)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default=None)
    ap.add_argument("--start", default="2016-01-01")
    ap.add_argument("--update", action="store_true")
    ap.add_argument("--intraday", action="store_true")
    a = ap.parse_args()
    cfg = load_config(a.config)
    from alpaca.data.timeframe import TimeFrame

    client = _client()
    end = datetime.now(timezone.utc) - timedelta(minutes=20)
    start = datetime.fromisoformat(a.start).replace(tzinfo=timezone.utc)
    syms = all_symbols(cfg)
    df = _bars(client, syms, TimeFrame.Day, start, end)
    out = Path(cfg["data"]["dir"])
    out.mkdir(parents=True, exist_ok=True)
    for s in syms:
        d = df.loc[s].copy()
        d.index = d.index.tz_convert("America/New_York").normalize().tz_localize(None)
        d = d[["open", "high", "low", "close", "volume"]]
        d.rename_axis("date").to_csv(out / f"{s}.csv", date_format="%Y-%m-%d")
        print(f"{s}: {len(d)} daily bars, last {d.index[-1].date()}")

    if a.intraday:
        sym = cfg["strategies"]["intraday_momentum"]["symbol"]
        m = _bars(client, [sym], TimeFrame.Minute, start, end).loc[sym]
        tab = session_table_from_minutes(m)
        p = Path(cfg["data"]["intraday_dir"])
        p.mkdir(parents=True, exist_ok=True)
        tab.to_csv(p / f"{sym}_sessions.csv")
        print(f"{sym}: {len(tab)} intraday sessions -> {p / f'{sym}_sessions.csv'}")


if __name__ == "__main__":
    main()
