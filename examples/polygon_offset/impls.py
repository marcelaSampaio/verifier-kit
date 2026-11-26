"""Implementations with a known verdict.

The whole example depends on these labels being true. ``reference`` has to be
right, or a verifier that rejects it looks too tight when it is merely correct.
The three wrong ones have to be wrong in *named, specific* ways, or "the
verifier caught it" tells you nothing about what it caught.
"""

from __future__ import annotations

import math
from typing import Sequence

from .geom import Pt, cross, norm, optimal_arc_segments, signed_area, sub

# --------------------------------------------------------------------------
# shared helpers
# --------------------------------------------------------------------------


def _outward_normals(poly: Sequence[Pt]) -> list[Pt]:
    """Unit normal pointing out of the polygon, one per edge."""
    n = len(poly)
    sign = 1.0 if signed_area(poly) > 0 else -1.0
    out: list[Pt] = []
    for i in range(n):
        a, b = poly[i], poly[(i + 1) % n]
        e = sub(b, a)
        length = norm(e)
        if length == 0:
            out.append((0.0, 0.0))
        else:
            out.append((sign * e[1] / length, -sign * e[0] / length))
    return out


def _line_intersection(p1: Pt, d1: Pt, p2: Pt, d2: Pt) -> Pt | None:
    denom = cross(d1, d2)
    if abs(denom) < 1e-15:
        return None
    t = cross(sub(p2, p1), d2) / denom
    return (p1[0] + d1[0] * t, p1[1] + d1[1] * t)


def _dedupe(points: Sequence[Pt], eps: float = 1e-12) -> list[Pt]:
    out: list[Pt] = []
    for p in points:
        if out and norm(sub(p, out[-1])) <= eps:
            continue
        out.append(p)
    while len(out) > 1 and norm(sub(out[0], out[-1])) <= eps:
        out.pop()
    return out


def _arc(center: Pt, radius: float, a0: float, a1: float, eps: float,
         segments: int | None = None) -> list[Pt]:
    """Points strictly between the two ends of a counter-clockwise arc."""
    sweep = a1 - a0
    while sweep < 0:
        sweep += 2 * math.pi
    if sweep <= 0:
        return []
    segments = segments or optimal_arc_segments(sweep, radius, eps)
    pts: list[Pt] = []
    for k in range(1, segments):
        t = a0 + sweep * k / segments
        pts.append((center[0] + radius * math.cos(t), center[1] + radius * math.sin(t)))
    return pts


# --------------------------------------------------------------------------
# correct
# --------------------------------------------------------------------------


def _offset_round(poly: Sequence[Pt], d: float, tolerance: float, miter_limit: float | None,
                  fallback: str = "arc", arc_segments: int | None = None) -> list[Pt]:
    """Outward offset: the Minkowski sum of the polygon with a disc of radius d.

    A convex corner becomes an arc, because every point of that arc is exactly
    d from the corner. A reflex corner becomes the intersection of its two
    offset edges, which is exactly d from both of them. With ``miter_limit``
    set, a convex corner stays a miter while the miter fits inside the limit
    and falls back to the arc when it would not.
    """
    n = len(poly)
    normals = _outward_normals(poly)
    edges = [sub(poly[(i + 1) % n], poly[i]) for i in range(n)]

    def shifted(index: int, at: int) -> Pt:
        return (poly[at][0] + normals[index][0] * d, poly[at][1] + normals[index][1] * d)

    # turn[j] is the turn at vertex j, between edge j-1 and edge j.
    turn = [cross(edges[(j - 1) % n], edges[j]) for j in range(n)]
    # joint[j] is the point the two offset edges share at a reflex vertex j.
    joint: list[Pt | None] = [None] * n
    for j in range(n):
        if turn[j] < -1e-12:
            joint[j] = _line_intersection(
                shifted((j - 1) % n, (j - 1) % n), edges[(j - 1) % n],
                shifted(j, j), edges[j],
            )

    out: list[Pt] = []
    for i in range(n):
        head, tail = i, (i + 1) % n
        start = joint[head] if joint[head] is not None else shifted(i, head)
        end = joint[tail] if joint[tail] is not None else shifted(i, tail)
        out.append(start)
        out.append(end)

        if turn[tail] <= 1e-12:
            continue  # reflex or collinear: the offset edges already meet

        if miter_limit is not None:
            half = _half_angle(normals[i], normals[tail])
            if half > 1e-12 and 1.0 / math.sin(half) <= miter_limit:
                tip = _line_intersection(shifted(i, tail), edges[i],
                                         shifted(tail, tail), edges[tail])
                if tip is not None:
                    out.append(tip)
                    continue

        if fallback == "bevel":
            continue  # straight cut between the two offset edges
        a0 = math.atan2(normals[i][1], normals[i][0])
        a1 = math.atan2(normals[tail][1], normals[tail][0])
        out.extend(_arc(poly[tail], d, a0, a1, tolerance, segments=arc_segments))

    return _dedupe(out)


def _half_angle(n1: Pt, n2: Pt) -> float:
    """Half the turn between two unit normals, as used by the miter formula."""
    bx, by = n1[0] + n2[0], n1[1] + n2[1]
    length = math.hypot(bx, by)
    if length < 1e-12:
        return 0.0
    cos_half = (bx / length) * n1[0] + (by / length) * n1[1]
    return math.asin(max(-1.0, min(1.0, cos_half)))


class Reference:
    """A correct implementation. If the verifier fails this, the verifier is wrong."""

    __name__ = "reference"

    @staticmethod
    def offset(poly: Sequence[Pt], d: float, tolerance: float) -> list[Pt]:
        return _offset_round(poly, d, tolerance, miter_limit=None)

    @staticmethod
    def offset_miter(poly: Sequence[Pt], d: float, miter_limit: float) -> list[Pt]:
        return _offset_round(poly, d, max(1e-9, d * 1e-6), miter_limit=miter_limit)

    @staticmethod
    def flatten_arc(cx: float, cy: float, r: float, a0: float, a1: float,
                    ccw: bool, eps: float) -> list[Pt]:
        sweep = a1 - a0
        segments = optimal_arc_segments(sweep, r, eps)
        return [
            (cx + r * math.cos(a0 + sweep * k / segments),
             cy + r * math.sin(a0 + sweep * k / segments))
            for k in range(segments + 1)
        ]


class ReferenceCoarseArcs:
    """Also correct, and deliberately different: twice as many arc segments.

    It exists to catch a verifier that pins a point count or an exact output
    instead of asserting a property. A second correct implementation that fails
    means the verifier is grading style.
    """

    __name__ = "reference-denser-arcs"

    @staticmethod
    def offset(poly: Sequence[Pt], d: float, tolerance: float) -> list[Pt]:
        return _offset_round(poly, d, tolerance / 4, miter_limit=None)

    @staticmethod
    def offset_miter(poly: Sequence[Pt], d: float, miter_limit: float) -> list[Pt]:
        return _offset_round(poly, d, max(1e-9, d * 1e-7), miter_limit=miter_limit)

    @staticmethod
    def flatten_arc(cx: float, cy: float, r: float, a0: float, a1: float,
                    ccw: bool, eps: float) -> list[Pt]:
        sweep = a1 - a0
        segments = 2 * optimal_arc_segments(sweep, r, eps)
        return [
            (cx + r * math.cos(a0 + sweep * k / segments),
             cy + r * math.sin(a0 + sweep * k / segments))
            for k in range(segments + 1)
        ]


# --------------------------------------------------------------------------
# wrong, in named ways
# --------------------------------------------------------------------------


class BisectorOffset:
    """Pushes every vertex along its angle bisector by d.

    The corner then sits at d / sin(theta / 2), not d. At 90 degrees that is
    41.4% too far. At one degree it is 114 times too far. This is the most
    common wrong polygon offset on the internet, and it looks right on screen.
    """

    __name__ = "bisector"

    @staticmethod
    def offset(poly: Sequence[Pt], d: float, tolerance: float) -> list[Pt]:
        n = len(poly)
        normals = _outward_normals(poly)
        out: list[Pt] = []
        for i in range(n):
            prev = (i - 1 + n) % n
            n1, n2 = normals[prev], normals[i]
            bx, by = n1[0] + n2[0], n1[1] + n2[1]
            length = math.hypot(bx, by)
            if length < 1e-12:
                out.append((poly[i][0] + n2[0] * d, poly[i][1] + n2[1] * d))
                continue
            bx, by = bx / length, by / length
            sin_half = bx * n1[0] + by * n1[1]
            miter = d / sin_half if abs(sin_half) > 1e-15 else float("inf")
            out.append((poly[i][0] + bx * miter, poly[i][1] + by * miter))
        return out

    @staticmethod
    def offset_miter(poly: Sequence[Pt], d: float, miter_limit: float) -> list[Pt]:
        return BisectorOffset.offset(poly, d, 0.0)

    @staticmethod
    def flatten_arc(cx: float, cy: float, r: float, a0: float, a1: float,
                    ccw: bool, eps: float) -> list[Pt]:
        return FixedSegmentArc.flatten_arc(cx, cy, r, a0, a1, ccw, eps)


class UnlimitedMiter:
    """Honours the join type and ignores the limit it was given."""

    __name__ = "unlimited-miter"

    @staticmethod
    def offset(poly: Sequence[Pt], d: float, tolerance: float) -> list[Pt]:
        return _offset_round(poly, d, tolerance, miter_limit=None)

    @staticmethod
    def offset_miter(poly: Sequence[Pt], d: float, miter_limit: float) -> list[Pt]:
        return BisectorOffset.offset(poly, d, 0.0)

    @staticmethod
    def flatten_arc(cx: float, cy: float, r: float, a0: float, a1: float,
                    ccw: bool, eps: float) -> list[Pt]:
        return Reference.flatten_arc(cx, cy, r, a0, a1, ccw, eps)


class FixedSegmentArc:
    """Flattens every arc into 32 segments, whatever the radius or tolerance.

    Fine for a 1-unit circle. On a 10,000-unit radius the sagitta is off by
    orders of magnitude, and on a tiny arc it emits 32 segments where 6 would do.
    """

    __name__ = "fixed-32-segments"

    SEGMENTS = 32

    @staticmethod
    def offset(poly: Sequence[Pt], d: float, tolerance: float) -> list[Pt]:
        return Reference.offset(poly, d, tolerance)

    @staticmethod
    def offset_miter(poly: Sequence[Pt], d: float, miter_limit: float) -> list[Pt]:
        return Reference.offset_miter(poly, d, miter_limit)

    @staticmethod
    def flatten_arc(cx: float, cy: float, r: float, a0: float, a1: float,
                    ccw: bool, eps: float) -> list[Pt]:
        n = FixedSegmentArc.SEGMENTS
        return [
            (cx + r * math.cos(a0 + (a1 - a0) * k / n),
             cy + r * math.sin(a0 + (a1 - a0) * k / n))
            for k in range(n + 1)
        ]


class CoarseArcOffset:
    """Right everywhere except the corner: eight segments per arc, always.

    The structure is correct, the joins are in the right place, and the result
    looks indistinguishable on screen. It is wrong by the sagitta of an eighth
    of a turn, which is the kind of error that reaches a cutting table.
    """

    __name__ = "coarse-arcs-8"

    @staticmethod
    def offset(poly: Sequence[Pt], d: float, tolerance: float) -> list[Pt]:
        return _offset_round(poly, d, tolerance, miter_limit=None, arc_segments=8)

    @staticmethod
    def offset_miter(poly: Sequence[Pt], d: float, miter_limit: float) -> list[Pt]:
        return Reference.offset_miter(poly, d, miter_limit)

    @staticmethod
    def flatten_arc(cx: float, cy: float, r: float, a0: float, a1: float,
                    ccw: bool, eps: float) -> list[Pt]:
        return Reference.flatten_arc(cx, cy, r, a0, a1, ccw, eps)


class BevelJoin:
    """Respects the miter limit by cutting the corner off flat.

    This is what SVG and most stroking engines do, and for stroking it is
    fine. For an offset it is wrong in the other direction: the bevel chord
    passes closer to the polygon than the d you asked for. A verifier that
    only checks the upper bound will never notice.
    """

    __name__ = "bevel-join"

    @staticmethod
    def offset(poly: Sequence[Pt], d: float, tolerance: float) -> list[Pt]:
        return Reference.offset(poly, d, tolerance)

    @staticmethod
    def offset_miter(poly: Sequence[Pt], d: float, miter_limit: float) -> list[Pt]:
        return _offset_round(poly, d, max(1e-9, d * 1e-6), miter_limit=miter_limit,
                             fallback="bevel")

    @staticmethod
    def flatten_arc(cx: float, cy: float, r: float, a0: float, a1: float,
                    ccw: bool, eps: float) -> list[Pt]:
        return Reference.flatten_arc(cx, cy, r, a0, a1, ccw, eps)


class SagittaDoubled:
    """Uses the right formula with the wrong tolerance: eps where eps/2 was due.

    An off-by-a-factor bug, not an off-by-an-order bug. It passes a segment
    budget check and a visual check, and misses the sagitta bound by exactly 2x.
    """

    __name__ = "sagitta-doubled"

    @staticmethod
    def offset(poly: Sequence[Pt], d: float, tolerance: float) -> list[Pt]:
        return Reference.offset(poly, d, tolerance)

    @staticmethod
    def offset_miter(poly: Sequence[Pt], d: float, miter_limit: float) -> list[Pt]:
        return Reference.offset_miter(poly, d, miter_limit)

    @staticmethod
    def flatten_arc(cx: float, cy: float, r: float, a0: float, a1: float,
                    ccw: bool, eps: float) -> list[Pt]:
        sweep = a1 - a0
        segments = optimal_arc_segments(sweep, r, eps * 2.5)
        return [
            (cx + r * math.cos(a0 + sweep * k / segments),
             cy + r * math.sin(a0 + sweep * k / segments))
            for k in range(segments + 1)
        ]
