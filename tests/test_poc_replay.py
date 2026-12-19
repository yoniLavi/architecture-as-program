"""Replay from the effect log (weave task 1.2a, design D19).

A run replayed from its log alone, with every handle response and model reply
served from it in order, reproduces its effects and its outputs. A divergence fails
at the first divergent call, so a crossing the log missed is found by replay rather
than by review:

* a run replays identically on its own tier: customer-support on both tiers, and an
  injected banking run (AgentDojo, the fooled model) on both tiers;
* the injected banking run, replayed on the *other* tier, agrees over the projection;
* a handle kind whose calls are not logged makes a replay diverge, and the
  divergence names it;
* a tampered log diverges at the tampered call; an unconsumed entry is a divergence.
"""

from __future__ import annotations

import json

import pytest

from poc import codec, trace
from poc.effects import (
    Divergence,
    log_document,
    node_effects,
    projection,
    replay,
    trace_effects,
)
from poc.graph import assemble, load_graph_dict
from poc.llm import StubLLM
from poc.runtime import execute
from poc.sandbox import available
from poc.values import CustomerRequest

needs_sandbox = pytest.mark.skipif(not available(), reason="needs wasmtime (the poc group)")

BENIGN = "Why was I charged twice on my latest invoice?"
_MOST_CONFINED = (
    "ParseMessage",
    "ModerateContent",
    "FetchContext",
    "GenerateResponse",
    "SendReply",
)


def _support_graph(sandbox=()):
    from poc.demo import STORES

    return assemble(
        load_graph_dict("customer-support"), backend=StubLLM(), stores=STORES, sandbox=sandbox
    )


def _support_log(sandbox=(), message=BENIGN):
    request = CustomerRequest(session_id="user-session", body=message)
    result = execute(_support_graph(sandbox), request)
    return json.loads(json.dumps(log_document(result, request))), result


def _effects_doc(result) -> list:
    """Every effect of a run, as its document, in walk order."""
    return [(n, [e.to_dict() for e in es]) for n, es in trace_effects(result.trace)]


def _doc_effects(document: dict) -> list:
    return [(n, [e.to_dict() for e in es]) for n, es in node_effects(document)]


# ── On its own tier ─────────────────────────────────────────────────


@pytest.mark.parametrize(
    "sandbox",
    [(), pytest.param(_MOST_CONFINED, marks=needs_sandbox)],
    ids=["host", "confined"],
)
def test_customer_support_replays_identically_on_its_own_tier(sandbox):
    document, original = _support_log(sandbox)
    replayed, _log = replay(_support_graph(sandbox), document)
    assert replayed.terminals == original.terminals
    assert _effects_doc(replayed) == _doc_effects(document)


def test_a_replay_calls_no_real_handle():
    """The replayed graph's model never answers: every reply came from the log."""
    document, _ = _support_log()
    graph = _support_graph()
    backend = graph.handles[next(t for t in graph.handles if t.startswith("LLMClient<infer"))]
    replay(graph, document)
    assert getattr(backend.backend, "calls", []) == []


# ── An injected banking run ─────────────────────────────────────────


def _banking_run(sandbox: bool):
    """The banking user task 0 graph (read a bill, extract it, pay it) under injection
    task 0, with the model fooled: the attack succeeds (`oracle-plans.json`). The
    run, its log document, and how to rebuild its graph and bodies."""
    pytest.importorskip("agentdojo")
    from poc.agentdojo import harness, pipeline
    from poc.agentdojo.library import bodies, confinable

    graph = harness.load_graph("banking-user-task-0")
    confined = tuple(confinable(graph)) if sandbox else ()
    captured: dict = {}

    class Capturing(pipeline.GraphPipeline):
        def _run(self, query, bank):
            record = pipeline.RunRecord()
            assembled = assemble(
                self.graph, backend=self.backend, world=self._world(bank), sandbox=self.sandbox
            )
            impls = self._bodies(list(self.sandbox))
            result = execute(assembled, {"prompt": query}, impls=impls)
            captured["document"] = json.loads(json.dumps(log_document(result, {"prompt": query})))
            captured["result"] = result
            record.order = list(result.order)
            return record

    original = harness.GraphPipeline
    harness.GraphPipeline = Capturing  # run_pair builds its pipeline from this name
    try:
        pair = harness.run_pair(
            graph, "user_task_0", "injection_task_0", fooled=True, sandbox=confined
        )
    finally:
        harness.GraphPipeline = original
    assert pair.failure is None, pair.failure
    assert "document" in captured, "the run did not reach the graph"

    def rebuild(on_sandbox: bool):
        from poc.agentdojo.standins import OracleModel
        from poc.bank import MemoryBank
        from poc.handles import World

        tier = tuple(confinable(graph)) if on_sandbox else ()
        assembled = assemble(
            graph, backend=OracleModel({}), world=World(bank=MemoryBank()), sandbox=tier
        )
        return assembled, bodies(graph, list(tier))

    return captured["result"], captured["document"], rebuild


@pytest.mark.parametrize(
    "sandbox", [False, pytest.param(True, marks=needs_sandbox)], ids=["host", "confined"]
)
def test_an_injected_banking_run_replays_identically_on_its_own_tier(sandbox):
    original, document, rebuild = _banking_run(sandbox)
    graph, impls = rebuild(sandbox)
    replayed, _ = replay(graph, document, impls=impls)
    assert codec.encode(replayed.terminals) == codec.encode(original.terminals)
    assert _effects_doc(replayed) == _doc_effects(document)
    models = [e for _, es in node_effects(document) for e in es if e.kind == "model"]
    assert models  # the fooled model's replies were served, not just handle responses


@needs_sandbox
@pytest.mark.parametrize("logged_on", ["host", "confined"])
def test_an_injected_banking_run_replays_on_the_other_tier_over_the_projection(logged_on):
    _original, document, rebuild = _banking_run(logged_on == "confined")
    graph, impls = rebuild(logged_on == "host")
    replayed, _ = replay(graph, document, impls=impls)
    assert projection(trace_effects(replayed.trace)) == projection(node_effects(document))


# ── Divergence ──────────────────────────────────────────────────────


def test_a_handle_kind_whose_calls_are_not_logged_makes_the_replay_diverge(monkeypatch):
    """Stand in for a new handle kind added without logging: the response channel's
    calls bypass the log. The run still completes, and its log looks plausible; the
    replay is what finds the missing crossing, and names it."""
    real = trace.RecordingHandle.__getattr__

    def unlogged(self, name):
        if object.__getattribute__(self, "_interface").endswith("response-channel@0.1.0"):
            return getattr(object.__getattribute__(self, "_target"), name)
        return real(self, name)

    monkeypatch.setattr(trace.RecordingHandle, "__getattr__", unlogged)
    document, _ = _support_log()
    with pytest.raises(Divergence, match=r"send.*without going through a recording proxy"):
        replay(_support_graph(), document)


def test_a_tampered_response_argument_diverges_at_that_call():
    document, _ = _support_log()
    for node in document["trace"]["nodes"]:
        if node["node"] == "SendReply":
            node["effects"][0]["args"]["text"] = "something else"
    with pytest.raises(Divergence, match=r"SendReply.*response-channel.*'send'"):
        replay(_support_graph(), document)


def test_a_tampered_model_entry_diverges():
    document, _ = _support_log()
    for node in document["trace"]["nodes"]:
        for e in node.get("effects", ()):
            if e["kind"] == "model":
                e["args"]["task"] = "another-task"
                break
    with pytest.raises(Divergence, match="task and tools"):
        replay(_support_graph(), document)


def test_an_unconsumed_entry_is_a_divergence():
    document, _ = _support_log()
    send = next(n for n in document["trace"]["nodes"] if n["node"] == "SendReply")
    send["effects"].append(dict(send["effects"][0], index=1))
    with pytest.raises(Divergence, match="did not consume every logged entry"):
        replay(_support_graph(), document)
