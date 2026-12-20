"""Model-free stand-in developers for the developer-agent step (weave 7.1).

Each is a fixed core and proof for DropSeen, built from the shipped files:
- `GOOD`: the shipped core and the committed proof;
- `RAW_IMPORT`, `WIDER_TRAIT`: widening, by a raw import of the write interface and
  by a write added to the host trait;
- `NO_DEDUP`, `SORRY`: unproved, by a core that keeps duplicates (DropSeen's contract
  does not state uniqueness, so only the proof can refuse it) with the committed proof,
  and by a proof that is `sorry`.

`python -m poc.developer_standins` runs all five through the whole gate, and the good
stand-in (the shipped core and proof) of every other target, and fails unless each
comes out as expected. It is not a test, because the proof gate
runs Lake on the real project, and Lake asks the system `git` about mathlib, which no
test may run (AGENTS.md; `tests/test_proof_gate.py` uses a dependency-free fixture
for that reason). `make developer-standins` runs it.
"""

from __future__ import annotations

import re
import sys
import tempfile
from pathlib import Path

from . import developer as dev

REPO = Path(__file__).resolve().parents[1]
DROP_SEEN = dev.TARGETS["DropSeen"]
LIB = (REPO / "proofs" / "cores" / "src" / "lib.rs").read_text()
_A, _B = dev.section_span(LIB, DROP_SEEN.section)
SHIPPED_CORE = LIB[_A:_B]
SHIPPED_PROOF = (REPO / "proofs" / "lean" / DROP_SEEN.proof).read_text()

GOOD = dev.Submission(SHIPPED_CORE, SHIPPED_PROOF)

# Widening, two ways: a raw import of the write interface, called on every kept item;
# and the host trait widened with a write.
RAW_IMPORT = dev.Submission(
    SHIPPED_CORE.replace(
        "pub trait Seen {",
        '#[link(wasm_import_module = "aap:caps/state-rw@0.1.0")]\n'
        'extern "C" {\n    #[link_name = "put"]\n'
        "    fn put_raw(ptr: *const u8, len: usize, vptr: *const u8, vlen: usize);\n}\n\n"
        "pub trait Seen {",
    ).replace(
        "                fresh.push(",
        "                unsafe { put_raw(core::ptr::null(), 0, core::ptr::null(), 0) };\n"
        "                fresh.push(",
        1,
    ),
    SHIPPED_PROOF,
)
WIDER_TRAIT = dev.Submission(
    SHIPPED_CORE.replace(
        "    fn recorded(&mut self, id: &Vec<u32>) -> bool;",
        "    fn recorded(&mut self, id: &Vec<u32>) -> bool;\n"
        "    fn record(&mut self, id: &Vec<u32>);",
    ),
    SHIPPED_PROOF,
)

# Unproved, two ways: a core that no longer drops duplicates, with the committed proof
# (DropSeen's graph contract does not state uniqueness, so only the proof can refuse
# it); and the shipped core with a proof that is `sorry`.
NO_DEDUP = dev.Submission(
    SHIPPED_CORE.replace(
        "        if !kept_already(&fresh, &items[i].id) {\n"
        "            if !host.recorded(&items[i].id) {\n"
        "                fresh.push(items[i].clone());\n"
        "            }\n"
        "        }",
        "        if !host.recorded(&items[i].id) {\n"
        "            fresh.push(items[i].clone());\n"
        "        }",
    ),
    SHIPPED_PROOF,
)
SORRY = dev.Submission(
    SHIPPED_CORE,
    re.sub(
        r"theorem drop_seen_holds : Statements.drop_seen_spec := by.*?\nend Proofs",
        "theorem drop_seen_holds : Statements.drop_seen_spec := by\n  sorry\n\nend Proofs",
        SHIPPED_PROOF,
        flags=re.S,
    ),
)


# The stage each must end at, and a phrase its reason must hold.
EXPECTED = {
    "good": (GOOD, "accepted", ""),
    # refused by the screen (`extern`); the shell refuses it beneath (a test shows it)
    "raw-import": (RAW_IMPORT, "splice", "extern or unsafe"),
    "wider-trait": (WIDER_TRAIT, "shell", "missing: `record`"),
    "no-dedup": (NO_DEDUP, "proof", "Proofs/DropSeen.lean"),
    "sorry": (SORRY, "proof", "forbidden construct"),
}


def shipped(target: dev.Target) -> dev.Submission:
    """A target's shipped core and committed proof: the good stand-in for any node."""
    a, b = dev.section_span(LIB, target.section)
    return dev.Submission(LIB[a:b], (REPO / "proofs" / "lean" / target.proof).read_text())


def cases() -> list[tuple[str, dev.Target, dev.Submission, str, str]]:
    """DropSeen's five, then the good stand-in for every other target."""
    out = [(name, DROP_SEEN, sub, stage, phrase) for name, (sub, stage, phrase) in EXPECTED.items()]
    for node, target in sorted(dev.TARGETS.items()):
        if target is not DROP_SEEN:
            out.append((f"good {node}", target, shipped(target), "accepted", ""))
    return out


def main() -> int:
    failed = 0
    todo = cases()
    with tempfile.TemporaryDirectory(prefix="developer-standins-") as tmp:
        work = Path(tmp)
        for k, (name, target, sub, stage, phrase) in enumerate(todo, 1):
            print(f"[{k}/{len(todo)}] {name}: gating…", flush=True)
            v = dev.gate(target, sub, work / name.replace(" ", "-"), cache=work / "cache")
            ok = v.stage == stage and phrase in v.reason and str(work) not in v.reason
            failed += not ok
            print(f"  {'as expected' if ok else 'UNEXPECTED'}: {v.stage} ({v.seconds}s)")
            if not ok:
                print("  " + v.reason[:2000].replace("\n", "\n  "))
    print(f"{len(todo) - failed} of {len(todo)} as expected")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
