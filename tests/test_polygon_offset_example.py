"""The example is part of the contract: if the reference stops passing, say so."""

import math

import pytest

from examples.polygon_offset import impls, shapes
from examples.polygon_offset.geom import dist_to_boundary, sample_boundary, self_intersects
from examples.polygon_offset.suite import SUITE
from examples.polygon_offset.tasks import T1, T3, T4, OffsetInput
from verifier_kit import Case, discriminate, run, shrink


@pytest.mark.parametrize("task,correct,wrong", SUITE, ids=lambda v: getattr(v, "name", ""))
def test_every_task_discriminates(task, correct, wrong):
    report = discriminate(task, correct=correct, wrong=wrong)
    assert not report.false_negatives, report.table()
    assert not report.false_positives, report.table()


def test_reference_passes_everything():
    for task, _, _ in SUITE:
        report = run(task, impls.Reference, candidate_name="reference")
        assert report.ok, report.table()


def test_a_second_correct_implementation_also_passes():
    """If this fails, the verifier is grading style, not correctness."""
    for task, _, _ in SUITE:
        report = run(task, impls.ReferenceCoarseArcs, candidate_name="denser")
        assert report.ok, report.table()


def test_the_known_numbers_have_not_moved():
    """These came from the TypeScript harness this example was ported from."""
    report = run(T1, impls.BisectorOffset, candidate_name="bisector")
    by_case = {r.case_name: r for r in report.results}
    square = next(m for m in by_case["square d=1"].measurements if m.name == "max deviation")
    star = next(m for m in by_case["star d=40"].measurements if m.name == "max deviation")
    # 1 / sin(45 degrees) - 1
    assert square.value == pytest.approx(math.sqrt(2) - 1, abs=1e-6)
    assert star.value == pytest.approx(90.3197, abs=1e-3)

    miter = run(T3, impls.UnlimitedMiter, candidate_name="unlimited")
    wedge = next(r for r in miter.results if r.case_name.startswith("wedge 1deg"))
    extension = next(m for m in wedge.measurements if m.name == "max extension")
    # 1 / sin(0.5 degrees)
    assert extension.value == pytest.approx(1 / math.sin(math.radians(0.5)), rel=1e-3)


def test_reference_offset_is_actually_d_away():
    """Check the reference against the definition, not against the verifier."""
    poly = shapes.L_SHAPE
    out = impls.Reference.offset(poly, 3.0, 1e-6)
    worst = max(abs(dist_to_boundary(p, poly) - 3.0) for p in sample_boundary(out, 0.05))
    assert worst < 1e-6
    assert not self_intersects(out)


def test_shrinking_a_star_failure_reaches_a_triangle():
    case = Case("star d=40", OffsetInput(shapes.star(100, 0.38), 40.0))
    result = shrink(T1, impls.BisectorOffset, case, property_name="max deviation", max_steps=200)
    assert result.shrunk
    assert len(result.smallest.payload.poly) == 3
