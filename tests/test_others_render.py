"""Notebook entry 09's figures, held to what was registered and run (try-lists-on-others-systems)."""

from __future__ import annotations

import json

import pytest

from poc.others import render
from poc.others.sample import RECORDS


@pytest.fixture(scope="module")
def got():
    return render.rendered()


def test_the_headline_figures(got):
    r = got["registered"]
    assert (r["drawn"], r["eligible"], r["translated"], r["destinations"]) == (334, 200, 118, 372)
    assert r["share"] == {
        "listed": "69%",
        "by the edges alone": "77%",
        "with no contract": "89%",
        "if conditions were held": "67%",
    }
    assert r["what contracts are worth"]["of the list with no contract"] == "83%"
    assert r["refused"]["by reason"]["a loop"] == 65
    assert (r["reading"], r["hand-written share"]) == ("longer", "82%")


def test_what_was_worked_out_afterwards(got):
    a = got["after"]
    assert a["families"] == {
        "customer-support": {"systems": 5, "least": "38%", "most": "39%"},
        "feed-triage": {"systems": 5, "least": "67%", "most": "100%"},
    }
    assert a["second reader"]["same lists"] == 32 and a["made-up bodies"]["differs"] == 0
    registered = got["registered"]
    assert a["as registered"]["listed"] == registered["share"]["listed"]
    assert a["as registered"]["translated"] == registered["translated"]


def test_the_records_hold_nothing_of_a_workflow_but_its_figures():
    rows = json.loads((RECORDS / "sample.json").read_text())["drawn"]
    assert {k for r in rows for k in r} <= {
        "number", "hash", "set aside", "steps", "code", "unreached", "leads", "refused", "apart",
        "destinations",
    }  # fmt: skip
    kept = {k for r in rows for d in r.get("destinations", []) for k in d}
    assert kept == {"leads", "wired", "listed", "if_held", "code", "kinds", "decides"}
