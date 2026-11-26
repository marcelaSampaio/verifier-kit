"""Delta debugging: from a failing case to the smallest one that still fails.

"The star with 10 vertices offset by 40 fails" is a bug report nobody can act
on. "The two-vertex wedge offset by 1 fails" is a fix.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .runner import run
from .task import Case, Task


@dataclass(frozen=True)
class ShrinkResult:
    original: Case
    smallest: Case
    steps: int
    #: The property name that kept failing all the way down.
    property_name: str | None

    @property
    def shrunk(self) -> bool:
        return self.smallest is not self.original


def shrink(
    task: Task,
    candidate: Any,
    case: Case,
    *,
    property_name: str | None = None,
    max_steps: int = 500,
) -> ShrinkResult:
    """Repeatedly replace a failing case with a simpler case that still fails.

    Requires ``task.simplify``. Stops when no simpler candidate still fails, or
    after ``max_steps`` attempts. Greedy and deterministic: it takes the first
    simplification that reproduces the failure, which is enough in practice and
    keeps the result reproducible.
    """
    if task.simplify is None:
        raise ValueError(f"task {task.name!r} has no simplify(); cannot shrink")
    if not _fails(task, candidate, case, property_name):
        return ShrinkResult(case, case, 0, property_name)

    current = case
    steps = 0
    improved = True
    while improved and steps < max_steps:
        improved = False
        for smaller in task.simplify(current):
            steps += 1
            if steps > max_steps:
                break
            if _fails(task, candidate, smaller, property_name):
                current = smaller
                improved = True
                break

    return ShrinkResult(case, current, steps, property_name)


def _fails(task: Task, candidate: Any, case: Case, property_name: str | None) -> bool:
    probe = Task(
        name=task.name,
        cases=(case,),
        invoke=task.invoke,
        properties=task.properties,
    )
    report = run(task=probe, candidate=candidate)
    result = report.results[0]
    if result.crash is not None:
        return True
    if property_name is None:
        return not result.ok
    return any(m.name == property_name and not m.ok for m in result.measurements)
