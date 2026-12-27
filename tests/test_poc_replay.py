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

import contextlib
import json

import pytest

from poc import codec, contracts, trace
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
    # Without the promise that one reply is sent, which would stop the run first.
    monkeypatch.setattr(contracts, "check", lambda *_, **__: None)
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


# ── After the strand's review (1.7) ─────────────────────────────────


def test_a_changed_model_prompt_diverges_on_the_same_tier():
    document, _ = _support_log()
    model = next(e for n in document["trace"]["nodes"] for e in n.get("effects", ())
                 if e["kind"] == "model")  # fmt: skip
    model["args"]["prompt"] = "something the model was never shown"
    with pytest.raises(Divergence, match="something the model was never shown"):
        replay(_support_graph(), document)


def test_changed_outputs_diverge():
    document, _ = _support_log()
    document["terminals"] = codec.encode({"SendReply": "not what was sent"})
    with pytest.raises(Divergence, match="outputs differ"):
        replay(_support_graph(), document)


def _bind_graph():
    from tests.test_bind_runtime import BOUND, _graph

    return _graph(BOUND)


def _assembled_bind():
    from poc.bank import MemoryBank
    from poc.handles import World

    return assemble(_bind_graph(), backend=StubLLM(), world=World(bank=MemoryBank()))


def test_a_facade_refusal_before_its_inner_handle_replays():
    """A bound grant spent by the first payment refuses the second inside the facade,
    which never reaches the (replayed) handle: the entry is still consumed."""
    from poc.effects import run_logged
    from poc.handles import CapabilityError
    from tests.test_bind_runtime import BILL

    def body(bill, pay):
        pay.send("GB1", 120.0, "bill", "d")
        with contextlib.suppress(CapabilityError):
            pay.send("GB1", 120.0, "again", "d")
        return {"result": "paid"}

    document = json.loads(json.dumps(run_logged(_assembled_bind(), BILL, impls={"PayBill": body})))
    outcomes = [e["outcome"] for n in document["trace"]["nodes"] for e in n.get("effects", ())]
    assert outcomes == ["crossed", "refused"]
    replay(_assembled_bind(), document, impls={"PayBill": body})


def test_order_across_handles_is_compared():
    """GenerateResponse interleaves model replies with knowledge-base reads, which
    replay serves from separate queues: swapping one of each leaves every queue in
    order, so only the whole-sequence comparison sees it."""
    document, _ = _support_log()
    node = next(n for n in document["trace"]["nodes"] if n["node"] == "GenerateResponse")
    effects = node["effects"]
    assert (effects[1]["kind"], effects[2]["kind"]) == ("model", "call")
    effects[1], effects[2] = dict(effects[2], index=1), dict(effects[1], index=2)
    with pytest.raises(Divergence, match=r"GenerateResponse.*entry 1"):
        replay(_support_graph(), document)


def test_a_declined_hold_is_logged_as_held_and_replays():
    """The hold facade sits outside the recording proxy; a declined write is logged
    through it, as `held`, with its scoped payee, and the failed run replays."""
    from poc.effects import run_logged
    from poc.hold import DeclineAll, HeldFacade
    from poc.outcomes import held
    from tests.test_bind_runtime import BILL, PAY

    def body(bill, pay):
        return HeldFacade(pay, DeclineAll(), "PayBill", PAY, {}).send("GB1", 120.0, "b", "d")

    graph = _bind_graph()
    graph["nodes"][-1].pop("bind", None)
    from poc.bank import MemoryBank
    from poc.handles import World

    def assembled():
        return assemble(graph, backend=StubLLM(), world=World(bank=MemoryBank()))

    document = json.loads(json.dumps(run_logged(assembled(), BILL, impls={"PayBill": body})))
    assert document["failure"]["type"] in ("HeldError", "ExecutionError")
    effects = [e for _, es in node_effects(document) for e in es]
    assert held(effects) == [0]
    assert codec.decode(effects[0].scope["recipient"]) == "GB1"
    replay(assembled(), document, impls={"PayBill": body})


def test_a_revoked_use_is_logged_as_refused():
    from poc.handles import ResponseChannel, RevokedCapabilityError, revocable
    from poc.trace import NodeTrace, RecordingHandle, TraceCollector

    collector = TraceCollector()
    node = NodeTrace(node="N", tier="host", input_trust="trusted")
    collector.current = node
    care, revoker = revocable(ResponseChannel("s"))
    handle = RecordingHandle(care, "rc", "inst", collector, "ResponseChannel<s>")
    handle.send("hi")
    revoker.revoke()
    with pytest.raises(RevokedCapabilityError):
        handle.send("again")
    assert [(e.operation, e.outcome) for e in node.effects] == [
        ("send", "crossed"), ("send", "refused")]  # fmt: skip
