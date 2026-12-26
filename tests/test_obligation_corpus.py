"""The planted mistakes of close-missing-obligations (D10), and what was said of them before."""

from __future__ import annotations

import json

import pytest

from poc import obligation_corpus as corpus
from poc.graph import load_graph_dict

LIVE = {s: load_graph_dict(s) for s in corpus.STEMS}


@pytest.mark.parametrize("case", corpus.CASES, ids=lambda c: c.name)
def test_each_case_changes_a_graph_beyond_tidying(case):
    before = {s: corpus.tidy(json.loads(json.dumps(g))) for s, g in LIVE.items()}
    after = corpus.edited(case)
    if case.edit is corpus.layout_moved:
        assert after != LIVE
        assert {s: corpus.tidy(g) for s, g in after.items()} == before
    else:
        assert after != before


def test_the_graphs_as_they_are_are_refused_by_nothing():
    said = corpus.verdict({s: corpus.tidy(json.loads(json.dumps(g))) for s, g in LIVE.items()})
    assert said == {"validator": [], "service": []}


def test_the_record_of_before_is_not_made_again(capsys):
    was = corpus.BEFORE.read_bytes()
    assert corpus.main(["before"]) == 1
    assert corpus.BEFORE.read_bytes() == was


def test_the_record_of_before_covers_mistakes_that_passed_everything():
    before = json.loads(corpus.BEFORE.read_text())
    assert set(before) <= {c.name for c in corpus.CASES}
    passed = [n for n, r in before.items() if r["aim"] == corpus.REFUSE
              and not r["validator"] and not r["service"]]  # fmt: skip
    assert len(passed) == 18
