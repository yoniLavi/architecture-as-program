"""Notebook entry 03's evidence: the registered report unchanged, and counts beside it."""

from __future__ import annotations

import json

import pytest

from poc import coverage_render as r


@pytest.fixture(scope="module")
def made():
    return r.render()


@pytest.mark.parametrize("name, root", [("registered", r.RUNS), ("corrected", r.CORRECTED)])
def test_each_report_passes_through_unchanged(made, name, root):
    kept = json.loads((root / "report.json").read_text())
    assert made[name]["report"] == {k: v for k, v in kept.items() if k not in r.ORIGIN}


@pytest.mark.parametrize("name", ["registered", "corrected"])
def test_the_counts_beside_it_agree_with_the_report(made, name):
    one = made[name]
    both = one["report"]["both operators"]
    n, silent, loud = one["mutants"], both["R2"]["all"]["V1"], both["R3"]["all"]["V1"]
    assert (n["silent"], n["loud"]) == (silent["of"], loud["of"])
    assert n["not_seen_to_differ"] == 2
    assert n["silent"] + n["loud"] + n["refused_at_the_gate"] + 2 == n["made"] == 105
    assert sum(one["left_over"].values()) == silent["of"] - silent["covered"]
    assert one["strict"]["both"]["V1"]["of"] == silent["of"]


def test_banking_on_the_other_reading_moves_four_defects_and_no_coverage():
    made = r.banking()
    assert made["entry_02"]["silent"] == {"covered": 8, "of": 30}
    assert made["other"]["silent"] == made["R6"]["silent"] == {"covered": 8, "of": 26}
    assert made["other"]["loud"]["of"] == made["entry_02"]["loud"]["of"] + 4


def test_the_correction_moves_two_defects_from_silent_to_loud_and_nothing_else():
    def sides(root):
        rows = json.loads((root / "TS.classified.json").read_text())["versions"]
        return {(v, m["id"]): (m.get("side"), m["class"])
                for v in ("V0", "V1") for m in rows[v]["mutants"]}  # fmt: skip

    old, new = sides(r.RUNS), sides(r.CORRECTED)
    moved = {k: (old[k], new[k]) for k in old if old[k] != new[k]}
    assert {i for _, i in moved} == {"34ef62e0a8c0", "9d4fbc7d9773"} and set(old) == set(new)
    assert set(moved.values()) == {(("silent", "not-statable"), ("loud", "stated-caught"))}


@pytest.mark.parametrize("p, said", [(0.0, "under 0.01"), (0.002, "under 0.01"), (0.366, "0.37"),
                                     (0.841, "0.84"), (0.997, "over 0.99")])  # fmt: skip
def test_a_probability_is_never_printed_as_certain(p, said):
    assert r.chance(p) == said


def test_what_a_left_over_defect_touches_is_read_from_its_change():
    assert r.touches("replace argument cc with &[] in email-send.send") == "a list"
    assert r.touches("replace argument end-time with None in x.reserve") == "an optional value"
    assert r.touches("delete ! in <impl Guest for Node>::run") == "other"
