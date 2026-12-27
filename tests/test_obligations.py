"""The build asks for a proof of each outward node, and stops at what was not accepted
(close-missing-obligations 5.1, 5.2, 5.4)."""

from __future__ import annotations

import copy
import json
import shutil
from pathlib import Path

import pytest

from poc import obligation_corpus as corpus
from poc import obligations as ob
from poc.feed_values import Category, FeedItem, Importance
from poc.graph import assemble, load_graph_dict
from poc.llm import LLMRequest, LLMResponse
from poc.runtime import execute
from poc.values import Untrusted

ROOT = Path(__file__).resolve().parent.parent
LIVE = ob.live_graphs()
NAMES = {s: json.loads((ROOT / "graphs" / f"{s}.json").read_text())["name"] for s in corpus.STEMS}
CS, FT, TI = (NAMES[s] for s in corpus.STEMS)


@pytest.fixture
def now() -> dict:
    return copy.deepcopy(ob.state())


def node(state: dict, graph: str, name: str) -> dict:
    return next(n for n in state["graphs"][graph]["nodes"] if n["name"] == name)


def diff(new: dict) -> list[ob.Difference]:
    return ob.differences(new, ob.state())


def harmless(new: dict) -> set[str]:
    """The lines of the table that let `new` pass; fails if anything stops."""
    found = diff(new)
    assert found, "nothing differs, so nothing was tried"
    assert [str(d) for d in found if not d.harmless] == []
    return {d.harmless for d in found}


def stopping(new: dict) -> list[str]:
    return [str(d) for d in diff(new) if not d.harmless]


# ── The repository as it is ──────────────────────────────────────────


def test_the_graphs_are_covered_and_as_accepted():
    assert ob.uncovered() == []
    assert ob.stops() == []


def test_the_outward_nodes_are_the_seven_found():
    found = {n: set(ob.outward(LIVE[n], LIVE)) for n in (CS, FT, TI)}
    assert found == {
        CS: {"SendReply", "HandleLLMError", "NotifyUser", "EscalateToHuman"},
        FT: {"FetchFeeds", "PublishDigest", "RecordSeen"},
        TI: set(),
    }


# ── The planted mistakes ─────────────────────────────────────────────


def _tidied(graphs: dict) -> dict:
    return {**LIVE, **{NAMES[s]: g for s, g in graphs.items()}}


@pytest.mark.parametrize("case", corpus.CASES, ids=lambda c: c.name)
def test_each_planted_mistake_is_caught_by_the_check_named_for_it(case):
    """Against a record of the same graphs tidied alike, so only the fault can stop it."""
    whole = {s: LIVE[NAMES[s]] for s in corpus.STEMS}
    plain = whole
    if case.edit is not corpus.layout_moved:
        plain = {s: corpus.tidy(copy.deepcopy(g)) for s, g in whole.items()}
    graphs = corpus.edited(case)
    new, old = (ob.state(graphs=_tidied(g)) for g in (graphs, plain))
    if case.aim == corpus.UNSEEN:
        old = new
    said = {
        "graph": corpus.verdict(graphs)["validator"],
        "uncovered": ob.uncovered(graphs=_tidied(graphs)),
        "accepted": [str(d) for d in ob.differences(new, old) if not d.harmless],
    }
    assert {k for k, v in said.items() if v} == set(case.caught)
    for check, words in case.caught.items():
        assert any(words in s for s in said[check]), said[check]
    assert bool(case.caught) == (case.aim == corpus.REFUSE)


class _Fooled:
    def generate(self, request: LLMRequest) -> LLMResponse:
        return LLMResponse(text="security must_read")


def test_a_model_that_judges_badly_is_seen_by_nothing():
    """Pinned as accepted (D10): every promise is kept, and the judgement is wrong."""
    item = FeedItem("1", "f", "Buy now", "https://a.example", "p", "An advertisement.")
    done = execute(assemble(load_graph_dict("triage-item"), backend=_Fooled()), Untrusted(item))
    [verdict] = done.terminals.values()  # no contract of the graph stopped the run
    assert verdict.importance is Importance.MUST_READ and verdict.category is Category.SECURITY


# ── Each line of the table of harmless differences ───────────────────


def _exempt(state: dict, reason: str = "its proof did not come out") -> None:
    state["exemptions"][f"{FT}.PublishDigest"] = reason


def test_a_stronger_promise_passes_and_only_alone(now):
    n = node(now, FT, "SelectItems")
    n["ensures"] = ["len(out.entries) <= 10", "len(out.considered) <= 20"]
    assert harmless(now) == {"promise"}
    n["description"] = "And more."
    assert any("promises" in s for s in stopping(now))


@pytest.mark.parametrize(
    ("old", "new"),
    [
        (["len(out.entries) <= 12"], ["len(out.entries) <= 13"]),
        (["len(out.entries) <= 12"], []),
        (["each out: it in in0"], ["len(out) <= 20"]),
        (["when out is ok: len(out.a) <= 5"], ["when out is error: len(out.a) <= 5"]),
        (["len(out.a) <= 5"], ["when out is ok: len(out.a) <= 5"]),
        (["len(out.a) <= 5"], ["len(out.b) <= 5"]),
        (["len(out.a) <= 5"], ["len(out.a) == 3", "len(out.a) == 4"]),
        (["each sent.send: it.text == in0.text"], ["out.text == in0.text"]),
        (["len(sent) == 1"], ["len(sent) <= 1"]),
        (["an older spelling"], ["len(out.a) <= 5"]),
    ],
)
def test_a_promise_not_implied_stops(now, old, new):
    was = copy.deepcopy(now)
    node(was, FT, "SelectItems")["ensures"] = old
    node(now, FT, "SelectItems")["ensures"] = new
    assert [d.harmless for d in ob.differences(now, was)] == [""]


def test_a_need_changed_either_way_stops_and_only_its_order_does_not(now):
    """Asking for less lets a value through that nothing asks about any more (D4)."""
    n, was = node(now, FT, "ComposeDigest"), copy.deepcopy(now)
    two = ["len(in1.date) == 10", "len(in0.entries) <= 12"]
    for lines in (["len(in1.date) <= 10"], [], two):
        n["requires"] = lines
        assert stopping(now), lines
    node(was, FT, "ComposeDigest")["requires"] = two
    n["requires"] = two[::-1]
    assert {d.harmless for d in ob.differences(now, was)} == {"order"}


def test_a_grant_removed_or_narrowed_passes_and_a_wider_one_stops(now):
    n = node(now, FT, "RecordSeen")
    was = copy.deepcopy(now)
    n["inputs"][1] = "StateHandle<'seen', read>"
    assert harmless(now) == {"grant"}
    [wider] = [d for d in ob.differences(was, now) if not d.harmless]
    assert "now holds StateHandle<'seen', read-write>" in str(wider)
    del n["inputs"][1]
    assert harmless(now) == {"grant"}
    assert [d.harmless for d in ob.differences(was, now)] == [""]


def test_more_distrust_passes_and_less_stops(now):
    was = copy.deepcopy(now)
    node(now, FT, "SelectItems")["output"] = "Untrusted<Selection>"
    node(now, FT, "ComposeDigest")["inputs"][0] = "Untrusted<Selection>"
    out = node(now, CS, "ModerateContent")
    out["output"] = out["output"].replace("PolicyViolation", "Untrusted<PolicyViolation>")
    del node(now, FT, "TriageItem")["discharges_trust"]
    now["graphs"][FT]["obligations"]["outside"]["Tick"] = True
    assert harmless(now) == {"trust"}
    back = ob.differences(was, now)
    assert len(back) == 5 and not any(d.harmless for d in back)


def test_a_property_added_passes_and_one_taken_away_stops(now):
    was = copy.deepcopy(now)
    props = now["graphs"][FT]["obligations"]["properties"]
    props.append({"node": "RecordSeen", "after": "PublishDigest"})
    assert harmless(now) == {"property"}
    assert [d.harmless for d in ob.differences(was, now)] == [""]


def test_an_exemption_removed_passes_and_one_added_or_edited_stops(now):
    was = copy.deepcopy(now)
    _exempt(was)
    assert [d.harmless for d in ob.differences(now, was)] == ["exemption"]
    assert [d.harmless for d in ob.differences(was, now)] == [""]
    other = copy.deepcopy(now)
    _exempt(other, "another reason")
    assert [d.harmless for d in ob.differences(other, was)] == [""]


def test_only_the_drawing_changed_is_no_difference():
    moved = copy.deepcopy(LIVE)
    moved[CS]["layout"] = {"anything": 1}
    moved[CS]["data_edges"][0]["label_side"] = "left"
    assert ob.differences(ob.state(graphs=moved), ob.state()) == []


# ── Each kind of stop ────────────────────────────────────────────────


def _uses(state: dict) -> None:
    uses = state["gate"][FT]["PublishDigest"]["uses"]
    uses["page"] += " ++ []"


STOPS = {
    "a new node": lambda s: s["graphs"][FT]["nodes"].append(
        {"name": "New", "inputs": [], "output": "X"}
    ),
    "a node gone": lambda s: s["graphs"][FT]["nodes"].pop(),
    "an edge moved": lambda s: s["graphs"][FT]["data_edges"][3].update({"from": "StartRun"}),
    "an edge gone": lambda s: s["graphs"][FT]["data_edges"].pop(),
    "edges reordered": lambda s: s["graphs"][FT]["data_edges"].reverse(),
    "nodes reordered": lambda s: s["graphs"][FT]["nodes"].reverse(),
    "a description": lambda s: node(s, TI, "SkipItem").update(description="Keeps it."),
    "an identity routed": lambda s: node(s, CS, "SendReply").update(
        capability_identities={"ResponseChannel<user-session>": "other"}
    ),
    "run once for all": lambda s: node(s, FT, "TriageItem").pop("each"),
    "another output": lambda s: node(s, FT, "ParseFeeds").update(output="FeedBatch"),
    "a word of the graph": lambda s: s["graphs"][FT].update(anything="else"),
    "obligations of a new kind": lambda s: s["graphs"][FT]["obligations"].update(x=1),
    "an input no longer outside": lambda s: s["graphs"][CS]["obligations"]["outside"].update(
        CustomerRequest=False
    ),
    "a graph taken off": lambda s: s["graphs"].pop(TI),
    "a graph put on": lambda s: s["graphs"].update(Other=s["graphs"][TI]),
    "a record's shape": lambda s: s["shapes"].update({sorted(s["shapes"])[0]: {}}),
    "a clause at the gate": lambda s: s["gate"][FT]["PublishDigest"]["binding"]["supplement"].pop(),
    "a definition it uses": _uses,
    "a budget or a line's source": lambda s: s["gate"][FT]["ComposeDigest"]["overlay"].update(x=1),
    "Hosts.lean anywhere": lambda s: s.update(hosts="0"),
    "a component's bytes": lambda s: s["gate"][FT]["PublishDigest"].update(component="0"),
    "a graph in a node's place": lambda s: s["children"][CS].append("NotifyUser"),
    "a child graph gone": lambda s: s["children"][FT].remove("TriageItem"),
    "a proof gone": lambda s: s["gate"][FT].pop("PublishDigest"),
}


@pytest.mark.parametrize("kind", STOPS)
def test_each_kind_of_change_off_the_list_stops(now, kind):
    STOPS[kind](now)
    assert stopping(now)


def test_an_order_changed_beside_a_harmless_edit_still_stops(now):
    """A parent hands a graph its parameters by position, and a node takes its inputs so."""
    was = copy.deepcopy(now)
    g, n = now["graphs"][FT], node(now, FT, "FetchFeeds")
    data, wide = n["inputs"]
    narrow = "HTTPClient<['lobste.rs']>"
    for key in ("parameters", "capabilities"):
        g[key] = [narrow if i == wide else i for i in g[key]]
    n["inputs"] = [narrow, data]
    assert any("another order" in str(d) for d in ob.differences(now, was) if not d.harmless)
    n["inputs"] = [data, narrow]
    assert {d.harmless for d in ob.differences(now, was)} == {"grant"}
    g["parameters"].reverse()
    assert any("another order" in str(d) for d in ob.differences(now, was) if not d.harmless)


def test_a_definition_is_followed_to_what_it_uses(now):
    """The statement names `page`; `is_gap` is four definitions further down."""
    uses = now["gate"][FT]["PublishDigest"]["uses"]
    assert {"page", "entry", "linked", "encode", "flat", "is_gap", "is_break"} <= set(uses)
    assert "Verdict" not in uses  # translated from the code, which the proof itself binds


# ── The files on disk ────────────────────────────────────────────────


@pytest.fixture
def tree(tmp_path) -> Path:
    shutil.copytree(ROOT / "graphs", tmp_path / "graphs")
    for f in (
        "overlay.json",
        "accepted.json",
        "statements.json",
        "lean/nodes.json",
        "lean/Hosts.lean",
    ):
        (tmp_path / "proofs" / f).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / "proofs" / f, tmp_path / "proofs" / f)
    shutil.copyfile(ROOT / "proofs/receipts.json", tmp_path / "proofs/receipts.json")
    shutil.copytree(ROOT / "poc/sandbox/wasm", tmp_path / "poc/sandbox/wasm")
    return tmp_path


def _edit(path: Path, change) -> None:
    data = json.loads(path.read_text())
    change(data)
    path.write_text(json.dumps(data))


def _named(graph: dict, name: str) -> dict:
    return next(n for n in graph["nodes"] if n["name"] == name)


def test_a_loosened_promise_stops_however_its_proof_stands(tree):
    """The proof can be made again for the weaker statement. That does not accept it."""

    def loosen(g):
        lines = _named(g, "ComposeDigest")["ensures"]
        lines[lines.index("len(out.overview) <= 600")] = "len(out.overview) <= 60000"

    _edit(tree / "graphs/feed-triage.json", loosen)
    _edit(tree / "proofs/accepted.json", lambda a: a["nodes"]["ComposeDigest"].update(new=1))
    assert ob.uncovered(tree) == []
    assert any("60000" in s for s in ob.stops(tree))
    ob.accept("for the test", "2026-12-27", tree)
    assert ob.stops(tree) == []
    last = json.loads((tree / ob.RECORD).read_text())["acceptances"][-1]
    assert last["reason"] == "for the test" and "60000" in " ".join(last["changes"])
    assert ob.accept("again", "2026-12-27", tree) == []


def test_the_record_cannot_be_edited_without_an_entry(tree):
    _edit(tree / ob.RECORD, lambda r: r["accepted"]["graphs"].pop(TI))
    assert "without an entry" in ob.stops(tree)[0]


@pytest.mark.parametrize("missing", ["date", "changes", "reason"])
def test_an_entry_written_by_hand_needs_every_part(tree, missing):
    def forge(r):
        node({"graphs": r["accepted"]["graphs"]}, FT, "SelectItems")["ensures"] = []
        entry = {"date": "2026-12-27", "changes": ["x"], "reason": "y"}
        entry[missing] = " " if missing == "reason" else ""
        r["acceptances"].append({**entry, "state": ob.digest(r["accepted"])})

    _edit(tree / ob.RECORD, forge)
    assert "lacks its date, its changes or its reason" in ob.stops(tree)[0]


def test_a_graph_file_cannot_take_a_proved_nodes_place(tree):
    """The runtime runs a graph of a node's name before any body, so a new file named for a
    proved sender sent what no proof speaks of (the review before the archive)."""
    parent = json.loads((tree / "graphs/customer-support.json").read_text())
    n = _named(parent, "NotifyUser")
    held = [i for i in n["inputs"] if i in parent["capabilities"]]
    leaf = {"name": "TellUser", "inputs": n["inputs"], "output": n["output"]}
    shadow = {"name": "NotifyUser", "parameters": n["inputs"], "capabilities": held,
              "nodes": [leaf], "data_edges": []}  # fmt: skip
    (tree / "graphs/notify-user.json").write_text(json.dumps(shadow))
    [said] = ob.uncovered(tree)
    assert said.startswith("CustomerSupport.NotifyUser acts outside")
    assert ob.stops(tree) == [
        "CustomerSupport, node NotifyUser: it now runs a graph of its name, and no body"
    ]


def test_a_shipped_component_cannot_change_unseen(tree):
    path = tree / "poc/sandbox/wasm/node_publish_digest.wasm"
    path.write_bytes(path.read_bytes().replace(b"discussion", b"disc<b>!!n"))
    assert ob.stops(tree) == [
        "FeedTriage, the proof of PublishDigest: the component that ships for it changed"
    ]


def test_an_instance_in_hosts_cannot_change_a_definition_unseen(tree):
    path = tree / "proofs/lean/Hosts.lean"
    text = path.read_text()
    path.write_text(text + "\n-- a remark\n")
    assert ob.stops(tree) == []
    path.write_text(text.replace("namespace Statements\n", "namespace Statements\n"
                    "local instance (priority := high) : BEq Nat := ⟨fun _ _ => true⟩\n", 1))  # fmt: skip
    assert ob.stops(tree) == ["every graph, proofs/lean/Hosts.lean: it changed"]


def test_a_harmless_difference_is_listed_until_it_is_recorded(tree):
    prop = {"node": "RecordSeen", "after": "PublishDigest"}
    _edit(
        tree / "graphs/feed-triage.json",
        lambda g: g["obligations"]["properties"].append(prop),
    )
    assert ob.stops(tree) == []
    assert any("RecordSeen" in s for s in ob.unrecorded(tree))
    ob.accept("one more property", "2026-12-27", tree)
    assert ob.unrecorded(tree) == []


def test_a_models_tool_not_known_only_to_read_acts_outside():
    acts = ob.statements.acts_outside
    assert acts("LLMClient<[send_email]>") and acts("LLMClient<[lookup, send_email]>")
    assert not acts("LLMClient<[lookup]>") and not acts("LLMClient<inference>")


def test_the_service_runs_graphs_that_are_under_obligation_and_its_proved_nodes_confined():
    from poc import serve
    from poc.receipts import receipt

    ran = serve.Config(var_dir=ROOT / "var")
    for g in (ran.graph, ran.child):
        assert g == LIVE[g["name"]] and "obligations" in g
        proved = {n["name"] for n in g["nodes"] if receipt(g, n["name"])["proof"]}
        assert proved <= set(serve.CONFINED_NODES[g["name"]])


def test_an_acceptance_needs_a_reason(tree):
    with pytest.raises(SystemExit):
        ob.accept("  ", "2026-12-27", tree)


@pytest.mark.parametrize(
    ("stem", "name", "grant"),
    [
        ("customer-support", "FetchContext", "EventEmitter<'support-queue'>"),
        ("feed-triage", "SelectItems", "Notifier<'digest'>"),
        ("triage-item", "SkipItem", "HTTPClient<['a.example']>"),
    ],
)
def test_a_new_sender_needs_a_proof_or_an_exemption(tree, stem, name, grant):
    def add(g):
        _named(g, name)["inputs"].append(grant)
        g["capabilities"].append(grant)

    _edit(tree / f"graphs/{stem}.json", add)
    [said] = ob.uncovered(tree)
    key = f"{NAMES[stem]}.{name}"
    assert said.startswith(f"{key} acts outside ({grant})")
    _edit(tree / ob.EXEMPTIONS, lambda e: e["nodes"].update({key: " "}))
    assert ob.uncovered(tree) == [said]  # an empty reason is none
    _edit(tree / ob.EXEMPTIONS, lambda e: e["nodes"].update({key: "why"}))
    assert ob.uncovered(tree) == []
    assert any("exemption" in s for s in ob.stops(tree))


def test_a_child_graph_under_no_obligation_hides_no_sender():
    graphs = copy.deepcopy(LIVE)
    held = "Notifier<'digest'>"
    _named(graphs[FT], "TriageItem")["inputs"].append(held)
    assert "TriageItem" not in ob.outward(graphs[FT], graphs)  # the child is held to its own
    del graphs[TI]["obligations"]
    assert ob.outward(graphs[FT], graphs)["TriageItem"] == [held]


def _without_calls(statements: dict) -> None:
    of_node = statements["statements"]["RecordSeen"]
    calls = ("count", "call-eq", "call-in")
    of_node["clauses"] = [c for c in of_node["clauses"] if c["atom"][0] not in calls]


def test_a_proof_of_another_graphs_node_or_silent_on_sending_does_not_cover(tree):
    other = "graphs/customer-support.json"
    _edit(
        tree / "proofs/accepted.json",
        lambda a: a["nodes"]["PublishDigest"]["source"].update(graph=other),
    )
    _edit(
        tree / "proofs/lean/nodes.json",
        lambda b: [c.pop("sends", None) for c in b["nodes"]["RecordSeen"]["supplement"]],
    )
    assert "FeedTriage.RecordSeen" not in " ".join(ob.uncovered(tree))  # its lines speak of it
    _edit(tree / "proofs/statements.json", _without_calls)
    said = " ".join(ob.uncovered(tree))
    assert "FeedTriage.PublishDigest" in said and "FeedTriage.RecordSeen" in said


def test_an_exemption_for_a_proved_node_or_for_none_is_refused(tree):
    _edit(
        tree / ob.EXEMPTIONS,
        lambda e: e["nodes"].update({f"{FT}.PublishDigest": "x", f"{FT}.Nobody": "x"}),
    )
    said = " ".join(ob.uncovered(tree))
    assert "still listed as exempt" in said and "Nobody" in said
