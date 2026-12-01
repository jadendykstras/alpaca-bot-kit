from pathlib import Path

from alpacabot import gates
from alpacabot.config import all_symbols
from alpacabot.data import synthetic_bars, synthetic_sessions


def test_gates_run_and_never_mark_passed(cfg, monkeypatch, tmp_path):
    monkeypatch.setattr(gates, "TREND_GRID", {"lookbacks": [[63, 126, 252], [126, 252]],
                                              "sma_filter": [200], "target_vol": [0.10]})
    bars = synthetic_bars(all_symbols(cfg), n_days=900, seed=13, drift=0.05)
    log = tmp_path / "trials.csv"
    tc = gates.gate_trend_core(bars, cfg, trials_log=log)
    r2 = gates.gate_rsi2(bars, cfg)
    im = gates.gate_intraday(synthetic_sessions(900, seed=1), cfg)
    for r in (tc, r2, im):
        assert r["criteria"] and all({"criterion", "value", "rule", "suggested_pass"} <= set(c) for c in r["criteria"])
        assert isinstance(r["suggested_pass"], bool)
    assert len(log.read_text().strip().splitlines()) == 1 + 2  # header + 2 grid trials
    text = gates.render([tc, r2, im])
    assert "only when a human" in text
    assert not (Path(cfg["paths"]["state_dir"]) / "curriculum_progress.json").exists()


def test_random_entry_data_fails_intraday_gate(cfg):
    res = gates.gate_intraday(synthetic_sessions(1500, seed=4, momentum=0.0), cfg)
    assert res["suggested_pass"] is False
