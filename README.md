# verifier-kit

Deterministic verifiers for code-generation evals — and a way to check the verifier itself.

A verifier you have not tested is a coin flip with extra steps.

---

## The problem

You are grading model output on a programming task. You write a checker. It
compares the candidate's result against the answer you had in mind, returns
`True` or `False`, and you ship it.

Two things go wrong, and neither announces itself.

**The checker is too tight.** A candidate solves the task correctly in a way
you did not anticipate — a different valid algorithm, a different number of
points on the same curve, a different but equivalent ordering — and fails. Now
you are grading style, and your benchmark has a ceiling nobody can reach.

**The checker is too loose.** A candidate is wrong in a way your cases never
touch, and passes. Now you are grading nothing, and your benchmark says every
model is excellent.

Both failures look identical from the outside: a number that goes up and down
for reasons you cannot inspect.

---

## What this does about it

**Measurements, not booleans.** A property reports the quantity the spec is
about. "Wrong" is not a verdict, it is a distance:

```
FAIL  square d=1   max deviation 0.414214 units <= 1.00e-06 units
FAIL  star d=40    max deviation 90.3197 units <= 1.00e-06 units
```

Those are the same bug, and the second number tells you where to look.

**Properties, not pinned outputs.** A pinned output passes an implementation
that happens to match and fails one that is correct and different. A property
— *every point of the result is `d` away from the source, within tolerance* —
does the opposite, which is what you wanted.

**A discrimination report.** Before you trust the verifier, you run it against
implementations whose verdict you already know: at least one correct, at least
one wrong. It tells you which of the two failures above you have, and which of
your cases are not pulling their weight.

---

## Install

```bash
pip install verifier-kit          # or: pip install -e ".[dev]" from a clone
```

No dependencies. Python 3.10+.

---

## Thirty seconds

Abridged from [`examples/quickstart.py`](examples/quickstart.py), where
`correct`, `crashes_on_empty`, `forgets_the_modulo` and `count_misplaced` are
each three lines:

```python
from verifier_kit import Case, Measurement, Property, Task, discriminate, run

task = Task(
    name="rotate left",
    cases=[
        Case("empty",   ([], 3)),
        Case("single",  ([1], 5)),
        Case("k > len", ([1, 2, 3], 7)),
        Case("k = len", ([1, 2, 3, 4], 4)),
        Case("long",    (list(range(50)), 17)),
    ],
    invoke=lambda impl, case: impl(*case.payload),
    properties=[
        Property("elements preserved", lambda case, out: Measurement(
            "elements changed", float(sorted(out) != sorted(case.payload[0])), 0.0)),
        Property("offset is exactly k", lambda case, out: Measurement(
            "misplaced elements", count_misplaced(case, out), 0.0, unit="elements")),
    ],
)

print(discriminate(
    task,
    correct={"correct": correct},
    wrong={"crashes-on-empty": crashes_on_empty, "forgets-modulo": forgets_the_modulo},
).table())
```

```
discrimination — rotate left

  correct  correct           5/5  ok
  wrong    crashes-on-empty  4/5  caught by empty
  wrong    forgets-modulo    4/5  caught by k > len

  cases no wrong implementation fails:
    - single
    - k = len
    - long

  verdict: discriminating, with 3 case(s) carrying no signal
```

Read the last block again. Three of five cases separate nothing. They cost
runtime on every candidate and buy no information. Keep them as regression
anchors if you like — but now it is a decision, not an accident.

```bash
python examples/quickstart.py
```

---

## The three verdicts

```
verdict: discriminating
verdict: too tight: a correct implementation fails
verdict: too loose: a known-wrong implementation passes
verdict: broken: rejects correct work and accepts wrong work
```

`discriminate()` requires both sides. Without a correct implementation you
cannot detect a verifier that is too tight; without a wrong one you cannot
detect a verifier that is too loose. Supplying only one is an error, not a
default.

Two correct implementations is better than one, and the second should be
*deliberately different*. In the worked example below, the second correct
implementation emits four times as many points on every arc. Both are right.
A verifier that accepts one and rejects the other is measuring the
implementation, not the result.

---

## A worked example: polygon offsetting

[`examples/polygon_offset`](examples/polygon_offset) is a real task with a real
wrong answer that looks right.

Offsetting a polygon outward by `d` means every point of the result is exactly
`d` from the source. The popular shortcut pushes each vertex along its angle
bisector, which puts the corner at `d / sin(θ/2)` instead of `d`. At 90° that
is 41.4% too far. At 1° it is 114 times too far. On screen it looks correct.
On a cutting table it ruins the material.

```
T1 exact offset  —  bisector

  FAIL  square d=1                max deviation 0.414214 units <= 1.00e-06 units
  FAIL  square d=5                max deviation 2.07107 units <= 1.00e-06 units
  FAIL  thin rect d=5             max deviation 2.07107 units <= 1.00e-06 units
  FAIL  star d=40                 max deviation 90.3197 units <= 1.00e-06 units
  FAIL  L (reflex) d=3            max deviation 1.24264 units <= 1.00e-06 units
  pass  T1 rotation equivariance  rotation equivariance 1.99e-15 units <= 1.00e-09 units

  1/6 passed
```

`0.414214` is `1/sin(45°) − 1`, closed form. `114.593` further down is
`1/sin(0.5°)`. When a verifier's numbers match the arithmetic you can do on
paper, you know the ruler is not the thing being measured.

Three tasks, each with two correct and two wrong implementations:

```
discrimination — T1 exact offset

  correct  reference              6/6  ok
  correct  reference-denser-arcs  6/6  ok
  wrong    bisector               1/6  caught by square d=1, square d=5, thin rect d=5, star d=40, L (reflex) d=3
  wrong    coarse-arcs-8          1/6  caught by square d=1, square d=5, thin rect d=5, star d=40, L (reflex) d=3

  cases no wrong implementation fails:
    - T1 rotation equivariance

  verdict: discriminating, with 1 case(s) carrying no signal

discrimination — T3 miter limit

  correct  reference              4/4  ok
  correct  reference-denser-arcs  4/4  ok
  wrong    unlimited-miter        2/4  caught by wedge 1deg d=10 m=2, wedge 5deg d=10 m=2
  wrong    bevel-join             2/4  caught by wedge 1deg d=10 m=2, wedge 5deg d=10 m=2

  cases no wrong implementation fails:
    - wedge 30deg d=10 m=4
    - square d=10 m=2

  verdict: discriminating, with 2 case(s) carrying no signal

discrimination — T4 arc flattening

  correct  reference              4/4  ok
  correct  reference-denser-arcs  4/4  ok
  wrong    fixed-32-segments      0/4  caught by r=1 90deg eps=1e-2, r=100 90deg eps=1e-4, r=10000 350deg eps=1e-4, r=100 10deg eps=1e-2
  wrong    sagitta-doubled        0/4  caught by r=1 90deg eps=1e-2, r=100 90deg eps=1e-4, r=10000 350deg eps=1e-4, r=100 10deg eps=1e-2

  verdict: discriminating
```

Reproduce it:

```bash
python -m examples.polygon_offset
```

Two honest readings of that output:

* **T3 has two dead cases.** The 30° wedge and the square never exceed their
  miter limits, so neither wrong implementation trips on them. They are real
  cases that measure nothing *against this set of known-wrong implementations*.
  Add a wrong implementation that fails on gentle corners and they come alive.
* **The rotation relation catches nothing.** Both wrong offsets are rotation
  equivariant — they are wrong in a way that rotates along with the input. The
  relation is still worth keeping, because the next bug may not be, but today
  it is paying rent with no income.

### "Wrong" is a property of an implementation *on a task*

`bevel-join` is a correct polygon offset and a wrong miter limit. Listing it as
wrong everywhere would report false positives that say more about the listing
than about the verifier. See [`suite.py`](examples/polygon_offset/suite.py).

---

## Shrinking

A failure on a ten-vertex star offset by 40 is a bug report nobody can act on.

```python
from verifier_kit import shrink

result = shrink(T1, candidate, failing_case, property_name="max deviation")
print(len(result.smallest.payload.poly))   # 3
```

`shrink()` repeatedly replaces a failing case with a simpler case that still
fails, using the `simplify` function the task supplies — for polygons, drop a
vertex or halve the distance. Greedy and deterministic, so the smallest case is
the same one every run.

---

## Metamorphic relations

Sometimes there is no right answer to compare against, but there is a relation
that must hold between two runs. Rotating the input should rotate the output
and nothing else. Scaling the input and the distance by `k` should scale the
output by `k`.

```python
Metamorphic(
    name="rotation equivariance",
    transform=lambda case: rotated_version_of(case),
    relate=lambda out_a, out_b, case: Measurement(
        "rotation equivariance", hausdorff(rotate(out_a, 37), out_b), 1e-9),
)
```

You do not need to know the correct offset of a star to know that turning the
star turns the answer.

---

## Design notes

**The ruler does not share code with the thing it measures.** In the example,
`geom.py` knows how to measure distance, containment and self-intersection, and
has no idea how to offset a polygon. A shared helper is a shared bug, and a
shared bug is invisible.

**A candidate is never trusted.** Exceptions, wrong shapes, `NaN` and infinities
become failed measurements with the reason attached, not tracebacks. A property
that raises is reported as a property that lost.

**A property that cannot be measured fails.** `NaN` never passes a bound. This
is deliberate: "could not tell" and "fine" are not the same answer.

**Structural properties short-circuit.** Mark the "is this even a polygon"
property `structural=True` and the rest are skipped when it fails, so the report
says "not a list of (x, y) points" instead of five derived complaints.

**Reports serialise.** `report.as_dict()` and `discrimination.as_dict()` give you
the same content as the tables, for a dashboard or a diff between runs.

### What this is not

* Not a test runner. It has no opinion about pytest and does not replace it.
* Not a property-based testing library. It does not generate inputs; Hypothesis
  does that well and the two compose.
* Not a sandbox. Candidate code runs in your process. If the code is untrusted,
  that is a separate problem and this does not solve it.
* Not an LLM judge. Everything here is deterministic on purpose.

---

## Tests

```bash
pip install -e ".[dev]"
pytest -q
```

The suite asserts the things the README claims: that the reference passes every
task, that a second, deliberately different correct implementation also passes,
that every task discriminates, and that the headline numbers have not moved from
the closed forms they were derived from.

---

## License

MIT.
