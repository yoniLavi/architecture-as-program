"""What a graph that states obligations is held to (close-missing-obligations 2.2, 2.3, 3.1, 3.2)."""

from __future__ import annotations

import copy
import json
import runpy
from pathlib import Path
from types import SimpleNamespace

import contract_composition as cc
import graph_obligations as go
import pytest
from graph_validator import CONTRADICTED, UNSATISFIABLE

from poc import contracts
from poc.as_published import respell
from poc.graph import assemble, load_graph_dict, load_published, validate_graph_dicts
from poc.runtime import execute

ROOT = Path(__file__).resolve().parent.parent
CS, FT, TI = "customer-support", "feed-triage", "triage-item"
OUTSIDE = {
    CS: {"CustomerRequest": True},
    FT: {"Tick": False},
    TI: {"Untrusted<FeedItem>": True},
}


def published(stem: str) -> dict:
    return respell.graph(load_published(stem))


def graph(stem: str, *properties: dict) -> dict:
    """The graph as published, stating only what a test gives it."""
    g = published(stem)
    g["obligations"] = {"outside": dict(OUTSIDE[stem]), "properties": list(properties)}
    return g


def node(g: dict, name: str) -> dict:
    return next(n for n in g["nodes"] if n["name"] == name)


def errors(*graphs: dict) -> list[str]:
    return validate_graph_dicts(list(graphs))


def state(g: dict, name: str, kind: str, *lines: str) -> dict:
    n = node(g, name)
    n[kind] = [*n.get(kind, []), *lines]
    return g


@pytest.mark.parametrize("stem", [CS, FT, TI])
def test_a_graph_with_the_block_and_nothing_wrong_is_accepted(stem):
    assert errors(graph(stem)) == []


# ── Fields ───────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("stem", "name", "kind", "line"),
    [
        (FT, "SelectItems", "ensures", "len(out.nothing) <= 12"),
        (FT, "PublishDigest", "requires", "len(in0.nothing) <= 12"),
        (FT, "LimitBatch", "ensures", "len(out.items) <= 20"),
        (FT, "TriageItem", "requires", "len(in0.nothing) <= 12"),
        (FT, "ComposeDigest", "requires", "len(in1.nothing) == 10"),
        (FT, "ComposeDigest", "ensures", "out.nothing == in1.date"),
        (FT, "ComposeDigest", "ensures", "out.date == in1.nothing"),
        (FT, "ComposeDigest", "ensures", "each out.entries: len(it.nothing) <= 3"),
        (FT, "ComposeDigest", "ensures", "each out.nothing: len(it.title) <= 3"),
        (FT, "ComposeDigest", "ensures", "each out.entries: it in in0.nothing"),
        (FT, "ComposeDigest", "ensures", "each out.date: len(it.title) <= 3"),
        (FT, "PublishDigest", "ensures", "each sent.notify: it.message == in0.nothing"),
        (CS, "ModerateContent", "ensures", "when out is ok: len(out.reason) > 0"),
        (CS, "ModerateContent", "ensures", "when out is ok: out.query.nothing == in0.question"),
        # Unguarded, a promise is of every variant, and only one of them has the field.
        (CS, "ModerateContent", "ensures", "len(out.reason) > 0"),
        # The wrapper is part of the path.
        (CS, "ParseMessage", "requires", "len(in0.text) <= 4000"),
        (FT, "ComposeDigest", "ensures", "len(out.date.year) == 4"),
        (FT, "PublishDigest", "ensures", "len(out.published) == 1"),
    ],
)
def test_a_contract_on_a_field_that_is_not_there_is_refused(stem, name, kind, line):
    found = errors(state(graph(stem), name, kind, line))
    said = [e for e in found if go.GUARANTEED not in e]  # nothing settles a need of nothing
    assert said and all(go.FIELD in e and repr(name) in e for e in said), found
    # And only where the graph states obligations: any other is judged as before.
    bare = state(published(stem), name, kind, line)
    assert errors(bare) == []


@pytest.mark.parametrize(
    ("stem", "name", "kind", "line"),
    [
        (CS, "ModerateContent", "ensures", "when out is escalation: len(out.reason) > 0"),
        (CS, "ModerateContent", "ensures", "when out is ok: out.query == in0"),
        (CS, "ParseMessage", "ensures", "out.intent in ['unknown', 'billing_question']"),
        (CS, "SendReply", "ensures", "each sent.send: it.text == in0.text"),
        (CS, "SendReply", "ensures", 'each sent.send: it.text == "{in0.text}"'),
        (CS, "SendReply", "ensures", "len(sent) == 1"),
        (FT, "ComposeDigest", "ensures", "each out.entries: it in in0.entries"),
        (FT, "ComposeDigest", "ensures", "each out.entries: len(it.title) <= 300"),
    ],
)
def test_a_contract_on_a_field_that_is_there_is_accepted(stem, name, kind, line):
    assert errors(state(graph(stem), name, kind, line)) == []


def test_a_record_with_no_shape_is_refused_under_obligation_only():
    g = graph(FT)
    node(g, "RecordSeen")["output"] = "SomethingNew"
    state(g, "RecordSeen", "ensures", "out.recorded >= 0")
    assert any("SomethingNew has no shape" in e for e in errors(g))
    del g["obligations"]
    assert errors(g) == []


# ── The length of a whole list ───────────────────────────────────────


def test_the_length_of_a_list_is_bounded_on_either_side():
    g = state(graph(FT), "LimitBatch", "ensures", "len(out) <= 20")
    assert errors(state(g, "TriageItem", "requires", "len(in0) <= 20")) == []


@pytest.mark.parametrize(
    ("name", "kind", "line", "why"),
    [
        ("SelectItems", "ensures", "len(out) <= 20", "not a list"),
        ("PublishDigest", "requires", "len(in0) <= 20", "not a list"),
        ("LimitBatch", "requires", "len(out) <= 20", "sees only the inputs"),
        ("LimitBatch", "ensures", "len(in0) <= 20", "not of an input"),
        ("LimitBatch", "requires", "len(in3) <= 20", "data input(s)"),
        # A marked list is a wrapper, which has no length.
        ("FetchFeeds", "ensures", "len(out) <= 20", "not a list"),
    ],
)
def test_a_length_of_something_else_is_refused_on_any_graph(name, kind, line, why):
    assert any(why in e for e in errors(state(published(FT), name, kind, line)))


def test_the_evaluator_counts_the_list_itself():
    promise = contracts.parse_all(["len(out) <= 2"], what="ensures")
    need = contracts.parse_all(["len(in0) <= 2"], what="requires")
    check, sides = contracts.check, contracts.Sides
    check(promise, sides(((),), (1, 2)), node="N", kind="ensures")
    check(need, sides(((1, 2),)), node="N", kind="requires")
    with pytest.raises(contracts.ContractViolation, match="blame: implementation"):
        check(promise, sides(((),), (1, 2, 3)), node="N", kind="ensures")
    with pytest.raises(contracts.ContractViolation, match="blame: caller"):
        check(need, sides(((1, 2, 3),)), node="N", kind="requires")
    with pytest.raises(contracts.ContractViolation):  # what has no length breaks it
        check(promise, sides(((),), 1), node="N", kind="ensures")


def test_a_joins_length_is_judged_as_any_other():
    line = "len(in1) <= 9"  # its second input is a record, which has no length
    assert any(
        "not a list" in e for e in errors(state(published(FT), "ComposeDigest", "requires", line))
    )


@pytest.mark.parametrize("line", ["each sent.notify: it.message.text == in0.date",
                                  "each sent.notify: it.nothing == in0.date"])  # fmt: skip
def test_an_argument_that_is_not_there_is_refused_on_any_graph(line):
    said = errors(state(published(FT), "PublishDigest", "ensures", line))
    assert any("no argument of the call" in e for e in said), said


# ── Contracts along edges, through the validator ─────────────────────


def test_a_contradicted_need_is_refused_on_any_graph():
    g = state(published(FT), "PublishDigest", "requires", "len(in0.overview) >= 700")
    (error,) = errors(g)
    assert CONTRADICTED in error and "'ComposeDigest'" in error


def test_a_promise_that_cannot_be_kept_is_refused_on_any_graph():
    g = state(published(FT), "ComposeDigest", "ensures", "len(out.overview) >= 700")
    (error,) = errors(g)
    assert UNSATISFIABLE in error


def test_the_command_line_lists_a_need_left_open(tmp_path, capsys):
    main = runpy.run_path(str(ROOT / "scripts" / "validate-graphs.py"))["main"]
    g = state(published(FT), "PublishDigest", "requires", "len(in0.date) == 10",
              "len(in0.considered) <= 5")  # fmt: skip
    path = tmp_path / "feed-triage.json"
    path.write_text(json.dumps(g))
    child = str(ROOT / "graphs" / "triage-item.json")
    assert main([str(path), child]) == 0  # listed, and no error
    said = capsys.readouterr().out
    assert "PublishDigest needs 'len(in0.considered) <= 5' from ComposeDigest: open" in said
    assert "len(in0.date)" not in said  # StartRun settles it, and ComposeDigest hands it on


def test_the_command_line_lists_a_need_between_two_inputs(tmp_path, capsys):
    """It is decided on no edge, so it is listed as undecided and left to the run."""
    line = "in0.considered == in1.date"
    for stem in (FT, TI):
        g = load_graph_dict(stem)
        if stem == FT:
            state(g, "ComposeDigest", "requires", line)
        (tmp_path / f"{stem}.json").write_text(json.dumps(g))
    main = runpy.run_path(str(ROOT / "scripts" / "validate-graphs.py"))["main"]
    assert main([str(p) for p in sorted(tmp_path.glob("*.json"))]) == 0
    (said,) = [s for s in capsys.readouterr().out.splitlines() if line in s]
    assert said.endswith("a relation between inputs: undecided")


def test_a_need_that_is_implied_is_still_checked_in_the_run(monkeypatch):
    asked = []
    real = contracts.check

    def seen(lines, sides, *, node, kind):
        asked.append((node, kind, [p.source for p in lines]))
        return real(lines, sides, node=node, kind=kind)

    monkeypatch.setattr(contracts, "check", seen)
    promise, need = "len(out.text) <= 5", "len(in0.text) <= 5"
    g = {
        "name": "G",
        "parameters": ["Quote"],
        "capabilities": [],
        "nodes": [
            {"name": "A", "inputs": ["Quote"], "output": "Quote", "ensures": [promise]},
            {"name": "B", "inputs": ["Quote"], "output": "Quote", "requires": [need]},
        ],
        "data_edges": [{"from": "A", "to": "B"}],
    }
    assert verdicts(g, "B") == {cc.IMPLIED}
    quote = SimpleNamespace(text="four")
    execute(assemble(g), quote, graphs={}, impls={"A": lambda v: v, "B": lambda v: v})
    assert ("B", "requires", [need]) in asked


def test_promises_of_two_variants_never_apply_together():
    g = state(published(CS), "ModerateContent", "ensures",
              "when out is violation: len(out.reason) <= 5",
              "when out is escalation: len(out.reason) >= 9")  # fmt: skip
    assert errors(g) == []


def verdicts(g: dict, name: str, children: dict | None = None) -> set[str]:
    return {f.verdict for f in cc.check(g, children) if f.node == name}


def test_a_bound_reaches_a_node_through_one_that_hands_the_value_on():
    g = published(CS)
    state(g, "ParseMessage", "ensures", "len(out.question) <= 512")
    state(g, "FetchContext", "requires", "len(in0.query.question) <= 512")
    assert verdicts(g, "FetchContext") == {cc.OPEN}
    state(g, "ModerateContent", "ensures", "when out is ok: out.query == in0")
    assert verdicts(g, "FetchContext") == {cc.IMPLIED}


def test_nothing_is_carried_to_another_variant():
    g = published(CS)
    state(g, "ParseMessage", "ensures", "len(out.question) <= 512")
    state(g, "ModerateContent", "ensures", "when out is ok: out.query == in0")
    state(g, "EscalateToHuman", "requires", "len(in0.query.question) <= 512")
    assert verdicts(g, "EscalateToHuman") == {cc.OPEN}


def test_a_clean_value_on_an_untrusted_input_is_undecided():
    g = published(FT)
    node(g, "FetchFeeds")["output"] = "FeedBatch"
    state(g, "FetchFeeds", "ensures", "len(out.documents) <= 5")
    state(g, "ParseFeeds", "requires", "len(in0.value.documents) <= 5")
    assert verdicts(g, "ParseFeeds") == {cc.UNDECIDED}


def test_a_childs_entry_is_compared_with_what_its_parent_hands_it():
    child = {
        "name": "Child", "parameters": ["Digest"], "capabilities": [],
        "nodes": [{"name": "In", "inputs": ["Digest"], "output": "Digest",
                   "requires": ["len(in0.overview) <= 600"]}],
        "data_edges": [],
    }  # fmt: skip
    parent = {
        "name": "Parent", "parameters": ["Tick"], "capabilities": [],
        "nodes": [
            {"name": "Make", "inputs": ["Tick"], "output": "Digest",
             "ensures": ["len(out.overview) <= 500"]},
            {"name": "Child", "inputs": ["Digest"], "output": "Digest"},
        ],
        "data_edges": [{"from": "Make", "to": "Child"}],
    }  # fmt: skip
    assert verdicts(child, "In") == {cc.OPEN}
    assert verdicts(parent, "Child.In", {"Child": child}) == {cc.IMPLIED}
    parent["nodes"][0]["ensures"] = ["len(out.overview) >= 700"]
    assert any(CONTRADICTED in e for e in errors(parent, child))


def test_a_childs_need_left_open_by_its_parents_edge_is_refused_under_obligation():
    def pair(promise: str) -> tuple[dict, dict]:
        child = {
            "name": "Child", "parameters": ["Digest"], "capabilities": [],
            "nodes": [{"name": "In", "inputs": ["Digest"], "output": "Digest",
                       "requires": ["len(in0.overview) <= 600"]}],
            "data_edges": [], "obligations": {"outside": {"Digest": False}},
        }  # fmt: skip
        parent = {
            "name": "Parent", "parameters": ["Tick"], "capabilities": [],
            "nodes": [
                {"name": "Make", "inputs": ["Tick"], "output": "Digest", "ensures": [promise]},
                {"name": "Child", "inputs": ["Digest"], "output": "Digest"},
            ],
            "data_edges": [{"from": "Make", "to": "Child"}],
            "obligations": {"outside": {"Tick": False}},
        }  # fmt: skip
        return parent, child

    assert errors(*pair("len(out.overview) <= 500")) == []
    (error,) = errors(*pair("len(out.overview) <= 700"))
    assert go.GUARANTEED in error and "'Child.In'" in error and "'Make'" in error


def test_an_undecided_need_is_refused_under_obligation_too():
    f = go.cc.Finding("B", "out.x == 1", go.cc.UNDECIDED, "A", "for a reason")
    [error] = go.unmet([f])
    assert "undecided (for a reason)" in error and "'A'" in error
    assert go.unmet([go.cc.Finding("B", "x", go.cc.UNDECIDED)]) == []


# ── What comes from outside ──────────────────────────────────────────


def test_an_unmarked_source_is_refused_by_this_rule_and_no_other():
    cs, ft = graph(CS), graph(FT)
    node(cs, "ReceiveMessage")["output"] = "RawMessage"
    node(ft, "FetchFeeds")["output"] = "FeedBatch"
    for g, name in ((cs, "ReceiveMessage"), (ft, "FetchFeeds")):
        (error,) = errors(g)
        assert go.OUTSIDE in error and repr(name) in error
        del g["obligations"]
        assert errors(g) == []


def test_one_marked_variant_does_not_excuse_the_other():
    g = graph(FT)
    node(g, "FetchFeeds")["output"] = "ok: FeedBatch | error: Untrusted<FetchFailure>"
    (error,) = go.outside(g)
    assert "declares ok clean" in error


def test_an_input_the_block_does_not_speak_of_is_refused():
    g = graph(CS)
    g["obligations"]["outside"] = {}
    assert any("must say of each data input" in e for e in errors(g))


def test_an_input_declared_to_be_ours_may_be_emitted_clean():
    g = graph(CS)
    node(g, "ReceiveMessage")["output"] = "RawMessage"
    g["obligations"]["outside"] = {"CustomerRequest": False}
    assert errors(g) == []


# ── Runs only after ──────────────────────────────────────────────────


def after(node: str, port: str) -> dict:
    return {"node": node, "after": port}


def test_what_runs_only_after_moderation_passed():
    g = load_graph_dict(CS)
    assert go.runs_after(g, "ModerateContent.ok") == {
        "FetchContext", "GenerateResponse", "SendReply", "HandleLLMError",
    }  # fmt: skip
    # Any variant of it: the three branches, and what follows them.
    assert go.runs_after(g, "ModerateContent") == {n["name"] for n in g["nodes"]} - {
        "ReceiveMessage",
        "ParseMessage",
        "ModerateContent",
    }


@pytest.mark.parametrize("name", ["ReceiveMessage", "ModerateContent", "NotifyUser"])
def test_an_entry_a_port_and_another_branch_are_not_after_it(name):
    (error,) = errors(graph(CS, after(name, "ModerateContent.ok")))
    assert go.AFTER in error and repr(name) in error


def small(*edges: str, positions: dict[str, int] | None = None) -> dict:
    """A graph of edges `A.x>B`, or `A>B:1` into the second position."""
    out = {"nodes": [], "data_edges": []}
    names: list[str] = []
    for e in edges:
        source, to = e.split(">")
        to, _, at = to.partition(":")
        out["data_edges"].append(
            {"from": source, "to": to, **({"to_input": int(at)} if at else {})}
        )
        names += [source.split(".")[0], to]
    out["nodes"] = [{"name": n} for n in dict.fromkeys(names)]
    return out


def test_a_join_waits_so_one_position_is_enough():
    g = small("S>P", "P.ok>J:0", "S>J:1")
    assert "J" in go.runs_after(g, "P.ok")


def test_a_join_fed_by_neither_position_from_the_port_is_not_after_it():
    g = small("S>P", "P.ok>Q", "S>J:0", "P.no>J:1")
    assert "J" not in go.runs_after(g, "P.ok")


def nested() -> dict:
    """The platform, whose customer support node runs a child graph once, under obligation."""
    g = published("support-platform")
    data = [p for p in g["parameters"] if p not in g["capabilities"]]
    g["obligations"] = {"outside": {p: False for p in data}, "properties": []}
    return g


def test_a_property_of_a_node_that_runs_a_child_once():
    g = nested()
    child = "CustomerSupport"
    fed = next(e["from"] for e in g["data_edges"] if e["to"] == child)
    g["obligations"]["properties"] = [after(child, fed)]
    assert go.properties(g) == []
    other = next(e["from"] for e in g["data_edges"] if e["from"].split(".")[0] == fed.split(".")[0]
                 and e["to"] != child)  # fmt: skip
    g["obligations"]["properties"] = [after(child, other)]
    (error,) = go.properties(g)
    assert go.AFTER in error and repr(child) in error


def test_a_merge_takes_either_edge_so_both_must_pass():
    assert "M" not in go.runs_after(small("S>P", "P.ok>M", "P.no>M"), "P.ok")
    both = small("S>P", "P.ok>Q", "Q.a>M", "Q.b>M")
    assert "M" in go.runs_after(both, "P.ok")


def test_a_property_holds_of_a_node_that_runs_a_child_for_each_item():
    assert errors(graph(FT, after("TriageItem", "DropSeen"))) == []
    g = graph(FT, after("TriageItem", "DropSeen"))
    for e in g["data_edges"]:
        if e["from"] == "DropSeen":
            e["from"] = "ParseFeeds"
    (error,) = errors(g)
    assert go.AFTER in error and "ParseFeeds → LimitBatch → TriageItem" in error


@pytest.mark.parametrize("port", ["Nothing", "ModerateContent.maybe"])
def test_a_port_that_is_not_there_is_refused(port):
    (error,) = errors(graph(CS, after("SendReply", port)))
    assert "no port of the graph" in error


# ── Every need is implied ─────────────────────────────────────────────

NEED = "len(in0) <= 20"


def limited(**change) -> dict:
    g = graph(FT)
    state(g, "LimitBatch", "ensures", change.get("promise", "len(out) <= 20"))
    return state(g, "TriageItem", "requires", change.get("need", NEED))


def test_a_need_that_is_promised_is_accepted():
    assert errors(limited()) == []


@pytest.mark.parametrize(
    "change",
    [{"need": "len(in0) <= 2"}, {"promise": "len(out) <= 2000"}, {"promise": "len(out) >= 0"}],
)
def test_a_need_that_is_left_open_is_refused_only_under_obligation(change):
    g = limited(**change)
    (error,) = errors(g)
    assert go.GUARANTEED in error and "'TriageItem'" in error
    del g["obligations"]
    assert errors(g) == []


def test_a_need_does_not_survive_the_step_that_met_it():
    g = limited()
    g["nodes"] = [n for n in g["nodes"] if n["name"] != "LimitBatch"]
    g["data_edges"] = [e for e in g["data_edges"] if e["from"] != "LimitBatch"]
    for e in g["data_edges"]:
        if e["to"] == "LimitBatch":
            e["to"] = "TriageItem"
    g.pop("layout", None)
    (error,) = errors(g)
    assert go.GUARANTEED in error and "'DropSeen'" in error


def test_a_need_that_no_edge_can_settle_is_listed_and_not_refused():
    """No node of the graph hands this value over, so the run alone holds it."""
    g = state(graph(FT), "StartRun", "requires", "len(in0.reason) <= 9")
    assert errors(g) == []
    (open_,) = [f for f in cc.check(g) if f.node == "StartRun"]
    assert open_.source is None and open_.verdict == cc.OPEN


LIVE = {stem: load_graph_dict(stem) for stem in (CS, FT, TI)}
STATED = [(stem, p) for stem, g in LIVE.items() for p in g["obligations"].get("properties", [])]


@pytest.mark.parametrize(("stem", "stated"), STATED, ids=lambda x: x if isinstance(x, str) else "")
def test_each_stated_property_fails_when_its_cause_is_removed(stem, stated):
    g = copy.deepcopy(LIVE[stem])
    g["obligations"]["properties"] = [stated]
    assert go.properties(g) == []
    for e in g["data_edges"]:  # what the port delivered now comes from the entry instead
        if e["from"] == stated["after"]:
            e["from"] = g["nodes"][0]["name"]
    assert go.properties(g)


def test_the_live_graphs_state_what_the_design_lists():
    assert len(STATED) == 4


@pytest.mark.parametrize(
    "block",
    [
        [],
        {},
        {"outside": {"Tick": "no"}},
        {"outside": {"Tick": False}, "more": 1},
        {"outside": {"Tick": False}, "properties": [{"node": "TriageItem"}]},
        # Every need must be implied, so none is singled out any more.
        {"outside": {"Tick": False}, "properties": [{"node": "TriageItem", "guaranteed": "c"}]},
        {
            "outside": {"Tick": False},
            "properties": [{"node": "A", "after": "B", "guaranteed": "c"}],
        },
    ],
)
def test_a_malformed_block_is_refused(block):
    g = copy.deepcopy(published(FT))
    g["obligations"] = block
    assert any("`obligations`" in e for e in errors(g))
