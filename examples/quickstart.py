"""The smallest useful verifier: 40 lines, including checking the verifier."""

from verifier_kit import Case, Measurement, Property, Task, discriminate, run


def rotated(xs, k):
    k %= len(xs) if xs else 1
    return xs[k:] + xs[:k]


# The task: rotate a list left by k. There are many right answers for the
# empty list and many wrong ones that pass a single pinned example.
task = Task(
    name="rotate left",
    cases=[
        Case("empty", ([], 3)),
        Case("single", ([1], 5)),
        Case("k > len", ([1, 2, 3], 7)),
        Case("k = len", ([1, 2, 3, 4], 4)),
        Case("long", (list(range(50)), 17)),
    ],
    invoke=lambda impl, case: impl(*case.payload),
    properties=[
        # A property, not a pinned output: the multiset is preserved...
        Property("elements preserved", lambda case, out: Measurement(
            "elements changed", float(sorted(out) != sorted(case.payload[0])), 0.0)),
        # ...and every element moved by exactly k, modulo the length.
        Property("offset is exactly k", lambda case, out: Measurement(
            "misplaced elements",
            float(sum(1 for i, v in enumerate(out) if v != rotated(case.payload[0], case.payload[1])[i])),
            0.0, unit="elements")),
    ],
)


def correct(xs, k):
    if not xs:
        return []
    k %= len(xs)
    return xs[k:] + xs[:k]


def crashes_on_empty(xs, k):
    k %= len(xs)          # ZeroDivisionError when xs is empty
    return xs[k:] + xs[:k]


def forgets_the_modulo(xs, k):
    return xs[k:] + xs[:k]


if __name__ == "__main__":
    print(run(task, forgets_the_modulo, candidate_name="forgets-modulo").table())
    print(discriminate(
        task,
        correct={"correct": correct},
        wrong={"crashes-on-empty": crashes_on_empty, "forgets-modulo": forgets_the_modulo},
    ).table())
