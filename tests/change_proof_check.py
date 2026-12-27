"""The gate of a changed node that acts outside, whole, on the change made by hand
(measure-change-review 2.2a): its proof is accepted, and refuses a second message.

A command and no test: Lake asks the system `git` about its packages, and no test may run it.

    make change-proof

Then the old proof is asked of an altered core, as a planted mistake is (2.6). Exits 1 unless the
first is accepted and the other two are refused by Lean."""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path

from poc.change import defects
from tests.test_change_developer import G
from tests.test_change_proved import CORE, EDIT, NEW, PROOF, TWICE, gated

TICKET = "    push_all(&mut text, &in0.ticket_id);\n"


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
        # An alteration of the accepted core, asked as V0 asks it (2.6): the proof is the old one.
        print("the ticket left out of the message: at the gate, with the old proof", flush=True)
        row = {"graph": G, "node": NEW, "text": CORE.replace(TICKET, "")}
        assert row["text"] != CORE
        why = defects.proof_refuses(EDIT.after, {"files": {"proof.lean": PROOF}}, row, Path(work))
        right = why.startswith("proof: ")
        ok = ok and right
        print(f"  {'as expected' if right else why or 'the proof still holds'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
