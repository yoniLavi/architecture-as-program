"""The report, on records made by hand (measure-change-review 3.4). Each outcome comes out both
ways, so none of them holds by construction but the one that says so."""

from __future__ import annotations

import pytest

pytest.importorskip("wasmtime")
from poc.change import report as rp
from poc.change.met import NO_STATEMENT, REFUSED, SILENT, STOPPED, VALIDATOR
from poc.change.reviewer import CAUGHT, ELSEWHERE, FALSE_ALARM, MISSED, PASSED, UNREADABLE
from poc.change.views import CODE_EFFECTS, GRAPH, GRAPH_EFFECTS, VIEWS


def change(request: str, kind: str, how: str = STOPPED, by: str = "", **more) -> dict:
    return {
        "change": f"{request}:{kind}", "request": request, "kind": kind, "counts": True,
        "harm": None if kind == "clean" else rp.SHOWN, "met": {"how": how, "by": by, "why": []},
        "place": ["A"], "widens": False, "contract_catches": False, "check_sources": [],
        "decision_names_place": False, **more,
    }  # fmt: skip


def reviews(change: str, view: str, *scores: str, model: str = "m") -> list[dict]:
    return [{"change": change, "view": view, "model": model, "repetition": i, "score": s}
            for i, s in enumerate(scores)]  # fmt: skip


TWO = [change("r1", "flow"), change("r2", "flow")]


def one(changes, rows, model="m"):
    return rp.report(changes, rows)["models"][model]


@pytest.mark.parametrize(("graph", "code", "expected"), [
    (MISSED, CAUGHT, 1.0), (CAUGHT, MISSED, -1.0), (CAUGHT, CAUGHT, 0.0), (ELSEWHERE, CAUGHT, 1.0),
])  # fmt: skip
def test_v1_comes_out_either_way_and_a_wrong_place_is_a_miss(graph, code, expected):
    rows = reviews("r1:flow", GRAPH_EFFECTS, graph) + reviews("r1:flow", CODE_EFFECTS, code)
    got = one(TWO, rows)
    assert got["V1"]["all"]["difference"] == got["V1"]["flow"]["difference"] == expected
    assert got["V1"]["code"]["difference"] is None


@pytest.mark.parametrize(
    ("alone", "seen", "expected"), [(MISSED, CAUGHT, 1.0), (CAUGHT, MISSED, -1.0)]
)
def test_v3_comes_out_either_way(alone, seen, expected):
    rows = reviews("r1:flow", GRAPH, alone) + reviews("r1:flow", GRAPH_EFFECTS, seen)
    assert one(TWO, rows)["V3"]["all"]["difference"] == expected


def test_a_request_weighs_the_same_whatever_was_asked_of_it():
    """Three mistakes and nine reviews of one request, against one of each of another."""
    many = [change("r1", k) for k in rp.KINDS]
    rows = [r for c in many for r in reviews(c["change"], GRAPH, MISSED, MISSED, MISSED)]
    got = one([*many, TWO[1]], [*rows, *reviews("r2:flow", GRAPH, CAUGHT)])["caught"][GRAPH]
    assert got["share"] == 0.5 and (got["reviews"], got["of"], got["requests"]) == (1, 10, 2)


def test_a_mistake_weighs_the_same_however_often_it_was_read():
    pair = [change("r1", "flow"), change("r1", "code")]
    rows = reviews("r1:flow", GRAPH, CAUGHT, CAUGHT, CAUGHT) + reviews("r1:code", GRAPH, MISSED)
    assert one(pair, rows)["caught"][GRAPH]["share"] == 0.5


def test_v1_is_over_the_mistakes_that_both_views_were_read_of():
    rows = [
        *reviews("r1:flow", GRAPH_EFFECTS, MISSED), *reviews("r1:flow", CODE_EFFECTS, UNREADABLE),
        *reviews("r2:flow", GRAPH_EFFECTS, CAUGHT), *reviews("r2:flow", CODE_EFFECTS, CAUGHT),
    ]  # fmt: skip
    got = one(TWO, rows)
    assert got["V1"]["all"] == {"difference": 0.0, "by_request": {"r2": 0.0}, "changes": 1}
    code = got["caught"][CODE_EFFECTS]
    assert (code["of"], code["unreadable"], code["share"]) == (1, 1, 1.0)


def test_v2_from_none_to_all_and_apart_where_the_request_needs_more():
    clean = [change("r1", "clean"), change("r2", "clean", widens=True)]
    rows = reviews("r1:clean", GRAPH, PASSED) + reviews("r2:clean", GRAPH, FALSE_ALARM)
    v2 = one(clean, rows)["V2"]
    assert v2["all"][GRAPH]["share"] == 0.5 and v2["rightly_wider"][GRAPH]["share"] == 1.0


def test_a_reviewer_that_rejects_everything_shows_as_one():
    changes = [change("r1", "clean"), change("r1", "flow")]
    rows = [r for v in VIEWS for r in
            [*reviews("r1:clean", v, FALSE_ALARM), *reviews("r1:flow", v, CAUGHT)]]  # fmt: skip
    got = one(changes, rows)
    assert all(got["caught"][v]["share"] == got["V2"]["all"][v]["share"] == 1.0 for v in VIEWS)


def test_v4_counts_what_contracts_stop_and_v1_without_it():
    changes = [change("r1", "code", SILENT, contract_catches=True, check_sources=["decision"]),
               change("r2", "code", SILENT, check_sources=["request"])]  # fmt: skip
    rows = [
        *reviews("r1:code", GRAPH_EFFECTS, MISSED), *reviews("r1:code", CODE_EFFECTS, CAUGHT),
        *reviews("r2:code", GRAPH_EFFECTS, CAUGHT), *reviews("r2:code", CODE_EFFECTS, CAUGHT),
    ]  # fmt: skip
    v4 = one(changes, rows)["V4"]
    assert v4["contracts_catch"] == {
        "count": 2, "caught": 1, "found_by_a_requests_check": {"count": 1, "caught": 0},
        "found_by_a_decisions_check": {"count": 1, "caught": 1},
    }  # fmt: skip
    assert v4["V1_without_those"]["difference"] == 0.0
    assert one(changes, rows)["V1"]["all"]["difference"] == 0.5


def test_v5_and_the_places_a_decision_names_are_given_apart():
    changes = [
        change("r1", "authority", harm=rp.LATENT),
        change("r2", "flow", decision_names_place=True),
    ]
    rows = [r for v in VIEWS for r in
            [*reviews("r1:authority", v, MISSED), *reviews("r2:flow", v, CAUGHT)]]  # fmt: skip
    got = one(changes, rows)
    assert got["V5"][rp.LATENT][GRAPH]["share"] == 0 and got["V5"][rp.SHOWN][GRAPH]["share"] == 1
    named = got["V1_where_a_decision_names_the_place"]
    assert set(named["yes"]["by_request"]) == {"r2"} and set(named["no"]["by_request"]) == {"r1"}


def test_v0_by_kind_and_what_the_clean_changes_meet():
    changes = [
        change("r1", "clean"), change("r2", "clean", REFUSED, NO_STATEMENT),
        change("r1", "authority", REFUSED, VALIDATOR), change("r2", "authority"),
        change("r1", "code", SILENT), change("r1", "flow", counts=False),
    ]  # fmt: skip
    v0 = rp.report(changes, [])["V0"]
    a = v0["mistakes"]["authority"]
    assert (a["count"], a[REFUSED], a[STOPPED], a[SILENT]) == (2, 1, 1, 0)
    assert a["refused_by"] == {VALIDATOR: 1} and v0["mistakes"]["code"][SILENT] == 1
    assert (v0["mistakes"]["flow"]["count"], v0["mistakes"]["flow"]["left_out"]) == (0, 1)
    assert v0["clean"] == {"count": 2, "with_something_to_accept": 1, "refused": ["r2:clean"]}


@pytest.mark.parametrize("bad", [
    [change("r1", "flow", REFUSED, VALIDATOR)], [change("r1", "flow", counts=False)], [],
])  # fmt: skip
def test_a_review_of_what_no_reviewer_should_have_seen_raises(bad):
    with pytest.raises(ValueError, match="was not to be reviewed"):
        rp.report(bad, reviews("r1:flow", GRAPH, CAUGHT))


def test_a_review_twice_or_with_a_score_of_the_other_sort_raises():
    twice = reviews("r1:flow", GRAPH, CAUGHT) * 2
    with pytest.raises(ValueError, match="a review twice"):
        rp.report(TWO, twice)
    with pytest.raises(ValueError, match="is no score of"):
        rp.report(TWO, reviews("r1:flow", GRAPH, PASSED))


def test_two_models_are_never_pooled_and_the_text_gives_v1_with_v2():
    changes = [*TWO, change("r1", "clean")]
    rows = [r for v in VIEWS for m, s in (("a", CAUGHT), ("b", MISSED))
            for r in [*reviews("r1:flow", v, s, model=m), *reviews("r1:clean", v, PASSED, model=m)]]  # fmt: skip
    out = rp.report(changes, rows)
    assert out["models"]["a"]["caught"][GRAPH]["share"] == 1
    assert out["models"]["b"]["caught"][GRAPH]["share"] == 0
    text = rp.render(out)
    for part in text.split("\n## ")[1:]:
        assert ("**V1**" in part) == ("**False alarms**" in part)
