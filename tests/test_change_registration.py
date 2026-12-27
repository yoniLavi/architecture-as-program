"""What the registered run is held to, and what it is believed to show (measure-change-review 5.2,
5.4). No model is called and no component is run."""

from __future__ import annotations

import functools
import json

import pytest

pytest.importorskip("wasmtime")

from poc import coverage
from poc.change import belief, measured, mistakes
from poc.change import registration as reg
from poc.records import RecordRefused
from tests import gitrepo

_design = functools.cache(reg.design)


@pytest.fixture
def design():
    return _design()


@pytest.fixture
def tree(tmp_path, design):
    """A repository that holds an approved registration, and an open entry that names it."""
    entry = {"registrations": [reg.REGISTRATION]}
    for rel, x in ((reg.REGISTRATION, {**design, "approved": True}),
                   ("notebook/05-x/entry.json", entry)):  # fmt: skip
        path = tmp_path / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(x))
    gitrepo.scratch_repo(tmp_path)
    gitrepo.commit_all(tmp_path, "registered")
    return tmp_path


def ready(tree, design, **more):
    everything = {"rows": dict.fromkeys((p["path"] for p in reg.COUNTS_ON), 1)}
    held = {"current": lambda: design["fixed"], "pilot": lambda: everything,
            "wanted": lambda: design}  # fmt: skip
    return reg.ready(tree, **{**held, **more})


def test_a_whole_registration_may_run_and_stamps_its_lines(tree, design):
    session = ready(tree, design)
    row = session.stamp({"index": 0})
    assert row["registration_commit"] == session.registration_commit
    out = tree / reg.RUNS / "x" / "alterations.jsonl"
    out.parent.mkdir(parents=True)
    out.write_text(json.dumps(row) + "\n")
    session.whole()
    for wrong, why in (({**row, "index": 1}, "digest"), ({"index": 0}, "digest")):
        out.write_text(json.dumps(wrong) + "\n")
        with pytest.raises(RecordRefused, match=why):
            ready(tree, design)
    other = {**{k: v for k, v in row.items() if k != "sha256"}, "registration_commit": "0" * 40}
    out.write_text(json.dumps({**other, "sha256": reg.digest(other)}) + "\n")
    with pytest.raises(RecordRefused, match="another registration"):
        ready(tree, design)


@pytest.mark.parametrize(("change", "said"), [
    ({"approved": False}, "not approved"), ({"cap": 5}, "cap"),
    ({"requests": {}}, "requests"), ({"models": ["claude-haiku-5-5"]}, "models"),
    ({"outcomes": {}}, "outcomes"), ({"priors": {}}, "priors"), ({"most_readings": 1}, "most"),
])  # fmt: skip
def test_a_registration_that_is_changed_or_unapproved_is_refused(tree, design, change, said):
    (tree / reg.REGISTRATION).write_text(json.dumps({**design, "approved": True, **change}))
    gitrepo.commit_all(tree, "changed")
    with pytest.raises(reg.Refused, match=said):
        ready(tree, design)


def test_what_moved_or_was_not_reached_or_has_no_entry_is_refused(tree, design):
    with pytest.raises(reg.Refused, match="tree_sha256"):
        ready(tree, design, current=lambda: {**design["fixed"], "tree_sha256": "0"})
    with pytest.raises(reg.Refused, match="never reached"):
        ready(tree, design, pilot=lambda: {"rows": {}})
    path = tree / reg.REGISTRATION
    path.write_text(path.read_text() + "\n")
    with pytest.raises(reg.Refused, match="differs"):
        ready(tree, design)
    path.write_text(path.read_text()[:-1])
    (tree / "notebook/05-x/entry.json").write_text('{"registrations": []}')
    with pytest.raises(reg.Refused, match="notebook"):
        ready(tree, design)


def test_a_file_that_moves_during_the_run_stops_it(tree, design):
    session = ready(tree, design)
    (tree / "poc" / "extra.py").write_text("x = 1\n")
    with pytest.raises(reg.Refused, match="differs from HEAD"):
        session.stamp({"index": 0})


def test_the_pilot_reached_every_path_that_is_counted_on():
    got = reg.reached()
    coverage.check_registration([dict(p) for p in reg.COUNTS_ON], got)
    assert got == json.loads((measured.PILOT / "reached.json").read_text())
    for path in got["rows"]:
        less = {"rows": {k: n for k, n in got["rows"].items() if k != path}}
        if {"path": path} in [dict(p) for p in reg.COUNTS_ON]:
            with pytest.raises(coverage.UnreachedPath):
                coverage.check_registration([dict(p) for p in reg.COUNTS_ON], less)


def test_every_outcome_has_its_label_and_unit_and_every_share_an_outcome(design):
    assert set(design["outcomes"]) == {"S1", "S2", "S3", "S4", "S5"}
    assert all(x["label"] and x["unit"] and x["kind"] for x in design["outcomes"].values())
    assert set(reg.CLAIMED) <= set(design["outcomes"])


# ── The belief ───────────────────────────────────────────────────────


def test_a_belief_starts_wide_and_goes_where_the_requests_go():
    was = belief.said(belief.before())
    assert was["interval_90"][0] < 0.15 and was["interval_90"][1] > 0.85
    few = belief.said(belief.after([(10, 0)] * 8))
    many = belief.said(belief.after([(10, 10)] * 8))
    assert few["little"] > 0.9 and few["much"] < 0.05
    assert many["much"] > 0.9 and many["little"] < 0.05


def test_requests_and_not_mistakes_are_what_teaches():
    """A hundred mistakes of one request say less than ten of each of eight."""

    def width(counts):
        lo, hi = belief.said(belief.after(counts))["interval_90"]
        return hi - lo

    assert width([(100, 50)]) > 1.5 * width([(10, 5)] * 8)


def test_a_request_with_no_harmful_mistake_moves_nothing():
    assert belief.said(belief.after([(0, 0)])) == belief.said(belief.before())
    a, b = (belief.said(belief.after(x)) for x in ([(9, 3)], [(9, 3), (0, 0)]))
    assert a == b


def test_the_counts_a_belief_reads_are_those_of_the_shares():
    got = json.loads((measured.PILOT / "report.json").read_text())["by request"]
    for f in got.values():
        for harm in ("both", "either"):
            for k, (n, y) in f[harm]["counts"].items():
                assert f[harm][k] == mistakes._share(y, n)
    made = reg.beliefs(got)
    assert set(made) == {f"{k}, harmful to {h}" for k in reg.CLAIMED for h in ("both", "either")}
