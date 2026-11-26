"""What a task is: inputs, a way to call a candidate, and properties to measure."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Iterable, Sequence

from .measurement import Measurement


@dataclass(frozen=True)
class Case:
    """One input to the task.

    ``payload`` is whatever the task's ``invoke`` needs. The kit never looks
    inside it.
    """

    name: str
    payload: Any

    def replace(self, name: str, payload: Any) -> "Case":
        return Case(name=name, payload=payload)


@dataclass(frozen=True)
class Property:
    """One measurable claim about the output.

    ``measure`` receives the case and the candidate's output and returns a
    :class:`Measurement`. It must not raise for a merely wrong output; it
    should return a failed measurement instead. Exceptions are caught by the
    runner and reported, but a property that raises on wrong input is a
    property that cannot tell you how wrong.
    """

    name: str
    measure: Callable[[Case, Any], Measurement]
    #: Properties marked structural are checked first; if one fails, the rest
    #: are skipped for that case. Use it for "the output is a polygon at all".
    structural: bool = False


@dataclass(frozen=True)
class Metamorphic:
    """A relation between two runs, used when there is no known right answer.

    ``transform`` maps a case to a related case. ``relate`` receives the output
    for the original case, the output for the transformed case, and the
    original case, and measures how far the expected relation is from holding.

    Example: rotating a polygon by 37 degrees should rotate the offset result
    by 37 degrees. You do not need to know the correct offset to check that.
    """

    name: str
    transform: Callable[[Case], Case]
    relate: Callable[[Any, Any, Case], Measurement]


@dataclass(frozen=True)
class Task:
    """A task is the unit a candidate is verified against."""

    name: str
    cases: Sequence[Case]
    invoke: Callable[[Any, Case], Any]
    properties: Sequence[Property]
    metamorphic: Sequence[Metamorphic] = field(default_factory=tuple)
    #: Optional: given a case, yield strictly simpler cases. Used by shrink().
    simplify: Callable[[Case], Iterable[Case]] | None = None

    def __post_init__(self) -> None:
        if not self.cases:
            raise ValueError(f"task {self.name!r} has no cases")
        if not self.properties and not self.metamorphic:
            raise ValueError(f"task {self.name!r} measures nothing")
        seen: set[str] = set()
        for c in self.cases:
            if c.name in seen:
                raise ValueError(f"task {self.name!r} has duplicate case {c.name!r}")
            seen.add(c.name)
