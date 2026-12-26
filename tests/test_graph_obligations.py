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
from poc.feed_values import FeedItem
from poc.graph import assemble, load_graph_dict, load_published, validate_graph_dicts
from poc.runtime import execute

ROOT = Path(__file__).resolve().parent.parent
CS, FT, TI = "customer-support", "feed-triage", "triage-item"
OUTSIDE = {
    CS: {"CustomerRequest": True},
    FT: {"Tick": False},
    TI: {"Untrusted<FeedItem>": True},
}


def graph(stem: str, *properties: dict) -> dict:
    """The graph as published, stating only what a test gives it."""
    g = load_published(stem)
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
        (FT, "SelectItems", "ensures", "len(nothing) <= 12"),
        (FT, "PublishDigest", "requires", "len(nothing) <= 12"),
        (FT, "LimitBatch", "ensures", "len(items) <= 20"),
        (FT, "TriageItem", "requires", "len(nothing) <= 12"),
        (FT, "ComposeDigest", "requires", "len(in1.nothing) == 10"),
        (FT, "ComposeDigest", "ensures", "out.nothing == in1.date"),
        (FT, "ComposeDigest", "ensures", "out.date == in1.nothing"),
        (FT, "ComposeDigest", "ensures", "each out.entries: len(it.nothing) <= 3"),
        (FT, "ComposeDigest", "ensures", "each out.nothing: len(it.title) <= 3"),
        (FT, "ComposeDigest", "ensures", "each out.entries: it in in0.nothing"),
        (FT, "ComposeDigest", "ensures", "each out.date: len(it.title) <= 3"),
        (FT, "PublishDigest", "ensures", "sent.message == in0.nothing"),
        (FT, "PublishDigest", "ensures", "sent.message.text == in0.date"),
        (CS, "ModerateContent", "ensures", "when out is ok: present(reason)"),
        (CS, "ModerateContent", "ensures", "when out is ok: out.query.nothing == in0.question"),
        # Unguarded, a promise is of every variant, and only one of them has the field.
        (CS, "ModerateContent", "ensures", "present(reason)"),
        # The wrapper is part of the path.
        (CS, "ParseMessage", "requires", "len(text) <= 4000"),
        (FT, "ComposeDigest", "ensures", "len(date.year) == 4"),
        (FT, "PublishDigest", "ensures", "len(published) == 1"),
    ],
)
def test_a_contract_on_a_field_that_is_not_there_is_refused(stem, name, kind, line):
    found = errors(state(graph(stem), name, kind, line))
    assert found and all(go.FIELD in e and repr(name) in e for e in found), found
    # And only where the graph states obligations: any other is judged as before.
    bare = state(load_published(stem), name, kind, line)
    assert errors(bare) == []


@pytest.mark.parametrize(
    ("stem", "name", "kind", "line"),
    [
        (CS, "ModerateContent", "ensures", "when out is escalation: present(reason)"),
        (CS, "ModerateContent", "ensures", "when out is ok: out.query == in0"),
        (CS, "ParseMessage", "requires", "len(value.text) <= 4000"),
        (CS, "ParseMessage", "ensures", "intent in ['unknown', 'billing_question']"),
        (CS, "SendReply", "ensures", "sent.text == in0.text"),
        (FT, "ComposeDigest", "ensures", "each out.entries: it in in0.entries"),
        (FT, "ComposeDigest", "ensures", "each out.entries: len(it.title) <= 300"),
    ],
)
def test_a_contract_on_a_field_that_is_there_is_accepted(stem, name, kind, line):
    assert errors(state(graph(stem), name, kind, line)) == []


def test_a_record_with_no_shape_is_refused_under_obligation_only():
    g = graph(FT)
    node(g, "RecordSeen")["output"] = "SomethingNew"
    state(g, "RecordSeen", "ensures", "present(recorded)")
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
        ("LimitBatch", "requires", "len(out) <= 20", "wrong side"),
        ("LimitBatch", "ensures", "len(in0) <= 20", "wrong side"),
        ("LimitBatch", "requires", "len(in3) <= 20", "data input(s)"),
        # A marked list is a wrapper, which has no length.
        ("FetchFeeds", "ensures", "len(out) <= 20", "not a list"),
    ],
)
def test_a_length_of_something_else_is_refused_on_any_graph(name, kind, line, why):
    assert any(why in e for e in errors(state(load_published(FT), name, kind, line)))


def test_the_evaluator_counts_the_list_itself():
    promise = contracts.parse_all(["len(out) <= 2"], what="ensures")
    need = contracts.parse_all(["len(in0) <= 2"], what="requires")
    contracts.check(promise, (1, 2), node="N", kind="ensures", inputs=((),))
    contracts.check(need, (1, 2), node="N", kind="requires", inputs=((1, 2),))
    with pytest.raises(contracts.ContractViolation, match="blame: implementation"):
        contracts.check(promise, (1, 2, 3), node="N", kind="ensures", inputs=((),))
    with pytest.raises(contracts.ContractViolation, match="blame: caller"):
        contracts.check(need, (1, 2, 3), node="N", kind="requires", inputs=((1, 2, 3),))
    with pytest.raises(contracts.ContractViolation):  # what has no length breaks it
        contracts.check(promise, 1, node="N", kind="ensures", inputs=((),))
    with pytest.raises(contracts.ContractError):
        contracts.parse_all(["len(out) <= 2"], what="requires")
    for line in ("len(in0) <= 2", "when out is V: len(in0) <= 2"):
        with pytest.raises(contracts.ContractError, match="not of an input"):
            contracts.parse_all([line], what="ensures")


def test_a_joins_length_is_judged_as_before_unless_the_graph_states_obligations():
    line = "len(in1) <= 9"  # its second input is a record, which has no length
    assert errors(state(load_published(FT), "ComposeDigest", "requires", line)) == []
    assert any(go.FIELD in e for e in errors(state(graph(FT), "ComposeDigest", "requires", line)))


def test_generated_inputs_reach_the_bound_and_keep_it():
    need = contracts.parse_all(["len(in0) <= 4"], what="requires")
    sizes = {len(v) for v in contracts.strategy(need, tuple[FeedItem, ...])}  # type: ignore[arg-type]
    assert {3, 4} <= sizes and max(sizes) == 4


# ── Contracts along edges, through the validator ─────────────────────


def test_a_contradicted_need_is_refused_on_any_graph():
    g = state(load_published(FT), "PublishDigest", "requires", "len(overview) >= 700")
    (error,) = errors(g)
    assert CONTRADICTED in error and "'ComposeDigest'" in error


def test_a_promise_that_cannot_be_kept_is_refused_on_any_graph():
    g = state(load_published(FT), "ComposeDigest", "ensures", "len(overview) >= 700")
    (error,) = errors(g)
    assert UNSATISFIABLE in error


def test_the_command_line_lists_a_need_left_open(tmp_path, capsys):
    main = runpy.run_path(str(ROOT / "scripts" / "validate-graphs.py"))["main"]
    g = state(load_published(FT), "PublishDigest", "requires", "len(date) == 10",
              "len(considered) <= 5")  # fmt: skip
    path = tmp_path / "feed-triage.json"
    path.write_text(json.dumps(g))
    child = str(ROOT / "graphs" / "triage-item.json")
    assert main([str(path), child]) == 0  # listed, and no error
    said = capsys.readouterr().out
    assert "PublishDigest needs 'len(considered) <= 5' from ComposeDigest: open" in said
    assert "len(date)" not in said  # StartRun settles it, and ComposeDigest hands it on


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

    def seen(predicates, value, *, node, kind, **kw):
        asked.append((node, kind, [p.source for p in predicates]))
        return real(predicates, value, node=node, kind=kind, **kw)

    monkeypatch.setattr(contracts, "check", seen)
    line = "len(text) <= 5"
    g = {
        "name": "G",
        "parameters": ["Quote"],
        "capabilities": [],
        "nodes": [
            {"name": "A", "inputs": ["Quote"], "output": "Quote", "ensures": [line]},
            {"name": "B", "inputs": ["Quote"], "output": "Quote", "requires": [line]},
        ],
        "data_edges": [{"from": "A", "to": "B"}],
    }
    assert verdicts(g, "B") == {cc.IMPLIED}
    quote = SimpleNamespace(text="four")
    execute(assemble(g), quote, graphs={}, impls={"A": lambda v: v, "B": lambda v: v})
    assert ("B", "requires", [line]) in asked


def test_promises_of_two_variants_never_apply_together():
    g = state(load_published(CS), "ModerateContent", "ensures",
              "when out is violation: len(reason) <= 5",
              "when out is escalation: len(reason) >= 9")  # fmt: skip
    assert errors(g) == []


def verdicts(g: dict, name: str, children: dict | None = None) -> set[str]:
    return {f.verdict for f in cc.check(g, children) if f.node == name}


def test_a_bound_reaches_a_node_through_one_that_hands_the_value_on():
    g = load_published(CS)
    state(g, "ParseMessage", "ensures", "len(question) <= 512")
    state(g, "FetchContext", "requires", "len(query.question) <= 512")
    assert verdicts(g, "FetchContext") == {cc.OPEN}
    state(g, "ModerateContent", "ensures", "when out is ok: out.query == in0")
    assert verdicts(g, "FetchContext") == {cc.IMPLIED}


def test_nothing_is_carried_to_another_variant():
    g = load_published(CS)
    state(g, "ParseMessage", "ensures", "len(question) <= 512")
    state(g, "ModerateContent", "ensures", "when out is ok: out.query == in0")
    state(g, "EscalateToHuman", "requires", "len(query.question) <= 512")
    assert verdicts(g, "EscalateToHuman") == {cc.OPEN}


def test_a_clean_value_on_an_untrusted_input_is_undecided():
    g = load_published(FT)
    node(g, "FetchFeeds")["output"] = "FeedBatch"
    state(g, "FetchFeeds", "ensures", "len(documents) <= 5")
    state(g, "ParseFeeds", "requires", "len(value.documents) <= 5")
    assert verdicts(g, "ParseFeeds") == {cc.UNDECIDED}


def test_a_childs_entry_is_compared_with_what_its_parent_hands_it():
    child = {
        "name": "Child", "parameters": ["Digest"], "capabilities": [],
        "nodes": [{"name": "In", "inputs": ["Digest"], "output": "Digest",
                   "requires": ["len(overview) <= 600"]}],
        "data_edges": [],
    }  # fmt: skip
    parent = {
        "name": "Parent", "parameters": ["Tick"], "capabilities": [],
        "nodes": [
            {"name": "Make", "inputs": ["Tick"], "output": "Digest",
             "ensures": ["len(overview) <= 500"]},
            {"name": "Child", "inputs": ["Digest"], "output": "Digest"},
        ],
        "data_edges": [{"from": "Make", "to": "Child"}],
    }  # fmt: skip
    assert verdicts(child, "In") == {cc.OPEN}
    assert verdicts(parent, "Child.In", {"Child": child}) == {cc.IMPLIED}
    parent["nodes"][0]["ensures"] = ["len(overview) >= 700"]
    assert any(CONTRADICTED in e for e in errors(parent, child))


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
    g = load_published("support-platform")
    data = [p for p in g["parameters"] if p not in g["capabilities"]]
    g["obligations"] = {"outside": {p: False for p in data}, "properties": []}
    return g


def test_a_property_of_a_node_that_runs_a_child_once():
    g = nested()
    child = "CustomerSupport"
    fed = next(e["from"] for e in g["data_edges"] if e["to"] == child)
    g["obligations"]["properties"] = [after(child, fed)]
    assert go.properties(g, cc.check(g)) == []
    other = next(e["from"] for e in g["data_edges"] if e["from"].split(".")[0] == fed.split(".")[0]
                 and e["to"] != child)  # fmt: skip
    g["obligations"]["properties"] = [after(child, other)]
    (error,) = go.properties(g, cc.check(g))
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


# ── Guaranteed ───────────────────────────────────────────────────────

NEED = "len(in0) <= 20"


def limited(**change) -> dict:
    g = graph(FT, {"node": "TriageItem", "guaranteed": NEED})
    state(g, "LimitBatch", "ensures", change.get("promise", "len(out) <= 20"))
    if change.get("need", NEED):
        state(g, "TriageItem", "requires", change.get("need", NEED))
    return g


def test_a_guaranteed_need_that_is_promised_is_accepted():
    assert errors(limited()) == []


@pytest.mark.parametrize(
    "change",
    [
        {"need": None},  # the need dropped, which leaves nothing to guarantee
        {"need": "len(in0) <= 2000"},  # or loosened
        {"promise": "len(out) <= 2000"},
        {"promise": "len(out) >= 0"},
    ],
)
def test_a_guarantee_cannot_be_emptied_or_left_open(change):
    (error,) = errors(limited(**change))
    assert go.GUARANTEED in error and "'TriageItem'" in error


def test_a_guarantee_does_not_survive_the_step_that_gave_it():
    g = limited()
    g["nodes"] = [n for n in g["nodes"] if n["name"] != "LimitBatch"]
    g["data_edges"] = [e for e in g["data_edges"] if e["from"] != "LimitBatch"]
    for e in g["data_edges"]:
        if e["to"] == "LimitBatch":
            e["to"] = "TriageItem"
    g.pop("layout", None)
    (error,) = errors(g)
    assert go.GUARANTEED in error and "'DropSeen'" in error


def test_a_guarantee_on_a_node_that_nothing_feeds_is_refused():
    g = graph(FT, {"node": "StartRun", "guaranteed": "len(reason) <= 9"})
    state(g, "StartRun", "requires", "len(reason) <= 9")
    (error,) = errors(g)
    assert "no edge brings the value" in error


LIVE = {stem: load_graph_dict(stem) for stem in (CS, FT, TI)}
STATED = [(stem, p) for stem, g in LIVE.items() for p in g["obligations"].get("properties", [])]


@pytest.mark.parametrize(("stem", "stated"), STATED, ids=lambda x: x if isinstance(x, str) else "")
def test_each_stated_property_fails_when_its_cause_is_removed(stem, stated):
    g = copy.deepcopy(LIVE[stem])
    g["obligations"]["properties"] = [stated]
    assert go.properties(g, cc.check(g)) == []
    if "after" in stated:  # what the port delivered now comes from the entry instead
        for e in g["data_edges"]:
            if e["from"] == stated["after"]:
                e["from"] = g["nodes"][0]["name"]
    else:  # nobody promises anything
        for n in g["nodes"]:
            n.pop("ensures", None)
    assert go.properties(g, cc.check(g))


def test_the_live_graphs_state_what_the_design_lists():
    assert len(STATED) == 6


@pytest.mark.parametrize(
    "block",
    [
        [],
        {},
        {"outside": {"Tick": "no"}},
        {"outside": {"Tick": False}, "more": 1},
        {"outside": {"Tick": False}, "properties": [{"node": "TriageItem"}]},
        {
            "outside": {"Tick": False},
            "properties": [{"node": "A", "after": "B", "guaranteed": "c"}],
        },
    ],
)
def test_a_malformed_block_is_refused(block):
    g = copy.deepcopy(load_published(FT))
    g["obligations"] = block
    assert any("`obligations`" in e for e in errors(g))
