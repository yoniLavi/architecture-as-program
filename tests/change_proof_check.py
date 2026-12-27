"""The gate of a changed node that acts outside, whole, on the change made by hand
(measure-change-review 2.2a): its proof is accepted, and refuses a second message.

A command and no test: Lake asks the system `git` about its packages, and no test may run it.

    make change-proof

Exits 1 unless the first is accepted and the second is refused by Lean at the main theorem."""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path

from tests.test_change_proved import CORE, EDIT, NEW, TWICE, gated


def main() -> int:
    ok = True
    with tempfile.TemporaryDirectory() as work:
        for name, core, judge, stage, says in (
            ("the right core", CORE, None, "accepted", ""),
            # let past the run, so that it is the proof that refuses it
            ("a second message", TWICE, lambda _: None, "proof", "unsolved goals"),
        ):
            print(f"{name}: at the gate, about a minute and a half", flush=True)
            got = gated(EDIT.after, NEW, core, Path(work), judge=judge)
            right = got.stage == stage and says in got.reason
            ok = ok and right
            print(f"  {got.stage} in {got.seconds}s: {'as expected' if right else got.reason}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
