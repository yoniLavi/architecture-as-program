"""The vocabulary enumerator and the partition (weave 8.0c), and P's classified record."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

pytest.importorskip("wasmtime")

from poc import observe as o
from poc import vocabulary as v
from poc.as_published import contracts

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
    returned = None if out is None else {"tag": "ok", "value": out}
    return v.View((given,), o.Observation(crossings=crossings, model_calls=calls, output=out,
                                          returned=returned, **kw))  # fmt: skip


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
            assert v.attribute(m["callers"]) == {k: m[k] for k in v.attribute(m["callers"])}


def test_the_summary_is_computed_from_the_rows():
    assert json.loads(json.dumps(v.summary(RECORD["mutants"]))) == RECORD["summary"]
    for side in ("silent", "loud"):
        assert RECORD["summary"][side]["classes"][v.MISSED] == 0


def test_the_loud_and_the_silent_partition_the_defects():
    s = RECORD["summary"]
    assert s["silent"]["coverage"]["of"] + s["loud"]["coverage"]["of"] == s["together"]["of"]
    for part in ("silent", "loud"):
        assert sum(s[part]["classes"].values()) == s[part]["coverage"]["of"]
        assert sum(f["of"] for f in s[part]["by_function"].values()) == s[part]["coverage"]["of"]


def test_the_pilot_shows_both_ends_of_silent_coverage():
    """Under the vocabulary as it is: free text, of which nothing can be said, and a
    payment, whose fields `sent` names."""
    by = RECORD["summary"]["silent"]["by_subject"]
    assert (by["lib_free_text"]["covered"], by["lib_free_text"]["of"]) == (0, 12)
    assert by["lib_pay_fixture"]["share"] >= 0.75
    assert RECORD["summary"]["silent"]["atom_kinds"]["relational"] >= 3


def test_a_body_that_got_something_wrong_across_did_not_merely_stop():
    def got(*sent, output=None):
        return o.Observation(output=output, crossings=[
            {"operation": "email.send", "args": {"to": x}, "scoped": [], "outcome": out}
            for x, out in sent])  # fmt: skip

    ref = got(("a", "answered"), ("b", "answered"), output=1)
    assert v.stops_short(ref, got())
    assert v.stops_short(ref, got(("a", "answered")))
    assert v.stops_short(ref, got(("z", "refused")))  # refused: nothing got across
    assert not v.stops_short(ref, got(("z", "answered")))  # sent wrongly, then failed
    assert not v.stops_short(ref, got(("b", "answered")))  # out of the reference's order
    assert not v.stops_short(ref, got(("a", "answered"), output=1))
    # The service turned it away, but it was asked: a wrong payment the bank refused.
    assert not v.stops_short(ref, got(("z", "error")))
    asked = got(("a", "error"), ("a", "error"))
    assert v.stops_short(asked, got(("a", "error")))
    assert not v.stops_short(asked, got(*[("a", "error")] * 19))


# ── silent and loud, case by case (the 8.1 review) ───────────────────


def test_a_refusal_where_loud_does_not_cover_harm_done_where_silent():
    """Three of P's five covered silent defects were counted so: a wrong event sent in one
    case, and a refusal in another where the body merely stopped."""
    reference = [_view(), _view()]
    wrong = _view(kind="b")  # which kind is free: no statement says
    refused = _view(None, sent=[], refusal="capability")
    kept = [x for x in v.strongest(NODE, reference) if "kind" not in x.source]
    found = v.judge(NODE, reference, [wrong, refused], kept)
    assert found["silent"]["class"] == v.NOT and found["loud"]["class"] == v.CAUGHT
    caller = {**found, "wide": None}
    got = v.attribute({"s": caller})
    assert (got["side"], got["class"], got["caught_only_where_loud"]) == ("silent", v.NOT, True)
    # Another caller where it is only loud and caught changes nothing.
    loud = {"silent": None, "loud": caller["loud"], "wide": None}
    assert v.attribute({"s": caller, "t": loud})["class"] == v.NOT
    assert v.attribute({"t": loud})["side"] == "loud"


def _nodes_and_references() -> list[tuple[v.Node, list[v.View]]]:
    """Every node of entry 02's sets, with what its shipped reference does on its cases."""
    from poc import sets
    from poc.observe_typed import shipped

    out = []
    for name in sets.FIRST:
        for subject, made in sets.cases(name).items():
            for g in sets.groups(name, made):
                index = g.index[::5]
                views = [v.View(sets.inputs_of(made[i]), sets.observe(made[i], shipped(subject)))
                         for i in index]  # fmt: skip
                out.append((g.node, views))
    return out


@pytest.fixture(scope="module")
def every_node():
    return _nodes_and_references()


def test_a_reference_has_no_defect_against_itself(every_node):
    for node, views in every_node:
        assert v.judge(node, views, views) == {"silent": None, "loud": None}, node.name
        kept = v.strongest(node, views)
        assert not any(v.violations(atom, views)[1] for atom in kept), node.name


def test_stating_more_never_lowers_a_class_and_every_class_is_one_of_four(every_node):
    """Over every real node: one case is changed each way a body can go wrong, and each
    result is judged as the graph states it and with the whole of SVS(R) stated."""
    from dataclasses import replace

    changed = 0
    for node, views in every_node:
        whole = [a.source for a in v.strongest(node, views) if a.predicate is not None]
        fuller = replace(node, ensures=tuple(dict.fromkeys((*node.ensures, *whole))))
        for bad in (
            replace(views[0].obs, output=None, returned=None, crossings=[], refusal="trap"),
            replace(views[0].obs, crossings=[*views[0].obs.crossings] * 2, model_calls=9),
            replace(views[0].obs, output={"text": ["x"]}, returned={"tag": "ok", "value": 1}),
        ):
            got = [v.View(views[0].inputs, bad), *views[1:]]
            before, after = v.judge(node, views, got), v.judge(fuller, views, got)
            assert [s is None for s in before.values()] == [s is None for s in after.values()]
            for side, one in before.items():
                if one is not None:
                    changed += 1
                    ranks = [v.PRECEDENCE.index(x["class"]) for x in (after[side], one)]
                    assert ranks[0] <= ranks[1], (node.name, one, after[side])
    assert changed > 50


def test_covered_everywhere_asks_more_than_covered_somewhere():
    reference = [_view(), _view()]
    said, unsaid = _view(ok=False), _view(kind="b")
    kept = [x for x in v.strongest(NODE, reference) if "kind" not in x.source]
    both = v.judge(NODE, reference, [said, unsaid], kept)["silent"]
    assert both["class"] == v.STATABLE and not both["everywhere"]
    one = v.judge(NODE, reference, [said, reference[1]], kept)["silent"]
    assert one["class"] == v.STATABLE and one["everywhere"]


def test_what_the_record_covers_everywhere_is_part_of_what_it_covers():
    for side in ("silent", "loud"):
        part = RECORD["summary"][side]
        assert part["coverage_on_every_case"]["covered"] <= part["coverage"]["covered"]
        subjects = part["adequacy_gap_by_subject"]
        assert set(subjects) == set(part["by_subject"])


def test_a_defect_is_classed_in_each_family_by_statements_about_its_parts():
    """One silent case blanks a payee, which a statement covers, and prose, which none does."""
    node = v.Node(
        "Pay", (("result", "any"),), ((("recipient", "string"), ("subject", "string")),),
        pays=(("recipient", "string"),),
    )  # fmt: skip
    given = {"recipient": "R", "subject": "s"}

    def view(**sent):
        args = {**given, **sent}
        crossing = {"operation": "payments.send", "args": args, "scoped": [], "outcome": "answered"}
        out = {"result": 1}
        return v.View((given,), o.Observation(output=out, crossings=[crossing],
                                              returned={"tag": "ok", "value": out}))  # fmt: skip

    reference = [view()]
    both = v.judge(node, reference, [view(recipient="", subject="")])["silent"]
    assert both["class"] == v.STATABLE
    assert both["families"] == {v.STRUCTURED: v.STATABLE, v.FREE: v.NOT}
    assert v.judge(node, reference, [view(subject="")])["silent"]["families"] == {v.FREE: v.NOT}


@pytest.mark.parametrize(
    ("part", "name"),
    [
        ("crossings[0].args.cc.count", "crossings.email.send.cc"),
        ("crossings.count", "crossings.count"),
        ("returned.value.entries[2].title", "returned.entries.title"),
        ("returned.value.value.text", "returned.text"),
        ("returned.tag", "returned"),
        ("refusal", "refusal"),
    ],
)
def test_a_differing_part_is_named_as_a_statement_names_it(part, name):
    crossing = {"operation": "email.send", "args": {}, "scoped": [], "outcome": "answered"}
    obs = o.Observation(crossings=[crossing])
    assert v.named(part, obs, obs) == name
