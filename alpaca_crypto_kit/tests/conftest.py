import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

from alpacacrypto.data import build_panel, load_panel  # noqa: E402

DATA = ROOT / "data" / "coinbase_daily.csv.gz"


def make_long(prices: dict[str, list[float]], start="2020-01-01", volume=1e9, opens=None) -> pd.DataFrame:
    """Long-format rows from simple close lists (open = previous close unless given)."""
    rows = []
    t0 = pd.Timestamp(start)
    for sym, closes in prices.items():
        for i, c in enumerate(closes):
            o = (opens or {}).get(sym, [None] * len(closes))[i]
            if o is None:
                o = closes[i - 1] if i > 0 else c
            vol = volume if np.isfinite(c) else 0.0
            c2 = c if np.isfinite(c) else (closes[i - 1] if i > 0 else 1.0)
            rows.append((sym, int((t0 + pd.Timedelta(days=i)).timestamp()), o, max(o, c2), min(o, c2), c2, vol))
    df = pd.DataFrame(rows, columns=["symbol", "time", "open", "high", "low", "close", "volume"])
    df["date"] = pd.to_datetime(df["time"], unit="s")
    return df


def panel_from(prices, **kw):
    return build_panel(make_long(prices, **kw))


@pytest.fixture(scope="session")
def real_panel():
    from alpacacrypto.config import Config

    return load_panel(DATA, symbols=Config().universe.candidates)


@pytest.fixture
def tmp_state(tmp_path):
    return str(tmp_path / "state")
