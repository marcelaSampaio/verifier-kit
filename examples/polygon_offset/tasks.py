"""The three tasks, built out of verifier_kit pieces.

Each property reports the quantity the specification is actually about, so a
failure reads "max deviation 90.32 units <= 1e-06 units" rather than "False".
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Iterator, Sequence

from verifier_kit import Case, Measurement, Metamorphic, Property, Task, failed

from . import shapes
from .geom import (
    Pt,
    all_finite,
    dist_to_boundary,
    is_polygon,
    norm,
    optimal_arc_segments,
    point_in_polygon,
    rotate,
    sample_boundary,
    self_intersects,
    signed_area,
    sub,
)

TOL = 1e-6


# --------------------------------------------------------------------------
# T1 — exact offset, round corners
# --------------------------------------------------------------------------


@dataclass(frozen=True)
class OffsetInput:
    poly: list[Pt]
    d: float
    tolerance: float = TOL


def _invoke_offset(candidate: Any, case: Case) -> Any:
    inp: OffsetInput = case.payload
    return candidate.offset(inp.poly, inp.d, inp.tolerance)


def _structural(case: Case, out: Any) -> Measurement:
    defects = 0
    if not is_polygon(out):
        return failed("shape", "not a list of at least 3 (x, y) points")
    if not all_finite(out):
        defects += 1
    return Measurement("shape", float(defects), 0.0, unit="defects")


def _max_deviation(case: Case, out: Any) -> Measurement:
    inp: OffsetInput = case.payload
    step = max(0.01, inp.d / 200)
    worst = 0.0
    for p in sample_boundary(out, step):
        worst = max(worst, abs(dist_to_boundary(p, inp.poly) - inp.d))
    return Measurement("max deviation", worst, inp.tolerance, unit="units")


def _contains_original(case: Case, out: Any) -> Measurement:
    inp: OffsetInput = case.payload
    outside = sum(1 for p in inp.poly if not point_in_polygon(p, out))
    return Measurement("original vertices outside", float(outside), 0.0, unit="vertices")


def _no_self_intersection(case: Case, out: Any) -> Measurement:
    return Measurement("self-intersections", 1.0 if self_intersects(out) else 0.0, 0.0)


def _orientation_kept(case: Case, out: Any) -> Measurement:
    inp: OffsetInput = case.payload
    same = math.copysign(1, signed_area(out)) == math.copysign(1, signed_area(inp.poly))
    return Measurement("orientation flipped", 0.0 if same else 1.0, 0.0)


def _rotate_case(case: Case) -> Case:
    inp: OffsetInput = case.payload
    angle = math.radians(37)
    return Case(f"{case.name} rotated 37deg",
                OffsetInput(rotate(inp.poly, angle), inp.d, inp.tolerance))


def _rotation_equivariance(out_a: Any, out_b: Any, case: Case) -> Measurement:
    """Rotating the input should rotate the output, nothing more."""
    inp: OffsetInput = case.payload
    turned = rotate(out_a, math.radians(37))
    if len(turned) != len(out_b):
        return failed("rotation equivariance",
                      f"point counts differ ({len(turned)} vs {len(out_b)})")
    worst = max(norm(sub(p, q)) for p, q in zip(turned, out_b))
    return Measurement("rotation equivariance", worst, max(1e-9, inp.d * 1e-9), unit="units")


def _simplify_offset(case: Case) -> Iterator[Case]:
    """Smaller polygons and smaller distances, both of which still reproduce."""
    inp: OffsetInput = case.payload
    if len(inp.poly) > 3:
        for i in range(len(inp.poly)):
            smaller = inp.poly[:i] + inp.poly[i + 1:]
            yield Case(f"{case.name} minus v{i}", OffsetInput(smaller, inp.d, inp.tolerance))
    if inp.d > 1e-3:
        yield Case(f"{case.name} d/2", OffsetInput(inp.poly, inp.d / 2, inp.tolerance))


T1 = Task(
    name="T1 exact offset",
    cases=[
        Case("square d=1", OffsetInput(shapes.SQUARE, 1.0)),
        Case("square d=5", OffsetInput(shapes.SQUARE, 5.0)),
        Case("thin rect d=5", OffsetInput(shapes.THIN_RECT, 5.0)),
        Case("star d=40", OffsetInput(shapes.star(100, 0.38), 40.0)),
        Case("L (reflex) d=3", OffsetInput(shapes.L_SHAPE, 3.0)),
    ],
    invoke=_invoke_offset,
    properties=[
        Property("shape", _structural, structural=True),
        Property("max deviation", _max_deviation),
        Property("contains original", _contains_original),
        Property("self-intersection", _no_self_intersection),
        Property("orientation", _orientation_kept),
    ],
    metamorphic=[
        Metamorphic("T1 rotation equivariance", _rotate_case, _rotation_equivariance),
    ],
    simplify=_simplify_offset,
)


# --------------------------------------------------------------------------
# T3 — miter with a limit
# --------------------------------------------------------------------------


@dataclass(frozen=True)
class MiterInput:
    poly: list[Pt]
    d: float
    miter_limit: float


def _invoke_miter(candidate: Any, case: Case) -> Any:
    inp: MiterInput = case.payload
    return candidate.offset_miter(inp.poly, inp.d, inp.miter_limit)


def _extension(case: Case, out: Any) -> Measurement:
    inp: MiterInput = case.payload
    step = max(0.02, inp.d / 100)
    worst = max(dist_to_boundary(p, inp.poly) for p in sample_boundary(out, step))
    return Measurement("max extension", worst / inp.d, inp.miter_limit, unit="xd")


def _never_closer_than_d(case: Case, out: Any) -> Measurement:
    inp: MiterInput = case.payload
    step = max(0.02, inp.d / 100)
    closest = min(dist_to_boundary(p, inp.poly) for p in sample_boundary(out, step))
    return Measurement("min distance", closest / inp.d, 1.0 - 1e-6, ">=", unit="xd")


T3 = Task(
    name="T3 miter limit",
    cases=[
        Case("wedge 1deg d=10 m=2", MiterInput(shapes.wedge(1), 10.0, 2.0)),
        Case("wedge 5deg d=10 m=2", MiterInput(shapes.wedge(5), 10.0, 2.0)),
        Case("wedge 30deg d=10 m=4", MiterInput(shapes.wedge(30), 10.0, 4.0)),
        Case("square d=10 m=2", MiterInput(shapes.SQUARE, 10.0, 2.0)),
    ],
    invoke=_invoke_miter,
    properties=[
        Property("shape", _structural, structural=True),
        Property("max extension", _extension),
        Property("min distance", _never_closer_than_d),
        Property("self-intersection", _no_self_intersection),
    ],
)


# --------------------------------------------------------------------------
# T4 — arc flattening by sagitta
# --------------------------------------------------------------------------


@dataclass(frozen=True)
class ArcInput:
    radius: float
    a0: float
    a1: float
    eps: float


def _invoke_arc(candidate: Any, case: Case) -> Any:
    inp: ArcInput = case.payload
    return candidate.flatten_arc(0.0, 0.0, inp.radius, inp.a0, inp.a1, True, inp.eps)


def _arc_structural(case: Case, out: Any) -> Measurement:
    if not is_polygon(out, minimum=2):
        return failed("shape", "not a list of at least 2 (x, y) points")
    if not all_finite(out):
        return failed("shape", "non-finite coordinate")
    return Measurement("shape", 0.0, 0.0, unit="defects")


def _sagitta(case: Case, out: Sequence[Pt]) -> Measurement:
    inp: ArcInput = case.payload
    worst = 0.0
    for i in range(len(out) - 1):
        t0 = math.atan2(out[i][1], out[i][0])
        t1 = math.atan2(out[i + 1][1], out[i + 1][0])
        dt = abs(t1 - t0)
        if dt > math.pi:
            dt = 2 * math.pi - dt
        worst = max(worst, inp.radius * (1 - math.cos(dt / 2)))
    return Measurement("sagitta", worst, inp.eps * (1 + 1e-9), unit="units")


def _on_the_arc(case: Case, out: Sequence[Pt]) -> Measurement:
    inp: ArcInput = case.payload
    worst = max(abs(norm(p) - inp.radius) for p in out)
    return Measurement("radial error", worst, 1e-9 * max(1.0, inp.radius), unit="units")


def _segment_budget(case: Case, out: Sequence[Pt]) -> Measurement:
    inp: ArcInput = case.payload
    best = optimal_arc_segments(inp.a1 - inp.a0, inp.radius, inp.eps)
    return Measurement("segments vs optimal", (len(out) - 1) / best, 2.0, unit="x")


T4 = Task(
    name="T4 arc flattening",
    cases=[
        Case("r=1 90deg eps=1e-2", ArcInput(1.0, 0.0, math.pi / 2, 1e-2)),
        Case("r=100 90deg eps=1e-4", ArcInput(100.0, 0.0, math.pi / 2, 1e-4)),
        Case("r=10000 350deg eps=1e-4", ArcInput(10000.0, 0.0, math.radians(350), 1e-4)),
        Case("r=100 10deg eps=1e-2", ArcInput(100.0, 0.0, math.radians(10), 1e-2)),
    ],
    invoke=_invoke_arc,
    properties=[
        Property("shape", _arc_structural, structural=True),
        Property("sagitta", _sagitta),
        Property("on the arc", _on_the_arc),
        Property("segment budget", _segment_budget),
    ],
)

ALL_TASKS = (T1, T3, T4)
