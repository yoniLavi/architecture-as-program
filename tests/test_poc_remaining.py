"""A graph that asks for remaining types, run (say-which-code-to-read, task 2.5; design D10)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from graph_obligations import shapes_of

from poc.contracts import ContractViolation
from poc.crossing import BoundaryError
from poc.graph import TIER_CONTRACT, assemble, reading
from poc.handles import World
from poc.llm import StubLLM
from poc.remaining import Excess, Left, plan_of
from poc.runtime import ExecutionError, execute
from poc.sandbox.host import available
from poc.values import DeliveryConfirmation

SHAPES = shapes_of(
    {
        "enums": {"Mood": ["very_glad", "cross"]},
        "records": {
            "Note": {"text": "String", "mood": "Mood", "tags": "List<String>", "by": "Person"},
            "Person": {"name": "String", "age": "Int"},
            "Ticket": {"ticket_id": "String", "note": "Note"},
            "Report": {
                "ticket_id": "String",
                "mood": "Mood",
                "seen": "Bool",
                "people": "List<Person>",
                "note": "Note",
            },
        },
        "texts": {},
    }
)
QUEUE = "EventEmitter<'queue'>"
STORE = "StateHandle<'store', read-write>"
NOTE = {"text": "help", "mood": "cross", "tags": ["a", "b"], "by": {"name": "Ann", "age": 7}}
ONCE = "len(sent) == 1"
TICKET = ["out.note == in0", ONCE, 'each sent.emit: it.event == "{out.ticket_id}: {in0.text}"']


def _graph(output, ensures, grants=(), asks=True, **more) -> dict:
    node = {"name": "N", "inputs": ["Note", *grants], "output": output, "ensures": ensures, **more}
    nodes, edges = [node], []
    for role, variant in re.findall(r"(\w+): (\w+)", output):  # each variant has to go somewhere
        nodes.append({"name": f"To{role}", "inputs": [variant], "output": variant,
                      "ensures": ["out == in0"]})  # fmt: skip
        edges.append({"from": f"N.{role}", "to": f"To{role}"})
    graph = {"name": "G", "parameters": ["Note", *grants], "capabilities": list(grants),
             "nodes": nodes, "data_edges": edges}  # fmt: skip
    return {**graph, "remaining_types": True} if asks else graph


class _Ran:
    def __init__(self, graph: dict, body=None, note=None) -> None:
        self.world, self.error, self.out, self.tier = World(), None, None, None
        self.end = ""
        with reading({"G": graph}, SHAPES):
            confined = [n["name"] for n in graph["nodes"] if "budget" in n]
            made = assemble(graph, backend=StubLLM(), world=self.world, sandbox=confined)
            plan = made.plans.get("N")
            records = plan.records if plan else None
            value = records.from_json({**NOTE, **(note or {})}, _type("Note")) if records else None
            try:
                done = execute(made, value, impls={"N": body} if body else {})
                [(self.end, self.out)] = done.terminals.items()
                self.tier = done.tiers["N"]
            except Exception as e:
                self.error = e
        self.sent = [h for h in made.handles.values()]


def _type(src):
    from type_parser import parse_type

    return parse_type(src)


def _events(ran: _Ran) -> list[str]:
    [queue] = [h for h in ran.sent if hasattr(h, "emitted")]
    return list(queue.emitted)


# ── What the code is asked for, and what the runtime does ─────────────


def test_a_field_that_is_passed_on_is_not_asked_for():
    ran = _Ran(_graph("Ticket", ["out.note == in0"]), lambda note: Left({"ticket_id": "T-1"}))
    assert ran.error is None
    assert (ran.out.ticket_id, ran.out.note.text, ran.out.note.by.age) == ("T-1", "help", 7)
    assert ran.out.note.tags == ("a", "b") and ran.out.note.mood.value == "cross"


def test_a_node_with_nothing_left_runs_with_no_code():
    ran = _Ran(
        _graph("Note", ["out == in0", ONCE, "each sent.emit: it.event == in0.text"], (QUEUE,))
    )
    assert ran.error is None and ran.tier == TIER_CONTRACT
    assert ran.out.text == "help" and _events(ran) == ["help"]


def test_a_stated_call_is_made_by_the_runtime_with_what_the_code_supplied():
    held = []

    def body(note, *handles):
        held.extend(handles)
        return Left({"ticket_id": "T-9"})

    ran = _Ran(_graph("Ticket", TICKET, (QUEUE,)), body)
    assert ran.error is None and held == [] and _events(ran) == ["T-9: help"]


@pytest.mark.parametrize(
    "left",
    [
        Left({}),
        Left({"ticket_id": "T", "note.text": "mine"}),
        Left({"ticket_id": "T"}, role="other"),
        DeliveryConfirmation("s", True),
        Left({"ticket_id": 7}),
    ],
)
def test_code_that_returns_something_else_is_refused_and_nothing_is_sent(left):
    ran = _Ran(_graph("Ticket", TICKET, (QUEUE,)), lambda note: left)
    assert isinstance(ran.error, Excess | ExecutionError | BoundaryError) and _events(ran) == []


def test_a_promise_about_what_is_left_is_checked_before_the_call_leaves():
    graph = _graph("Ticket", [*TICKET, "len(out.ticket_id) <= 4"], (QUEUE,))
    ran = _Ran(graph, lambda note: Left({"ticket_id": "T-12345"}))
    assert isinstance(ran.error, ContractViolation) and _events(ran) == []


def test_two_lines_that_ask_for_different_calls_send_nothing():
    lines = ["out == in0", ONCE, "each sent.emit: it.event == in0.text"]
    ran = _Ran(_graph("Note", [*lines, "each sent.emit: it.event == 'other'"], (QUEUE,)))
    assert isinstance(ran.error, ContractViolation) and _events(ran) == []


def test_a_call_that_is_left_open_stays_with_the_code_and_is_checked():
    lines = ["out == in0", "len(sent) <= 1", "each sent.emit: it.event == in0.text"]

    def body(event):
        def run(note, queue):
            queue.emit(event)
            return Left()

        return run

    right, wrong = (_Ran(_graph("Note", lines, (QUEUE,)), body(e)) for e in ("help", "mine"))
    assert right.error is None and _events(right) == ["help"]
    assert isinstance(wrong.error, ContractViolation) and _events(wrong) == []


def test_a_store_that_the_runtime_writes_can_still_be_read_and_not_written():
    puts = ["len(sent.put) == 1", "len(sent.delete) == 0", "each sent.put: it.key == in0.text",
            "each sent.put: it.value == out.ticket_id"]  # fmt: skip
    seen = {}

    def body(note, store):
        seen["had"], seen["can write"] = store.get("help"), hasattr(store, "put")
        return Left({"ticket_id": "T-3"})

    ran = _Ran(_graph("Ticket", ["out.note == in0", *puts], (STORE,)), body)
    assert ran.error is None and seen == {"had": None, "can write": False}
    assert ran.world.store("store").get("help") == "T-3"


SUM = "glad: Note | cross: Ticket"
APART = ["when out is glad: out == in0", "when out is cross: out.note == in0",
         "when out is glad: in0.mood == 'very_glad'",
         "when out is cross: in0.mood == 'cross'"]  # fmt: skip


def test_the_variant_follows_from_the_input_where_the_contract_says_so():
    def body(role):
        return lambda note: Left({"ticket_id": "T"} if role == "cross" else {}, role)

    ran = _Ran(_graph(SUM, APART), body("cross"))
    assert ran.error is None and ran.end == "Tocross" and ran.out.ticket_id == "T"
    assert isinstance(_Ran(_graph(SUM, APART), body("glad")).error, Excess)
    glad = _Ran(_graph(SUM, APART), body("glad"), {"mood": "very_glad"})
    assert glad.error is None and glad.end == "Toglad"


# ── A graph that does not ask ─────────────────────────────────────────


def test_a_graph_that_does_not_ask_has_no_plans_and_neither_has_a_node_that_is_left_all():
    with reading({}, SHAPES):
        for graph in (_graph("Ticket", TICKET, (QUEUE,), asks=False), _graph("Ticket", [])):
            assert not assemble(graph, backend=StubLLM()).plans


# ── A component's interface ───────────────────────────────────────────


def _plan(output, ensures, grants=()):
    graph = _graph(output, ensures, grants)
    plan = plan_of(graph, graph["nodes"][0], SHAPES)
    assert plan is not None
    return plan


def _component(tmp_path: Path, plan, returns: str, imports: str = "", more: str = "") -> Path:
    """A component of a given interface, in the text format: what the gate reads is its type."""
    path = tmp_path / "c.wasm"
    path.write_text(f"""(component {imports}
      (core module $m (memory (export "m") 1)
        (func (export "a") (param i32 i32 i32 i32) (result i32) unreachable)
        (func (export "r") (param i32 i32) (result i32) unreachable))
      (core instance $i (instantiate $m)) {returns}
      (func $f (param "inputs" (list string)) (result (result $e (error string)))
        (canon lift (core func $i "r") (memory $i "m") (realloc (func $i "a"))))
      (export "run" (func $f)) {more})""")
    return path


ONE = '(type $t (record (field "ticket-id" string))) (export $e "remaining" (type $t))'
TWO = ONE.replace("string)))", 'string) (field "text" string)))', 1)
EMITS = '(import "aap:caps/event-emitter@0.1.0" (instance (export "emit" (func))))'


@pytest.mark.skipif(not available(), reason="needs wasmtime")
def test_a_component_that_returns_or_imports_more_is_refused_before_it_runs(tmp_path):
    plan = _plan("Ticket", TICKET, (QUEUE,))
    assert plan.gate(_component(tmp_path, plan, ONE)) == []
    plan.body(_component(tmp_path, plan, ONE))
    for returns, imports, says in ((TWO, "", "run"), (ONE, EMITS, "event-emitter")):
        with pytest.raises(Excess, match=says):
            plan.body(_component(tmp_path, plan, returns, imports))


def test_the_world_holds_what_is_left_and_no_more():
    world = _plan("Ticket", TICKET, (QUEUE,)).world()
    assert "record %remaining { %ticket-id: string }" in world and "import" not in world
    keeps = _plan("Ticket", TICKET[:1], (QUEUE,)).world()
    assert "import aap:caps/event-emitter@0.1.0;" in keeps


FIXTURE = Path(__file__).parent / "fixtures" / "remaining"
REPORT = _graph(
    "glad: Note | cross: Report",
    ["when out is glad: out == in0", "when out is cross: out.note == in0"],
)


def test_the_fixture_is_written_against_the_world_that_its_contract_leaves():
    plan = plan_of(REPORT, REPORT["nodes"][0], SHAPES)
    assert plan is not None and (FIXTURE / "world.wit").read_text() == plan.world()


@pytest.mark.skipif(not available(), reason="needs wasmtime")
def test_a_compiled_component_supplies_what_is_left_and_no_more():
    plan = plan_of(REPORT, REPORT["nodes"][0], SHAPES)
    assert plan is not None
    body = plan.body(FIXTURE / "node.wasm")
    cross = _Ran(REPORT, body)
    assert cross.error is None and cross.end == "Tocross"
    out = cross.out
    assert (out.ticket_id, out.mood.value, out.seen, out.note.text) == (
        "T-5",
        "very_glad",
        True,
        "help",
    )
    assert [(p.name, p.age) for p in out.people] == [("Zoë", -3)]
    glad = _Ran(REPORT, body, {"mood": "very_glad"})
    assert glad.error is None and glad.end == "Toglad" and glad.out.text == "help"
    assert isinstance(_Ran(REPORT, body, {"text": "give up"}).error, BoundaryError)
