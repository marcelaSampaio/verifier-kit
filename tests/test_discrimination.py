import pytest

from verifier_kit import Case, Measurement, Property, Task, discriminate


def task(bound: float) -> Task:
    return Task(
        name="within bound",
        cases=[Case("small", 1.0), Case("large", 100.0)],
        invoke=lambda impl, case: impl(case.payload),
        properties=[Property("error", lambda case, out: Measurement("error", abs(out - case.payload), bound))],
    )


exact = lambda x: x
off_by_a_lot = lambda x: x * 2
off_by_a_hair = lambda x: x + 1e-9


def test_a_sane_verifier_is_discriminating():
    d = discriminate(task(1e-6), correct={"exact": exact}, wrong={"doubling": off_by_a_lot})
    assert d.discriminating
    assert d.verdict == "discriminating"
    assert not d.false_negatives and not d.false_positives


def test_too_loose_is_named():
    d = discriminate(task(1e6), correct={"exact": exact}, wrong={"doubling": off_by_a_lot})
    assert not d.discriminating
    assert "too loose" in d.verdict
    assert [r.candidate_name for r in d.false_positives] == ["doubling"]


def test_too_tight_is_named():
    d = discriminate(task(0.0), correct={"hair": off_by_a_hair}, wrong={"doubling": off_by_a_lot})
    assert "too tight" in d.verdict
    assert [r.candidate_name for r in d.false_negatives] == ["hair"]


def test_broken_both_ways():
    # The bound rejects a correct implementation and accepts a wrong one at once.
    d = discriminate(task(0.0), correct={"hair": off_by_a_hair}, wrong={"exact-but-labelled-wrong": exact})
    assert d.verdict.startswith("broken")
    assert d.false_negatives and d.false_positives


def test_dead_cases_are_listed():
    # Only the large case can separate a 1% error from a 0.5-unit bound.
    d = discriminate(
        Task(
            name="t",
            cases=[Case("small", 1.0), Case("large", 100.0)],
            invoke=lambda impl, case: impl(case.payload),
            properties=[Property("error", lambda case, out: Measurement("error", abs(out - case.payload), 0.5))],
        ),
        correct={"exact": exact},
        wrong={"one percent": lambda x: x * 1.01},
    )
    assert d.dead_cases == ["small"]
    assert "carrying no signal" in d.verdict


def test_needs_both_sides():
    with pytest.raises(ValueError, match="correct"):
        discriminate(task(1.0), correct={}, wrong={"a": exact})
    with pytest.raises(ValueError, match="known-wrong"):
        discriminate(task(1.0), correct={"a": exact}, wrong={})


def test_report_serialises():
    d = discriminate(task(1e-6), correct={"exact": exact}, wrong={"doubling": off_by_a_lot})
    data = d.as_dict()
    assert data["discriminating"] is True
    assert len(data["wrong"][0]["results"]) == 2
