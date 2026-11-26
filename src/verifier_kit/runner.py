"""Running a task against a candidate."""

from __future__ import annotations

import traceback
from typing import Any

from .measurement import Measurement, failed
from .report import CaseResult, Report
from .task import Case, Metamorphic, Property, Task


def run(task: Task, candidate: Any, *, candidate_name: str | None = None) -> Report:
    """Measure one candidate against every case and property of a task.

    The candidate is never trusted: exceptions, wrong shapes and non-finite
    numbers are turned into failed measurements rather than propagated.
    """
    name = candidate_name or _name_of(candidate)
    results: list[CaseResult] = []

    for case in task.cases:
        output, crash = _invoke(task, candidate, case)
        if crash is not None:
            results.append(CaseResult(case.name, (), crash=crash))
            continue
        results.append(CaseResult(case.name, _measure_all(task.properties, case, output)))

    for relation in task.metamorphic:
        results.append(_run_metamorphic(task, candidate, relation))

    return Report(task_name=task.name, candidate_name=name, results=tuple(results))


def _measure_all(properties, case: Case, output: Any) -> tuple[Measurement, ...]:
    measurements: list[Measurement] = []
    for prop in properties:
        m = _measure(prop, case, output)
        measurements.append(m)
        if prop.structural and not m.ok:
            # The output is not even the right shape; the rest would be noise.
            break
    return tuple(measurements)


def _measure(prop: Property, case: Case, output: Any) -> Measurement:
    try:
        m = prop.measure(case, output)
    except Exception as exc:  # a property that raises is a property that lost
        return failed(prop.name, f"measure raised {type(exc).__name__}: {exc}")
    if not isinstance(m, Measurement):
        return failed(prop.name, f"measure returned {type(m).__name__}, expected Measurement")
    return m


def _run_metamorphic(task: Task, candidate: Any, relation: Metamorphic) -> CaseResult:
    base = task.cases[0]
    try:
        transformed = relation.transform(base)
    except Exception as exc:
        return CaseResult(relation.name, (), crash=f"transform raised {exc}")

    out_a, crash = _invoke(task, candidate, base)
    if crash is not None:
        return CaseResult(relation.name, (), crash=crash)
    out_b, crash = _invoke(task, candidate, transformed)
    if crash is not None:
        return CaseResult(relation.name, (), crash=crash)

    try:
        m = relation.relate(out_a, out_b, base)
    except Exception as exc:
        m = failed(relation.name, f"relate raised {type(exc).__name__}: {exc}")
    return CaseResult(relation.name, (m,))


def _invoke(task: Task, candidate: Any, case: Case) -> tuple[Any, str | None]:
    try:
        return task.invoke(candidate, case), None
    except Exception as exc:
        tb = traceback.extract_tb(exc.__traceback__)
        where = f" at {tb[-1].filename.rsplit('/', 1)[-1]}:{tb[-1].lineno}" if tb else ""
        return None, f"{type(exc).__name__}: {exc}{where}"


def _name_of(candidate: Any) -> str:
    for attr in ("__name__", "name"):
        value = getattr(candidate, attr, None)
        if isinstance(value, str):
            return value
    return type(candidate).__name__
