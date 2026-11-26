"""python -m examples.polygon_offset  —  prints every table in the README."""

from __future__ import annotations

import sys

from verifier_kit import discriminate, run

from .suite import SUITE


def main(argv: list[str]) -> int:
    only = argv[1].lower() if len(argv) > 1 else ""
    for task, correct, wrong in SUITE:
        if only and only not in task.name.lower():
            continue
        print(run(task, wrong[list(wrong)[0]], candidate_name=list(wrong)[0]).table())
        print(discriminate(task, correct=correct, wrong=wrong).table())
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
