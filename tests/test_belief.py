"""What the experiment believes, before and after its data (weave 8.1)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

pytest.importorskip("numpy")

from poc import belief as b
from poc.architect.cost_model import COARSE
from poc.vocabulary import FREE, NOT, STATABLE, STRUCTURED

REPO = Path(__file__).resolve().parents[1]
P = json.loads((REPO / "poc" / "seeds" / "P-belief.json").read_text())
WORTH = json.loads((REPO / "poc" / "seeds" / "belief-worth.json").read_text())


def test_the_stated_prior_is_the_one_the_docstring_and_the_draft_state():
    passed, prose = (b.said(b.before(b.STATED[f], 6)) for f in (STRUCTURED, FREE))
    assert passed["median"] == pytest.approx(0.50, abs=0.02)
    assert passed["interval_90"] == pytest.approx([0.17, 0.83], abs=0.03)
    assert prose["median"] == pytest.approx(0.20, abs=0.02)
    assert prose["interval_90"] == pytest.approx([0.04, 0.57], abs=0.03)
    made = b.contrast([(1, 1)] * 6, [(1, 0)] * 8, COARSE)
    assert made["stated"]["before"]["both"] == pytest.approx(0.38, abs=0.03)
    assert made["weak"]["before"]["both"] == pytest.approx(0.17, abs=0.03)


def test_with_no_defects_a_belief_does_not_move():
    for prior in (b.WEAK, *b.STATED.values()):
        start, end = (b.said(x) for x in (b.before(prior, 1), b.after(prior, [], COARSE)))
        assert end["median"] == pytest.approx(start["median"], abs=0.03)
    # Nor do the claims, which compare two such beliefs: their draws once came from one
    # seed, and `twice` moved with no data at all (the fourth 8.1 review).
    made = b.contrast([], [], COARSE)
    for prior in ("stated", "weak"):
        for claim, p in made[prior]["before"].items():
            assert made[prior]["after"][claim] == pytest.approx(p, abs=0.03), (prior, claim)
    assert made["seen"] is None and not made["the_priors_agree"]


def test_data_move_the_belief_their_way_and_reproduce():
    start = b.contrast([], [], COARSE)["stated"]["after"]["both"]
    held = b.contrast([(4, 4)] * 6, [(4, 0)] * 6, COARSE)
    broken = b.contrast([(4, 0)] * 6, [(4, 0)] * 6, COARSE)
    assert held["stated"]["after"]["both"] > 0.95 > start
    assert broken["stated"]["after"]["both"] < 0.05 < start
    assert held == b.contrast([(4, 4)] * 6, [(4, 0)] * 6, COARSE)


def test_a_prior_that_speaks_for_the_data_is_said_to():
    """One defect of each kind says little, so the two priors still disagree; many defects
    bring them together. With none of one kind there is nothing to agree on."""
    assert not b.contrast([(1, 1)], [(1, 0)], COARSE)["the_priors_agree"]
    assert not b.contrast([], [(6, 0)] * 8, COARSE)["the_priors_agree"]
    sure = b.contrast([(6, 6)] * 8, [(6, 0)] * 8, COARSE)
    assert sure["the_priors_agree"] and set(sure["gap"]) == {"half", "twice", "both"}


def test_what_is_seen_is_told_apart_from_what_is_believed():
    made = b.contrast([(1, 1)] * 4, [(1, 0)] * 4, COARSE)
    assert made["seen"] == {"half": True, "twice": True, "both": True}
    assert made["stated"]["after"]["both"] < 0.95  # four of four, and still not certain


def test_a_function_with_many_mutants_does_not_set_the_figure():
    made = b.said(b.after(b.WEAK, [(60, 0), (2, 2), (2, 2), (2, 2)], COARSE))
    # 6 of 66 defects are covered, and three functions of four are.
    assert made["median"] > 0.5


def test_a_defect_counts_in_every_family_it_shows_in_whatever_its_class():
    """Filed under its best caller's family alone, an uncovered defect in a payment's field
    left the count, and the covered ones stayed (the fourth 8.1 review)."""

    def row(function, families, cls=NOT, side="silent") -> dict:
        return {"unit": "u", "function": function, "class": cls, "side": side,
                "families": families}  # fmt: skip

    rows = [row("f", {STRUCTURED: STATABLE, FREE: NOT}, STATABLE), row("f", {STRUCTURED: NOT}),
            row("g", {FREE: NOT}), row("g", {FREE: NOT}, side="loud"),
            {"unit": "u", "function": "f", "class": "gate-refused"}]  # fmt: skip
    assert b.by_function(rows, "silent") == [(2, 1), (1, 0)]
    assert b.by_function(rows, "silent", STRUCTURED) == [(2, 1)]
    assert b.by_function(rows, "silent", FREE) == [(1, 0), (1, 0)]
    assert b.by_function(rows, "loud") == [(1, 0)]


def test_the_pilot_s_belief_is_marked_a_demonstration_and_matches_its_counts():
    rows = json.loads((REPO / "poc" / "seeds" / "P-classified.json").read_text())
    assert P["demonstration"] is True
    for side in ("silent", "loud"):
        seen = rows["summary"][side]["coverage"]
        assert (P[side]["covered"], P[side]["of"]) == (seen["covered"], seen["of"])


def test_a_run_of_this_size_can_move_the_belief_either_way():
    for size in WORTH:
        assert size["after_where_false"] < size["before"] < size["after_where_true"]
