import copy

import pytest

from alpacabot.config import all_symbols, load_config
from alpacabot.data import save_bars, synthetic_bars


@pytest.fixture
def cfg(tmp_path):
    return load_config(overrides={
        "paths": {"state_dir": str(tmp_path / "state"), "reports_dir": str(tmp_path / "reports")},
        "data": {"dir": str(tmp_path / "data")},
    })


@pytest.fixture
def small_cfg(cfg):
    c = copy.deepcopy(cfg)
    c["backtest"]["warmup_days"] = 260
    return c


@pytest.fixture
def bars(cfg):
    return synthetic_bars(all_symbols(cfg), n_days=700, seed=11, drift=0.05)


@pytest.fixture
def bars_on_disk(cfg, bars):
    save_bars(bars, cfg["data"]["dir"])
    return bars
