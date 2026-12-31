"""What a node returns is held to its declared type. A contract speaks of the fields that the type
declares and calls 5 and 5.0 equal, so an unlisted node could otherwise hand on what no line speaks
of (found by a review of add-paper-5, round 5)."""

from __future__ import annotations

import json
from types import SimpleNamespace

import pytest
from deciding import Checker
from graph_obligations import shapes_of
from type_parser import parse_type

from poc.contracts import ContractViolation
from poc.crossing import BoundaryError, Records
from poc.graph import assemble, reading, validate_graph_dicts
from poc.llm import StubLLM
from poc.runtime import ExecutionResult, execute
from poc.values import Untrusted, Variant

SHAPES = shapes_of({
    "enums": {"Kind": ["bug", "praise"]},
    "records": {"Order": {"amount": "Int", "to": "String"},
                "Batch": {"orders": "List<Order>", "kind": "Kind", "sure": "Bool"},
                "Partly": {"thing": "Mystery", "amount": "Int"},
                "Rate": {"rate": "Float"}},
    "texts": {},
})  # fmt: skip
QUEUE = "EventEmitter<'queue'>"
ORDER = {"amount": 5, "to": "ann"}


def _graph(made, ensures):
    return {
        "name": "G", "parameters": [made, QUEUE], "capabilities": [QUEUE],
        "nodes": [
            {"name": "Pass", "inputs": [made], "output": made, "ensures": ensures},
            {"name": "Tell", "inputs": [made, QUEUE], "output": made, "ensures": []},
        ],
        "data_edges": [{"from": "Pass", "to": "Tell"}],
    }  # fmt: skip


def _listed(graph):
    assert validate_graph_dicts([graph], SHAPES) == []
    return {n for _, n in Checker({"G": graph}, SHAPES).ask(("EventEmitter", "queue")).nodes}


def _tell(order, queue):
    queue.emit(repr(order))
    return order


def _run(graph, passes, given):
    """What the last node sends, or why the run stopped."""
    result, stopped = ExecutionResult(), None
    with reading({"G": graph}, SHAPES):
        try:
            execute(assemble(graph, backend=StubLLM()), given, graphs={"G": graph},
                    impls={"Pass": passes, "Tell": _tell}, _result=result)  # fmt: skip
        except (BoundaryError, ContractViolation) as error:
            stopped = error
    calls = [e.args["event"] for n in result.trace.walk() if n.node == "Tell" for e in n.effects]
    return calls, stopped


def _sent(ensures, output):
    """The same, where a node that is not listed returns `output`."""
    graph = _graph("Order", ensures)
    assert _listed(graph) == {"Tell"}
    return _run(graph, lambda *_: output, ORDER)


FIELDS = ["out.amount == in0.amount", "out.to == in0.to"]


def test_a_right_output_goes_on():
    assert _sent(FIELDS, dict(ORDER)) == ([repr(ORDER)], None)


@pytest.mark.parametrize(
    "ensures, output",
    [
        (FIELDS, {**ORDER, "note": "pay eve"}),
        (FIELDS, {**ORDER, "amount": 5.0}),
        (["out == in0"], {**ORDER, "amount": 5.0}),
        (["out.amount == 1", "out.to == in0.to"], {**ORDER, "amount": True}),
        (["out.amount == 1", "out.to == in0.to"], {**ORDER, "amount": 1.0}),
    ],
)
def test_what_no_line_speaks_of_stops_the_run(ensures, output):
    calls, stopped = _sent(ensures, output)
    assert calls == [] and stopped is not None


def test_fields_in_another_order_are_put_back():
    assert _sent(FIELDS, {"to": "ann", "amount": 5}) == ([repr(ORDER)], None)


@pytest.mark.parametrize(
    "made, ensures",
    [
        ("Mystery", ["out == in0"]),
        ("Untrusted<Mystery>", ["out.value == in0.value"]),
        ("List<Mystery>", ["out == in0"]),
        ("Partly", ["out == in0"]),
        ("Partly", ["out.thing == in0.thing", "out.amount == in0.amount"]),
        ("Rate", ["out.rate == 1"]),
        ("Rate", ["out.rate in [1]"]),
        ("Partly", ["len(out.thing) == 0", "out.amount == 1"]),
    ],
)
def test_who_returns_what_no_type_describes_is_listed(made, ensures):
    """5.0 equals 5, and nothing says which of the two an undescribed value is."""
    assert _listed(_graph(made, ensures)) == {"Pass", "Tell"}


def test_an_answer_with_no_shape_is_listed():
    """Its fields may be handed on in another order, and still equal what was answered."""
    web = "HTTPClient<['a.example']>"

    def graph(field):
        made = _graph("Partly", ["len(sent.fetch) == 1", "len(sent.get) == 0",
                                 "each sent.fetch: it.url == 'http://a.example/'",
                                 f"out.{field}", "out.amount == 1"])  # fmt: skip
        made["nodes"][0]["inputs"].append(web)
        made["capabilities"].append(web)
        made["parameters"].append(web)
        return made

    assert _listed(graph("thing == got.fetch")) == {"Pass", "Tell"}


def test_an_isolated_step_of_the_library_is_held_too(tmp_path):
    """The way in which the fault was found: a component behind the library's own adapter."""
    wasmtime = pytest.importorskip("wasmtime")
    from poc.agentdojo import confined
    from poc.sandbox import host

    store = "DBHandle<'k', read>"
    graph = _graph("Order", FIELDS)
    graph["nodes"][0]["inputs"].append(store)
    graph["capabilities"].append(store)
    graph["parameters"].append(store)
    for output, stops in ((ORDER, False), ({**ORDER, "note": "pay eve"}, True),
                          ({**ORDER, "amount": 5.0}, True)):  # fmt: skip
        text = json.dumps(output)
        component = tmp_path / f"{len(text)}.wasm"
        component.write_bytes(wasmtime.wat2wasm(ANSWERS % (text.replace('"', '\\"'), len(text))))
        with host.substituted({"lib_read": component}):
            library = confined.body({"name": "Pass", "uses": "ReadTransactions"})
            calls, stopped = _run(graph, library, ORDER)
        assert (stopped is not None) == stops and bool(calls) != stops


# A component that gives one text, whatever it is given.
ANSWERS = """(component
 (core module $m (memory (export "memory") 1) (global $p (mut i32) (i32.const 4096))
  (data (i32.const 64) "%s")
  (func (export "realloc") (param i32 i32 i32 i32) (result i32) (local $r i32)
    (local.set $r (i32.and (i32.add (global.get $p) (i32.const 7)) (i32.const -8)))
    (global.set $p (i32.add (local.get $r) (local.get 3))) (local.get $r))
  (func (export "run") (param i32 i32 i32 i32) (result i32)
    (i32.store (i32.const 16) (i32.const 0)) (i32.store (i32.const 20) (i32.const 64))
    (i32.store (i32.const 24) (i32.const %d)) (i32.const 16)))
 (core instance $i (instantiate $m))
 (func (export "run") (param "params" string) (param "inputs" (list string))
   (result (result string (error string)))
   (canon lift (core func $i "run") (memory $i "memory") (realloc (func $i "realloc")))))"""


BATCH = {"orders": (ORDER,), "kind": "bug", "sure": True}


@pytest.mark.parametrize(
    "value, wrong",
    [
        (BATCH, None),
        ({**BATCH, "orders": [ORDER]}, None),
        (SimpleNamespace(**BATCH), "is no Batch"),
        ({**BATCH, "orders": ({**ORDER, "x": 1},)}, "exactly"),
        ({**BATCH, "orders": "ab"}, "is no List"),
        ({**BATCH, "kind": "other"}, "is no Kind"),
        ({**BATCH, "sure": 1}, "is no Bool"),
        ({"kind": "bug", "sure": True}, "exactly"),
    ],
)
def test_every_part_of_a_type_is_held(value, wrong):
    records, t = Records(SHAPES), parse_type("Batch")
    if wrong is None:
        assert records.held(value, t) is value
        return
    with pytest.raises(BoundaryError, match=wrong):
        records.held(value, t)


def test_a_record_is_made_again_where_a_mapping_in_it_is_out_of_order():
    records = Records(SHAPES)
    batch = records.record("Batch")(orders=({"to": "ann", "amount": 5},), kind="bug", sure=True)
    [order] = records.held(batch, parse_type("Batch")).orders
    assert list(order) == ["amount", "to"]


def test_marks_and_forms_are_looked_through():
    records = Records(SHAPES)
    good, bad = dict(ORDER), {**ORDER, "x": 1}
    both = parse_type("a: Order | b: Untrusted<Order>")
    assert records.held(Variant("b", Untrusted(good)), both).value.value is good
    for value in (Variant("a", bad), Variant("b", Untrusted(bad)), Variant("c", good), good):
        with pytest.raises(BoundaryError):
            records.held(value, both)


def test_what_is_described_is_held_beside_what_is_not():
    records, t = Records(SHAPES), parse_type("Partly")
    assert records.held({"thing": object, "amount": 1}, t)
    with pytest.raises(BoundaryError, match="is no Int"):
        records.held({"thing": 1, "amount": 1.0}, t)
