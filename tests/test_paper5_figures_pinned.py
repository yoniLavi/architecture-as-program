"""Paper 5's figures must not move under it (task 3.3 of `add-paper-5`).

Paper 5 typesets every figure from one artifact, `dist/grants.json`, which
`poc/slice/grants.py` renders from committed records. Later work in the same
repository could shift a count the paper interpolates without touching its source.
This test holds the whole artifact to a pinned value, as
`test_paper4_figures_pinned.py` does for Paper 4, and a second test fails if the
paper reads JSON from anywhere else, so a new interpolation cannot escape the pin.

Seeded while Paper 5 is in draft. Re-seed for a deliberate change to the evidence or
the keys the paper reads, and say so in the commit; once Paper 5 is stamped, only for
a deliberate revision:

    uv run python tests/test_paper5_figures_pinned.py --reseed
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

PIN_PATH = Path(__file__).parent / "paper5_figures_pin.json"
PAPER = REPO / "papers" / "05-grants" / "proposal.typ"


def paper5_view() -> dict:
    return json.loads(json.dumps(grants.build(), sort_keys=True))


def test_every_figure_paper_5_reads_holds_its_pinned_value():
    pin = json.loads(PIN_PATH.read_text())
    now = paper5_view()
    moved = sorted(k for k in pin.keys() | now.keys() if pin.get(k) != now.get(k))
    assert not moved, (
        f"data Paper 5 typesets from has moved: {moved}. Re-seed this pin only for a "
        f"deliberate change, and say so in the commit."
    )


def test_the_paper_reads_only_the_pinned_artifact():
    """Any other json() read would be free to drift."""
    source = re.sub(r"//[^\n]*", "", PAPER.read_text())
    reads = re.findall(r'json\("([^"]+)"\)', source)
    assert reads == ["/dist/grants.json"], reads


if __name__ == "__main__":
    if sys.argv[1:] != ["--reseed"]:
        raise SystemExit("usage: test_paper5_figures_pinned.py --reseed")
    PIN_PATH.write_text(json.dumps(paper5_view(), indent=1, sort_keys=True) + "\n")
    print(f"Wrote {PIN_PATH.relative_to(REPO)}")
