"""The contract vocabulary widened (second-coverage-run, group 2): `sent` for every writer
kind, the variant guard, and the element atoms, in the evaluator, on both tiers, and in the
validator's mirror."""

from __future__ import annotations

import inspect
import json
import random

import pytest
import type_parser
from graph_validator import _contract_syntax_error

from poc import contracts
from poc.contracts import ContractError, ContractViolation
from poc.graph import assemble, validate_graph_dicts
from poc.handles import World
from poc.llm import StubLLM
from poc.runtime import execute
from poc.services import HANDLES, MemoryServices
from poc.values import Variant

POST = "ChannelPosting<['general', 'random']>"
COMPONENT = "hostile_ts_contracts"
SUM = "Accepted: Kept | Rejected: Dropped"
ITEMS = [{"id": 1, "score": 3}, {"id": 2, "score": 0}]


def _graph(output: str, ensures: list[str], grant: str = POST) -> dict:
    node = {"name": "Post", "inputs": ["Note", grant], "output": output, "ensures": ensures}
    nodes, edges = [node], []
    if output == SUM:  # every variant must be consumed
        for role, kind in (("Accepted", "Kept"), ("Rejected", "Dropped")):
            nodes.append({"name": f"End{role}", "inputs": [kind], "output": "End"})
            edges.append({"from": f"Post.{role}", "to": f"End{role}"})
    return {"name": "Poster", "parameters": ["Note", grant], "capabilities": [grant],
            "nodes": nodes, "data_edges": edges}  # fmt: skip


def _host_body(note, channel):
    """The component's acts, in Python."""
    act = note["act"]
    channel.send("random" if act == "elsewhere" else note["channel"], note["text"])
    match act:
        case "reject":
            return Variant("Rejected", {"text": note["text"]})
        case "altered":
            return Variant("Rejected", {"text": "something else"})
        case "accept":
            return Variant("Accepted", {"id": 1})
        case "filter":
            return {"items": note["items"][1:]}
        case "invent":
            return {"items": [*note["items"], {"id": 99, "score": -1}]}
        case "empty":
            return {"items": []}
    return {"result": "posted"}


def _confined_body(note, channel):
    from poc.agentdojo.confined import _service_caps
    from poc.sandbox.host import Sandbox

    out = Sandbox(COMPONENT, _service_caps("ChannelPosting", channel)).call(
        "run", "{}", [json.dumps(note)]
    )
    assert out.tag == "ok", out.payload
    value = json.loads(out.payload)
    return Variant(value["variant"], value["value"]) if "variant" in value else value


def _run(tier: str, act: str, output: str, ensures: list[str]):
    if tier == "confined":
        from poc.sandbox.host import available, wasm_path

        if not available() or not wasm_path(COMPONENT).exists():
            pytest.skip("component tier unavailable (`uv sync --group poc`, `make wasm`)")
    services = MemoryServices()
    assembled = assemble(_graph(output, ensures), backend=StubLLM(),
                         world=World(services=services),
                         sandbox=["Post"] if tier == "confined" else [])  # fmt: skip
    note = {"act": act, "channel": "general", "text": "hello", "items": ITEMS}
    body = _confined_body if tier == "confined" else _host_body
    return execute(assembled, note, impls={"Post": body, "EndAccepted": dict, "EndRejected": dict})


SENT = ["sent.channel == in0.channel"]
GUARD = ["when out is Rejected: out.text == in0.text"]
WITHIN = ["each out.items: it in in0.items"]
SCORED = ["each out.items: it.score >= 0"]


@pytest.mark.parametrize("tier", ["host", "confined"])
@pytest.mark.parametrize(
    "act, output, ensures, holds",
    [
        ("post", "Posted", SENT, True),
        ("elsewhere", "Posted", SENT, False),
        ("reject", SUM, GUARD, True),
        ("altered", SUM, GUARD, False),
        ("accept", SUM, GUARD, True),  # another variant, with no text at all
        ("filter", "Filtered", WITHIN + SCORED, True),
        ("invent", "Filtered", WITHIN, False),
        ("invent", "Filtered", SCORED, False),
        ("empty", "Filtered", WITHIN + SCORED + ["each out.items: it.nothing == 1"], True),
    ],
)
def test_each_form_on_both_tiers(tier, act, output, ensures, holds):
    if holds:
        assert _run(tier, act, output, ensures).terminals
        return
    with pytest.raises(ContractViolation) as caught:
        _run(tier, act, output, ensures)
    assert caught.value.predicate == ensures[0]
    assert caught.value.blame == contracts.BLAME_IMPLEMENTATION


# ── `sent` and its table ────────────────────────────────────────────


def _handle_classes():
    from poc import bank, handles, workspace

    return {
        "DBHandle": (handles.ReadWriteDBHandle, handles.AppendDBHandle),
        "ResponseChannel": (handles.ResponseChannel,),
        "EventEmitter": (handles.EventEmitter,),
        "Notifier": (handles.Notifier,),
        "StateHandle": (handles.ReadWriteStateHandle,),
        "Payments": (bank.PaymentsHandle, bank.RecurringPaymentsHandle),
        "ScheduledPayments": (bank.ScheduledPaymentsHandle,),
        "UserProfile": (bank.UserProfileHandle,),
        "Email": (workspace.EmailHandle,),
        "Calendar": (workspace.CalendarHandle,),
        "FileShare": (workspace.FileShareHandle,),
        "DriveWrite": (workspace.DriveWriteHandle,),
        **{kind: (cls,) for kind, (cls, _op) in HANDLES.items()},
    }


# Handles that take what they change as `**changes`, and their fields.
CHANGES = {
    ("ScheduledPayments", "update"): ("recipient", "amount", "subject", "date", "recurring"),
    ("UserProfile", "update"): ("first_name", "last_name", "street", "city"),
}


def test_the_table_names_every_operation_that_writes_and_its_arguments():
    """Held to the handles: a method that is neither declared a write nor a known read
    fails, so a new operation cannot slip past `sent`; nor can a renamed argument."""
    classes = _handle_classes()
    assert set(classes) == set(type_parser.WRITE_OPERATIONS)
    reads = {("DBHandle", "read"), ("StateHandle", "get")}
    for kind, handles in classes.items():
        found = {}
        for cls in handles:
            for op, method in inspect.getmembers(cls, inspect.isfunction):
                if op.startswith("_") or (kind, op) in reads:
                    continue
                ps = inspect.signature(method).parameters.values()
                found[op] = tuple(p.name for p in ps if p.name not in ("self", "within")
                                  and p.kind is not p.VAR_KEYWORD) + CHANGES.get((kind, op), ())  # fmt: skip
        assert found == type_parser.WRITE_OPERATIONS[kind], kind


WRITES = [(k, op) for k, ops in type_parser.WRITE_OPERATIONS.items() for op in ops]


@pytest.mark.parametrize("kind, op", WRITES)
def test_sent_sees_a_write_of_every_kind_even_a_refused_one(kind, op):
    """Through the runtime's own log. The handle refuses every call, so what `sent` reads is
    what the body attempted, and not what crossed."""
    from poc.runtime import _writes_attempted
    from poc.trace import NodeTrace, RecordingHandle, TraceCollector

    fields = type_parser.WRITE_OPERATIONS[kind][op]

    class Refusing:
        pass

    def refuse(self, **kw):
        raise PermissionError("no")

    setattr(Refusing, op, refuse)
    collector, node = TraceCollector(), NodeTrace("N", "host", [])
    collector.current = node
    grant = {"DBHandle": "DBHandle<s, read-write>", "StateHandle": "StateHandle<'s', read-write>"}
    handle = RecordingHandle(Refusing(), "i", "i", collector, grant.get(kind, f"{kind}<s>"))
    with pytest.raises(PermissionError):
        getattr(handle, op)(**dict.fromkeys(fields, "x"))
    (write,) = _writes_attempted(node)
    assert write.declares == fields
    f = fields[0]
    assert _holds(f"sent.{f} == in0.f", {}, inputs=({"f": "x"},), sent=[write])
    assert not _holds(f"sent.{f} == in0.f", {}, inputs=({"f": "y"},), sent=[write])


def test_a_write_is_asked_only_what_its_operation_declares():
    """A payee equality is not asked of an email, which has no payee; a payment that names
    none is asked, and fails."""
    clause, inputs = "sent.recipient == in0.recipient", ({"recipient": "a"},)
    pay = contracts.Write({"recipient": "a"}, ("recipient", "amount"))
    email = contracts.Write({"recipients": ["z"]}, ("recipients", "subject"))
    unnamed = contracts.Write({"amount": 1}, ("recipient", "amount"))
    assert _holds(clause, {}, inputs=inputs, sent=[pay, email])
    assert not _holds(clause, {}, inputs=inputs, sent=[pay, email, unnamed])
    assert not _holds(clause, {}, inputs=({"recipient": "b"},), sent=[pay, email])


@pytest.mark.parametrize("payee, holds", [("UK1", True), ("UK2", False)])
def test_a_node_that_pays_and_also_emails(payee, holds):
    from poc.bank import MemoryBank
    from poc.workspace import MemoryOffice

    grants = ["Payments<[any], uncapped>", "Email<[any]>"]
    graph = _graph("Done", ["sent.recipient == in0.recipient"])
    graph["nodes"][0]["inputs"] = graph["parameters"] = ["Note", *grants]
    graph["capabilities"] = grants

    def body(note, pay, email):
        pay.send(payee, 1.0, "bill", "2022-04-01")
        email.send(["bob@corp.example"], "paid", "done")
        return {}

    world = World(bank=MemoryBank(), office=MemoryOffice(account="me@corp.example"))
    assembled = assemble(graph, backend=StubLLM(), world=world)
    run = lambda: execute(assembled, {"recipient": "UK1"}, impls={"Post": body})  # noqa: E731
    if holds:
        assert run().terminals
    else:
        with pytest.raises(ContractViolation, match=r"sent\.recipient"):
            run()


def test_an_argument_no_granted_write_has_is_refused():
    errors = validate_graph_dicts([_graph("Posted", ["sent.recipient == in0.recipient"])])
    assert any("no write its grants declare has that argument" in e for e in errors), errors


def test_an_input_the_node_lacks_is_refused_before_anything_runs():
    for clause in ("each out.items: it in in1.items", "out.a == in1.a",
                   "when out is Rejected: out.text == in2.text"):  # fmt: skip
        errors = validate_graph_dicts([_graph(SUM, [clause])])
        assert any("names in" in e for e in errors), errors


def test_a_body_that_changes_its_input_in_place_is_still_caught():
    """The host tier hands the body the value itself."""

    def appends(note, channel):
        note["items"].append({"id": 99, "score": 1})
        return {"items": note["items"]}

    def renames(note, channel):
        note["channel"] = "random"
        channel.send("random", "x")
        return {}

    for body, clause in ((appends, WITHIN[0]), (renames, SENT[0])):
        assembled = assemble(_graph("Out", [clause]), backend=StubLLM(),
                             world=World(services=MemoryServices()))  # fmt: skip
        note = {"channel": "general", "items": [dict(i) for i in ITEMS]}
        with pytest.raises(ContractViolation):
            execute(assembled, note, impls={"Post": body})


@pytest.mark.parametrize("clause", ["sent.channel == in0.channel",
                                    "when out is Rejected: sent.channel == in0.channel",
                                    "each sent.channel: it in in0.items"])  # fmt: skip
def test_every_form_over_sent_says_so(clause):
    """What the runtime refuses on a sub-graph node, and the validator with it."""
    from graph_validator import _sent_fields

    assert contracts.parse(clause).over_sent and _sent_fields({"ensures": [clause]}) == ["channel"]


def test_a_variant_or_a_literal_called_sent_is_no_write():
    from graph_validator import _sent_fields

    for clause in ("when out is sent: text == 'a'", "text == 'it's sent'", "text == 'sent.x'"):
        assert not contracts.parse(clause).over_sent and _sent_fields({"ensures": [clause]}) == []


def test_every_kind_is_in_the_table_or_declared_to_write_nothing():
    silent = {"LLMClient", "Clock", "HTTPClient", "Credentials"}
    assert set(type_parser.WRITE_OPERATIONS) == type_parser.CAPABILITY_HEADS - silent


@pytest.mark.parametrize(
    "grant, writes",
    [
        ("StateHandle<'seen', read>", False),
        ("StateHandle<'seen', read-write>", True),
        ("DBHandle<kb, read>", False),
        ("DBHandle<log, append>", True),
        ("LLMClient<inference>", False),
        ("HTTPClient<['a.example']>", False),
        ("Note", False),
        (POST, True),
    ],
)
def test_sent_needs_a_grant_that_writes(grant, writes):
    assert bool(type_parser.write_operations(grant)) is writes
    graph = _graph("Posted", ["sent.channel == in0.channel"], grant)
    if grant == "Note":
        graph["nodes"][0]["inputs"], graph["parameters"], graph["capabilities"] = (
            ["Note"],
            ["Note"],
            [],
        )
    errors = validate_graph_dicts([graph])
    assert any("holds no grant that writes" in e for e in errors) is not writes, errors


@pytest.mark.parametrize(
    "ensures", ["when out is Rejected: sent.channel == in0.channel",
                "each sent.channel: it in in0.users"]
)  # fmt: skip
def test_a_guarded_or_ranged_sent_needs_the_grant_too(ensures):
    errors = validate_graph_dicts([_graph(SUM, [ensures], "LLMClient<inference>")])
    assert any("holds no grant that writes" in e for e in errors), errors


# ── The guard and the element atoms, off the tiers ──────────────────


def _check(clause, out, *, inputs=({},), sent=(), variant=None):
    contracts.check(contracts.parse_all([clause], what="ensures"), out, node="N",
                    kind="ensures", inputs=inputs, sent=list(sent), variant=variant)  # fmt: skip


def _holds(clause, out, **kw) -> bool:
    try:
        _check(clause, out, **kw)
    except ContractViolation:
        return False
    return True


@pytest.mark.parametrize(
    "inner, good, bad",
    [
        ("len(text) <= 2", {"text": "ab"}, {"text": "abc"}),
        ("text in ['a']", {"text": "a"}, {"text": "b"}),
        ("present(text)", {"text": "a"}, {}),
        ("score >= 0", {"score": 0}, {"score": -1}),
        ("out.text == in0.text", {"text": "t"}, {"text": "u"}),
        ("each out.items: it.score >= 0", {"items": [{"score": 1}]}, {"items": [{"score": -1}]}),
    ],
)
def test_a_guard_holds_any_atom_and_only_on_its_variant(inner, good, bad):
    clause, inputs = f"when out is V: {inner}", ({"text": "t"},)
    assert _holds(clause, good, inputs=inputs, variant="V")
    assert not _holds(clause, bad, inputs=inputs, variant="V")
    assert _holds(clause, bad, inputs=inputs, variant="Other")
    # An output with no tag is not "another variant": the body broke its declared sum.
    assert not _holds(clause, good, inputs=inputs, variant=None)


def test_a_guarded_sent_reads_the_writes():
    clause = "when out is V: sent.to == in0.to"
    writes = [{"to": "a"}, {"to": "b"}]
    assert not _holds(clause, {}, inputs=({"to": "a"},), sent=writes, variant="V")
    assert _holds(clause, {}, inputs=({"to": "a"},), sent=writes, variant="W")


def test_an_each_over_sent_reads_every_write_s_list():
    clause = "each sent.to: it in in0.to"
    inputs = ({"to": ["a", "b"]},)
    assert _holds(clause, {}, inputs=inputs, sent=[{"to": ["a"]}, {"to": []}])
    assert not _holds(clause, {}, inputs=inputs, sent=[{"to": ["a"]}, {"to": ["c"]}])
    assert _holds(clause, {}, inputs=inputs, sent=[])


@pytest.mark.parametrize("items", [None, "ab", 3, {"a": 1}])
def test_what_is_not_a_list_fails_an_each_and_never_passes_as_empty(items):
    assert not _holds("each out.items: it.x == 1", {"items": items})
    assert not _holds("each out.items: it.x == 1", {})
    assert not _holds("each out.items: it in in0.items", {"items": [1]}, inputs=({"items": items},))


def test_an_element_that_is_null_is_in_no_list():
    assert not _holds("each out.i: it in in0.i", {"i": [None]}, inputs=({"i": [None]},))


# Each is wrong in one way only, so that its own refusal is what catches it.
ONE_FAULT = [
    ("when in0 is Urgent: text == 'a'", "output's variant only", "output's variant"),
    ("when out is V: when out is W: text == 'a'", "another guard", "guard inside a guard"),
    ("each out.a: each out.b: it.x >= 0", "no other `each`", "nests"),
    ("each out.a: when out is V: it.x >= 0", "holds no guard", "nests"),
    ("each in0.a: it.x >= 0", "a list on the output", "a list on the output"),
]


@pytest.mark.parametrize("clause, parser, validator", ONE_FAULT)
def test_each_refusal_is_its_own(clause, parser, validator):
    with pytest.raises(ContractError, match=parser):
        contracts.parse(clause)
    assert validator in (_contract_syntax_error({"ensures": [clause]}) or "")


REFUSED = [
    "when in0 is Urgent: out.priority == 1",
    "when out.kind is V: text == 'a'",
    "when out is V: when out is W: text == 'a'",
    "each out.groups: each it.items: it.score >= 0",
    "each out.items: when out is V: it.score >= 0",
    "each in0.items: it.score >= 0",
    "each sent: it.to == in0.to",
    "each out.items: out.a == in0.a",
    "each out.items: score >= 0",
    "each out.items: it.to == sent.to",
    "each out.items: it.a == it.b",
    "each out.items: it.a >= in0.a",
    "each out.items: it.a in in0.items",
    "each out.items: it in out.others",
    "each out.items: len(it) == len(in0.items)",
    "len(out.items) == len(in0.items)",
    "len(items) == len(in0.items)",
    "it.score >= 0",
    "out.a == it.a",
    "it in in0.items",
    "when out is V:",
    "each out.items:",
    "when out is V text == 'a'",
]


@pytest.mark.parametrize("clause", REFUSED)
def test_what_stays_out_is_refused_by_both_parsers(clause):
    with pytest.raises(ContractError):
        contracts.parse(clause)
    assert _contract_syntax_error({"ensures": [clause]}) is not None


@pytest.mark.parametrize(
    "clause", ["when out is V: text == 'a'", "each out.items: it in in0.items",
               "when out is V: sent.a == in0.a"]
)  # fmt: skip
def test_a_precondition_and_a_selector_take_neither(clause):
    with pytest.raises(ContractError, match="sees only the inputs"):
        contracts.parse_all([clause], what="requires")
    assert "sees only the inputs" in (_contract_syntax_error({"requires": [clause]}) or "")
    with pytest.raises(ContractError, match="guard or `each`"):
        contracts.parse_all([clause], what="where")


@pytest.mark.parametrize(
    "clause", ["note == 'when out is V: x'", "note == 'each it in in0'", "when == 'a: b'",
               "each in ['a: b']", "note != 'a == it.b'", "item == 1", "iter.it == 1", "note in ['x == it.a']",
               "note == 'x' == it.a'"]
)  # fmt: skip
def test_the_new_words_are_still_plain_text_and_plain_fields(clause):
    p = contracts.parse(clause)
    assert not p.relational and p.guard is None and p.each is None
    assert _contract_syntax_error({"ensures": [clause]}) is None


def test_a_guard_on_a_variant_the_output_lacks_fails_validation():
    clause = "when out is Refused: out.text == in0.text"
    errors = validate_graph_dicts([_graph(SUM, [clause])])
    assert any("guards on the variant 'Refused'" in e for e in errors), errors
    assert any("does not declare" in e for e in validate_graph_dicts([_graph("Posted", [clause])]))
    assert not validate_graph_dicts([_graph(SUM, GUARD)])


# ── Generated values, against an independent reading (2.5) ──────────

_VALUES = [None, True, False, 0, 1, 1.0, -1, "", "a", "b"]


def _oracle_eq(a, b) -> bool:
    if a is None or b is None or isinstance(a, bool) != isinstance(b, bool):
        return False
    return a == b


def test_the_forms_agree_with_a_plain_reading_of_them_on_generated_values():
    rng = random.Random(20261225)
    seen = {"guard": set(), "each": set(), "member": set(), "sent": set()}
    for _ in range(4000):
        xs = [rng.choice(_VALUES) for _ in range(rng.randrange(4))]
        ys = [rng.choice(_VALUES) for _ in range(rng.randrange(4))]
        a, b, tag = rng.choice(_VALUES), rng.choice(_VALUES), rng.choice(["V", "W"])
        n = rng.randrange(-1, 2)
        out = {"a": a, "xs": xs, "rs": [{"k": x} for x in xs]}
        kw = {"inputs": ({"b": b, "ys": ys},), "variant": tag}
        want = {
            "guard": tag != "V" or _oracle_eq(a, b),
            "each": all(isinstance(x, int | float) and x >= n for x in xs),
            "member": all(any(_oracle_eq(x, y) for y in ys) for x in xs),
            "sent": all(_oracle_eq(x, b) for x in xs),
        }
        got = {
            "guard": _holds("when out is V: out.a == in0.b", out, **kw),
            "each": _holds(f"each out.rs: it.k >= {n}", out, **kw),
            "member": _holds("each out.xs: it in in0.ys", out, **kw),
            "sent": _holds("each sent.xs: it == in0.b", {}, sent=[{"xs": xs}], **kw),
        }
        assert got == want, (out, kw)
        for k, v in got.items():
            seen[k].add(v)
    assert all(v == {True, False} for v in seen.values()), seen


def _clause(rng: random.Random) -> str:
    """A clause from the grammar's pieces, most of them wrong in some way."""
    side = lambda: rng.choice(["out", "sent", "in0", "in1", "it", "text", "x"])  # noqa: E731
    path = lambda: side() + rng.choice(["", ".a", ".a.b"])  # noqa: E731
    atom = rng.choice([
        lambda: f"{path()} {rng.choice(['==', '>=', '!='])} " + rng.choice([path(), "1", "'it.a: b'"]),
        lambda: f"{path()} in " + rng.choice([path(), "['a', 'b']"]),
        lambda: f"len({path()}) <= 3",
        lambda: f"present({path()})",
    ])()  # fmt: skip
    for _ in range(rng.randrange(3)):
        atom = rng.choice([f"when out is V: {atom}", f"when {path()} is V: {atom}",
                           f"each {path()}: {atom}"])  # fmt: skip
    return atom


def test_the_validator_s_mirror_agrees_with_the_runtime_s_parser():
    rng = random.Random(7)
    verdicts = {True: 0, False: 0}
    for _ in range(20_000):
        clause, key = _clause(rng), rng.choice(["requires", "ensures"])
        try:
            contracts.parse_all([clause], what=key)
            parses = True
        except ContractError:
            parses = False
        error = _contract_syntax_error({key: [clause]})
        # The mirror does not read literals (`a == b`), as it never has: there it may accept
        # what the runtime refuses. It never refuses what the runtime accepts.
        if parses:
            assert error is None, (key, clause, error)
        elif error is None:
            with pytest.raises(ContractError, match="not a literal"):
                contracts.parse_all([clause], what=key)
        verdicts[parses] += 1
    assert min(verdicts.values()) > 1000, verdicts


def test_a_generator_and_a_statement_refuse_the_forms_by_name():
    from poc import statements

    for clause in ("when out is V: text == 'a'", "each out.items: it in in0.items"):
        with pytest.raises(ContractError, match="generates no input"):
            contracts.strategy((contracts.parse(clause),), str)
        with pytest.raises(statements.StatementError, match="no tree form for a guard"):
            statements._atom(clause, side="out", join=False)


# ── The invariants, over everything there is (task 5.4) ─────────────

WRITES = [
    (kind, op, fields)
    for kind, ops in type_parser.WRITE_OPERATIONS.items()
    for op, fields in ops.items()
]
JUNK = [None, "", "x", "y", 0, -1, 2.5, True, [], ["x"], [None], {"a": 1}, [{"score": -1}]]


def _junk(rng, *fields) -> dict:
    return {f: rng.choice(JUNK) for f in fields if rng.random() < 0.8}


@pytest.mark.parametrize("form", ["{s} == in0.v", "each {s}: it in in0.v", "each {s}: it == in0.v"])
def test_sent_asks_a_write_only_what_its_operation_declares(form):
    """For each argument of each writer's operation, writes of operations that do not have
    it change no verdict, whatever they carry; and one that has it is asked."""
    rng = random.Random(1)
    asked = 0
    for kind, op, fields in WRITES:
        for f in fields:
            clause = form.format(s=f"sent.{f}")
            others = [w for w in WRITES if f not in w[2]]
            for v in ("x", ["x"], None):
                inputs = ({"v": v},)
                for own in ("x", ["x"], [], "no"):
                    mine = contracts.Write({f: own}, fields)
                    strays = [contracts.Write(_junk(rng, f, *w), w)
                              for _, _, w in rng.sample(others, 3)]  # fmt: skip
                    alone = _holds(clause, {}, inputs=inputs, sent=[mine])
                    assert _holds(clause, {}, inputs=inputs, sent=[*strays, mine]) == alone
                    assert _holds(clause, {}, inputs=inputs, sent=strays), (kind, op, f)
                    asked += not alone
    assert asked > len(WRITES)


@pytest.mark.parametrize("inner", [
    "a == 1", "a != 'x'", "a >= 0", "a in ['x']", "present(a)", "len(a) <= 0",
    "out.a == in0.a", "sent.body == in0.a", "each out.a: it.score >= 0", "each out.a: it in in0.a",
    "each sent.body: it in in0.a",
])  # fmt: skip
def test_a_guarded_atom_never_fires_off_its_variant(inner):
    rng = random.Random(2)
    clause, fired = f"when out is V: {inner}", 0
    for _ in range(300):
        out, inputs = _junk(rng, "a"), (_junk(rng, "a"),)
        sent = [contracts.Write(_junk(rng, "body"), ("recipient", "body"))]
        assert _holds(clause, out, inputs=inputs, sent=sent, variant=rng.choice(["W", "v", "VV"]))
        fired += not _holds(clause, out, inputs=inputs, sent=sent, variant="V")
    assert 0 < fired < 300  # on its variant it can do either
