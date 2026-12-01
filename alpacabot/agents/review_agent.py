"""Last step - Review agent: journal every step, write the daily report, and commit
the book only if nothing halted. Always runs, even after a halt."""

from __future__ import annotations

from pathlib import Path

from ..journal import append, write_json
from .base import HALT, OK, WARN, Agent, Cycle, StepResult


class ReviewAgent(Agent):
    name = "review"

    def run(self, cyc: Cycle) -> StepResult:
        cfg = cyc.cfg
        state = Path(cfg["paths"]["state_dir"])
        for name, r in cyc.results.items():
            append(state / "decisions.jsonl", {"cycle_id": cyc.cycle_id, "kind": cyc.kind,
                                               "as_of": str(cyc.as_of.date()), **r.to_dict()})
        halted = [n for n, r in cyc.results.items() if r.status == HALT]
        committed = False
        if not halted and cyc.pending_book is not None:
            book = dict(cyc.pending_book)
            book["cycles_run"] = int(book.get("cycles_run", 0)) + 1
            write_json(state / "book.json", book)
            committed = True
        report = self._report(cyc, halted, committed)
        rpath = Path(cfg["paths"]["reports_dir"]) / "daily" / f"{cyc.as_of.date()}_{cyc.kind}.md"
        rpath.parent.mkdir(parents=True, exist_ok=True)
        rpath.write_text(report)
        status = WARN if halted else OK
        return StepResult(self.name, status,
                          ("HALTED at " + ", ".join(halted) if halted else "cycle complete")
                          + ("; book committed" if committed else "; book NOT committed"),
                          data={"report": str(rpath), "halted_steps": halted, "book_committed": committed})

    def _report(self, cyc: Cycle, halted: list[str], committed: bool) -> str:
        lines = [f"# {cyc.kind.title()} cycle {cyc.cycle_id}", "",
                 f"- As of: {cyc.as_of.date()}",
                 f"- Result: {'HALTED at ' + ', '.join(halted) if halted else 'completed'}",
                 f"- Book committed: {'yes' if committed else 'no'}", ""]
        for name, r in cyc.results.items():
            lines += [f"## {name} — {r.status}", "", r.summary, ""]
            lines += [f"- {x}" for x in r.reasons[:30]]
            lines.append("")
        lines += ["---", "Paper trading only. Not financial advice."]
        return "\n".join(lines)
