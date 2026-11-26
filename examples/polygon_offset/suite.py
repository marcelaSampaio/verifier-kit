"""Which implementations are correct, and which are wrong, per task.

"Wrong" is a property of an implementation *on a task*, not of the class. The
bevel join is a perfectly good offset and a bad miter limit. Listing it as
wrong everywhere would report false positives that say more about the listing
than about the verifier.
"""

from __future__ import annotations

from . import impls as I
from .tasks import T1, T3, T4

CORRECT = {"reference": I.Reference, "reference-denser-arcs": I.ReferenceCoarseArcs}

#: (task, correct implementations, implementations known to be wrong *on that task*)
SUITE = (
    (T1, CORRECT, {"bisector": I.BisectorOffset, "coarse-arcs-8": I.CoarseArcOffset}),
    (T3, CORRECT, {"unlimited-miter": I.UnlimitedMiter, "bevel-join": I.BevelJoin}),
    (T4, CORRECT, {"fixed-32-segments": I.FixedSegmentArc, "sagitta-doubled": I.SagittaDoubled}),
)
