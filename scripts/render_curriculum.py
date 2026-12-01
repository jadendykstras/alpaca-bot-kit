"""Render curriculum/curriculum.yaml (the source of truth) to curriculum/CURRICULUM.md."""

from __future__ import annotations

from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]


def render(doc: dict) -> str:
    src = doc["sources"]
    L = [f"# {doc['title']}", "", f"_Version {doc['version']}. Generated from curriculum.yaml; edit that file, not this one._",
         "", doc["scope"].strip(), "", "## Principles", ""]
    L += [f"- {p}" for p in doc["principles"]]
    L += ["", "## How to use", ""] + [f"- {h}" for h in doc["how_to_use"]]
    L += ["", "## Which agent studies what", "", "| Agent | Modules |", "|---|---|"]
    L += [f"| {a} | {', '.join(m)} |" for a, m in doc["agent_modules"].items()]
    for m in doc["modules"]:
        L += ["", f"## {m['id']}: {m['title']}", "", f"**Objective:** {m['objective']}",
              f"**Prerequisites:** {', '.join(m['prerequisites']) or 'none'}", ""]
        if m.get("key_facts"):
            L += ["**Key facts**", ""]
            for f in m["key_facts"]:
                L.append(f"- {f['fact']} ({', '.join(f['sources'])})")
            L.append("")
        L += ["**Rules**", ""] + [f"- {r}" for r in m["rules"]] + [""]
        L += ["**Exercises**", ""] + [f"- {e['id']}: {e['task']} → `{e['artifact']}`" for e in m["exercises"]] + [""]
        if m.get("self_check"):
            L += ["**Self-check**", ""]
            for q in m["self_check"]:
                L += [f"- Q: {q['q']}", f"  - A: {q['a']}"]
            L.append("")
        g = m["gate"]
        L += [f"**Gate ({g['type']})**", ""] + [f"- {c}" for c in g["criteria"]]
        if g.get("on_fail"):
            L.append(f"- If it fails: {g['on_fail']}")
    L += ["", "## Sources", ""] + [f"- {k}: [{v['title']}]({v['url']})" for k, v in src.items()]
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    doc = yaml.safe_load((ROOT / "curriculum" / "curriculum.yaml").read_text())
    (ROOT / "curriculum" / "CURRICULUM.md").write_text(render(doc))
    print("wrote curriculum/CURRICULUM.md")
