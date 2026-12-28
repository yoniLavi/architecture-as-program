"""What a contract leaves to a node's code (say-which-code-to-read, task 2.4): a test for each
row of the change's `rules.md`, and the counts over the ten systems."""

from __future__ import annotations

import json
from collections import Counter

import contract_language as cl
import outward_calls as oc
import pytest
import remaining_type as rt
from graph_obligations import shapes_of
from remaining_type import Empty, Literal

SHAPES = shapes_of(
    {
        "enums": {"Kind": ["bug", "praise", "other"]},
        "records": {
            "Note": {"text": "String", "kind": "Kind", "tags": "List<String>", "from": "Person"},
            "Person": {"name": "String", "id": "String"},
            "Reply": {"text": "String", "to": "Person", "tags": "List<String>", "kind": "Kind"},
            "Short": {"text": "String", "extra": "String"},
            "Ticket": {"id": "String", "note": "Note"},
        },
        "texts": {"KindWords": {"of": "Kind", "bug": "a bug", "praise": "praise", "other": "-"}},
    }
)
QUEUE = "EventEmitter<'queue'>"
STORE = "StateHandle<'store', read-write>"
MODEL = "LLMClient<inference>"
FIELDS = {("text",), ("to", "name"), ("to", "id"), ("tags",), ("kind",)}


def _of(output: str, ensures: list[str], grants=(), inputs=("Note",)) -> rt.Remaining:
    node = {"name": "N", "inputs": [*inputs, *grants], "output": output, "ensures": ensures}
    return rt.of({"name": "G", "capabilities": list(grants), "nodes": [node]}, node, SHAPES)


def _fixed(ensures: list[str], output="Reply") -> dict:
    r = _of(output, ensures)
    assert not set(r.fixed[None]) & set(r.left[None])
    return r.fixed[None]


def _path(text: str) -> cl.Path:
    root, *rest = text.split(".")
    return cl.Path(root, tuple(rest))


# ── A field ──────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    "ensures, fixed",
    [
        (["out.text == in0.text"], {("text",): _path("in0.text")}),
        (["in0.text == out.text"], {("text",): _path("in0.text")}),
        (["out.to == in0.from"], {("to", f): _path(f"in0.from.{f}") for f in ("name", "id")}),
        (["out.text == 'hello'"], {("text",): Literal("hello")}),
        (["out.kind in ['bug']"], {("kind",): Literal("bug")}),
        (["len(out.tags) == 0"], {("tags",): Empty()}),
        # As fixed as the field it is equal to.
        (["out.to.name == out.text", "out.text == in0.text"],
         {("text",): _path("in0.text"), ("to", "name"): _path("in0.text")}),
        (["out.to.name == out.text"], {}),
        # What does not say what a value is.
        (["len(out.text) <= 512"], {}),
        (["len(out.tags) == 2"], {}),
        (["out.kind in ['bug', 'praise']"], {}),
        (["out.kind != 'bug'"], {}),
        (["each out.tags: it in in0.tags"], {}),
        (["each out.tags: it == 'x'"], {}),
        ([], {}),
    ],
)  # fmt: skip
def test_which_lines_fix_a_field(ensures, fixed):
    assert _fixed(ensures) == fixed


def test_a_text_is_fixed_when_every_hole_is():
    line = 'out.text == "{KindWords(in0.kind)} from {out.to.name}"'
    assert ("text",) not in _fixed([line])
    assert set(_fixed([line, "out.to.name == in0.from.name"])) == {("text",), ("to", "name")}


def test_every_field_is_either_fixed_or_left():
    r = _of("Reply", ["out.text == in0.text"])
    assert set(r.fixed[None]) | set(r.left[None]) == FIELDS and not r.nothing


def test_a_record_handed_on_does_not_fix_a_field_that_it_lacks():
    r = _of("Ticket", ["out.note == in0", "out.id == 'x'"], inputs=("Short",))
    assert set(r.fixed[None]) == {("id",), ("note", "text")}


def test_a_mark_of_distrust_is_looked_through():
    r = _of("Untrusted<Person>", ["out.value == in0.value.from"], inputs=("Untrusted<Note>",))
    assert r.nothing and r.fixed[None][("value", "id")] == _path("in0.value.from.id")


def test_a_record_with_no_known_shape_is_one_field():
    assert set(_of("Mystery", []).left[None]) == {()}


# ── The choice of variant ────────────────────────────────────────────

SUM = "bug: Note | rest: Note"
SAME = ["when out is bug: out == in0", "when out is rest: out == in0"]
APART = ["when out is bug: out.kind == 'bug'", "when out is rest: out.kind in ['praise', 'other']"]


def test_a_line_for_one_variant_fixes_it_for_that_one_only():
    r = _of(SUM, SAME[:1])
    assert not r.left["bug"] and len(r.left["rest"]) == 5


def test_a_choice_that_follows_from_the_input_is_not_the_codes():
    r = _of(SUM, SAME + APART)
    assert r.route.by == _path("in0.kind") and r.nothing and not r.chooses
    assert r.route.admits == {"bug": {"bug"}, "rest": {"praise", "other"}}


@pytest.mark.parametrize(
    "ensures",
    [
        SAME,  # nothing says which
        APART,  # held apart, and not said to be the input's: the code could say what it likes
        [APART[0], *APART[1:], SAME[1], "when out is bug: out.text == in0.text"],  # `RouteItem`
        [*SAME, APART[0], "when out is rest: out.kind in ['bug', 'other']"],  # they overlap
        [*SAME, APART[0]],  # `DecideAlert`: the other says nothing of it
    ],
)
def test_a_choice_that_is_left_to_the_code(ensures):
    r = _of(SUM, ensures)
    assert r.chooses and not r.nothing


# ── Calls ────────────────────────────────────────────────────────────

ONCE = "len(sent) == 1"
SAYS = 'each sent.emit: it.event == "{in0.text}"'
ECHO = "out == in0"


def test_a_call_that_is_stated_in_full_is_taken_from_the_code():
    r = _of("Note", [ONCE, SAYS], (MODEL, QUEUE))
    [call] = r.calls[None]
    assert (call.grant, call.operation, set(call.args)) == (QUEUE, "emit", {"event"})
    assert r.grants == (MODEL,) and not r.nothing
    assert _of("Note", [ONCE, SAYS, ECHO], (QUEUE,)).nothing


def test_a_call_may_name_what_the_code_returns():
    r = _of("Ticket", [ONCE, 'each sent.emit: it.event == "{out.id}"', "out.note == in0"], (QUEUE,))
    assert r.calls[None] and set(r.left[None]) == {("id",)} and r.grants == ()


@pytest.mark.parametrize(
    "ensures",
    [
        [SAYS],  # not how often
        ["len(sent) <= 1", SAYS],  # it may not call at all
        ["len(sent) == 2", SAYS],
        [ONCE],  # not what
        [ONCE, "each sent.emit: it.event in ['a', 'b']"],
    ],
)
def test_a_call_that_is_left_partly_open_keeps_the_handle(ensures):
    r = _of("Note", [*ensures, ECHO], (QUEUE,))
    assert r.calls is None and r.grants == (QUEUE,) and not r.nothing


def test_no_call_is_stated_as_well_as_one():
    r = _of("Note", ["len(sent) == 0", ECHO], (QUEUE,))
    assert r.calls == {None: ()} and r.nothing


def test_a_call_on_one_variant_only():
    """It can be judged, since the call is made once the variant is known."""
    ensures = [f"when out is bug: {ONCE}", SAYS, "when out is rest: len(sent) == 0"]
    r = _of(SUM, ensures, (QUEUE,))
    assert len(r.calls["bug"]) == 1 and r.calls["rest"] == () and r.chooses
    assert _of(SUM, ensures[:2], (QUEUE,)).calls is None  # silent on the other


PUTS = ["each sent.put: it.key == in0.text", "each sent.put: it.value == 'x'"]


def test_one_call_on_a_store_does_not_say_which():
    """`len(sent) == 1` and what every `put` holds leave the code free to delete instead."""
    assert _of("Note", [ONCE, *PUTS, ECHO], (STORE,)).calls is None
    for none in ("len(sent.delete) == 0", "len(sent.delete) <= 0", "len(sent.delete) < 1"):
        assert _of("Note", ["len(sent.put) == 1", none, *PUTS, ECHO], (STORE,)).nothing
        assert _of("Note", [ONCE, none, *PUTS, ECHO], (STORE,)).nothing


def test_a_store_may_still_be_read_by_code_that_no_longer_writes_it():
    r = _of("Note", ["len(sent.put) == 1", "len(sent.delete) == 0", *PUTS], (STORE,))
    assert r.calls and r.grants == ("StateHandle<'store', read>",)


CHANNEL = "ResponseChannel<user>"
REPLIES = [ONCE, "each sent.send: it.text == in0.text"]


def test_a_call_whose_answer_may_be_what_is_left_stays_with_the_code():
    """`SendReply`: its `delivered` is what the channel answers. Made after the code has
    returned, the call would leave the code to say that a reply arrived before it was sent."""
    assert _of("Note", REPLIES, (CHANNEL,)).calls is None
    assert _of(SUM, [*REPLIES, *SAME], (CHANNEL,)).calls is None  # so may be the choice
    assert _of("Note", [*REPLIES, ECHO], (CHANNEL,)).nothing  # nobody asks for the answer


_HANDLES = {
    "DBHandle": "AppendDBHandle",
    "EventEmitter": "EventEmitter",
    "Notifier": "Notifier",
    "StateHandle": "ReadWriteStateHandle",
}


def test_the_operations_that_are_said_to_give_nothing_back_do_not():
    from poc import handles

    for kind, op in rt.SILENT:
        assert getattr(getattr(handles, _HANDLES[kind]), op).__annotations__["return"] == "None"


def test_two_calls_whose_order_is_not_said_stay_with_the_code():
    lines = [ONCE.replace("sent", "sent.emit"), SAYS, "len(sent.put) == 1", "len(sent.delete) == 0"]
    assert _of("Note", [*lines, *PUTS, ECHO], (QUEUE, STORE)).calls is None


def test_two_grants_with_the_same_operation_stay_with_the_code():
    assert _of("Note", [ONCE, SAYS, ECHO], (QUEUE, "EventEmitter<'other'>")).calls is None


# ── The ten systems ──────────────────────────────────────────────────


def _writes(grant: str) -> bool:
    """A grant to act outside, a fetch apart, which is a read whose address goes out."""
    return bool(oc.of([grant])) and not grant.startswith("HTTPClient")


@pytest.fixture(scope="module")
def counted() -> tuple[Counter, dict[str, rt.Remaining]]:
    """Each distinct node with code, of the two systems and their eight changes (entry 05)."""
    from poc.change import architect, unseen

    bases = {n: architect.load(n) for n in ("customer-support", "feed-triage")}
    systems = list(bases.values())
    for name in unseen.names():
        path = architect.ROOT / "poc/change/registered" / name / "edit.json"
        record = json.loads(path.read_text())
        for base in bases.values():
            edit, _ = architect.apply(base, {**record["changes"], "decisions": record["decisions"]})
            if edit is not None and architect.given(edit) == record["after_sha256"]:
                systems.append(edit.after)
    counts, seen, by_name = Counter(systems=len(systems)), set(), {}
    for system in systems:
        for graph in system.graphs.values():
            for node in graph["nodes"]:
                bodiless = node["name"] in {*system.graphs, "AgentDashboard", "BillingService"}
                key = json.dumps(
                    [node["name"], node["inputs"], node["output"], node.get("ensures")]
                )
                if bodiless or key in seen:
                    continue
                seen.add(key)
                by_name[node["name"]] = r = rt.of(graph, node, system.shapes)
                counts["nodes"] += 1
                counts["left"] += sum(map(len, r.left.values()))
                counts["fixed"] += sum(map(len, r.fixed.values()))
                counts["nothing"] += r.nothing
                acts = [g for g in node["inputs"] if g in graph["capabilities"] and _writes(g)]
                counts["act"] += bool(acts)
                counts["act and keep the handle"] += bool(acts) and r.calls is None
    return counts, by_name


def test_the_counts_of_the_ten_systems(counted):
    """The table of the change's design, D10."""
    assert counted[0] == {
        "systems": 10,
        "nodes": 74,
        "fixed": 230,
        "left": 103,
        "nothing": 10,
        "act": 29,
        "act and keep the handle": 22,
    }


def test_nodes_whose_place_is_known(counted):
    _, nodes = counted
    assert set(nodes["EscalateToHuman"].left[None]) == {("ticket_id",)}
    assert nodes["SortQuery"].nothing and nodes["QueueChange"].nothing
    assert (
        nodes["RouteItem"].chooses and nodes["ReadReply"].chooses and nodes["DecideAlert"].chooses
    )
    assert nodes["RecordGap"].calls is None  # it may delete another's entry, and keep its word
