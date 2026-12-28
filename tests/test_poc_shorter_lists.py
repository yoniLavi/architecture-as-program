"""Two lists shortened on copies (say-which-code-to-read, task 4.2)."""

from __future__ import annotations

import copy
import json

import pytest

from poc import shorter_lists as sl
from poc.change import architect


@pytest.fixture(scope="module")
def rows():
    return {r["system"]: r["steps"] for r in sl.report()}


def test_each_step_and_what_it_saves(rows):
    def sizes(name):
        return [(s["kind"], len(s["read"]), s["nodes"]) for s in rows[name]]

    assert sizes("customer-support") == [("", 5, 13), ("contract", 4, 13), ("code", 3, 13)]
    assert sizes("feed-triage") == [
        ("", 13, 13), ("contract", 12, 13), ("code", 9, 14), ("code", 6, 15),
    ]  # fmt: skip


def test_no_step_is_refused_or_stops_a_known_case(rows):
    for steps in rows.values():
        assert all(s["refused"] == [] and s["stopped"] == 0 for s in steps[1:])


def test_a_contract_alone_changes_nothing_outside(rows):
    """What moving code costs: the event and the audit's record of it, and the stored word."""
    where = {name: [set(s["differs_at"]) for s in steps[1:]] for name, steps in rows.items()}
    assert where["customer-support"] == [
        set(), {"support-queue (support-queue)", "audit (audit)"},
    ]  # fmt: skip
    assert where["feed-triage"] == [set(), {"seen (seen)"}, {"seen (seen)"}]


def test_no_node_that_asks_a_model_is_left_to_decide_what_is_marked(rows):
    assert rows["feed-triage"][-1]["ask_a_model"] == []
    assert len(rows["customer-support"][-1]["ask_a_model"]) == 2


def test_a_step_works_on_its_copy_alone():
    base = architect.load("feed-triage")
    before = json.dumps(base.graphs)
    graphs, bodies = copy.deepcopy(base.graphs), {}
    for _, _, change in sl.STEPS["feed-triage", ("StateHandle", "seen")]:
        change(graphs, bodies)
    assert json.dumps(base.graphs) == before != json.dumps(graphs)
