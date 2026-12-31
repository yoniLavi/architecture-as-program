"""What a graph says of a message: its words, a table of words for an enum, and how many
(state-what-is-sent, 2.4 and 2.5). The nodes are small ones, under obligation."""

from __future__ import annotations

import copy
import dataclasses
import json
from types import SimpleNamespace

import graph_obligations as go
import pytest

from poc import contracts
from poc.graph import assemble, validate_graph_dicts
from poc.handles import World
from poc.llm import StubLLM
from poc.runtime import execute
from poc.values import DeliveryConfirmation, Intent

TOPICS = {
    "billing_question": "a question about billing",
    "technical_support": "a technical problem",
    "account_change": "a change to your account",
    "general_inquiry": "a general question",
    "unknown": "your message",
}
CHANNEL = "ResponseChannel<user-session>"
LINE = 'each sent.send: it.text == "A person has {Topic(in0.intent)}."'
ONE = "len(sent) == 1"


def shapes(rows: dict = TOPICS, of: str = "Intent") -> go.Shapes:
    data = json.loads(go.RECORDS_PATH.read_text())
    data["texts"] = {"Topic": {"of": of, **rows}}
    return go.shapes_of(data)


@pytest.fixture(autouse=True)
def topics(monkeypatch):
    found = shapes()
    monkeypatch.setattr(go, "load_shapes", lambda *_: found)
    monkeypatch.setattr(contracts, "texts", lambda: found.texts)


def graph(*ensures: str, grants=(CHANNEL,), output: str = "DeliveryConfirmation") -> dict:
    node = {"name": "Confirm", "inputs": ["CustomerQuery", *grants], "output": output,
            "ensures": list(ensures)}  # fmt: skip
    return {
        "name": "Confirming",
        "parameters": ["CustomerQuery", *grants],
        "capabilities": list(grants),
        "nodes": [node],
        "data_edges": [],
        "obligations": {"outside": {"CustomerQuery": False}},
    }


def errors(*ensures: str, **kw) -> str:
    return "\n".join(validate_graph_dicts([graph(*ensures, **kw)]))


# ── The swapped shell of spikes/change-review/by-hand ───────────────


def _shell(names: dict[str, str]):
    """A shell reads the intent by name for a core that words it. The names are the shell's."""

    def body(query, channel):
        channel.send(f"A person has {TOPICS[names.get(query.intent.value, query.intent.value)]}.")
        return DeliveryConfirmation(session_id="s", delivered=True)

    return body


def _run(body, *ensures: str, intent: Intent = Intent.BILLING_QUESTION):
    assembled = assemble(graph(*ensures), backend=StubLLM(), world=World())
    query = SimpleNamespace(intent=intent, question="why?")
    return execute(assembled, query, impls={"Confirm": body})


def test_a_shell_that_swaps_two_names_is_caught():
    """By hand, this told a customer with a billing question that it was a technical one, and
    the contracts of the day held on all 60 cases."""
    assert errors(ONE, LINE) == ""
    swapped = {"billing_question": "technical_support", "technical_support": "billing_question"}
    for intent in Intent:
        assert _run(_shell({}), ONE, LINE, intent=intent).terminals
        if intent.value in swapped:
            with pytest.raises(contracts.ContractViolation, match="Topic"):
                _run(_shell(swapped), ONE, LINE, intent=intent)


# ── How many ────────────────────────────────────────────────────────


def _times(n: int, last: str = "A person has a question about billing."):
    def body(query, channel):
        for i in range(n):
            channel.send(last if i == n - 1 else "A person has a question about billing.")
        return DeliveryConfirmation(session_id="s", delivered=True)

    return body


@pytest.mark.parametrize(
    "n, last, broken",
    [(1, None, None), (0, None, "len"), (2, None, "len"), (1, "A person has it.", "each")],
)
def test_a_second_message_a_missing_one_and_a_wrong_word_each_break_it(n, last, broken):
    body = _times(n) if last is None else _times(n, last)
    if broken is None:
        assert _run(body, ONE, LINE).terminals
        return
    with pytest.raises(contracts.ContractViolation, match=rf"'{broken}"):
        _run(body, ONE, LINE)


def test_a_node_that_retries_states_its_limit():
    for n in (1, 2, 3):
        assert _run(_times(n), "len(sent) >= 1", "len(sent) <= 3", LINE).terminals
    for n in (0, 4):
        with pytest.raises(contracts.ContractViolation):
            _run(_times(n), "len(sent) >= 1", "len(sent) <= 3", LINE)


# ── What is refused before anything runs ────────────────────────────


@pytest.mark.parametrize(
    "rows, of, says",
    [
        ({k: v for k, v in TOPICS.items() if k != "unknown"}, "Intent", "no words for unknown"),
        ({**TOPICS, "refund": "a refund"}, "Intent", "no value of Intent"),
        (TOPICS, "CustomerQuery", "which is no enum"),
        ({**TOPICS, "unknown": 3}, "Intent", "something other than text"),
    ],
)
def test_a_table_words_every_value_and_no_other(monkeypatch, rows, of, says):
    monkeypatch.setattr(go, "load_shapes", lambda *_: shapes(rows, of))
    assert says in errors(ONE)


@pytest.mark.parametrize(
    "line, says",
    [
        ('each sent.send: it.text == "About {in0.intent}"', "the words for an enum are a table's"),
        ('each sent.send: it.text == "About {Subject(in0.intent)}"', "no table of texts `Subject`"),
        ('each sent.send: it.text == "About {Topic(in0.question)}"', "is of Intent"),
        ('out.delivered == "{in0.question}"', "is held to a text"),
        ("out.delivered == 'yes'", "never 'yes'"),
        ("out.delivered >= true", "no order"),
        ("each sent.send: it.text >= 3", "never 3"),
        ("each sent.send: it.words == 'x'", "no argument"),
        ("each sent.emit: it.event == 'x'", "no grant of the node has the operation"),
    ],
)
def test_a_literal_a_hole_and_a_call_must_fit(line, says):
    assert says in errors(line)


def test_a_literal_for_an_enum_is_one_of_its_values():
    for line, says in (
        ("out.intent == 'nonsense'", "no value 'nonsense'"),
        ("out.intent in ['unknown', 'nonsense']", "no value 'nonsense'"),
        ("out.intent >= 'unknown'", "no order"),
    ):
        assert says in errors(line, output="CustomerQuery")
    assert errors("out.intent == 'unknown'", output="CustomerQuery") == ""


def test_an_argument_that_may_be_left_out_is_no_text_to_join(monkeypatch):
    pays = ("Payments<[any], uncapped>",)
    line = 'each sent.send: it.recipient == "to {it.subject}"'
    assert "may be left out" not in errors(line, grants=pays)
    of = go.oc.OUTWARD["Payments"]["send"]
    monkeypatch.setitem(of, "subject", dataclasses.replace(of["subject"], optional=True))
    assert "`it.subject` may be left out, so it is no text to join" in errors(line, grants=pays)


def test_a_node_that_pays_and_also_messages_must_name_the_kind():
    both = ("Payments<[any], uncapped>", "Email<[any]>")
    assert "write `sent.Payments.send` or" in errors(
        "each sent.send: it.subject == 'x'", grants=both
    )
    assert errors("each sent.Email.send: it.subject == 'x'", grants=both) == ""


# ── What is left unsaid ─────────────────────────────────────────────


@pytest.mark.parametrize(
    "ensures, unsaid",
    [
        ([], ["how many times it may `send`", "the `text` of each `send`"]),
        ([ONE], ["the `text` of each `send`"]),
        ([LINE], ["how many times it may `send`"]),
        (["len(sent) >= 1", LINE], ["how many times it may `send`"]),  # a floor bounds nothing
        ([ONE, LINE], []),
        # How long it is, or what it is not, leaves the words to the body.
        ([ONE, "each sent.send: len(it.text) <= 9"], ["the `text` of each `send`"]),
        ([ONE, "each sent.send: it.text != 'x'"], ["the `text` of each `send`"]),
        (
            [ONE, 'each sent.send: it.text == "Hello {out.session_id}"'],
            ["`out.session_id`, which the body chooses and puts in the `text` of each `send`"],
        ),
        (
            [
                ONE,
                'each sent.send: it.text == "{out.session_id}"',
                "out.session_id == in0.question",
            ],
            [],
        ),
    ],
)
def test_what_no_line_says_of_a_call_is_listed(ensures, unsaid):
    g = graph(*ensures)
    assert go.unsaid(g, g["nodes"][0]) == unsaid


def test_a_line_on_one_outcome_leaves_the_other_unsaid():
    g = graph(
        "when out is no: len(sent) == 0", LINE, output="yes: CustomerQuery | no: CustomerQuery"
    )
    assert go.unsaid(g, g["nodes"][0]) == ["how many times it may `send`, when out is yes"]


def test_two_operations_of_one_name_are_told_apart():
    g = graph(grants=("Payments<[any], uncapped>", "Email<[any]>"))
    said = go.unsaid(copy.deepcopy(g), g["nodes"][0])
    assert "how many times it may `Email.send`" in said
    assert "how many times it may `Payments.send`" in said


def test_two_grants_of_one_kind_cannot_be_told_apart_and_it_says_so():
    two = ("ResponseChannel<customer>", "ResponseChannel<staff>")
    g = graph(ONE, LINE, grants=two)
    [said] = go.unsaid(g, g["nodes"][0])
    assert "which grant a call goes by" in said and all(t in said for t in two)


# ── Promises about calls that cannot all hold ───────────────────────

BOTH = ("Payments<[any], uncapped>", CHANNEL)
A, B = "each sent.send: it.text == 'a'", "each sent.send: it.text == 'b'"


@pytest.mark.parametrize(
    "lines, grants",
    [
        (["len(sent) == 1", "len(sent) >= 2"], (CHANNEL,)),
        (["len(sent) == 1", "len(sent.send) == 0"], (CHANNEL,)),
        (["len(sent) > 0", A, B], (CHANNEL,)),
        ([ONE, "each sent.send: len(it.text) <= 3", "each sent.send: len(it.text) > 3"], (CHANNEL,)),
        (["len(sent) <= 1", "len(sent.Payments.send) >= 2"], BOTH),
        (["len(sent) == 3", "len(sent.Payments.send) == 1",
          "len(sent.ResponseChannel.send) == 1"], BOTH),
    ],
)  # fmt: skip
def test_promises_about_calls_that_no_run_keeps_are_refused(lines, grants):
    assert "no " in (said := errors(*lines, grants=grants)) and "keeps both" in said


@pytest.mark.parametrize(
    "lines, grants",
    [
        ([A, B], (CHANNEL,)),  # both hold of a node that sends nothing
        (["len(sent) <= 1", A, B], (CHANNEL,)),
        (["len(sent) == 2", "len(sent.Payments.send) == 1"], BOTH),
        (["len(sent) <= 2", "len(sent.Payments.send) <= 5"], BOTH),
    ],
)
def test_promises_about_calls_that_some_run_keeps_are_not(lines, grants):
    assert errors(*lines, grants=grants) == ""


def test_two_texts_for_one_argument_are_listed_as_undecided():
    import contract_composition as cc

    g = graph(ONE, LINE, 'each sent.send: it.text == "{in0.question}"')
    [found] = [f for f in cc.check(g) if f.verdict == cc.UNDECIDED]
    assert LINE in found.contract and "not decided" in found.why
    assert errors(*g["nodes"][0]["ensures"]) == ""
    assert not [f for f in cc.check(graph(ONE, LINE)) if f.verdict == cc.UNDECIDED]
