"""Workflows of others as graphs of ours (try-lists-on-others-systems, 2.1). Every workflow here is
ours: none that others made is in the repository."""

from __future__ import annotations

import deciding
import pytest
from graph_obligations import shapes_of

from poc.others.translate import MEMORY, refusals, translate
from poc.others.workflow import Computed, Path, Refused, expression, read, value

HOOK, SEND = (
    ("Hook", "webhook", {}),
    ("Send", "slack", {"operation": "post", "text": "={{ $json.a }}"}),
)


def _flow(*steps, edges, **flags):
    """`edges` as "A B", "A.1 B" for a second way out, "A B 1" for a second input."""
    nodes = [{"name": n, "type": f"n8n-nodes-base.{t}", "typeVersion": 3.4, "parameters": p,
              **flags.get(n, {})} for n, t, p in steps]  # fmt: skip
    joined: dict = {}
    for e in edges:
        a, b, *k = e.split()
        a, _, kind = a.partition(":")
        a, _, out = a.partition(".")
        outs = joined.setdefault(a, {}).setdefault(kind or "main", [])
        while len(outs) <= int(out or 0):
            outs.append([])
        outs[int(out or 0)].append({"node": b, "type": "main", "index": int(k[0]) if k else 0})
    return {"nodes": nodes, "connections": joined}


def _lists(flow, whole=False) -> dict[str, set[str]]:
    t = translate(read(flow), whole)
    assert refusals(t) == []
    checker = deciding.Checker({g["name"]: g for g in t.graphs}, shapes_of(t.records))
    return {to[1]: {t.steps[n] for _, n in checker.ask(to).nodes if n in t.counted}
            for to in checker.destinations() if to[1] != MEMORY}  # fmt: skip


def _set(name="Set", keeps=False, **fields):
    rows = [{"name": k, "value": v} for k, v in fields.items()]
    return name, "set", {"assignments": {"assignments": rows}, "includeOtherFields": keeps}


# ── Expressions ──


@pytest.mark.parametrize(
    "text, path",
    [
        ("$json.a.b", Path(None, ("a", "b"))),
        (" $json['a b'][0].c ", Path(None, ("a b", "0", "c"))),
        ("$json?.a?.b", Path(None, ("a", "b"))),
        ("$('A step').item.json.x", Path("A step", ("x",))),
        ('$node["A"].json["x"]', Path("A", ("x",))),
        ("$('A').first().json.x", Path("A", ("x",))),
        ("$('A').item.binary.data", Path("A", ("binary", "data"))),
        ("$json.a.trim()", Computed(frozenset())),
        ("$json.a.length", Computed(frozenset())),
        ("$json.a || 'x'", Computed(frozenset())),
        ("$json.a + $('B').item.json.c", Computed(frozenset({"B"}))),
        ("$now", Computed(frozenset())),
    ],
)
def test_an_expression_hands_a_value_on_or_computes(text, path):
    assert expression(text) == path


def test_only_a_text_that_begins_with_an_equals_sign_has_expressions():
    assert value("{{ $json.a }}") == ["{{ $json.a }}"]
    assert value("=to {{ $json.a }}!") == ["to ", Path(None, ("a",)), "!"]


# ── Values ──


@pytest.mark.parametrize(
    "middle, listed",
    [
        (_set(a="={{ $json.b }}"), set()),
        (_set(a="fixed"), set()),
        (_set(a="=It is {{ $json.b }}"), set()),
        (_set(a="={{ $json.b.trim() }}"), {"Set"}),
        (_set(other="={{ $json.b.trim() }}", a="x"), set()),  # what is computed is not sent
        (_set(b="x"), set()),  # `a` is not kept, so it is empty
        (_set(b="x", keeps=True), set()),
        (("Set", "code", {"jsCode": "return items"}), {"Set"}),
        (("Set", "noOp", {}), set()),
        (("Set", "wait", {"amount": 5}), set()),
        (("Set", "wait", {"resume": "webhook"}), {"Set"}),
        (("Set", "somethingNew", {}), {"Set"}),
    ],
)
def test_what_a_step_hands_on(middle, listed):
    assert _lists(_flow(HOOK, middle, SEND, edges=["Hook Set", "Set Send"]))["slack"] == listed


def test_a_value_from_a_step_that_is_named_leads_to_that_step_alone():
    send = ("Send", "slack", {"operation": "post", "text": "={{ $('One').item.json.a }}"})
    one, two = _set("One", a="={{ $json.b.trim() }}"), _set("Two", a="={{ $json.b.trim() }}")
    flow = _flow(HOOK, one, two, send, edges=["Hook One", "One Two", "Two Send"])
    assert _lists(flow)["slack"] == {"One"}


def test_a_step_that_computes_may_use_every_step_it_names():
    send = ("Send", "slack", {"operation": "post", "text": "={{ $('One').item.json.a + 1 }}"})
    one, two = _set("One", a="={{ $json.b.trim() }}"), _set("Two", a="x")
    flow = _flow(HOOK, one, two, send, edges=["Hook One", "One Two", "Two Send"])
    assert _lists(flow)["slack"] == {"One", "Send"}


def test_a_file_is_a_use_of_what_comes_in():
    make = ("Make", "editImage", {})
    for params, read_ in (({"inputDataFieldName": "data"}, {"Make"}), ({"text": "data"}, set())):
        send = ("Send", "slack", {"operation": "upload", **params})
        assert _lists(_flow(HOOK, make, send, edges=["Hook Make", "Make Send"]))["slack"] == read_


# ── Routes, and how many ──


def _if(left, kind, op, right=""):
    c = {"leftValue": left, "rightValue": right, "operator": {"type": kind, "operation": op}}
    return "If", "if", {"conditions": {"conditions": [c], "combinator": "and"}}


@pytest.mark.parametrize(
    "way, listed, whole",
    [
        (_if("={{ $json.ok }}", "boolean", "true"), set(), set()),
        (_if("={{ $json.b }}", "string", "equals", "x"), {"If"}, set()),
        (_if("={{ $json.b }}", "string", "contains", "x"), {"If"}, set()),
        (_if("={{ $json.b.length }}", "number", "gt", 3), {"If"}, {"If"}),
        (_if("={{ $json.b }}", "string", "equals", "={{ $json.c }}"), {"If"}, {"If"}),
    ],
)
def test_a_condition(way, listed, whole):
    flow = _flow(HOOK, way, SEND, edges=["Hook If", "If Send"])
    assert (_lists(flow)["slack"], _lists(flow, whole=True)["slack"]) == (listed, whole)


@pytest.mark.parametrize("kind", ["code", "splitOut", "limit", "aggregate"])
def test_a_step_that_may_give_none_decides_what_follows(kind):
    """Nothing it hands on is sent. Whether and how often anything is sent is still up to it."""
    send = ("Send", "slack", {"operation": "post", "text": "fixed"})
    flow = _flow(HOOK, ("Many", kind, {}), send, edges=["Hook Many", "Many Send"])
    assert _lists(flow)["slack"] == {"Many"}


def test_ways_that_exclude_each_other_may_meet_and_streams_may_not():
    a, b = _set("A", a="x"), _set("B", a="y")
    both = _flow(HOOK, _if("={{ $json.ok }}", "boolean", "true"), a, b, SEND,
                 edges=["Hook If", "If A", "If.1 B", "A Send", "B Send"])  # fmt: skip
    assert _lists(both)["slack"] == set()
    split = _flow(HOOK, a, b, SEND, edges=["Hook A", "Hook B", "A Send", "B Send"])
    assert "not exclusive" in " ".join(refusals(translate(read(split))))


# ── Acting outside ──


def test_what_a_step_sends():
    for more, listed in (({}, set()), ({"to": "={{ $json.b.trim() }}"}, {"Send"})):
        send = ("Send", "slack", {"operation": "post", "text": "={{ $json.a }}", **more})
        assert _lists(_flow(HOOK, send, edges=["Hook Send"]))["slack"] == listed
    again = _flow(HOOK, SEND, edges=["Hook Send"], Send={"retryOnFail": True})
    assert _lists(again)["slack"] == {"Send"}


def test_a_step_that_is_switched_off_does_nothing():
    flow = _flow(HOOK, SEND, edges=["Hook Send"], Send={"disabled": True})
    assert _lists(flow) == {}


def test_what_is_stored_is_followed_to_who_stored_it():
    keep = ("Keep", "airtable", {"operation": "create", "a": "={{ $json.b.trim() }}"})
    look = ("Look", "airtable", {"operation": "search"})
    timer = ("Timer", "scheduleTrigger", {})
    flow = _flow(HOOK, keep, timer, look, SEND, edges=["Hook Keep", "Timer Look", "Look Send"])
    assert _lists(flow)["slack"] == {"Look", "Keep"}


def test_an_agent_is_listed_for_every_tool_it_holds():
    agent = ("Agent", "agent", {"text": "={{ $json.a }}"})
    tool, memory = ("Tool", "gmailTool", {"operation": "send"}), ("Memory", "memoryRedis", {})
    flow = _flow(HOOK, agent, tool, memory,
                 edges=["Hook Agent", "Tool:ai_tool Agent", "Memory:ai_memory Agent"])  # fmt: skip
    assert _lists(flow) == {"gmail": {"Agent"}}


def test_web_requests_are_told_apart_by_host():
    a = ("A", "httpRequest", {"url": "https://one.example/x"})
    b = ("B", "httpRequest", {"url": "=https://two.example/{{ $json.a.trim() }}"})
    assert set(_lists(_flow(HOOK, a, b, edges=["Hook A", "Hook B"]))) == {
        "web one.example", "web two.example"
    }  # fmt: skip


# ── Refused ──


@pytest.mark.parametrize(
    "steps, edges, why",
    [
        ((HOOK, _set("A"), _set("B")), ["Hook A", "A B", "B A"], "a loop"),
        ((_set("A"), _set("B")), ["A B"], "no trigger"),
        ((HOOK, _set("A"), _set("A")), ["Hook A"], "two steps of one name"),
    ],
)
def test_what_cannot_be_put_is_refused(steps, edges, why):
    with pytest.raises(Refused, match=why):
        read(_flow(*steps, edges=edges))


def test_a_workflow_that_runs_itself_is_a_loop():
    again = ("Again", "executeWorkflow", {"workflowId": "={{ $workflow.id }}"})
    with pytest.raises(Refused, match="a loop"):
        translate(read(_flow(HOOK, again, edges=["Hook Again"])))


def test_a_step_that_never_runs_is_counted_and_left_out():
    t = translate(read(_flow(HOOK, SEND, _set("Lost"), edges=["Hook Send"])))
    assert t.unreached == 1 and set(t.steps.values()) == {"Hook", "Send"}


def test_no_word_of_a_workflow_is_in_its_graph():
    send = ("Send", "slack", {"operation": "post", "text": "=Dear {{ $json.secretField }}"})
    t = translate(read(_flow(HOOK, send, edges=["Hook Send"])))
    assert not any(w in str((t.graphs, t.records)) for w in ("Dear", "secretField", "Send"))
