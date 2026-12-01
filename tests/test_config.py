import pytest

from alpacabot.config import ConfigError, load_config


def test_defaults_are_valid_and_paper():
    cfg = load_config()
    assert cfg["mode"] == "paper"
    assert cfg["risk"]["max_gross"] <= 1.0
    assert cfg["strategies"]["rsi2"]["enabled"] is False
    assert cfg["strategies"]["intraday_momentum"]["enabled"] is False


def test_shipped_yaml_matches_code_defaults():
    from pathlib import Path

    from alpacabot.config import DEFAULTS
    path = Path(__file__).resolve().parents[1] / "config" / "default.yaml"
    assert load_config(path) == load_config() == DEFAULTS


def test_unknown_key_rejected():
    with pytest.raises(ConfigError, match="unknown config key"):
        load_config(overrides={"risk": {"max_grosss": 0.5}})


def test_live_mode_rejected():
    with pytest.raises(ConfigError, match="paper"):
        load_config(overrides={"mode": "live"})


def test_margin_and_shorting_rejected():
    with pytest.raises(ConfigError):
        load_config(overrides={"risk": {"max_gross": 1.5}})
    with pytest.raises(ConfigError):
        load_config(overrides={"risk": {"allow_short": True}})


def test_fractional_moo_rejected():
    with pytest.raises(ConfigError, match="fractional"):
        load_config(overrides={"execution": {"order_style": "moo", "fractional": True}})
    load_config(overrides={"execution": {"order_style": "moo", "fractional": False}})


@pytest.mark.parametrize("sym", ["MNQ", "NQ", "ES", "MES"])
def test_futures_symbols_rejected(sym):
    with pytest.raises(ConfigError, match="futures"):
        load_config(overrides={"universe": {"core": ["SPY", sym]}})
