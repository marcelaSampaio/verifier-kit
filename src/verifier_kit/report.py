"""Results and the tables they print as."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Sequence

from .measurement import Measurement


@dataclass(frozen=True)
class CaseResult:
    case_name: str
    measurements: Sequence[Measurement]
    #: Set when invoking the candidate itself blew up.
    crash: str | None = None

    @property
    def ok(self) -> bool:
        return self.crash is None and all(m.ok for m in self.measurements)

    @property
    def failures(self) -> list[Measurement]:
        return [m for m in self.measurements if not m.ok]

    @property
    def headline(self) -> str:
        """The single number worth printing: the worst margin."""
        if self.crash is not None:
            return f"crashed: {self.crash}"
        if not self.measurements:
            return "nothing measured"
        worst = min(self.measurements, key=lambda m: m.margin)
        return worst.render()

    def as_dict(self) -> dict:
        return {
            "case": self.case_name,
            "ok": self.ok,
            "crash": self.crash,
            "measurements": [m.as_dict() for m in self.measurements],
        }


@dataclass(frozen=True)
class Report:
    task_name: str
    candidate_name: str
    results: Sequence[CaseResult] = field(default_factory=tuple)

    @property
    def passed(self) -> int:
        return sum(1 for r in self.results if r.ok)

    @property
    def total(self) -> int:
        return len(self.results)

    @property
    def ok(self) -> bool:
        return self.total > 0 and self.passed == self.total

    @property
    def pass_rate(self) -> float:
        return self.passed / self.total if self.total else 0.0

    def failing_cases(self) -> list[str]:
        return [r.case_name for r in self.results if not r.ok]

    def table(self) -> str:
        if not self.results:
            return f"{self.task_name} / {self.candidate_name}: no cases\n"
        width = max(len(r.case_name) for r in self.results)
        lines = [f"{self.task_name}  —  {self.candidate_name}", ""]
        for r in self.results:
            mark = "pass" if r.ok else "FAIL"
            line = f"  {mark}  {r.case_name.ljust(width)}  {r.headline}"
            lines.append(line)
            if not r.ok and r.crash is None:
                for m in r.failures[1:]:
                    lines.append(f"        {' ' * width}  {m.render()}")
        lines.append("")
        lines.append(f"  {self.passed}/{self.total} passed")
        lines.append("")
        return "\n".join(lines)

    def as_dict(self) -> dict:
        return {
            "task": self.task_name,
            "candidate": self.candidate_name,
            "passed": self.passed,
            "total": self.total,
            "results": [r.as_dict() for r in self.results],
        }
