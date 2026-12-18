"""The figures of lab notebook entry 01 must not move (`add-lab-notebook` 2.2).

Notebook entry 01 (`notebook/01-grants/entry.typ`) is the former grants paper, *Bound
to the Value* (`add-paper-5`), re-framed as a lab notebook entry; its last text as a
paper is at the git tag `paper-5-before-fold`. It typesets every figure from one
artifact, `dist/grants.json`, which `poc/slice/grants.py` renders from committed
records. Later work, the weave included, could shift a count the entry interpolates
without touching its source, and a paper that restates a figure from the entry reads
the same artifact. This test holds the whole artifact to a pinned value, as
`test_paper4_figures_pinned.py` does for Paper 4, and a second test fails if the entry
reads JSON from anywhere else, so a new interpolation cannot escape the pin.
(`scripts/check-notebook.py` holds every entry to the artifacts its `entry.json`
lists; this test is the stricter, entry-specific form.)

Re-seed only for a deliberate change to the evidence, and say so in the commit:

    uv run python tests/test_grants_entry_pinned.py --reseed
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from poc.slice import grants  # noqa: E402

PIN_PATH = Path(__file__).parent / "grants_entry_pin.json"
ENTRY = REPO / "notebook" / "01-grants" / "entry.typ"


def grants_view() -> dict:
    return json.loads(json.dumps(grants.build(), sort_keys=True))


def test_the_grants_artifact_holds_its_pinned_value():
    pin = json.loads(PIN_PATH.read_text())
    now = grants_view()
    moved = sorted(k for k in pin.keys() | now.keys() if pin.get(k) != now.get(k))
    assert not moved, (
        f"dist/grants.json has moved: {moved}. Re-seed this pin only for a "
        f"deliberate change, and say so in the commit."
    )


def test_the_entry_reads_only_the_pinned_artifact():
    """Any other json() read would be free to drift."""
    source = re.sub(r"//[^\n]*", "", ENTRY.read_text())
    reads = re.findall(r'json\("([^"]+)"\)', source)
    assert reads == ["/dist/grants.json"], reads


if __name__ == "__main__":
    if sys.argv[1:] != ["--reseed"]:
        raise SystemExit("usage: test_grants_entry_pinned.py --reseed")
    PIN_PATH.write_text(json.dumps(grants_view(), indent=1, sort_keys=True) + "\n")
    print(f"Wrote {PIN_PATH.relative_to(REPO)}")
