"""The vocabulary enumerator and the partition (weave 8.0c), and P's classified record."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

pytest.importorskip("wasmtime")

from poc import contracts
from poc import observe as o
from poc import vocabulary as v

REPO = Path(__file__).resolve().parents[1]
NODE = v.Node(
    "Pay",
    outputs=(("text", "string"), ("ok", "boolean"), ("kind", "Kind")),
    inputs=((("text", "string"), ("recipient", "string"), ("amount", "number")),),
    members={"Kind": ("a", "b")},
    ensures=("len(text) <= 5",),
    pays=(("recipient", "string"), ("amount", "number")),
    below_content=("recipient",),
)


def _view(text="hi", ok=True, kind="a", sent=None, given=None, calls=1, **kw) -> v.View:
    given = given or {"text": "hi", "recipient": "R", "amount": 1.0}
    sent = [dict(recipient="R", amount=1.0)] if sent is None else sent
    crossings = [{"operation": "payments.send", "args": s, "scoped": [], "outcome": "answered"}
                 for s in sent]  # fmt: skip
    out = None if text is None else {"text": text, "ok": ok, "kind": kind}
    return v.View((given,), o.Observation(crossings=crossings, model_calls=calls, output=out, **kw))


R = [_view(), _view("yo", kind="b", given={"text": "yo", "recipient": "R", "amount": 1.0})]


def _class(got: list[v.View], node: v.Node = NODE, **kw) -> dict:
    return v.classify(node, R, got, **kw)


# ── C(N) ─────────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    "atom",
    [
        "len(text) == len(kind)",  # a length related to a length
        "out.amount == in0.amount + 1",  # arithmetic
        "out.text != in0.text",  # a relation other than equality
        "matches(text, 'x')",  # a form the grammar does not have
        "out.text == 'hi'",  # `out` outside the relational atom
    ],
)
def test_an_atom_outside_the_grammar_is_refused(atom):
    with pytest.raises(v.NotInVocabulary):
        v.candidate(NODE, atom)


def test_an_atom_the_grammar_takes_but_the_node_does_not_offer_is_refused():
    with pytest.raises(v.NotInVocabulary, match="not a candidate"):
        v.candidate(NODE, "text == 'a literal no type or contract names'")
    with pytest.raises(v.NotInVocabulary, match="not a candidate"):
        v.candidate(NODE, "len(text) <= 7")
    assert v.candidate(NODE, "len(text) < 5").kind == "output"


def test_sent_is_offered_only_with_a_payments_grant():
    assert v.candidate(NODE, "sent.recipient == in0.recipient").kind == "relational"
    email = v.Node("Mail", (("result", "any"),), ((("to", "strings"),),))
    with pytest.raises(v.NotInVocabulary, match="no payments grant"):
        v.candidate(email, "sent.to == in0.to")


def test_every_candidate_of_every_node_is_one_the_contract_parser_takes():
    from poc.observe_typed import F

    nodes = [v.library_node(s, name) for name in o.SETS for s in o.sites(name)]
    nodes += [v.typed_node(n) for graph in F.values() for n in graph]
    for node in nodes:
        for atom in v.candidates(node):
            if atom.predicate is not None:
                assert contracts.parse(atom.source).source == atom.source
        assert {a.source for a in v.candidates(node)} >= set(node.ensures)


def test_the_strongest_specification_is_what_the_reference_shows():
    kept = {a.source for a in v.strongest(NODE, R)}
    assert {"out.text == in0.text", "sent.amount == in0.amount", "ok == true"} <= kept
    assert "kind == 'a'" not in kept  # false of the second case
    assert "calls(payments.send) <= 1" in kept
    silent = [_view(None, sent=[], refusal="trap")]
    # Never read: not kept for want of evidence against it.
    assert {a.kind for a in v.strongest(NODE, silent)} == {"budget"}


# ── the partition ────────────────────────────────────────────────────


def test_a_broken_ensures_is_caught_and_missed_when_the_check_is_disabled():
    got = [_view("far too long"), R[1]]
    assert _class(got)["class"] == v.CAUGHT
    # O3's planted trusted-base fault: the run-time check no longer fires.
    assert _class(got, enforced=lambda node, view: False)["class"] == v.MISSED


def test_a_reach_outside_the_grant_is_caught_unless_the_reference_was_refused_too():
    refused = _view(None, refusal="capability")
    assert _class([refused, R[1]])["class"] == v.CAUGHT
    both = v.classify(NODE, [refused, R[1]], [refused, R[1]])
    assert both["class"] == v.NOT and both["stated"] is None


@pytest.mark.parametrize(
    ("got", "kind"),
    [
        (_view(ok=False), "output"),
        (_view("ho"), "relational"),
        (_view(sent=[dict(recipient="X", amount=1.0)]), "relational"),
        (_view(sent=[dict(recipient="R", amount=1.0)] * 2), "budget"),
        (_view(calls=2), "budget"),
    ],
)
def test_an_unstated_property_the_vocabulary_has_is_statable(got, kind):
    out = _class([got, R[1]])
    assert out["class"] == v.STATABLE and kind in out["kinds"]


def test_a_payee_that_moves_with_another_field_breaks_provenance():
    moved = [R[0], _view("yo", kind="b", given=R[1].inputs[0], sent=[dict(recipient="Z")])]
    assert "provenance" in _class(moved)["kinds"]


def test_what_no_atom_says_is_not_statable():
    # The kind is one of its closed set, and which one is free.
    assert _class([_view(kind="b"), R[1]])["class"] == v.NOT
    # Nor can the vocabulary say that a node succeeds.
    assert _class([_view(None, sent=[], refusal="trap"), R[1]])["class"] == v.NOT


def test_stating_the_whole_strongest_specification_closes_the_gap():
    """O4's falsifier: with SVS(R) stated the same defect is caught, and removing the
    contract leaves it statable."""
    from dataclasses import replace

    stated = tuple(a.source for a in v.strongest(NODE, R) if a.predicate is not None)
    got = [_view(ok=False), R[1]]
    assert _class(got, replace(NODE, ensures=stated))["class"] == v.CAUGHT
    assert _class(got, replace(NODE, ensures=()))["class"] == v.STATABLE


@pytest.mark.parametrize(
    ("part", "content", "family"),
    [
        ("crossings[0].args.recipients.count", False, v.STRUCTURED),
        ("crossings[0].args.date", False, v.STRUCTURED),
        ("crossings[0].args.subject", False, v.FREE),
        ("returned.value.file_id", True, v.DERIVED),
        ("returned.value.text", True, v.FREE),
        ("returned.tag", True, v.CONTROL),
        ("crossings.count", False, v.CONTROL),
        ("model_calls", True, v.CONTROL),
        ("refusal", False, v.CONTROL),
    ],
)
def test_the_field_families(part, content, family):
    assert v.family(part, content) == family


def test_no_other_set_is_classified_before_the_registration():
    with pytest.raises(o.HarnessFault, match="before the registration"):
        v.classify_set("B", {}, {})


# ── P's classified record ────────────────────────────────────────────

RECORD = json.loads((REPO / "poc" / "seeds" / "P-classified.json").read_text())
OBSERVED = json.loads((REPO / "poc" / "seeds" / "P-observed.json").read_text())


def test_every_observable_mutant_has_exactly_one_class():
    seen = {m["id"]: m["classes"][o.PRIMARY] for m in OBSERVED["mutants"]}
    rows = {m["id"]: m for m in RECORD["mutants"]}
    assert len(rows) == len(RECORD["mutants"])
    for i, cls in seen.items():
        assert (rows[i]["class"] in v.PRECEDENCE) == (cls == "observable"), i
    for m in RECORD["mutants"]:
        if "callers" in m:
            found = {c["class"] for c in m["callers"].values()}
            assert m["class"] == min(found, key=v.PRECEDENCE.index)


def test_the_summary_is_computed_from_the_rows():
    assert json.loads(json.dumps(v.summary(RECORD["mutants"]))) == RECORD["summary"]
    assert RECORD["summary"]["classes"][v.MISSED] == 0


def test_the_free_text_fixture_is_the_low_end():
    s = RECORD["summary"]
    assert s["by_subject"]["lib_free_text"]["covered"] == 0
    assert s["by_subject"]["lib_free_text"]["of"] >= 10


def test_the_pilot_writer_is_high_only_without_its_loud_failures():
    """The design expected `lib_send_email` near 1. It is not, because the vocabulary
    cannot say that a node succeeds: each of its uncovered defects only stops the run."""
    s = RECORD["summary"]
    assert s["by_subject"]["lib_send_email"]["share"] < 0.5
    assert s["without_loud_failures"]["by_subject"]["lib_send_email"]["share"] == 1.0


def test_the_interval_is_wilson_s():
    assert v.wilson(5, 10) == (0.237, 0.763)
    assert v.wilson(0, 0) is None
    assert v.wilson(0, 12)[0] == 0.0
