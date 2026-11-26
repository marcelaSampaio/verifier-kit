"""A verifier reports numbers, not booleans.

A boolean tells you a candidate failed. A number tells you by how much, which
is the difference between "the offset is wrong" and "the offset is 90.32 units
wrong on a star, and 0.41 units wrong on a square".
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Literal

Direction = Literal["<=", ">=", "=="]


@dataclass(frozen=True)
class Measurement:
    """One measured quantity, compared against one bound.

    ``value`` is what the candidate produced. ``bound`` is what the task
    allows. ``direction`` says which side of the bound is acceptable.
    """

    name: str
    value: float
    bound: float
    direction: Direction = "<="
    unit: str = ""
    #: Set when the quantity could not be measured at all (exception, bad shape).
    error: str | None = None

    @property
    def ok(self) -> bool:
        if self.error is not None:
            return False
        if not math.isfinite(self.value):
            return False
        if self.direction == "<=":
            return self.value <= self.bound
        if self.direction == ">=":
            return self.value >= self.bound
        return self.value == self.bound

    @property
    def margin(self) -> float:
        """Room left before the bound. Negative means the bound was broken.

        Returns ``inf`` for an unmeasurable quantity so that sorting by margin
        puts real failures first.
        """
        if self.error is not None or not math.isfinite(self.value):
            return float("-inf")
        if self.direction == "<=":
            return self.bound - self.value
        if self.direction == ">=":
            return self.value - self.bound
        return -abs(self.value - self.bound)

    @property
    def ratio(self) -> float | None:
        """value / bound, when the bound is a nonzero number. Handy for a table."""
        if self.error is not None or self.bound == 0 or not math.isfinite(self.value):
            return None
        return self.value / self.bound

    def render(self) -> str:
        if self.error is not None:
            return f"{self.name}: {self.error}"
        unit = f" {self.unit}" if self.unit else ""
        return f"{self.name} {_num(self.value)}{unit} {self.direction} {_num(self.bound)}{unit}"

    def as_dict(self) -> dict:
        return {
            "name": self.name,
            "value": self.value,
            "bound": self.bound,
            "direction": self.direction,
            "unit": self.unit,
            "error": self.error,
            "ok": self.ok,
            "margin": self.margin,
        }


def failed(name: str, error: str, unit: str = "") -> Measurement:
    """A measurement that could not be taken."""
    return Measurement(name=name, value=float("nan"), bound=0.0, unit=unit, error=error)


def _num(x: float) -> str:
    if not math.isfinite(x):
        return str(x)
    if x != 0 and (abs(x) < 1e-3 or abs(x) >= 1e6):
        return f"{x:.2e}"
    return f"{x:.6g}"
