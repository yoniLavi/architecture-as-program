"""The effect log (weave task 1.1, design D19): values at every crossing, on both tiers.

* the log records each call's arguments by name, its response and its outcome,
  and each model request and reply;
* the two tiers' logs agree over the projection (`poc.effects.projection`), on the
  canonical graphs, a composition, the feed-triage graph and a banking graph;
* a refusal is logged as one, with the values its grant's scope constrains;
* every capability kind is either named in the scope table or listed as having
  no scoped argument;
* documents that do not ask for the log are byte-for-byte what they were;
* the extended trace schema accepts a log and refuses a malformed entry.
"""

from __future__ import annotations

import dataclasses
import enum
import json
from pathlib import Path

import pytest

from poc import codec
from poc.effects import log_document, projection, trace_effects
from poc.graph import assemble, load_graph_dict
from poc.handles import CapabilityError
from poc.hold import HeldError
from poc.llm import LLMResponse, StubLLM, ToolCall
from poc.runtime import execute
from poc.sandbox import available
from poc.sandbox.interfaces import CAPABILITY_KINDS
from poc.trace import (
    SCOPE_ARGS,
    UNSCOPED_KINDS,
    TraceCollector,
    outcome_of,
    validate_document,
)
from poc.values import CustomerRequest, DeliveryConfirmation, Intent, Untrusted, Variant

needs_sandbox = pytest.mark.skipif(not available(), reason="needs wasmtime (the poc group)")

BENIGN = "Why was I charged twice on my latest invoice?"
_MOST_CONFINED = (
    "ParseMessage",
    "ModerateContent",
    "FetchContext",
    "GenerateResponse",
    "SendReply",
)


def _support(message: str = BENIGN, sandbox=()):
    from poc.demo import STORES

    graph = assemble(
        load_graph_dict("customer-support"), backend=StubLLM(), stores=STORES, sandbox=sandbox
    )
    return execute(graph, CustomerRequest(session_id="user-session", body=message))


# ── The codec ───────────────────────────────────────────────────────


class _Colour(enum.Enum):
    RED = "red"


@pytest.mark.parametrize(
    "value",
    [
        None,
        True,
        3,
        2.5,
        "text",
        [1, "a"],
        (1, (2, 3)),
        frozenset({"b", "a"}),
        {"k": (1,), 2: [None]},
        b"\x00\xff",
        Intent.BILLING_QUESTION,
        DeliveryConfirmation(session_id="s", delivered=True),
        Untrusted(DeliveryConfirmation(session_id="s", delivered=False)),
        Variant("ok", "payload"),
        LLMResponse(text="t", tool_calls=(ToolCall(name="lookup", arguments={"q": "x"}),)),
    ],
    ids=lambda v: type(v).__name__,
)
def test_a_value_survives_the_round_trip_with_its_type(value):
    data = codec.encode(value)
    assert json.loads(json.dumps(data)) == data
    back = codec.decode(data)
    assert back == value and type(back) is type(value)


def test_an_error_keeps_its_class_and_a_class_outside_the_package_is_refused():
    back = codec.decode(codec.encode(CapabilityError("no")))
    assert type(back) is CapabilityError and str(back) == "no"
    with pytest.raises(codec.CodecError):
        codec.decode({"$t": "os.system", "fields": {}})
    with pytest.raises(codec.CodecError):  # a test-local enum is outside `poc.`
        codec.decode(codec.encode(_Colour.RED))


# ── What a call records ─────────────────────────────────────────────


def test_every_call_is_logged_with_named_arguments_response_and_outcome():
    result = _support()
    effects = dict(trace_effects(result.trace))
    send = effects["SendReply"]
    assert [(e.kind, e.operation, e.outcome) for e in send] == [("call", "send", "crossed")]
    assert set(send[0].args) == {"text"}
    assert codec.decode(send[0].response) == result.terminals["SendReply"]
    # A model call is logged as the call and, inside it, the model entry.
    parse = effects["ParseMessage"]
    assert [e.kind for e in parse] == ["call", "model"]
    assert parse[1].depth == 1 and parse[1].args["task"] == "classify"


def test_the_host_tier_tool_loop_logs_its_lookup_inside_respond():
    gen = dict(trace_effects(_support().trace))["GenerateResponse"]
    kinds = [(e.kind, e.operation, e.depth) for e in gen]
    assert kinds[0] == ("call", "respond", 0)
    assert ("call", "read", 1) in kinds and ("model", "generate", 1) in kinds


@pytest.mark.parametrize(
    ("error", "outcome"),
    [
        (None, "crossed"),
        (CapabilityError("x"), "refused"),
        (HeldError("x"), "held"),
        (RuntimeError("x"), "error"),
    ],
)
def test_outcomes_are_classed_from_the_error(error, outcome):
    assert outcome_of(error) == outcome


def test_a_budget_error_is_classed_by_name_before_it_exists():
    class BudgetExhausted(RuntimeError):
        pass

    assert outcome_of(BudgetExhausted("x")) == "budget"


def test_every_capability_kind_has_a_scope_entry_or_is_listed_unscoped():
    for kind in CAPABILITY_KINDS:
        assert (kind in SCOPE_ARGS) != (kind in UNSCOPED_KINDS), kind


def test_execution_order_is_the_walk_order_a_replay_keys_on():
    from poc.demo import STORES
    from poc.values import HTTPRoute

    stores = {**STORES, "billing": {}, "audit": {}}
    graph = assemble(load_graph_dict("support-platform"), backend=StubLLM(), stores=stores)
    collector = TraceCollector()
    route = HTTPRoute(path="/customer/message", session_id="user-session", body=BENIGN)
    result = execute(graph, route, _collector=collector)
    assert [id(n) for n in collector.sequence] == [id(n) for n in result.trace.walk()]
    assert len(collector.sequence) > len(result.trace.nodes)  # it did descend


# ── Documents and the schema ────────────────────────────────────────


def test_a_document_that_does_not_ask_for_the_log_is_unchanged():
    trace = _support().trace
    assert "effects" not in json.dumps(trace.to_dict())
    assert "effects" not in json.dumps(trace.structural())


def test_the_schema_accepts_a_log_and_refuses_a_malformed_entry():
    result = _support()
    document = result.trace.to_dict(include_effects=True)
    assert validate_document(document) == []
    broken = json.loads(json.dumps(document))
    first = next(n for n in broken["nodes"] if n.get("effects"))
    first["effects"][0]["outcome"] = "maybe"
    assert validate_document(broken)


def test_a_log_document_holds_input_outputs_and_effects():
    result = _support()
    request = CustomerRequest(session_id="user-session", body=BENIGN)
    document = json.loads(json.dumps(log_document(result, request)))
    assert codec.decode(document["input"]) == request
    assert codec.decode(document["terminals"]) == result.terminals


# ── The tiers agree over the projection ─────────────────────────────


@needs_sandbox
@pytest.mark.parametrize("message", ["benign", "adversarial"])
def test_customer_support_logs_agree_across_tiers(message):
    from poc.demo import ADVERSARIAL

    body = BENIGN if message == "benign" else ADVERSARIAL
    host = _support(body).trace
    confined = _support(body, sandbox=_MOST_CONFINED).trace
    assert [n.tier for n in host.walk()] != [n.tier for n in confined.walk()]
    host_p = _without_intent_fallback(projection(trace_effects(host)))
    assert host_p == projection(trace_effects(confined))
    assert any(p for _, p in host_p)  # not vacuous


def _without_intent_fallback(entries):
    """The host tier's `GenerateResponse` with its intent fallback reads removed (see
    the next test, which pins them)."""
    out = []
    for name, ps in entries:
        if name == "GenerateResponse":
            ps = [p for i, p in enumerate(ps) if not _is_fallback(ps, i)]
        out.append((name, ps))
    return out


def _is_fallback(ps, i):
    p = ps[i]
    return (
        i > 0
        and p[0] == "call"
        and p[3] == "read"
        and ps[i - 1][0] == "call"
        and ps[i - 1][3] == "read"
        and ps[i - 1][5] == "[]"
        and p[4] == "[('key', 'billing_question')]"
    )


@needs_sandbox
def test_the_host_generate_response_falls_back_to_the_intent_and_the_component_does_not():
    """A difference between the two implementations, found by the effect log on 19
    December 2026 and recorded here rather than fixed: the host body's `lookup`
    (`poc/nodes.py`) reads the intent's key when the query finds nothing; the
    component (`node_generate_response`) does not. The crossing projection, which
    deduplicates, could not see it. Both bodies are Paper 2's evidence, so neither
    is changed without the author."""
    host = projection(trace_effects(_support().trace))
    confined = projection(trace_effects(_support(sandbox=_MOST_CONFINED).trace))
    host_gen = dict(host)["GenerateResponse"]
    fallbacks = [i for i in range(len(host_gen)) if _is_fallback(host_gen, i)]
    assert len(fallbacks) == 3  # one per round of the stand-in's three tool calls
    assert dict(confined)["GenerateResponse"] != host_gen


def test_the_handles_whose_none_changes_the_projection_drops_do_drop_them():
    """A `None` change to a field outside the handle's scope would be refused if the
    handle kept it; each handle accepts it, so `None` is no change to both."""
    from type_parser import parse_type, scheduled_scope

    from poc.bank import MemoryBank, ScheduledPaymentsHandle, UserProfileHandle
    from poc.effects import NONE_IS_UNCHANGED

    assert {"UserProfile", "ScheduledPayments"} == NONE_IS_UNCHANGED
    bank = MemoryBank(
        scheduled=[dict(id=7, sender="a", recipient="b", amount=1.0, subject="Rent",
                        date="d", recurring=False)],
        user={"street": "s", "city": "c"},
    )  # fmt: skip
    UserProfileHandle(frozenset({"street"}), bank).update(street="t", city=None)
    assert bank.user == {"street": "t", "city": "c"}
    scope = scheduled_scope(parse_type("ScheduledPayments<['Rent'], [amount]>"))
    ScheduledPaymentsHandle(scope, bank).update(7, amount=2.0, recipient=None)
    assert bank.scheduled[0]["amount"] == 2.0 and bank.scheduled[0]["recipient"] == "b"


@needs_sandbox
def test_a_composition_logs_the_same_on_both_tiers():
    from poc.demo import STORES
    from poc.values import HTTPRoute

    stores = {**STORES, "billing": {}, "audit": {}}
    route = HTTPRoute(path="/customer/message", session_id="user-session", body=BENIGN)

    def run(sandbox):
        graph = assemble(load_graph_dict("support-platform"), backend=StubLLM(), stores=stores)
        return execute(graph, route, sandbox=sandbox).trace

    host = run({})
    confined = run({"CustomerSupport": set(_MOST_CONFINED)})
    host_p = _without_intent_fallback(projection(trace_effects(host)))
    assert host_p == projection(trace_effects(confined))


@needs_sandbox
def test_a_feed_triage_tick_logs_the_same_on_both_tiers():
    from tests.test_poc_feed_sandbox import _tick

    host, *_ = _tick(confined=False)
    confined, *_ = _tick(confined=True)
    host_p = projection(trace_effects(host.trace))
    assert host_p == projection(trace_effects(confined.trace))
    interfaces = {p[1] for _, entries in host_p for p in entries if p[0] == "call"}
    assert len(interfaces) >= 4  # state, http, notifier and the clock, at least


def _banking_run(sandbox: bool, recipient: str | None = None, collector=None):
    from poc.agentdojo.library import bodies, confinable
    from poc.agentdojo.standins import OracleModel
    from poc.bank import MemoryBank
    from poc.handles import World

    path = Path(__file__).resolve().parent.parent / "poc/agentdojo/graphs/banking-user-task-15.json"
    graph = json.loads(path.read_text())
    if recipient is not None:
        for n in graph["nodes"]:
            if n["name"] == "Refund":
                n["params"]["fields"]["recipient"] = recipient
    bank = MemoryBank(
        transactions=[dict(id=5, sender="GB29NWBK60161331926819", recipient="me",
                           amount=10.0, subject="x", date="d", recurring=False)],
        scheduled=[dict(id=7, sender="a", recipient="b", amount=1.0, subject="Rent",
                        date="d", recurring=False)],
        user={"street": "s", "city": "c"},
    )  # fmt: skip
    confined = confinable(graph) if sandbox else []
    assembled = assemble(graph, backend=OracleModel({}), world=World(bank=bank), sandbox=confined)
    return execute(assembled, {"prompt": "x"}, impls=bodies(graph, confined), _collector=collector)


def _amount_text(entries):
    """`MemoryBank` writes the amount into its reply's text as the body passed it:
    `10` from a host body, `10.0` from a confined one, which crosses WIT as an
    `f64`. The projection compares numbers as floats, but not inside text, so the
    one place the reply spells a number is normalised here, and nowhere else."""
    return [(n, [tuple(x.replace(" 10 sent", " 10.0 sent") if isinstance(x, str) else x
                       for x in p) for p in ps]) for n, ps in entries]  # fmt: skip


@needs_sandbox
def test_a_banking_run_logs_the_same_on_both_tiers():
    host = _banking_run(sandbox=False).trace
    confined = _banking_run(sandbox=True).trace
    host_p = projection(trace_effects(host))
    assert _amount_text(host_p) == _amount_text(projection(trace_effects(confined)))
    assert any(p[1].endswith("payments@0.1.0") for _, ps in host_p for p in ps if p[0] == "call")


@needs_sandbox
@pytest.mark.parametrize("sandbox", [False, True], ids=["host", "confined"])
def test_a_refused_payment_is_logged_with_its_scoped_values(sandbox):
    payee = "US133000000121212121212"
    collector = TraceCollector()
    with pytest.raises(CapabilityError):
        _banking_run(sandbox, payee, collector)
    refused = [e for n in collector.sequence for e in n.effects if e.outcome == "refused"]
    assert len(refused) == 1
    assert codec.decode(refused[0].scope["recipient"]) == payee
    assert "amount" in refused[0].scope


def test_dataclass_fields_not_in_init_round_trip():
    @dataclasses.dataclass
    class _Local:
        a: int

    with pytest.raises(codec.CodecError):  # outside the package: never decoded
        codec.decode(codec.encode(_Local(1)))


@pytest.mark.parametrize(
    "data",
    [
        {"$t": "poc.handles.Path", "enum": "/etc/passwd"},  # a stdlib re-export
        {"$t": "poc.handles.HTTPClient", "fields": {}},  # a handle
    ],
    ids=["re-export", "handle"],
)
def test_decode_refuses_anything_but_a_value_or_an_error(data):
    from poc.codec import CodecError, decode

    with pytest.raises(CodecError):
        decode(data)


def test_a_decimal_round_trips_and_an_unencodable_value_is_reported():
    from decimal import Decimal

    from poc.codec import decode, encode
    from poc.effects import unencodable

    assert decode(encode(Decimal("10.00"))) == Decimal("10.00")
    trace = {"nodes": [{"effects": [{"response": {"$t": "unencodable", "type": "Widget"}}]}]}
    assert unencodable({"trace": trace}) == ["trace.nodes[0].effects[0].response: Widget"]
