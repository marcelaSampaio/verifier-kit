"""The input battery. Every shape is counter-clockwise, as the contract says."""

from __future__ import annotations

import math

from .geom import Pt, signed_area

SQUARE: list[Pt] = [(0.0, 0.0), (10.0, 0.0), (10.0, 10.0), (0.0, 10.0)]
THIN_RECT: list[Pt] = [(0.0, 0.0), (10.0, 0.0), (10.0, 2.0), (0.0, 2.0)]

#: An L has one reflex vertex, which is where naive offsetting stops being wrong
#: in the obvious direction and starts being wrong in a subtle one.
L_SHAPE: list[Pt] = [
    (0.0, 0.0), (20.0, 0.0), (20.0, 8.0), (8.0, 8.0), (8.0, 20.0), (0.0, 20.0),
]


def ccw(poly: list[Pt]) -> list[Pt]:
    return poly if signed_area(poly) > 0 else list(reversed(poly))


def star(outer: float = 100.0, inner_ratio: float = 0.38, points: int = 5) -> list[Pt]:
    """A star. Lower ``inner_ratio`` means sharper tips, which is the hard part."""
    pts: list[Pt] = []
    for i in range(2 * points):
        r = outer if i % 2 == 0 else outer * inner_ratio
        a = math.pi / 2 + (i * math.pi) / points
        pts.append((r * math.cos(a), r * math.sin(a)))
    return ccw(pts)


def wedge(degrees: float, length: float = 50.0) -> list[Pt]:
    """A spike with an interior angle of roughly ``degrees`` at the origin.

    This is the shape that turns a miter join into a number with no upper bound:
    the tip travels d / sin(theta / 2), which at one degree is 114 times d.
    """
    h = math.radians(degrees) / 2
    return ccw([
        (0.0, 0.0),
        (length * math.cos(-h), length * math.sin(-h)),
        (length * 1.02, 0.0),
        (length * math.cos(h), length * math.sin(h)),
    ])
