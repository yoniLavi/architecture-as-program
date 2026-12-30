"""The trial of the checker on made-up graphs (add-paper-5, task 1.1), again on a small part of it."""

import json
from collections import Counter

import pytest

pytest.importorskip("wasmtime")

from poc import made_up as m

RECORD = json.loads(m.RECORD.read_text())
BREAKS = [q for q in m.LEFT_OUT if "control" not in q]


def test_no_unlisted_node_changes_what_is_sent_on_a_few_graphs():
    tally: Counter = Counter()
    assert [d for seed in range(25) for d in m.trial(seed, tally)] == []
    # It would say nothing if every run stopped, or nothing were ever sent.
    assert tally["graphs that are valid"] > 10
    assert tally["runs"] > tally["runs that stopped"] > 0
    assert tally["runs that changed what was sent somewhere"] > 50


@pytest.mark.parametrize("question", BREAKS)
def test_a_question_that_is_left_out_is_noticed(question):
    seed = RECORD["left out"][question]["which"][0]["seed"]
    with m.without(question):
        assert m.trial(seed, Counter())
    assert m.trial(seed, Counter()) == []


def test_the_record_is_of_the_whole_trial_and_finds_nothing():
    built = RECORD["as built"]
    assert RECORD["seeds"] == m.SEEDS and RECORD["differences"] == []
    assert (built["graphs that are valid"], built["lists tried"], built["runs"]) == (
        4904, 15488, 92928)  # fmt: skip
    assert set(RECORD["left out"]) == set(m.LEFT_OUT)
    shown = {q: x["graphs that show it"] for q, x in RECORD["left out"].items()}
    assert [q for q, n in shown.items() if not n] == ["nothing (a control)"]
    assert RECORD["left out"]["nothing (a control)"]["graphs tried"] > 2000
