import pytest

from verifier_kit import Case, Measurement, Metamorphic, Property, Task, run


def ident_task(**kwargs):
    return Task(
        name="double",
        cases=[Case("two", 2), Case("three", 3)],
        invoke=lambda c, case: c(case.payload),
        properties=[Property("result", lambda case, out: Measurement("result", out, case.payload * 2, "=="))],
        **kwargs,
    )


def test_passing_candidate():
    report = run(ident_task(), lambda x: x * 2, candidate_name="double")
    assert report.ok
    assert report.passed == 2
    assert "2/2 passed" in report.table()


def test_failing_candidate_reports_the_number():
    report = run(ident_task(), lambda x: x * 3, candidate_name="triple")
    assert not report.ok
    assert report.failing_cases() == ["two", "three"]
    assert "6" in report.table()


def test_candidate_exception_becomes_a_result_not_a_crash():
    def boom(x):
        raise ValueError("nope")

    report = run(ident_task(), boom, candidate_name="boom")
    assert not report.ok
    assert all(r.crash and "ValueError: nope" in r.crash for r in report.results)


def test_property_exception_is_contained():
    def explode(case, out):
        raise RuntimeError("bad ruler")

    task = Task(
        name="t", cases=[Case("a", 1)], invoke=lambda c, case: c(case.payload),
        properties=[Property("p", explode)],
    )
    report = run(task, lambda x: x)
    assert not report.ok
    assert "bad ruler" in report.table()


def test_property_returning_the_wrong_type_is_rejected():
    task = Task(
        name="t", cases=[Case("a", 1)], invoke=lambda c, case: c(case.payload),
        properties=[Property("p", lambda case, out: True)],
    )
    report = run(task, lambda x: x)
    assert not report.ok
    assert "expected Measurement" in report.table()


def test_structural_property_short_circuits():
    seen = []

    def structural(case, out):
        return Measurement("shape", 1.0, 0.0)

    def should_not_run(case, out):
        seen.append(case.name)
        return Measurement("other", 0.0, 0.0)

    task = Task(
        name="t", cases=[Case("a", 1)], invoke=lambda c, case: c(case.payload),
        properties=[Property("shape", structural, structural=True), Property("other", should_not_run)],
    )
    run(task, lambda x: x)
    assert seen == []


def test_metamorphic_relation_runs_twice():
    calls = []

    def invoke(candidate, case):
        calls.append(case.payload)
        return case.payload * 2

    task = Task(
        name="t", cases=[Case("a", 2)], invoke=invoke,
        properties=[Property("p", lambda case, out: Measurement("p", 0.0, 0.0))],
        metamorphic=[Metamorphic(
            "scaling",
            lambda case: Case("a scaled", case.payload * 10),
            lambda a, b, case: Measurement("scaling", abs(b - a * 10), 0.0),
        )],
    )
    report = run(task, None)
    assert report.ok
    assert 20 in calls


def test_task_rejects_duplicate_cases():
    with pytest.raises(ValueError, match="duplicate case"):
        Task(name="t", cases=[Case("a", 1), Case("a", 2)], invoke=lambda c, case: None,
             properties=[Property("p", lambda case, out: Measurement("p", 0, 0))])


def test_task_rejects_measuring_nothing():
    with pytest.raises(ValueError, match="measures nothing"):
        Task(name="t", cases=[Case("a", 1)], invoke=lambda c, case: None, properties=[])
