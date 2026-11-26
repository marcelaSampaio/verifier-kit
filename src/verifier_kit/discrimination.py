"""Verifying the verifier.

A verifier you have not tested is a coin flip with extra steps. Two ways it
can be silently useless:

* **Too tight.** A correct implementation that differs from the one you had in
  mind fails. Every candidate looks wrong, and you are grading style.
* **Too loose.** A known-wrong implementation passes. Every candidate looks
  right, and you are grading nothing.

:func:`discriminate` runs both directions and says which one you have. It also
names the cases that no wrong implementation fails, because a case that
separates nothing is cost without signal.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping, Sequence

from .report import Report
from .runner import run
from .task import Task


@dataclass(frozen=True)
class DiscriminationReport:
    task_name: str
    correct: Sequence[Report]
    wrong: Sequence[Report]

    @property
    def false_negatives(self) -> list[Report]:
        """Correct implementations the verifier rejected. Should be empty."""
        return [r for r in self.correct if not r.ok]

    @property
    def false_positives(self) -> list[Report]:
        """Wrong implementations the verifier accepted. Should be empty."""
        return [r for r in self.wrong if r.ok]

    @property
    def dead_cases(self) -> list[str]:
        """Cases that no wrong implementation fails.

        They may still be worth keeping as regression anchors, but they are not
        doing discrimination work today.
        """
        if not self.wrong:
            return []
        caught: set[str] = set()
        for report in self.wrong:
            caught.update(report.failing_cases())
        all_cases = [r.case_name for r in self.wrong[0].results]
        return [name for name in all_cases if name not in caught]

    @property
    def discriminating(self) -> bool:
        return not self.false_negatives and not self.false_positives

    @property
    def verdict(self) -> str:
        if self.false_negatives and self.false_positives:
            return "broken: rejects correct work and accepts wrong work"
        if self.false_negatives:
            return "too tight: a correct implementation fails"
        if self.false_positives:
            return "too loose: a known-wrong implementation passes"
        if self.dead_cases:
            return f"discriminating, with {len(self.dead_cases)} case(s) carrying no signal"
        return "discriminating"

    def table(self) -> str:
        rows: list[tuple[str, str, str]] = []
        for r in self.correct:
            note = "ok" if r.ok else "FALSE NEGATIVE: " + ", ".join(r.failing_cases())
            rows.append(("correct", r.candidate_name, f"{r.passed}/{r.total}  {note}"))
        for r in self.wrong:
            if r.ok:
                note = "FALSE POSITIVE: passed everything"
            else:
                note = "caught by " + ", ".join(r.failing_cases())
            rows.append(("wrong", r.candidate_name, f"{r.passed}/{r.total}  {note}"))

        kind_w = max((len(k) for k, _, _ in rows), default=7)
        name_w = max((len(n) for _, n, _ in rows), default=4)
        lines = [f"discrimination — {self.task_name}", ""]
        for kind, name, detail in rows:
            lines.append(f"  {kind.ljust(kind_w)}  {name.ljust(name_w)}  {detail}")
        if self.dead_cases:
            lines.append("")
            lines.append("  cases no wrong implementation fails:")
            for name in self.dead_cases:
                lines.append(f"    - {name}")
        lines.append("")
        lines.append(f"  verdict: {self.verdict}")
        lines.append("")
        return "\n".join(lines)

    def as_dict(self) -> dict:
        return {
            "task": self.task_name,
            "verdict": self.verdict,
            "discriminating": self.discriminating,
            "dead_cases": self.dead_cases,
            "correct": [r.as_dict() for r in self.correct],
            "wrong": [r.as_dict() for r in self.wrong],
        }


def discriminate(
    task: Task,
    *,
    correct: Mapping[str, Any],
    wrong: Mapping[str, Any],
) -> DiscriminationReport:
    """Run a task against implementations you already know the verdict for.

    ``correct`` and ``wrong`` map a label to an implementation. At least one
    of each is required: without a correct implementation you cannot detect a
    verifier that is too tight, and without a wrong one you cannot detect a
    verifier that is too loose.
    """
    if not correct:
        raise ValueError("discriminate() needs at least one correct implementation")
    if not wrong:
        raise ValueError("discriminate() needs at least one known-wrong implementation")

    return DiscriminationReport(
        task_name=task.name,
        correct=tuple(run(task, impl, candidate_name=label) for label, impl in correct.items()),
        wrong=tuple(run(task, impl, candidate_name=label) for label, impl in wrong.items()),
    )
