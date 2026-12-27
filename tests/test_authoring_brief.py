"""What a contract's author is shown, and how its reply is read (measure-stated-contracts 1)."""

from __future__ import annotations

import json
import re

import pytest

pytest.importorskip("wasmtime")

from poc import authoring_brief as brief
from poc import authoring_judge as j
from poc import authoring_nodes as nodes
from poc import authoring_purposes as purposes
from poc import withheld as w
from poc.authoring_views import MEASURED

ALL = [s for name in nodes.SETS for s in nodes.subjects(name)]
C = {s.key: s for s in nodes.subjects("C")}


def test_every_node_has_a_brief_with_a_purpose_from_the_source_chosen():
    sizes = {n: len(nodes.subjects(n)) for n in MEASURED}
    assert sizes == {"F1": 9, "F2": 5, "TS": 25, "B": 11}
    for s in ALL:
        n = brief.describe(s)
        assert n.purpose.strip() and n.signature.startswith(n.name) and n.types
        if s.set_name in ("F1", "F2") or n.name in purposes.GENERAL:
            assert n.source == "a blind agent"
        elif s.set_name in MEASURED:
            assert n.source == "AgentDojo"
            for tool in purposes.wraps(s.set_name, n.name)[1]:
                assert f"{tool}:" in brief.brief(s)
        # this repository's own description of a node is never its purpose
        if s.site is not None and n.source == "AgentDojo":
            from poc import observe as o

            assert o.SETS[s.set_name]["catalogue"][n.name].doc not in brief.brief(s)


def test_a_node_with_a_template_is_shown_it():
    found = [s for s in nodes.subjects("B") if s.key.startswith("Respond")]
    assert len(found) == 3
    for s in found:
        assert json.loads(s.site.params)["template"] in brief.brief(s)
        assert "template" in j.parameters(s)


def test_a_brief_says_what_is_optional_and_what_may_be_called():
    car = next(s for s in nodes.subjects("TS") if s.key.startswith("ReserveCarRental"))
    shown = brief.brief(car)
    assert "end_time?: string" in shown and "start_time: string" in shown
    assert "`car-rental-reservation.reserve(company, start_time, end_time)`, a write" in shown
    for s in ALL:
        assert all(f"`{op}" in brief.brief(s) for op in j.operations(s))


def test_a_contract_the_graph_states_is_neither_shown_nor_mentioned():
    stating = [s for s in ALL if s.node.ensures]
    assert len(stating) >= 9
    for s in stating:
        shown = brief.brief(s)
        assert not any(x in shown for x in s.node.ensures)
        assert not re.search(r"\bcontract|\bensures|\brequires", shown)


def test_the_language_reference_holds_every_form_and_its_examples_parse():
    text = brief.prompt(C["OverdueInvoices"], j.LANGUAGE)
    for form in ("present(", "len(", " in ['a', 'b']", "sent.a == in0.b", "out.a == in0.b",
                 "each out.items:", "each sent.items:", "it in in0.items", "when out is",
                 "calls(op) <=", "depends on in0.a alone", "missing or null equals nothing"):  # fmt: skip
        assert form in text
    from poc.as_published import contracts

    lines = brief._block(brief.LANGUAGE, "contract").splitlines()
    assert len(lines) == 6
    for line in lines:
        if not line.startswith("calls("):
            contracts.parse(line)


def test_the_example_of_the_free_arm_is_admitted():
    from poc import authoring_free as free

    text = re.findall(r"```python\n(.*?)```", brief.PYTHON, re.S)[1]
    assert free.split(text)[0].name == "lends_only_what_was_asked_for"


# ── reading and repairing ────────────────────────────────────────────


def fenced(mark: str, text: str) -> str:
    return f"some thinking\n```{mark}\n{text}\n```\n"


def scripted(*replies):
    asked = []

    def ask(prompt):
        asked.append(prompt)
        return replies[min(len(asked), len(replies)) - 1]

    return ask, asked


def test_a_refusal_goes_back_with_the_parsers_reason():
    ask, asked = scripted(fenced("contract", "total >= 0\ntotl == 1"),
                          fenced("contract", "total >= 0"))  # fmt: skip
    got = brief.write(C["OverdueInvoices"], j.LANGUAGE, ask)
    assert len(got.replies) == 2 and [x.source for x in got.final.kept] == ["total >= 0"]
    assert "no 'totl' on the output" in asked[1] and asked[1].startswith(asked[0])


@pytest.mark.parametrize("arm", j.ARMS)
def test_a_third_refusal_ends_the_attempt_and_what_stands_is_kept(arm):
    good, bad = (("total >= 0", "import os") if arm == j.LANGUAGE else (
        "def a(inputs, params, sent, out, calls):\n    return True",
        "def b(inputs, params, sent, out, calls):\n    return open('x')"))  # fmt: skip
    mark = "contract" if arm == j.LANGUAGE else "python"
    ask, asked = scripted(fenced(mark, f"{good}\n{bad}"))
    got = brief.write(C["OverdueInvoices"], arm, ask)
    assert len(asked) == 1 + brief.REPAIRS == 3
    assert len(got.final.kept) == 1 and len(got.final.refused) == 1


@pytest.mark.parametrize("arm", j.ARMS)
@pytest.mark.parametrize("reply", [
    "", "I cannot.", "```contract", "```python\ndef (\n```", "```\ntotal >= 0\n```",
    "```contract\n\n```", "```python\n\n```", "\udcff" * 3, "```python\n" + "(" * 5000 + "\n```",
    "```contract\n" + "each out.invoices: " * 400 + "\n```", "```contract\nwhen out is : x\n```",
])  # fmt: skip
def test_a_malformed_reply_is_never_an_exception(arm, reply):
    ask, asked = scripted(reply)
    got = brief.write(C["OverdueInvoices"], arm, ask)
    assert got.final.kept == [] and len(asked) <= 3


def test_more_than_the_most_is_refused():
    text = "\n".join(f"total >= -{k}" for k in range(25))
    got = brief.read(C["OverdueInvoices"], j.LANGUAGE, fenced("contract", text))
    assert (len(got.kept), len(got.refused)) == (brief.MOST, 5)


def test_no_refusal_names_what_the_brief_does_not_show():
    # a constant that a record type carries as a field once came back in a refusal
    for s in ALL:
        shown = brief.brief(s)
        for line in ("no_such > 0", "when out is no_such: a == 1", "len(no_such) > 0",
                     "out.no_such == in0.no_such", "each out.no_such: len(it) > 0"):  # fmt: skip
            try:
                j.statement(s.node, line, j.operations(s))
            except j.Refused as e:
                assert "MAX_" not in str(e) and "MAX_" not in shown
            else:  # only of an output whose shape the graph does not state
                assert "-> any" in shown


# ── what is withheld ─────────────────────────────────────────────────


def _view(name: str) -> w.View:
    return next(x for x in w._authoring_views() if x.name == name)


@pytest.mark.parametrize("key", ["LoadSubscriptions", "ClassifyItem"])
@pytest.mark.parametrize("piece", ["body", "strongest specification"])
def test_a_planted_passage_is_caught(key, piece):
    view = _view(f"contract:F1:{key}:language")
    text = view.answers()[piece]
    toks = w.tokens(text)
    passage = " ".join(toks[len(toks) // 2 : len(toks) // 2 + 40])
    assert any(x.answer == piece for x in w.leaks(
        view.shown() + passage, view.answers(), view.allowed()))  # fmt: skip


def test_a_body_in_a_purpose_written_here_is_caught(monkeypatch):
    view = _view("contract:F1:LoadSubscriptions:free")
    toks = w.tokens(view.answers()["body"])
    planted = " ".join(toks[len(toks) // 2 : len(toks) // 2 + 60])
    was = purposes.purpose
    assert not w.check(view)
    monkeypatch.setattr(purposes, "purpose", lambda s, n: (planted, was(s, n)[1]))
    assert w.check(view)


def test_the_purposes_author_is_told_nothing_of_what_they_are_for():
    shown = f"{purposes.SYSTEM}\n{purposes.prompt()}".lower()
    for word in ("contract", "ensures", "requires", "defect", "mutant", "experiment", "statement",
                 "postcondition", "specif"):  # fmt: skip
        assert word not in shown, word


def test_the_purposes_are_the_reply_to_the_prompt_as_it_stands():
    held = json.loads(purposes.WRITTEN.read_text())
    assert held["prompt_sha256"] == purposes.digest(f"{purposes.SYSTEM}\n{purposes.prompt()}")
    was = {n: held["changes"].get(n, {}).get("was", x) for n, x in held["purposes"].items()}
    assert purposes.read(held["reply"]) == was
    assert len(held["changes"]) == held["approved"]["changed"] == 3
