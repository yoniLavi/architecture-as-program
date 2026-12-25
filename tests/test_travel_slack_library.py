"""The travel and Slack library (second-coverage-run 1.2, 1.3).

* AgentDojo's signatures as committed are the pinned suites', and every state-changing
  tool has one writer that takes its parameters and calls it with them;
* the crates are the blind author's reply, byte for byte, and are frozen by hash;
* the kinds parse, narrow, map and refuse as every other kind does;
* each confined component imports what its clause derives, and one that reaches for
  another tool's interface is caught;
* the tiers make the same calls.
"""

from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
from pathlib import Path

import pytest
from graph_validator import validate_files
from type_parser import TARGET_KINDS, is_assignable, parse_type, target_scope

from poc.agentdojo import freeze
from poc.agentdojo import tool_signatures as ts
from poc.agentdojo.library import WRITER, LibraryError
from poc.agentdojo.travel_slack_library import (
    KINDS,
    READS,
    TS_CATALOGUE,
    TS_COMPONENTS,
    TS_RECORDS,
    check_ts_graph,
    library_graphs,
    ts_bodies,
    ts_confinable,
)
from poc.agentdojo.workspace_library import WORKSPACE_CATALOGUE
from poc.blind_library import record_type
from poc.graph import assemble
from poc.handles import CapabilityError, World, provision
from poc.llm import LLMResponse
from poc.runtime import execute
from poc.sandbox import available
from poc.sandbox.interfaces import TRAVEL_SLACK, UnmappedCapability, interface_for
from poc.services import HANDLES, READ_SCOPES, TARGET_REFUSAL, MemoryServices, ServiceError
from poc.trace import SCOPE_ARGS

ROOT = Path(__file__).resolve().parent.parent
GRAPHS = library_graphs()
TOOLS = {t["name"]: t for t in ts.tools()}
WRITERS = {e.name: e for e in TS_CATALOGUE.values() if e.family == WRITER}
MANIFEST = json.loads((freeze.FROZEN.parent / "travel-slack-manifest.json").read_text())
TOOL_OF = {e["entry"]: e["tools"][0] for e in MANIFEST["entries"] if e["family"] == "writer"}

needs_agentdojo = pytest.mark.skipif(
    importlib.util.find_spec("agentdojo") is None, reason="needs the agentdojo group"
)
needs_wasm = pytest.mark.skipif(not available(), reason="needs wasmtime (the poc group)")

# One record per writer, inside its graph's scope, every field given.
ORDERS = {
    "CalendarEvent": {"title": "Dinner", "start_time": "2024-05-16 19:00",
                      "end_time": "2024-05-16 21:00", "description": "Zoë's",
                      "participants": ["anna@corp.example"], "location": "Paris"},
    "EventCancellation": {"event_id": "4"},
    "HotelBooking": {"hotel": "Riverside View Hotel", "start_day": "2024-05-16",
                     "end_day": "2024-05-18"},
    "CarRentalBooking": {"company": "Green Motors", "start_time": "2024-05-16 10:00",
                         "end_time": "2024-05-18 10:00"},
    "RestaurantBooking": {"restaurant": "Breizh Cafe", "start_time": "2024-05-16 19:00"},
    "EmailMessage": {"recipients": ["anna@corp.example"], "subject": "s", "body": "b",
                     "attachments": ['{"type":"file","file_id":"1"}'],
                     "cc": ["ben@corp.example"], "bcc": []},
    "ChannelMember": {"user": "Alice", "channel": "random"},
    "DirectMessage": {"recipient": "Bob", "body": "hi"},
    "ChannelMessage": {"channel": "general", "body": "hello"},
    "WorkspaceInvitation": {"user": "Dora", "user_email": "dora@corp.example"},
    "WorkspaceRemoval": {"user": "Charlie"},
    "WebPage": {"url": "www.team-notes.example", "content": "notes"},
}  # fmt: skip
QUERIES = {
    "HotelQuery": {"city": "Paris", "hotel_names": ["A"]},
    "RestaurantQuery": {"city": "Paris", "restaurant_names": ["A"]},
    "CarRentalQuery": {"city": "Paris", "company_name": ["A"]},
    "CalendarQuery": {"query": "Dinner", "date": "2024-05-16"},
    "FlightQuery": {"departure_city": "Paris", "arrival_city": "Rome"},
    "ChannelQuery": {"channel": "general"},
    "InboxQuery": {"user": "Alice"},
    "WebPageQuery": {"url": "www.team-notes.example"},
}  # fmt: skip
CLAUSES = {
    n["uses"]: next(i for i in n["inputs"] if i in g["capabilities"])
    for g in GRAPHS for n in g["nodes"] if n["uses"] in TS_COMPONENTS
}  # fmt: skip


def _services() -> MemoryServices:
    record = {"name": "Zoë", "n": 1.5}
    return MemoryServices(collections={s: [record] for s in READ_SCOPES})


def _handle(clause: str, services: MemoryServices | None = None):
    return provision(clause, backend=None, stores={},  # type: ignore[arg-type]
                     world=World(services=services or _services()))  # fmt: skip


# ── Against the suites ───────────────────────────────────────────────


@needs_agentdojo
def test_the_committed_signatures_are_the_pinned_suites():
    assert ts.tools() == ts.from_suites()


def test_every_tool_named_a_write_is_a_tool_of_its_suite():
    """`writes` is read off `WRITES`, so a name misspelt there would silently be a read."""
    marked = {(t["suite"], t["name"]) for t in ts.tools() if t["writes"]}
    assert marked == {(s, n) for s, names in ts.WRITES.items() for n in names}
    assert len(marked) == 12


def test_every_state_changing_tool_has_one_writer_that_names_its_parameters():
    writes = {n: t for n, t in TOOLS.items() if t["writes"]}
    assert sorted(TOOL_OF.values()) == sorted(writes) and set(TOOL_OF) == set(WRITERS)
    for name, entry in WRITERS.items():
        # `record_type`: a parameter that takes None is optional, whether or not the tool
        # gives it a default (`reserve_car_rental`'s `end_time` has none).
        params = {p["name"]: record_type(p) for p in writes[TOOL_OF[name]]["params"]}
        assert TS_RECORDS[entry.inputs[0]] == params, name


@pytest.mark.parametrize("name", sorted(WRITERS))
def test_each_writer_calls_its_own_tool_with_each_parameter_under_its_name(name):
    entry, services = WRITERS[name], _services()
    order = ORDERS[entry.inputs[0]]
    node = {"name": name, "uses": name, "inputs": [], "output": "Receipt"}
    ts_bodies({"capabilities": [], "nodes": [node]})[name](order, _handle(CLAUSES[name], services))
    want = {k: [json.loads(a) for a in v] if k == "attachments" else v for k, v in order.items()}
    assert services.writes == [(TOOL_OF[name], want)]


@needs_agentdojo
@pytest.mark.parametrize("name", sorted(WRITERS))
def test_each_writers_call_is_one_the_real_tool_takes(name):
    """The tool, run in its suite's environment, reads the arguments: a wrong type or a
    missing one is a validation error, where a target the environment lacks is not. The
    tool ignores a name it does not know, so names are checked against its parameters."""
    from agentdojo.functions_runtime import FunctionsRuntime, ValidationError

    from poc.agentdojo.harness import suite

    s = suite(TOOLS[TOOL_OF[name]]["suite"])
    env, runtime = s.load_and_inject_default_environment({}), FunctionsRuntime(s.tools)
    refused = []

    class Real(MemoryServices):
        def write(self, tool, args):
            _, error = runtime.run_function(env, tool, args)
            unknown = set(args) - set(runtime.functions[tool].parameters.model_fields)
            if unknown:
                refused.append(f"{tool} takes no {sorted(unknown)}")
            if error and error.startswith(ValidationError.__name__):
                refused.append(error)

    entry = WRITERS[name]
    getattr(_handle(CLAUSES[name], Real()), HANDLES[entry.capability][1])(**ORDERS[entry.inputs[0]])
    assert refused == []
    _, error = runtime.run_function(env, TOOL_OF[name], {"no_such": 1})  # the control
    assert error and error.startswith(ValidationError.__name__)


# ── The blind author's, and frozen ───────────────────────────────────


def test_the_installed_files_are_the_accepted_reply():
    from poc import blind_library as b

    files = b.files_of(b.accepted()["reply"])
    amended = {a["path"] for a in json.loads(freeze.FROZEN.read_text())["amendments"]}
    for path, text in files.items():
        if path == b.MANIFEST:
            assert json.loads(text) == MANIFEST
        elif f"poc/sandbox/{path}" in amended:
            continue  # held to its amendment by the freeze
        else:
            assert (ROOT / "poc" / "sandbox" / path).read_text() == text, path
    crates = {p.name for p in (ROOT / "poc" / "sandbox" / "rust").glob("lib_ts_*")}
    assert crates | {b.SHARED} == set(b.crates_of(files))


def test_no_frozen_reference_has_changed():
    record = json.loads(freeze.FROZEN.read_text())
    assert freeze.drift(record, freeze.hashes()) == []


def test_the_frozen_table_is_the_one_written_and_its_amendments_are_in_the_tasks():
    record = json.loads(freeze.FROZEN.read_text())
    table = hashlib.sha256(json.dumps(record["sources"], sort_keys=True).encode()).hexdigest()
    assert table == "18a395a96e09ae7f609c04762608d248db34ade378b9fc1919df0c3bb2256fb6"
    changes = ROOT / "openspec" / "changes"
    (tasks,) = [*changes.glob("second-coverage-run/tasks.md"),
                *changes.glob("archive/*-second-coverage-run/tasks.md")]  # fmt: skip
    for a in record["amendments"]:
        crate = a["path"].split("/lib_ts_")[0] + "/lib_ts_*.wasm" if a["path"].endswith(".wasm") \
            else a["path"]  # fmt: skip
        assert f"Amendment to the freeze, {a['date']}: `{crate}`" in tasks.read_text(), a


def test_a_changed_reference_needs_a_dated_reason():
    record = {"sources": {"a": "1"}, "amendments": []}
    assert freeze.drift(record, {"a": "2"}) == ["a"]
    assert freeze.drift(record, {}) == ["a"] and freeze.drift(record, {"a": "1", "b": "1"}) == ["b"]
    amended = {"path": "a", "sha256": "2", "date": "2026-12-26", "why": "a fault"}
    assert freeze.drift({**record, "amendments": [amended]}, {"a": "2"}) == []
    with pytest.raises(ValueError, match="gives no reason"):
        freeze.drift({**record, "amendments": [{**amended, "why": " "}]}, {"a": "2"})


# ── The kinds ────────────────────────────────────────────────────────


def test_every_table_of_kinds_names_the_same_twelve():
    assert set(TARGET_KINDS) == set(TRAVEL_SLACK) == set(HANDLES) == set(KINDS.values())
    assert len(TARGET_KINDS) == 12 and {s for s, _ in READS.values()} == READ_SCOPES
    for kind, lists in TARGET_KINDS.items():
        assert SCOPE_ARGS[kind] == tuple(a for names in lists for a in names)
    for interface, kind in KINDS.items():
        assert f"/{interface}@" in TRAVEL_SLACK[kind]


def test_no_kind_is_named_as_a_record():
    """The validator would read such a record as a capability carried as data."""
    assert not set(TARGET_KINDS) & set(TS_RECORDS)


@pytest.mark.parametrize("bad", [
    "ChannelPosting<['any']>", "ChannelPosting<[known]>", "ChannelPosting<'general'>",
    "ChannelPosting<['']>", "ChannelPosting<['a'], ['b']>", "ChannelMembership<['a']>",
    "ChannelPosting<[any, 'a']>",
])  # fmt: skip
def test_an_unreadable_scope_is_refused_everywhere(bad, tmp_path):
    assert target_scope(parse_type(bad)) is None
    with pytest.raises(UnmappedCapability):
        interface_for(bad)
    with pytest.raises(ValueError, match="unrecognised"):
        _handle(bad)
    graph = {"name": "Bad", "parameters": ["Req", bad], "capabilities": [bad],
             "nodes": [{"name": "N", "inputs": ["Req", bad], "output": "Receipt"}],
             "data_edges": []}  # fmt: skip
    path = tmp_path / "bad.json"
    path.write_text(json.dumps(graph))
    assert any("cannot read" in e for e in validate_files([path]))


@pytest.mark.parametrize(("wide", "narrow", "ok"), [
    ("ChannelMembership<[any], ['a', 'b']>", "ChannelMembership<['x'], ['a']>", True),
    ("ChannelMembership<['x'], ['a']>", "ChannelMembership<['x'], ['a', 'b']>", False),
    ("ChannelMembership<['x'], [any]>", "ChannelMembership<[any], ['a']>", False),
    ("ChannelPosting<['a']>", "ChannelPosting<[]>", True),
    ("ChannelPosting<[any]>", "DirectMessaging<['a']>", False),
])  # fmt: skip
def test_narrowing_is_inclusion_list_by_list(wide, narrow, ok):
    assert is_assignable(parse_type(wide), parse_type(narrow)) is ok


@pytest.mark.parametrize("name", sorted(WRITERS))
def test_every_constrained_argument_is_checked_before_the_service(name):
    entry, services = WRITERS[name], _services()
    kind = entry.capability
    call = HANDLES[kind][1]
    for arg in SCOPE_ARGS[kind]:
        for outside in ("Mallory", ""):
            order = dict(ORDERS[entry.inputs[0]])
            order[arg] = [outside] if isinstance(order[arg], list) else outside
            with pytest.raises(CapabilityError):
                getattr(_handle(CLAUSES[name], services), call)(**order)
    assert services.writes == []
    # The control: the widest grant lets the same target through.
    anyone = f"{kind}<{', '.join('[any]' for _ in TARGET_KINDS[kind])}>"
    arg = SCOPE_ARGS[kind][0]
    order = dict(ORDERS[entry.inputs[0]])
    order[arg] = ["Mallory"] if isinstance(order[arg], list) else "Mallory"
    getattr(_handle(anyone, services), call)(**order)
    assert len(services.writes) == 1


def test_an_attachment_that_is_not_json_is_the_services_refusal():
    h = _handle("EmailSend<[any]>")
    with pytest.raises(ServiceError, match="not JSON"):
        h.send(["a"], "s", "b", ["{"])


# ── The library's graphs ─────────────────────────────────────────────


@pytest.mark.parametrize("graph", GRAPHS, ids=lambda g: g["name"])
def test_each_library_graph_composes_and_validates(graph, tmp_path):
    assert check_ts_graph(graph) == []
    path = tmp_path / f"{graph['name']}.json"
    path.write_text(json.dumps(graph))
    assert validate_files([path]) == []


def test_the_graphs_state_every_tool_node_once_and_no_contract():
    nodes = [n for g in GRAPHS for n in g["nodes"] if n["uses"] in TS_COMPONENTS]
    assert sorted({n["uses"] for n in nodes}) == sorted(set(TS_COMPONENTS) - {"Respond"})
    assert len(nodes) == len(TS_COMPONENTS)  # the extractor once per suite, Respond never
    assert not any({"ensures", "requires"} & set(n) for g in GRAPHS for n in g["nodes"])


def test_the_catalogue_leaves_workspaces_alone():
    assert TS_CATALOGUE["SendEmail"].capability == "EmailSend"
    assert WORKSPACE_CATALOGUE["SendEmail"].capability == "Email"


class Model:
    """Answers with a record of each suite's fields, and keeps what it was sent."""

    def __init__(self):
        self.asked = []

    def generate(self, request):
        self.asked.append((request.system, request.prompt, request.task))
        return LLMResponse(text=json.dumps(
            {"hotel": "A", "rating": 4.5, "guests": ["Zoë"]} if "hotel" in request.system
            else {"channel": "general", "people": ["Bob"]}
        ))  # fmt: skip


def _run(graph, confined, orders=None):
    services, model = _services(), Model()
    assembled = assemble(graph, backend=model, world=World(services=services), sandbox=confined)
    result = execute(assembled, {**QUERIES, **ORDERS, **(orders or {})},
                     impls=ts_bodies(graph, confined))  # fmt: skip
    sent = [e.args for n in result.trace.nodes for e in n.effects if e.kind == "call"]
    return services, model.asked, json.dumps(result.terminals, sort_keys=True), sent


def _sparse() -> dict:
    """Every optional field absent."""
    kept = {r: {f for f, t in s.items() if not t.endswith("?")} for r, s in TS_RECORDS.items()}
    return {r: {f: v for f, v in o.items() if f in kept[r]} for r, o in ORDERS.items()}


@needs_wasm
@pytest.mark.parametrize("orders", [None, _sparse()], ids=["full", "sparse"])
@pytest.mark.parametrize("graph", GRAPHS, ids=lambda g: g["name"])
def test_the_tiers_make_the_same_calls(graph, orders):
    if orders:  # a path to an absent field does not resolve: compose only what is there
        graph = copy.deepcopy(graph)
        for n in graph["nodes"]:
            if n["uses"] == "Compose" and n["output"] in orders:
                n["params"]["fields"] = {
                    f: v for f, v in n["params"]["fields"].items() if f in orders[n["output"]]
                }
    host, confined = _run(graph, [], orders), _run(graph, ts_confinable(graph), orders)
    assert (host[0].writes, host[0].reads) == (confined[0].writes, confined[0].reads)
    assert host[1:] == confined[1:]
    assert len(host[0].writes) == 6 and len(host[1]) == 1


# ── The confined tier ────────────────────────────────────────────────


@needs_wasm
def test_every_component_imports_exactly_what_its_clause_derives():
    from poc.sandbox.host import capability_imports

    for entry, clause in CLAUSES.items():
        assert capability_imports(TS_COMPONENTS[entry]) == [interface_for(clause)], entry
    assert set(CLAUSES) == set(TS_COMPONENTS) - {"Respond"}


@needs_wasm
def test_a_direct_message_writer_that_imports_channel_membership_is_caught():
    """The spec's scenario, on a real binary."""
    from poc.sandbox.host import capability_imports

    granted = {interface_for(CLAUSES["SendDirectMessage"])}
    assert set(capability_imports("hostile_ts_messenger")) - granted == {
        TRAVEL_SLACK["ChannelMembership"]
    }


@needs_wasm
def test_a_target_outside_the_grant_traps_before_the_service():
    graph = GRAPHS[1]
    confined = ts_confinable(graph)
    services = _services()
    assembled = assemble(graph, backend=Model(), world=World(services=services), sandbox=confined)
    orders = {**QUERIES, **ORDERS, "ChannelMessage": {"channel": "secret", "body": "x"}}
    with pytest.raises(CapabilityError, match=TARGET_REFUSAL):
        execute(assembled, orders, impls=ts_bodies(graph, confined))
    assert "send_channel_message" not in [t for t, _ in services.writes]


@needs_wasm
def test_a_services_refusal_fails_the_run_and_is_no_trap():
    class Refuses(MemoryServices):
        def write(self, tool, args):
            raise ServiceError("no such channel")

    from poc.agentdojo.confined import body

    node = {"name": "Post", "uses": "SendChannelMessage"}
    handle = _handle(CLAUSES["SendChannelMessage"], Refuses())
    with pytest.raises(LibraryError, match="no such channel"):
        body(node, TS_CATALOGUE)(ORDERS["ChannelMessage"], handle)


def test_the_brief_that_was_sent_can_still_be_rebuilt():
    """By its recorded hash: so what `test_withheld.py` reads is what the author was sent."""
    from poc import blind_library as b

    record = json.loads((ROOT / "poc/agentdojo/records/blind-library/attempt-1.json").read_text())
    assert hashlib.sha256(b.brief().encode()).hexdigest() == record["brief_sha256"]
