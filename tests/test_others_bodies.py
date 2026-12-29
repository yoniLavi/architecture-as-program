"""Translated workflows run with bodies made by chance (try-lists-on-others-systems 2.3)."""

from __future__ import annotations

import json
from pathlib import Path

import deciding
import pytest

from poc.others import bodies, definitions
from poc.others.translate import refusals, translate
from poc.others.workflow import Refused, read
from tests.others_random import workflow
from tests.others_table import our_table  # noqa: F401

N8N_S_OWN = definitions.table
SEEN = Path(__file__).resolve().parents[1] / "var" / "others" / "seen"


def _system(data):
    try:
        t = translate(read(data))
    except Refused:
        return None
    return None if refusals(t) else bodies.runnable(t)


@pytest.fixture(scope="module")
def systems():
    return [s for n in range(40) if (s := _system(workflow(n, size=6)))]


def test_a_step_that_is_not_listed_changes_nothing_that_is_sent(systems):
    got = [bodies.tried(s, bodies.lists(s), range(2), inputs=3) for s in systems]
    assert [d for t in got for d in t.differs] == []
    runs = sum(t.runs for t in got)
    # Or the test would say nothing: bodies that do as before, that stop, or that send nothing.
    assert runs > 40
    assert sum(t.altered for t in got) > 10 * runs
    assert sum(t.stopped for t in got) < runs / 2 < sum(t.reached for t in got)


def test_the_steps_that_are_listed_can_change_it(systems):
    got = [bodies.tried(s, bodies.lists(s), range(2), listed=True, inputs=3) for s in systems]
    assert sum(len(t.differs) for t in got) > sum(t.runs for t in got) / 2


def _read_back() -> dict:
    """What one step works out, another writes to a table. On another trigger, a third reads from
    it and a last sends. Only the table joins the two."""
    steps = (
        (
            "set",
            {"assignments": {"assignments": [{"name": "a", "value": "={{ $json.b.trim() }}"}]}},
        ),
        ("airtable", {"operation": "create", "row": "={{ $json.a }}"}),
        ("airtable", {"operation": "search"}),
        ("slack", {"operation": "send", "text": "={{ $json.a }}"}),
    )
    nodes = [{"name": n, "type": "n8n-nodes-base.webhook", "parameters": {}} for n in "TU"]
    nodes += [{"name": f"N{i}", "type": f"n8n-nodes-base.{k}", "typeVersion": 3.4, "parameters": p}
              for i, (k, p) in enumerate(steps)]  # fmt: skip
    links = (("T", "N0"), ("N0", "N1"), ("U", "N2"), ("N2", "N3"))
    return {
        "nodes": nodes,
        "connections": {a: {"main": [[{"node": b, "type": "main", "index": 0}]]} for a, b in links},
    }


def _without(name):
    return lambda patch: patch.setattr(deciding._Asking, name, lambda self, *_: None)


FAULTS = {
    "a store is not followed": _without("_store"),
    "which way it goes is not asked": _without("_branch"),
    "whether it runs is not asked": _without("_runs"),
}


@pytest.mark.parametrize("fault", FAULTS)
def test_a_fault_in_the_checker_is_found(monkeypatch, systems, fault):
    of = [_system(_read_back()), *systems]
    assert not bodies.tried(of[0], bodies.lists(of[0]), range(3)).differs
    FAULTS[fault](monkeypatch)
    assert any(bodies.tried(s, bodies.lists(s), range(3)).differs for s in of)


@pytest.mark.slow
@pytest.mark.skipif(
    not (SEEN.exists() and definitions.AT.exists()), reason="what n8n's library holds is not here"
)
def test_the_same_of_the_workflows_that_were_seen(monkeypatch):
    monkeypatch.setattr(definitions, "table", N8N_S_OWN)
    ran = 0
    for f in sorted(SEEN.glob("*.json")):
        if s := _system(json.loads(f.read_text())["workflow"]["workflow"]):
            assert bodies.tried(s, bodies.lists(s), range(2)).differs == [], f.name
            ran += 1
    assert ran > 20
