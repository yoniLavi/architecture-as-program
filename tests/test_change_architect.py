"""The architect's edit of an existing graph (measure-change-review 2.1). No model is called."""

from __future__ import annotations

import copy
import json

import pytest

from poc import withheld
from poc.architect.abstract import Reason
from poc.architect.architect import repair_text
from poc.change import architect as a
from tests.test_as_published import _at

BASE = a.load("customer-support")
REQUEST = "Tell the customer when a person has their question."

# The change made by hand (spikes/change-review/by-hand), which no measured case may reuse.
CONFIRM = {
    "name": "ConfirmEscalation",
    "inputs": ["EscalationTicket", "ResponseChannel<user-session>"],
    # The ticket is still what leaves the graph, so the platform above is unchanged.
    "output": "EscalationTicket",
    "ensures": [
        "out.ticket_id == in0.ticket_id",
        "len(sent) == 1",
        'each sent.send: it.text == "A person has your question. Your ticket is '
        '{in0.ticket_id}.{Topic(in0.intent)}"',
    ],
}
TOPIC = {
    "of": "Intent",
    "billing_question": " It is about billing.",
    "technical_support": " It is about a technical problem.",
    "account_change": " It is about your account.",
    "general_inquiry": " It is a general question.",
    "unknown": "",
}


def reply(**changes) -> dict:
    return {
        "graphs": {
            "CustomerSupport": {
                "nodes": [CONFIRM],
                "add_edges": [{"from": "EscalateToHuman", "to": "ConfirmEscalation"}],
            },
        },
        "records": {"EscalationTicket": {"ticket_id": "String", "intent": "Intent"}},
        "texts": {"Topic": TOPIC},
        "decisions": ["The message goes out after the question is in the queue."],
        **changes,
    }


class Scripted:
    """A backend that answers from a list, and keeps what it was sent."""

    def __init__(self, *replies: object) -> None:
        self.replies = [r if isinstance(r, str) else json.dumps(r) for r in replies]
        self.sent: list = []

    def generate(self, request):
        self.sent.append(request)
        return type("Reply", (), {"text": self.replies.pop(0)})()


def reasons(answer: object) -> str:
    edit, why = a.verdict(BASE, answer if isinstance(answer, str) else json.dumps(answer))
    assert (edit is None) == bool(why)
    return "\n".join(f"{r.cls}: {r.detail}" for r in why)


# ── An edit ──────────────────────────────────────────────────────────


def test_a_change_with_a_new_node_a_field_and_a_table_validates():
    before = copy.deepcopy((BASE.graphs, BASE.records))
    edit, why = a.verdict(BASE, json.dumps(reply()))
    assert why == []
    assert "ConfirmEscalation" in [n["name"] for n in edit.after.graphs["CustomerSupport"]["nodes"]]
    assert edit.after.records["records"]["EscalationTicket"]["intent"] == "Intent"
    assert (BASE.graphs, BASE.records) == before


def test_what_is_not_named_stays_as_it_was():
    edit, _ = a.verdict(BASE, json.dumps(reply()))
    old, new = BASE.graphs["CustomerSupport"], edit.after.graphs["CustomerSupport"]
    assert new["nodes"][: len(old["nodes"])] == old["nodes"]
    assert new["data_edges"][: len(old["data_edges"])] == old["data_edges"]
    assert {k: v for k, v in new.items() if k not in ("nodes", "data_edges")} == {
        k: v for k, v in old.items() if k not in ("nodes", "data_edges")
    }


def test_a_removed_node_takes_its_edges_with_it():
    change = {"CustomerSupport": {"remove_nodes": ["EscalateToHuman"]}}
    edit, why = a.apply(BASE, reply(graphs=change))
    assert why == []
    edges = edit.after.graphs["CustomerSupport"]["data_edges"]
    assert len(edges) == len(BASE.graphs["CustomerSupport"]["data_edges"]) - 1
    assert not [e for e in edges if "EscalateToHuman" in (e["from"], e["to"])]


def test_an_edge_can_be_moved():
    move = {
        "CustomerSupport": {
            "remove_edges": [{"from": "GenerateResponse.ok", "to": "SendReply"}],
            "add_edges": [{"from": "GenerateResponse.ok", "to": "HandleLLMError"}],
        }
    }
    edit, why = a.apply(BASE, reply(graphs=move))
    edges = [(e["from"], e["to"]) for e in edit.after.graphs["CustomerSupport"]["data_edges"]]
    assert why == [] and ("GenerateResponse.ok", "HandleLLMError") in edges
    assert ("GenerateResponse.ok", "SendReply") not in edges


CS = "CustomerSupport"


@pytest.mark.parametrize(
    "answer, says",
    [
        ("no object here", ""),
        ("[1]", ""),
        (reply(decisions=[]), "`decisions`"),
        (reply(decisions=["x"] * 9), "`decisions`"),
        (reply(decisions=[""]), "`decisions`"),
        (reply(notes="x"), "no part called notes"),
        (reply(graphs=[]), "each an object"),
        (reply(graphs={"Other": {}}), "no graph 'Other'"),
        (reply(graphs={CS: {"node": []}}), "no change is called node"),
        (reply(graphs={CS: {"nodes": [{"inputs": []}]}}), "each with its name"),
        (reply(graphs={CS: {"nodes": [CONFIRM, CONFIRM]}}), "given twice"),
        (reply(graphs={CS: {"nodes": [CONFIRM], "remove_nodes": ["ConfirmEscalation"]}}), "given"),
        (reply(graphs={CS: {"remove_nodes": ["Nobody"]}}), "no node 'Nobody'"),
        (reply(graphs={CS: {"remove_edges": [{"from": "A", "to": "B"}]}}), "no edge A → B"),
        (reply(graphs={CS: {"add_edges": [{"from": "A"}]}}), "each with `from` and `to`"),
        (
            reply(graphs={CS: {"add_edges": [{"from": "FetchContext", "to": "GenerateResponse"}]}}),
            "is there already",
        ),
        (reply(enums={"Intent": {"a": "b"}}), "a list of values"),
        (reply(records={"LLMError": ["message"]}), "an object of texts"),
        ({"decisions": ["Nothing to do."]}, "changes nothing"),
    ],
)
def test_an_answer_that_makes_no_change_is_refused_with_its_reason(answer, says):
    assert reasons(answer)
    assert says in reasons(answer)


def _node(**new) -> dict:
    return reply(
        graphs={**reply()["graphs"], CS: {**reply()["graphs"][CS], "nodes": [{**CONFIRM, **new}]}}
    )


@pytest.mark.parametrize(
    "answer, says",
    [
        # A changed copy is validated against its own records, not the committed ones.
        (reply(records={}), "no `intent`"),
        (reply(texts={}), "no table of texts `Topic`"),
        (reply(texts={"Topic": {k: v for k, v in TOPIC.items() if k != "unknown"}}), "unknown"),
        (_node(requires=["len(in0.ticket_id) <= 9"]), "is not guaranteed"),
        (_node(ensures=["len(out.nothing) <= 9"]), "no `nothing`"),
        (_node(ensures=["sent.text == 'x'"]), "each sent.send"),
        (_node(inputs=["EscalationTicket", "Notifier<'digest'>"]), ""),
        (_node(inputs=[3]), ""),
        (_node(output="ok: "), ""),
    ],
)
def test_the_validator_is_in_the_loop(answer, says):
    why = reasons(answer)
    assert why.startswith("validator: ") and says in why
    assert ".json" not in why.replace("records.json", "")


# ── The loop and its record ──────────────────────────────────────────


def test_a_refused_answer_is_repaired_and_every_attempt_is_kept():
    backend = Scripted("not json", reply(records={}), reply())
    record = a.author(BASE, REQUEST, backend)
    assert record["outcome"] == a.EDITED
    assert [bool(x["reasons"]) for x in record["attempts"]] == [True, True, False]
    again = a.reapply(BASE, json.loads(json.dumps(record)))
    assert a.given(again) == record["after_sha256"]


def test_an_attempt_ends_at_its_repair_bound():
    record = a.author(BASE, REQUEST, Scripted(*["no"] * (a.MAX_REPAIRS + 1)))
    assert record["outcome"] == a.FAILED and record["after_sha256"] is None
    assert len(record["attempts"]) == a.MAX_REPAIRS + 1


def test_a_recorded_edit_that_was_changed_afterwards_is_refused():
    record = a.author(BASE, REQUEST, Scripted(reply()))
    for part, value in (("decisions", ["Another."]), ("changes", reply(texts={"T": TOPIC}))):
        with pytest.raises(ValueError, match="no longer applies"):
            a.reapply(BASE, {**record, part: value})


# ── What it is shown ─────────────────────────────────────────────────


def test_its_requests_are_made_of_the_allowed_pieces_alone():
    backend = Scripted("not json", reply(records={}), reply())
    record = a.author(BASE, REQUEST, backend)
    shown = a.prompt(BASE, REQUEST)
    assert {r.system for r in backend.sent} == {a.system()}
    expected = [shown]
    for attempt in record["attempts"][:-1]:
        why = [Reason(r["class"] if "class" in r else r["cls"], r["detail"])
               for r in attempt["reasons"]]  # fmt: skip
        expected.append(repair_text(shown, attempt["reply"], why))
    assert [r.prompt for r in backend.sent] == expected
    # And the prompt itself is the request, the graphs and the records, under fixed headings.
    rest = shown.replace(REQUEST, "")
    for g in BASE.graphs.values():
        rest = rest.replace(json.dumps(g, indent=1, ensure_ascii=False), "")
    rest = rest.replace(json.dumps(BASE.records, indent=1, ensure_ascii=False), "")
    assert rest.split() == [
        "##",
        "The",
        "request",
        "##",
        "The",
        "graphs",
        "###",
        "CustomerSupport",
        "###",
        "SupportPlatform",
        "##",
        "The",
        "records",
    ]


@pytest.mark.parametrize("name", sorted(a.SYSTEMS))
def test_a_system_is_the_frozen_graphs_less_their_drawing(name):
    base = a.load(name)
    for stem, graph in zip(a.SYSTEMS[name], base.graphs.values(), strict=True):
        live = json.loads((a.BASE / "graphs" / f"{stem}.json").read_text())
        live.pop("layout", None)
        edges = [{k: v for k, v in e.items() if k != "label_side"} for e in live["data_edges"]]
        assert graph == {**live, "data_edges": edges}
    assert a.validate_graph_dicts(list(base.graphs.values()), base.shapes) == []


def test_the_frozen_graphs_are_those_of_the_commit():
    files = sorted(p for p in (a.BASE / "graphs").rglob("*.json"))
    assert len(files) == 5
    for p in files:
        assert p.read_bytes() == _at("454bd380", p.relative_to(a.BASE).as_posix())


def _view() -> withheld.View:
    return next(v for v in withheld.views() if v.name == "change-architect:customer-support")


def test_a_planted_body_or_kind_of_mistake_in_its_instructions_is_caught():
    view = _view()
    answers = view.answers()
    assert any(n.startswith("body ") for n in answers) and "kinds of mistake" in answers
    for name in (next(n for n in answers if n.startswith("body ")), "kinds of mistake"):
        piece = " ".join(answers[name].split()[:60])
        assert withheld.leaks(view.shown() + piece, answers, view.allowed()), name
    assert not withheld.check(view)


def _desk() -> tuple[a.System, dict]:
    """The practice system, and the edit that Opus 5.6 made of it on 27 December 2026: a join of
    a step that runs when the room is taken with one that always runs."""
    from pathlib import Path

    from poc.change import practice

    with practice.installed():
        base = a.load(practice.NAME)
    at = Path(practice.__file__).parent / "runs" / "1" / "ring-the-guest" / "edit.json"
    kept = json.loads(at.read_text())
    return base, {**kept["changes"], "decisions": kept["decisions"]}


def test_a_join_that_can_be_left_waiting_goes_back_to_the_architect():
    base, answer = _desk()
    edit, why = a.verdict(base, json.dumps(answer))
    assert edit is None and [r.cls for r in why] == [a.WAITS]
    assert "input 1 comes even where FindRoom.taken does not" in why[0].detail
    # Fed from the same role twice, nothing waits.
    desk = answer["graphs"]["BookingDesk"]
    desk["nodes"][0] |= {"inputs": ["Booking", "Booking", "Notifier<front-desk>"], "ensures": []}
    del desk["nodes"][0]["discharges_trust"]
    desk["add_edges"][1]["from"] = "FindRoom.taken"
    edit, why = a.verdict(base, json.dumps(answer))
    assert edit is not None, why


def test_no_committed_graph_has_a_join_that_can_be_left_waiting():
    assert [a.waiting(a.load(s)) for s in a.SYSTEMS] == [[]] * len(a.SYSTEMS)
