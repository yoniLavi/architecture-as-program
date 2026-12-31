"""Paper 5's figures must not move under it (add-paper-5 3.1).

Every artifact that the paper typesets from belongs to a closed notebook entry, whose closing
record holds the artifact's hash (`scripts/check-notebook.py`). So the whole file is pinned, and
with it each key that the paper reads. What it reads beside these is listed here, and the paper
asserts what it says of them.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from poc import example_lines

REPO = Path(__file__).resolve().parent.parent
PAPER = REPO / "papers" / "05-reading" / "proposal.typ"
LISTED = "/poc/change/listed.json"
MADE_UP = "/poc/made_up.json"
LINES = "/poc/example_lines.json"
SIZE = "/dist/reading-list.json"  # of what is trusted, which the paper gives as a round number
ASSERTED = {"/graphs/customer-support.json", LISTED, MADE_UP, SIZE, LINES}


def test_every_artifact_is_pinned_by_a_closed_entry():
    read = set(re.findall(r'json\("([^"]+)"\)', PAPER.read_text()))
    entries = [json.loads(p.read_text()) for p in (REPO / "notebook").glob("*/entry.json")]
    pinned = {a for e in entries if "closed" in e for a in e["closed"]["artifacts"]}
    assert len(read) > 1
    assert read - ASSERTED <= pinned


def test_where_the_harmful_mistakes_stand():
    """No mistake that the contracts let through stands in a step that need not be read."""
    kept = json.loads((REPO / LISTED[1:]).read_text())
    rows, said = kept["mistakes"], kept["summary"]
    review = json.loads((REPO / "poc" / "change" / "runs" / "report.json").read_text())
    counts = [x["both"]["counts"]["S1"] for x in review["by request"].values()]
    assert [len(rows), sum(x["past"] for x in rows)] == [sum(c) for c in zip(*counts, strict=True)]
    assert all(x["contract"] for x in rows if x["not listed for"])
    past = [x for x in rows if x["past"]]
    assert said["got past everything"] == {
        "mistakes": len(past), "in a step not listed for something it changed": 0,
        "listed by chance": round(sum(min(a / b for a, b in x["listed"]) for x in past)),
    }  # fmt: skip


def test_the_draft_is_not_deployed():
    """`build` makes what Pages serves, and the draft goes elsewhere."""
    make = (REPO / "Makefile").read_text()
    built = re.search(r"^build:(.*)$", make, re.M)
    assert built and "paper5" not in built[1]
    assert "P5_DRAFT := $(DIST)/drafts/05-reading" in make


def test_the_lines_of_the_example():
    assert example_lines.count() == json.loads((REPO / LINES[1:]).read_text())
