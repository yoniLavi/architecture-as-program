"""Every figure the second coverage run registers, from records (second-coverage-run 5.1)."""

from __future__ import annotations

import json

import pytest

from poc import belief, coverage_report
from poc import coverage_fixtures as fixtures
from poc import observe as o
from poc import vocabulary as v

NONE = lambda rows: {}  # noqa: E731


@pytest.fixture(autouse=True)
def quick(monkeypatch):
    """The beliefs on the coarse grid: what is tested is what goes into them."""
    real = belief.contrast
    monkeypatch.setattr(belief, "contrast", lambda a, b: real(a, b, belief.model.COARSE))


def _pilot(name):
    return [json.loads((o.RECORDS_DIR / f"{name}-{k}.json").read_text())
            for k in ("count", "widened")]  # fmt: skip


def test_the_pilots_give_every_registered_figure():
    count, classed = _pilot("PA")
    made = coverage_report.build("PA", count, classed, {"B": _pilot("P")[1]})
    both, alone = made["both operators"], made["the tool's alone"]
    assert both["R2"]["all"]["V1 less V0"]["covered"] == 24 - 5
    sent = both["R2"]["by_family"][v.STRUCTURED]
    assert (sent["V0"]["covered"], sent["V1"]["covered"], sent["V1"]["of"]) == (4, 17, 22)
    assert both["R2"]["by_form"]["sent"] == {"breaks": 17, "gained": 17}
    assert both["R3"]["all"]["V1 less V0"] == {
        "covered": 0, "share": 0.0, "mean_over_functions": 0.0}  # fmt: skip
    # PA has no mutant of the tool's, so that half is empty and its answers the prior's.
    assert alone["R2"]["all"]["V1"]["of"] == 0 and alone["size"]["fewer_than_wanted"]
    assert all(alone["R1"]["V1"]["the_answer_is_the_prior_s"].values())
    # Banking's functions are added as groups, under the same version, and only beside it.
    more = both["R1"]["V1"]["with_banking"]["functions"][v.STRUCTURED]
    assert more == both["R1"]["V1"]["functions"][v.STRUCTURED] + 6
    assert set(made["R6"]) == {"B"} and made["R6"]["B"]["silent"]["all"]["V1"]["of"] == 29


@pytest.mark.parametrize("name", ["P", "PA"])
def test_a_loud_defect_is_classed_the_same_under_both_versions(name):
    _, classed = _pilot(name)
    rows = coverage_report._rows(classed, False)
    loud = [{r["id"]: r["class"] for r in rows[x] if r.get("side") == "loud"} for x in v.VERSIONS]
    assert loud[0] == loud[1] != {}


def test_what_a_form_breaks_on_and_what_it_gains_are_told_apart():
    """The payment fixture's sent values are V0's already; a copying writer's are V1's."""
    _, made = fixtures.copies().through(NONE)
    forms = coverage_report._forms(coverage_report._rows(made, False), "silent")
    assert forms["sent"]["gained"] == forms["sent"]["breaks"] > 0
    rows = {x: [{"id": "0", "class": v.STATABLE, "side": "silent", "kinds": ["sent"]}]
            for x in v.VERSIONS}  # fmt: skip
    assert coverage_report._forms(rows, "silent")["sent"] == {"breaks": 1, "gained": 0}


def test_a_reader_s_question_is_left_out_of_the_sensitivity():
    one = {"class": v.NOT, "kinds": [], "everywhere": False, "families": {v.STRUCTURED: v.NOT}}
    row = {"id": "0", "unit": "ts_common", "function": "query", "class": v.NOT, "side": "silent",
           "families": {v.STRUCTURED: v.NOT}}  # fmt: skip
    asks = {**row, "callers": {"lib_ts_read": {"silent": one, "loud": None}}}
    both = {**row, "callers": {**asks["callers"], "lib_x": {"silent": one, "loud": None}}}
    assert coverage_report._without_readers([asks]) == []
    (left,) = coverage_report._without_readers([both])
    assert left["families"] == {v.STRUCTURED: v.NOT} and left["class"] == v.NOT


def test_the_gate_s_check_says_where_there_is_nothing_to_miss():
    for make, missed, stating in ((fixtures.missed_by_the_gate, 1, 1), (fixtures.copies, 0, 0)):
        _, made = make().through(NONE)
        got = coverage_report._gate(made, made["versions"][v.V1]["mutants"])
        assert (got["stated_missed"], got["nodes_stating_a_contract"]) == (missed, stating)


def test_the_guarded_form_can_be_no_part_of_travel_or_slack():
    """Holds by construction, as registered: no node of theirs returns a sum."""
    from poc import sets, widened

    for made in sets.cases("TS").values():
        for g in sets.groups("TS", made):
            assert not widened.widen(g.node, g.site, "TS").variants and not g.node.ensures
