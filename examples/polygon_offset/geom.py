"""Measurement primitives. These are the ruler, not the thing being measured.

Nothing here knows how to offset a polygon. That separation is the point: if
the ruler shared code with the implementation, a shared bug would be invisible.
"""

from __future__ import annotations

import math
from typing import Iterable, Sequence

Pt = tuple[float, float]


def sub(a: Pt, b: Pt) -> Pt:
    return (a[0] - b[0], a[1] - b[1])


def cross(a: Pt, b: Pt) -> float:
    return a[0] * b[1] - a[1] * b[0]


def norm(a: Pt) -> float:
    return math.hypot(a[0], a[1])


def dist_point_segment(p: Pt, a: Pt, b: Pt) -> float:
    ab = sub(b, a)
    l2 = ab[0] * ab[0] + ab[1] * ab[1]
    if l2 == 0.0:
        return norm(sub(p, a))
    t = ((p[0] - a[0]) * ab[0] + (p[1] - a[1]) * ab[1]) / l2
    t = max(0.0, min(1.0, t))
    foot = (a[0] + t * ab[0], a[1] + t * ab[1])
    return norm(sub(p, foot))


def dist_to_boundary(p: Pt, poly: Sequence[Pt]) -> float:
    """Distance from a point to the polygon's boundary, not to its interior."""
    n = len(poly)
    return min(dist_point_segment(p, poly[i], poly[(i + 1) % n]) for i in range(n))


def signed_area(poly: Sequence[Pt]) -> float:
    n = len(poly)
    s = 0.0
    for i in range(n):
        a, b = poly[i], poly[(i + 1) % n]
        s += a[0] * b[1] - b[0] * a[1]
    return s / 2.0


def point_in_polygon(p: Pt, poly: Sequence[Pt]) -> bool:
    inside = False
    n = len(poly)
    j = n - 1
    for i in range(n):
        xi, yi = poly[i]
        xj, yj = poly[j]
        if (yi > p[1]) != (yj > p[1]):
            x_at = (xj - xi) * (p[1] - yi) / (yj - yi) + xi
            if p[0] < x_at:
                inside = not inside
        j = i
    return inside


def _segments_cross(a: Pt, b: Pt, c: Pt, d: Pt) -> bool:
    d1 = cross(sub(b, a), sub(c, a))
    d2 = cross(sub(b, a), sub(d, a))
    d3 = cross(sub(d, c), sub(a, c))
    d4 = cross(sub(d, c), sub(b, c))
    return ((d1 > 0) != (d2 > 0)) and ((d3 > 0) != (d4 > 0))


def self_intersects(poly: Sequence[Pt], grid_threshold: int = 400) -> bool:
    """Does the closed polyline cross itself? Adjacent edges do not count.

    Small inputs take the obvious quadratic path. A correct offset of a curved
    corner is a few thousand points, so above ``grid_threshold`` the segments
    are bucketed into a uniform grid and only co-located pairs are tested. Same
    answer, without the quadratic blow-up.
    """
    n = len(poly)
    if n < 4:
        return False
    if n <= grid_threshold:
        return _self_intersects_quadratic(poly)
    return _self_intersects_grid(poly)


def _adjacent(i: int, j: int, n: int) -> bool:
    return i == j or (i + 1) % n == j or (j + 1) % n == i


def _self_intersects_quadratic(poly: Sequence[Pt]) -> bool:
    n = len(poly)
    for i in range(n):
        for j in range(i + 2, n):
            if i == 0 and j == n - 1:
                continue
            if _segments_cross(poly[i], poly[(i + 1) % n], poly[j], poly[(j + 1) % n]):
                return True
    return False


def _self_intersects_grid(poly: Sequence[Pt]) -> bool:
    n = len(poly)
    xs = [p[0] for p in poly]
    ys = [p[1] for p in poly]
    width = max(xs) - min(xs)
    height = max(ys) - min(ys)
    span = max(width, height)
    if span <= 0:
        return False
    # Roughly sqrt(n) cells per side keeps a handful of segments per cell.
    cells = max(1, int(math.isqrt(n)))
    size = span / cells
    if size <= 0:
        return _self_intersects_quadratic(poly)
    x0, y0 = min(xs), min(ys)

    buckets: dict[tuple[int, int], list[int]] = {}
    for i in range(n):
        a, b = poly[i], poly[(i + 1) % n]
        cx0 = int((min(a[0], b[0]) - x0) / size)
        cx1 = int((max(a[0], b[0]) - x0) / size)
        cy0 = int((min(a[1], b[1]) - y0) / size)
        cy1 = int((max(a[1], b[1]) - y0) / size)
        for cx in range(cx0, cx1 + 1):
            for cy in range(cy0, cy1 + 1):
                buckets.setdefault((cx, cy), []).append(i)

    tested: set[tuple[int, int]] = set()
    for members in buckets.values():
        for ii in range(len(members)):
            for jj in range(ii + 1, len(members)):
                i, j = members[ii], members[jj]
                if _adjacent(i, j, n):
                    continue
                key = (i, j) if i < j else (j, i)
                if key in tested:
                    continue
                tested.add(key)
                if _segments_cross(poly[i], poly[(i + 1) % n], poly[j], poly[(j + 1) % n]):
                    return True
    return False


def sample_boundary(poly: Sequence[Pt], step: float = 0.05) -> list[Pt]:
    """Every vertex, plus points along every edge at roughly ``step`` spacing."""
    out: list[Pt] = []
    n = len(poly)
    for i in range(n):
        a, b = poly[i], poly[(i + 1) % n]
        length = norm(sub(b, a))
        k = max(1, math.ceil(length / step))
        for t in range(k):
            u = t / k
            out.append((a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u))
    return out


def all_finite(poly: Iterable[Pt]) -> bool:
    return all(math.isfinite(x) and math.isfinite(y) for x, y in poly)


def is_polygon(value: object, minimum: int = 3) -> bool:
    if not isinstance(value, (list, tuple)) or len(value) < minimum:
        return False
    for p in value:
        if not isinstance(p, (list, tuple)) or len(p) != 2:
            return False
        if not all(isinstance(c, (int, float)) for c in p):
            return False
    return True


def rotate(poly: Sequence[Pt], radians: float) -> list[Pt]:
    c, s = math.cos(radians), math.sin(radians)
    return [(x * c - y * s, x * s + y * c) for x, y in poly]


def scale(poly: Sequence[Pt], k: float) -> list[Pt]:
    return [(x * k, y * k) for x, y in poly]


def hausdorff(a: Sequence[Pt], b: Sequence[Pt], step: float = 0.05) -> float:
    """Symmetric Hausdorff distance between two closed polylines."""
    if not a or not b:
        return float("inf")
    sa, sb = sample_boundary(a, step), sample_boundary(b, step)
    forward = max(dist_to_boundary(p, b) for p in sa)
    backward = max(dist_to_boundary(p, a) for p in sb)
    return max(forward, backward)


def optimal_arc_segments(sweep: float, radius: float, eps: float) -> int:
    """Fewest equal segments whose sagitta stays within ``eps``."""
    if radius <= 0 or eps <= 0:
        return 1
    ratio = max(-1.0, min(1.0, 1.0 - eps / radius))
    per = 2.0 * math.acos(ratio)
    if per <= 0:
        return 1
    return max(1, math.ceil(abs(sweep) / per))
