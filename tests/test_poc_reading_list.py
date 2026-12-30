"""The report of which code to read (say-which-code-to-read, tasks 3.3 and 3.5)."""

from __future__ import annotations

import hashlib

import pytest

from poc import reading_list as rl
from tests.test_deciding import (
    MODEL,
    QUEUE,
    READ,
    SAME,
    SAYS,
    SHAPES,
    _graph,
    _line,
    _node,
    _stores,
)

RULE = rl.ROOT / "proofs" / "rule"


@pytest.fixture(scope="module")
def live():
    return rl.report()


def _row(live, kind, target):
    [row] = [d for d in live["destinations"] if (d["kind"], d["target"]) == (kind, target)]
    return row


def test_the_lists_of_the_canonical_graphs(live):
    count = {(d["kind"], d["target"]): (len(d["read"]), d["nodes"]) for d in live["destinations"]}
    assert count == {
        ("DBHandle", "audit"): (12, 13),
        ("DBHandle", "billing"): (2, 13),
        ("EventEmitter", "support-queue"): (5, 13),
        ("ResponseChannel", "agent-session"): (2, 13),
        ("ResponseChannel", "user-session"): (6, 13),
        ("HTTPClient", ""): (2, 13),
        ("Notifier", "digest"): (13, 13),
        ("StateHandle", "seen"): (13, 13),
    }


def test_a_node_that_asks_a_model_is_marked(live):
    asks = {r["node"]: r["model"] for r in _row(live, "EventEmitter", "support-queue")["read"]}
    assert asks["CustomerSupport.ParseMessage"] and not asks["CustomerSupport.EscalateToHuman"]
    text = rl.render(live)
    assert "| yes: reading the code does not settle what it says |" in text


def test_a_node_with_no_confined_body_is_said_to_hold_by_discipline():
    row = rl.of({"G": _line(SAME, first=SAME)}, SHAPES, {"Start"})[0]
    assert row["read"] == [] and row["discipline"] == ["G.Middle", "G.Send"]
    assert "by discipline and is not enforced: G.Middle, G.Send" in _rendered([row])


def _rendered(rows):
    return rl.render({"destinations": rows, "trusted": {}, "trusted_lines": 0, "beside": [],
                      "stops": rl.STOPS})  # fmt: skip


def test_a_store_that_no_node_writes_is_named_as_trusted():
    g = _graph([_node("Look", ["Note", READ]), _node("Send", ["Note", QUEUE], ensures=SAYS)],
               ["Look Send"])  # fmt: skip
    [row] = rl.of({"G": g}, SHAPES, set())
    assert "what StateHandle 'store' held at first" in row["trusted"]
    assert "Taken as given: what StateHandle 'store' held at first" in _rendered([row])
    rows = rl.of({x["name"]: x for x in _stores([])}, SHAPES, set())
    assert {r["kind"] for r in rows} == {"EventEmitter", "StateHandle"}


def test_a_default_that_can_reach_a_destination_is_named():
    g = _line(SAME, first=SAME)
    g["nodes"][1] |= {"budget": {"fuel": 9}, "default": {"output": []}}
    [row] = rl.of({"G": g}, SHAPES, set())
    assert row["defaults"] == ["G.Middle"]
    assert "A stated default of these can reach it: G.Middle." in _rendered([row])


def test_it_says_that_other_code_decides_how_far_a_run_gets(live):
    said = rl.render(live)
    assert "can stop a run with an error, or go on where" in said
    assert "has to be stated in the graph" in said


def test_only_the_nodes_of_its_own_system_are_counted():
    other = {**_graph([_node("Alone", ["Note", MODEL])], [], name="Other")}
    [row] = rl.of({"G": _line(SAME, first=SAME), "Other": other}, SHAPES, set())
    assert row["nodes"] == 3


def test_the_trusted_part_is_counted_from_files_that_exist(live):
    assert live["trusted_lines"] == sum(n for p in live["trusted"].values() for n in p.values())
    assert min(n for p in live["trusted"].values() for n in p.values()) > 50


def test_the_proof_of_the_rule_is_what_the_gate_accepted():
    """The gate itself is run by `make proof-of-rule`: Lake asks `git`, and no test may."""
    said = (RULE / "accepted.sha256").read_text().split()
    held = {f: h for h, f in zip(said[::2], said[1::2], strict=True)}
    assert set(held) == {"Proofs.lean", "Statements.lean", "lakefile.toml", "lean-toolchain"}
    for f, digest in held.items():
        assert hashlib.sha256((RULE / f).read_bytes()).hexdigest() == digest
    assert "What it does not cover:" in (RULE / "Statements.lean").read_text()
