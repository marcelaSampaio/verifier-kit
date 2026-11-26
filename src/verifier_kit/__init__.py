"""verifier-kit — deterministic verifiers for code-generation evals.

The short version:

* A verifier reports a **number**, not a boolean, so you can see how wrong.
* It asserts **properties**, not pinned outputs, so a different but correct
  implementation passes.
* Before you trust it, you run :func:`discriminate` against implementations you
  already know the verdict for. A verifier you have not tested is a coin flip
  with extra steps.
"""

from .discrimination import DiscriminationReport, discriminate
from .measurement import Measurement, failed
from .report import CaseResult, Report
from .runner import run
from .shrink import ShrinkResult, shrink
from .task import Case, Metamorphic, Property, Task

__all__ = [
    "Case",
    "CaseResult",
    "DiscriminationReport",
    "Measurement",
    "Metamorphic",
    "Property",
    "Report",
    "ShrinkResult",
    "Task",
    "discriminate",
    "failed",
    "run",
    "shrink",
]

__version__ = "0.1.0"
