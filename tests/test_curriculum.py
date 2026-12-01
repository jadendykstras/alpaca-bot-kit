import json
import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
DOC = yaml.safe_load((ROOT / "curriculum" / "curriculum.yaml").read_text())
FUTURES = re.compile(r"\b(NQ|MNQ|ES|MES|YM|MYM|RTY|M2K|ICT|SMT|OTE)\b")


def test_modules_complete():
    ids = [m["id"] for m in DOC["modules"]]
    assert ids == [f"M{i}" for i in range(10)]
    for m in DOC["modules"]:
        assert m["rules"] and m["exercises"] and m["gate"]["criteria"], m["id"]
        for f in m.get("key_facts", []):
            assert f["sources"] and all(s in DOC["sources"] for s in f["sources"]), (m["id"], f)
        for p in m["prerequisites"]:
            assert p in ids


def test_every_step_has_an_agent_prompt_and_modules():
    steps = ["data", "trade_manager", "regime", "signal", "risk", "execution", "review"]
    prompts = sorted(p.name for p in (ROOT / "agent_prompts").glob("0*_*.md"))
    assert prompts[0] == "00_SHARED_CONSTITUTION.md"
    for i, step in enumerate(steps, start=1):
        assert f"{i:02d}_{step}_agent.md" in prompts
        assert step in DOC["agent_modules"]


def test_strategy_modules_teach_no_futures():
    """The Alpaca agents must not be trained on futures setups they can't trade."""
    for m in DOC["modules"]:
        if m["id"] in ("M0", "M1"):  # these only state that futures are NOT available
            continue
        text = json.dumps(m)
        assert not FUTURES.search(text), (m["id"], FUTURES.search(text).group(0))
        assert "futures" not in text.lower(), m["id"]
    for p in (ROOT / "agent_prompts").glob("0[1-7]_*.md"):
        assert not FUTURES.search(p.read_text()), p.name


def test_agents_never_mark_gates():
    tpl = json.loads((ROOT / "curriculum" / "progress_template.json").read_text())
    assert all(v["passed"] is False for v in tpl["modules"].values())
    assert "Agents never mark their own gates" in " ".join(DOC["how_to_use"])


def test_rendered_markdown_is_current():
    import importlib.util
    spec = importlib.util.spec_from_file_location("rc", ROOT / "scripts" / "render_curriculum.py")
    rc = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rc)
    assert (ROOT / "curriculum" / "CURRICULUM.md").read_text() == rc.render(DOC)
