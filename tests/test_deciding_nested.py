"""A graph that runs another one states its list, and runs (say-which-code-to-read, D14)."""

from __future__ import annotations

import pytest
from deciding import Checker, named, target
from graph_obligations import load_shapes

from poc import graph as graph_module
from poc.demo import BENIGN, STORES
from poc.graph import AssemblyError, assemble, load_graph_dict
from poc.llm import StubLLM
from poc.runtime import execute
from poc.values import HTTPRoute

QUEUE = "EventEmitter<'support-queue'>"


def _platform(leave_out=0):
    names = ("support-platform", "customer-support")
    graphs = {g["name"]: g for g in map(load_graph_dict, names)}
    found = Checker(graphs, load_shapes()).ask(target(QUEUE)).nodes
    mine = sorted(named(at, "SupportPlatform") for at in found)
    assert len(mine) == 5
    return {**load_graph_dict("support-platform"), "decided_by": {QUEUE: mine[leave_out:]}}


def test_a_graph_that_runs_another_states_its_list_and_runs():
    made = assemble(_platform(), backend=StubLLM(), stores=STORES)
    done = execute(made, HTTPRoute("/support", "user-session", BENIGN))
    assert done.terminals


def test_its_list_is_held_to_when_it_is_assembled():
    with pytest.raises(AssemblyError, match="is not on the list"):
        assemble(_platform(leave_out=1), backend=StubLLM(), stores=STORES)


def test_a_graph_that_runs_none_has_its_list_held_to_too():
    alone = load_graph_dict("customer-support")
    alone["decided_by"] = {QUEUE: []}
    with pytest.raises(AssemblyError, match="is not on the list"):
        assemble(alone, backend=StubLLM(), stores=STORES)


def test_a_child_given_by_hand_is_held_to_the_parent_s_list(monkeypatch):
    """The child that runs has a contract less than the one that was assembled with."""
    child = load_graph_dict("customer-support")
    del child["decided_by"]
    next(n for n in child["nodes"] if n["name"] == "EscalateToHuman")["ensures"] = []
    parent = load_graph_dict("support-platform")
    graphs = {g["name"]: g for g in (parent, load_graph_dict("customer-support"))}
    user = "ResponseChannel<user-session>"
    lists = Checker(graphs, load_shapes()).ask(target(user)).nodes
    parent["decided_by"] = {user: sorted(named(at, "SupportPlatform") for at in lists)}
    monkeypatch.setattr(graph_module, "graphs_by_name", lambda: graphs)
    made = assemble(parent, backend=StubLLM(), stores=STORES)
    route = HTTPRoute("/support", "user-session", BENIGN)
    assert execute(made, route, graphs=graphs).terminals
    next(n for n in child["nodes"] if n["name"] == "SendReply")["ensures"] = []
    with pytest.raises(AssemblyError, match="SendReply is not on the list"):
        execute(made, route, graphs={**graphs, "CustomerSupport": child})
