import gzip
import shutil

import pandas as pd

import alpacacrypto.trader as trader
from alpacacrypto.cli import main
from conftest import DATA


def test_refresh_history_appends_and_dedupes(tmp_path, monkeypatch):
    path = tmp_path / "hist.csv.gz"
    shutil.copy(DATA, path)
    old = pd.read_csv(path)
    last = int(old[old.symbol == "BTC"].time.max())

    def fake_fetch(symbols, start, log=None, **kw):
        rows = []
        for t in (last - 86400, last, last + 86400):        # overlaps two known days, adds one new
            rows.append((symbols[0], t, 1.0, 1.0, 1.0, 1.0, 5.0))
        return pd.DataFrame(rows, columns=["symbol", "time", "open", "high", "low", "close", "volume"])

    monkeypatch.setattr(trader, "fetch_coinbase_daily", fake_fetch)
    trader.refresh_history(path, ["BTC"], log=lambda *_: None)
    new = pd.read_csv(path)
    btc = new[new.symbol == "BTC"]
    assert btc.time.is_unique
    assert int(btc.time.max()) == last + 86400
    assert len(new) == len(old) + 1


def test_cli_demo_and_signal_run_offline(capsys):
    main(["demo", "--as-of", "2021-02-01"])
    out = capsys.readouterr().out
    assert "DEMO on a fake $100,000 account" in out and "Order: buy BTC" in out
    main(["signal", "--as-of", "2022-06-20"])
    out = capsys.readouterr().out
    assert "Target: 0.0% invested" in out
