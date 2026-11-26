import pytest

from verifier_kit import Case, Measurement, Property, Task, shrink


def listy_task(simplify=None) -> Task:
    """Fails whenever the input list contains the number 7."""
    return Task(
        name="no sevens",
        cases=[Case("start", [1, 2, 7, 4, 5])],
        invoke=lambda impl, case: case.payload,
        properties=[Property("sevens", lambda case, out: Measurement("sevens", float(out.count(7)), 0.0))],
        simplify=simplify,
    )


def drop_one(case: Case):
    for i in range(len(case.payload)):
        smaller = case.payload[:i] + case.payload[i + 1:]
        if smaller:
            yield Case(f"{case.name}-{i}", smaller)


def test_shrinks_to_the_single_offending_element():
    task = listy_task(drop_one)
    result = shrink(task, None, task.cases[0])
    assert result.smallest.payload == [7]
    assert result.shrunk
    assert result.steps > 0


def test_a_passing_case_is_left_alone():
    task = Task(
        name="no sevens",
        cases=[Case("clean", [1, 2, 3])],
        invoke=lambda impl, case: case.payload,
        properties=[Property("sevens", lambda case, out: Measurement("sevens", float(out.count(7)), 0.0))],
        simplify=drop_one,
    )
    result = shrink(task, None, task.cases[0])
    assert not result.shrunk
    assert result.steps == 0


def test_without_simplify_it_refuses():
    task = listy_task(None)
    with pytest.raises(ValueError, match="no simplify"):
        shrink(task, None, task.cases[0])


def test_respects_the_step_budget():
    task = listy_task(drop_one)
    result = shrink(task, None, task.cases[0], max_steps=1)
    assert result.steps <= 2
