"""Which nodes decide what reaches a destination (say-which-code-to-read, task 3.1): a test for
each row of the change's `rules.md`, each with its counterexample beside it."""

from __future__ import annotations

import json

import deciding
import outward_calls
import pytest
from deciding import Checker, target
from graph_obligations import shapes_of
from graph_validator import validate_files

SHAPES = shapes_of(
    {
        "enums": {"Kind": ["bug", "praise", "other"]},
        "records": {
            "Note": {"text": "String", "kind": "Kind", "to": "String"},
            "Notes": {"items": "List<Note>"},
            "Pair": {"left": "Note", "right": "Note"},
        },
    }
)
QUEUE, LOG = "EventEmitter<'queue'>", "EventEmitter<'log'>"
STORE, READ = "StateHandle<'store', read-write>", "StateHandle<'store', read>"
MODEL = "LLMClient<inference>"
SAME = ["out.text == in0.text", "out.kind == in0.kind", "out.to == in0.to"]
SAYS = ["len(sent) == 1", "each sent.emit: it.event == in0.text"]


def _node(name, inputs="Note", output="Note", ensures=(), **more):
    inputs = [inputs] if isinstance(inputs, str) else list(inputs)
    return {"name": name, "inputs": inputs, "output": output, "ensures": list(ensures), **more}


def _graph(nodes, edges, name="G", parameters=("Note",)):
    caps = [i for n in nodes for i in n["inputs"] if target(i)[0] in
            ("EventEmitter", "StateHandle", "LLMClient", "Clock", "ResponseChannel")]  # fmt: skip
    made = []
    for e in edges:
        a, b, *k = e.split()
        made.append({"from": a, "to": b, **({"to_input": int(k[0])} if k else {})})
    return {"name": name, "parameters": list(parameters), "nodes": nodes, "data_edges": made,
            "capabilities": list(dict.fromkeys(caps))}  # fmt: skip


def _found(*graphs, to=("EventEmitter", "queue")):
    return Checker({g["name"]: g for g in graphs}, SHAPES).ask(to)


def _read(*graphs, to=("EventEmitter", "queue")) -> set[str]:
    return {n for _, n in _found(*graphs, to=to).nodes}


def _line(middle, send=SAYS, first=()):
    """Start → Middle → Send, which speaks of the queue."""
    return _graph([_node("Start", ensures=first), _node("Middle", ensures=middle),
                   _node("Send", ["Note", QUEUE], ensures=send)],
                  ["Start Middle", "Middle Send"])  # fmt: skip


# ── A value ──


@pytest.mark.parametrize(
    "middle, read",
    [
        (SAME, {"Start"}),
        (["out == in0"], {"Start"}),
        (["out.text == in0.text"], {"Start"}),  # nothing sent depends on the rest
        (["out.kind == in0.kind"], {"Start", "Middle"}),
        (["out.text == 'fixed'"], set()),
        (['out.text == "It is {in0.to}"'], {"Start"}),
        (["len(out.text) == 0"], set()),
        (["len(out.text) <= 512"], {"Start", "Middle"}),
        (["out.text in ['a', 'b']"], {"Start", "Middle"}),
        (["out.text == out.to"], {"Start", "Middle"}),
        ([], {"Start", "Middle"}),
    ],
)
def test_a_value(middle, read):
    assert _read(_line(middle)) == read


def test_a_node_that_is_read_has_every_input_followed():
    """`Middle` states where `text` comes from, but its code chooses `to`, by anything it saw."""
    says = ["len(sent) == 1", "each sent.emit: it.event == in0.to"]
    assert _read(_line(["out.text == in0.text"], send=says)) == {"Start", "Middle"}


# ── A call ──


@pytest.mark.parametrize(
    "send, sender",
    [
        (SAYS, False),
        (["each sent.emit: it.event == in0.text"], True),  # it may not call
        (["len(sent) <= 1", "each sent.emit: it.event == in0.text"], True),
        (["len(sent) == 1"], True),  # it may say anything
        (["len(sent) == 1", "each sent.emit: it.event == out.text"], True),  # judged too late
        ([], True),
    ],
)
def test_a_call(send, sender):
    assert ("Send" in _read(_line(SAME, send=send))) is sender


def test_a_promise_about_a_call_that_is_judged_too_late_does_not_count():
    """Even where the output it names is itself fixed: the call has left by then."""
    late = ["len(sent) == 1", "out.text == in0.text", "each sent.emit: it.event == out.text"]
    assert _read(_line(SAME, first=SAME, send=late)) == {"Send"}
    form = ["when out is a: len(sent) == 1", "when out is a: each sent.emit: it.event == in0.text"]
    send = _node("Send", ["Note", QUEUE], "a: Note | b: Note", ensures=form)
    assert _read(_graph([_node("Start", ensures=SAME), send], ["Start Send"])) == {"Send"}


def test_the_order_of_two_calls_and_which_grant_makes_one_are_the_code_s():
    both = ["len(sent.put) == 1", "len(sent.delete) == 1", "each sent.put: it.key == in0.to",
            "each sent.put: it.value == in0.text", "each sent.delete: it.key == in0.to"]  # fmt: skip
    keep = _graph([_node("Keep", ["Note", STORE], ensures=both)], [])
    found = _found(keep, to=("StateHandle", "store"))
    assert found.nodes == {("G", "Keep"): {"the order of its calls"}}
    two = _graph([_node("Send", ["Note", QUEUE, LOG], ensures=SAYS)], [])
    assert _found(two).nodes == {("G", "Send"): {"which grant it calls by"}}


# ── A service, whose records are read by another name than they are written by ──

PAY, BOOK = "Payments<[any], '100'>", "DBHandle<'transactions', read>"


def _bank(*more, reads=BOOK):
    """`Payer` hands its note on whole, and `Report` sends what it read."""
    nodes = [_node("Payer", ["Note", PAY], ensures=SAME), _node("Report", ["Note", reads, QUEUE])]
    g = _graph(nodes, ["Payer Report"])
    g["capabilities"] = [PAY, reads, QUEUE]
    return g


def test_a_service_s_records_are_followed_to_who_can_change_them():
    found = _found(_bank())
    assert {n for _, n in found.nodes} == {"Payer", "Report"}
    assert "what the services behind the handles held at first" in found.trusted
    # One that acts on a service hears from it, and may be refused for what another did.
    assert _read(_bank(reads="ScheduledPayments<['Rent'], [amount]>")) == {"Payer", "Report"}


def test_a_payment_rests_on_what_else_the_service_was_told():
    says = [f"each sent.send: it.{k} == {v}" for k, v in (("recipient", "in0.to"), ("amount", 5),
            ("subject", "in0.text"), ("date", "'2026-12-29'"))]  # fmt: skip
    pays = _node("Pays", ["Note", PAY], ensures=[*SAME, "len(sent) == 1", *says])
    tells = _node("Tells", ["Note", "UserProfile<[city]>"], ensures=SAME)
    g = _graph([pays, tells], ["Pays Tells"])
    g["capabilities"] = [PAY, "UserProfile<[city]>"]
    assert _read(g, to=target(PAY)) == {"Tells"}


def test_every_kind_that_acts_is_a_service_or_is_known_not_to_be():
    assert set(outward_calls.OUTWARD) == deciding.PLAIN | deciding.SERVICES
    assert set(outward_calls.OUTWARD) >= deciding.PLAIN


def test_a_store_that_can_also_delete():
    says = [
        "len(sent) == 1",
        "each sent.put: it.key == in0.to",
        "each sent.put: it.value == in0.text",
    ]
    for more, read in (([], {"Keep"}), (["len(sent.delete) == 0"], set())):
        g = _graph([_node("Keep", ["Note", STORE], ensures=[*says, *more])], [])
        assert _read(g, to=("StateHandle", "store")) == read


def test_every_holder_of_the_destination_is_asked():
    g = _line(SAME, first=SAME)
    assert _read(g) == set()
    g["nodes"].append(_node("Other", ["Note", QUEUE]))
    g["data_edges"].append({"from": "Start", "to": "Other"})
    assert _read(g) == {"Other"}


def test_a_node_that_reaches_another_destination_is_not_asked():
    g = _line(SAME, first=SAME)
    g["nodes"].append(_node("Other", ["Note", LOG]))
    g["capabilities"].append(LOG)
    g["data_edges"].append({"from": "Start", "to": "Other"})
    assert _read(g) == set() and _read(g, to=("EventEmitter", "log")) == {"Other"}


# ── Which way it goes ──

TIED = ["when out is bug: out.kind == 'bug'", "when out is rest: out.kind in ['praise', 'other']"]


def _fork(ensures, start=SAME, same=SAME):
    return _graph([_node("Start", ensures=start),
                   _node("Sort", output="bug: Note | rest: Note", ensures=[*same, *ensures]),
                   _node("Send", ["Note", QUEUE], ensures=SAYS), _node("Drop")],
                  ["Start Sort", "Sort.bug Send", "Sort.rest Drop"])  # fmt: skip


def test_which_branch_is_taken():
    assert _read(_fork(TIED)) == set()
    # The field the branch goes by is asked about: `Start` may make it up.
    assert _read(_fork(TIED, start=["out.text == in0.text"])) == {"Start"}
    # One form says what it is held to and the other does not, so the code may take either.
    assert "Sort" in _read(_fork(TIED[:1]))
    assert "Sort" in _read(_fork([]))
    # Said, but not as a set of values: when in doubt, the node is listed.
    assert "Sort" in _read(_fork([TIED[0], "when out is rest: out.kind != 'bug'"]))
    # Held to values that no line says are the input's.
    assert "Sort" in _read(_fork(TIED, same=["out.text == in0.text"]))


def test_a_node_before_the_branch_decides_whether_the_rest_runs():
    """`Gate` hands the note on whole, but may take the other way, long before `Send`."""
    g = _graph([_node("Gate", output="go: Note | stop: Note", ensures=SAME),
                _node("Middle", ensures=SAME), _node("Send", ["Note", QUEUE], ensures=SAYS)],
               ["Gate.go Middle", "Middle Send"])  # fmt: skip
    assert _read(g) == {"Gate"}


# ── Joins, merges and graphs in graphs ──


def test_a_join_needs_every_input_to_arrive():
    g = _graph([_node("Start", ensures=SAME), _node("Gate", output="go: Note | stop: Note"),
                _node("Send", ["Note", "Note", QUEUE], ensures=SAYS)],
               ["Start Send 0", "Start Gate", "Gate.go Send 1"])  # fmt: skip
    assert _read(g) == {"Gate"}


def test_a_merge_follows_what_chooses_between_its_edges():
    for how, read in ((TIED, set()), ([], {"Sort"})):
        g = _graph([_node("Sort", output="bug: Note | rest: Note", ensures=[*SAME, *how]),
                    _node("A", ensures=SAME), _node("B", ensures=["out.text == 'b'"]),
                    _node("Send", ["Note", QUEUE], ensures=SAYS, merge=True)],
                   ["Sort.bug A", "Sort.rest B", "A Send", "B Send"])  # fmt: skip
        assert _read(g) == read


def _nested(child_first=SAME, each=False):
    child = _graph([_node("In", ensures=child_first), _node("Out", ensures=SAME)], ["In Out"],
                   name="Child")  # fmt: skip
    if not each:
        return child, _graph([_node("Start", ensures=SAME), _node("Child"),
                              _node("Send", ["Note", QUEUE], ensures=SAYS)],
                             ["Start Child", "Child Send"])  # fmt: skip
    send = ["len(sent) == 1", "each sent.emit: it.event == 'done'"]
    return child, _graph([_node("Start", output="List<Note>"),
                          _node("Child", "List<Note>", "List<Note>", each=True),
                          _node("Send", ["List<Note>", QUEUE], ensures=send)],
                         ["Start Child", "Child Send"])  # fmt: skip


def test_a_graph_in_a_graph():
    assert _read(*_nested()) == set()
    assert _read(*_nested(child_first=[])) == {"In"}


def test_a_child_that_acts_is_reached_through_its_parent():
    child = _graph([_node("Send", ["Note", QUEUE], ensures=SAYS)], [], name="Child",
                   parameters=("Note", QUEUE))  # fmt: skip
    parent = _graph([_node("Start"), _node("Child", ["Note", QUEUE])], ["Start Child"])
    assert _read(child, parent) == {"Start"}


def test_a_child_that_acts_runs_as_often_as_its_parent_lets_it():
    says = ["len(sent) == 1", "each sent.emit: it.event == 'done'"]
    child = _graph([_node("Send", ["Note", QUEUE], ensures=says)], [], name="Child",
                   parameters=("Note", QUEUE))  # fmt: skip
    fork = _graph([_node("Fork", output="go: Note | stop: Note", ensures=SAME), _node("Other"),
                   _node("Child", ["Note", QUEUE])], ["Fork.go Child", "Fork.stop Other"])  # fmt: skip
    assert _read(child, fork) == {"Fork"}
    each = _graph([_node("Start", output="List<Note>"),
                   _node("Child", ["List<Note>", QUEUE], "List<Note>", each=True)],
                  ["Start Child"])  # fmt: skip
    assert _read(child, each) == {"Start"}


def test_a_channel_known_to_the_child_by_another_name():
    inner = "EventEmitter<'mine'>"
    child = _graph([_node("Send", ["Note", inner])], [], name="Child", parameters=("Note", inner))
    parent = _graph([_node("Start"), _node("Child", ["Note", QUEUE])], ["Start Child"])
    assert _read(child, parent) == {"Start", "Send"}


def test_a_child_run_for_each_item():
    """How many items there are, and in which order, is the parent's list."""
    child, parent = _nested(each=True)
    assert _read(child, parent) == set()
    parent["nodes"][2]["ensures"] = []
    assert _read(child, parent) == {"Start", "Send"}
    child["nodes"][0]["ensures"] = []
    assert _read(child, parent) == {"Start", "Send", "In"}


# ── What is kept between runs, and what is trusted ──


def _stores(keep):
    return [_graph([_node("Keep", ["Note", STORE], ensures=keep)], [], name="Writes"),
            _graph([_node("Look", ["Note", READ]), _node("Send", ["Note", QUEUE], ensures=SAYS)],
                   ["Look Send"])]  # fmt: skip


def test_a_store_is_followed_to_its_writers_in_any_graph():
    says = ["len(sent) == 1", "len(sent.delete) == 0", "each sent.put: it.key == in0.to",
            "each sent.put: it.value == in0.text"]  # fmt: skip
    found = _found(*_stores(says))
    assert {n for _, n in found.nodes} == {"Look"}
    assert "what StateHandle 'store' held at first" in found.trusted
    assert "what comes in to Writes" in found.trusted
    assert _read(*_stores([])) == {"Look", "Keep"}


def test_what_is_trusted_and_which_nodes_ask_a_model():
    g = _graph([_node("Start", ["Note", MODEL, "Clock"]),
                _node("Send", ["Note", QUEUE], ensures=SAYS)], ["Start Send"])  # fmt: skip
    found = _found(g)
    assert found.models == {("G", "Start")}
    assert found.trusted == {"the clock", "what comes in to G"}


def test_a_default_is_named_and_its_node_is_not_listed_for_it():
    g = _line(SAME, first=SAME)
    g["nodes"][1] |= {"budget": {"fuel": 1000}, "default": {"output": []}}
    found = _found(g)
    assert found.defaults == {("G", "Middle")} and not found.nodes


# ── The answer says why ──


def test_what_each_node_decides_is_said():
    found = _found(_line(["out.kind == in0.kind"], send=["len(sent) == 1"], first=SAME))
    assert found.nodes == {("G", "Send"): {"the `event` of `emit`"},
                           ("G", "Middle"): {"`text`", "`to`"}}  # fmt: skip


# ── A list stated in the graph (task 3.2) ──


def _stated(tmp_path, lists, *graphs):
    graphs = graphs or (_line(SAME, first=["out.text == in0.text"], send=SAYS),)
    graphs[-1]["decided_by"] = lists
    files = []
    for g in graphs:
        files.append(tmp_path / f"{g['name']}.json")
        files[-1].write_text(json.dumps({**g, "parameters": [*dict.fromkeys(
            [*g["parameters"], *g["capabilities"]])]}))  # fmt: skip
    return validate_files(files, SHAPES)


def test_a_list_that_is_right_is_accepted_and_none_is_asked_for(tmp_path):
    middle = _line(["out.kind == in0.kind"], first=SAME)
    assert _stated(tmp_path, {QUEUE: ["Middle"]}, middle) == []
    assert _stated(tmp_path, {}, middle) == []


def test_a_node_left_out_is_named_with_what_it_decides(tmp_path):
    [error] = _stated(tmp_path, {QUEUE: []}, _line(["out.kind == in0.kind"], first=SAME))
    assert "Middle is not on the list" in error and "decides `text`" in error
    sends = _line(SAME, first=SAME, send=["each sent.emit: it.event == in0.text"])
    [error] = _stated(tmp_path, {QUEUE: []}, sends)
    assert "Send is not on the list" in error and "whether and how often it calls" in error
    [error] = _stated(tmp_path, {QUEUE: []}, _fork([]))
    assert "Sort is not on the list" in error and "which way it goes" in error


def test_a_node_listed_for_nothing_is_refused(tmp_path):
    [error] = _stated(tmp_path, {QUEUE: ["Middle"]}, _line(SAME, first=SAME))
    assert "Middle is on the list" in error and "decides nothing" in error


def test_a_node_of_another_graph_goes_by_both_names(tmp_path):
    for listed, wrong in ((["Child.In"], 0), (["In"], 2)):
        assert len(_stated(tmp_path, {QUEUE: listed}, *_nested(child_first=[]))) == wrong


def test_a_list_is_the_same_whether_or_not_another_graph_runs_this_one(tmp_path):
    def child():
        return _graph([_node("Make"), _node("Send", ["Note", QUEUE], ensures=SAYS)],
                      ["Make Send"], name="Child", parameters=("Note", QUEUE))  # fmt: skip

    parent = _graph([_node("Start"), _node("Child", ["Note", QUEUE])], ["Start Child"])
    assert _read(child(), parent) == {"Start", "Make"}
    assert _stated(tmp_path, {QUEUE: ["Make"]}, child()) == []
    assert _stated(tmp_path, {QUEUE: ["Make"]}, parent, child()) == []
    [error] = _stated(tmp_path, {QUEUE: []}, parent, child())
    assert "Make is not on the list" in error
    # and the parent states what it adds
    assert _stated(tmp_path, {QUEUE: ["Child.Make", "Start"]}, child(), parent) == []


def test_a_stated_list_takes_what_another_graph_stores_as_given(tmp_path):
    """The report has the other graph's writer; the graph's own list cannot know of it."""
    look = _graph([_node("Look", ["Note", READ, QUEUE])], [], name="Reads")
    keep = _graph([_node("Keep", ["Note", STORE])], [], name="Writes")
    assert _read(look, keep) == {"Look", "Keep"}
    assert _stated(tmp_path, {QUEUE: ["Look"]}, keep, look) == []


def test_remaining_types_leave_what_a_call_names_and_whether_a_form_makes_one():
    says = ["len(sent) == 1", "each sent.emit: it.event == in0.text", "out == in0"]
    line = {**_line(SAME, first=[], send=says), "remaining_types": True}
    assert _read(line) == {"Start"}
    form = ["when out is a: len(sent) == 1", "when out is a: each sent.emit: it.event == 'x'",
            "when out is b: len(sent) == 0"]  # fmt: skip
    sort = _node("Sort", ["Note", QUEUE], "a: Note | b: Note", ensures=[*SAME, *form])
    g = _graph([sort, _node("A"), _node("B")], ["Sort.a A", "Sort.b B"])
    assert "Sort" in _read({**g, "remaining_types": True})


@pytest.mark.parametrize(
    "lists, says",
    [
        ({"EventEmitter<'other'>": []}, "no capability of this graph"),
        ({MODEL: []}, "sends nothing outside"),
        ({QUEUE: "Start"}, "a list of nodes"),
        ({QUEUE: ["Middle", "Middle"]}, "a list of nodes"),
        ([], "a list of nodes"),
    ],
)
def test_a_list_of_what_is_no_destination(tmp_path, lists, says):
    g = _line(["out.kind == in0.kind"], first=SAME)
    g["nodes"][1]["inputs"].append(MODEL)
    g["capabilities"].append(MODEL)
    [error] = _stated(tmp_path, lists, g)
    assert says in error
