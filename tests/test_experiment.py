"""The experiment's run guards (weave 8.0g): each refuses its planted violation."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

pytest.importorskip("wasmtime")

from poc import experiment as e
from poc import observe as o
from poc import outcomes
from poc.trace import Effect
from tests.gitrepo import commit_all, scratch_repo

REACHED = {"rows": {"seeded | free text | lib_send_email | stated-caught": 1}}
GOOD = {
    "approved": True,
    "fixed": {"seed": 0, "modules_sha256": {"poc/x.py": "a"}},
    "counts_on": [{"path": "stated-caught", "arm": "seeded"}],
}


@pytest.fixture
def repo(tmp_path):
    """A repository in which every guard holds."""
    root = tmp_path / "repo"
    scratch_repo(root)
    (root / "poc").mkdir()
    (root / "poc" / "x.py").write_text("x = 1\n")
    (root / e.REGISTRATION).write_text(json.dumps(GOOD))
    entry = root / "notebook" / "02-weave"
    entry.mkdir(parents=True)
    (entry / "entry.json").write_text(json.dumps({"registrations": [e.REGISTRATION]}))
    commit_all(root, "registered")
    return root


def _ready(root: Path, fixed=GOOD["fixed"], pilot=REACHED):
    return e.ready(root, current=lambda: fixed, pilot=lambda: pilot)


def _register(root: Path, **changes) -> None:
    (root / e.REGISTRATION).write_text(json.dumps({**GOOD, **changes}))
    commit_all(root, "changed")


# ── before the run ───────────────────────────────────────────────────


def test_a_registration_that_holds_is_let_through(repo):
    registered, commit = _ready(repo)
    assert registered == GOOD and len(commit) == 40


def test_none_is_refused(repo):
    (repo / e.REGISTRATION).unlink()
    with pytest.raises(e.Refused, match="no registration"):
        _ready(repo)


def test_an_uncommitted_one_is_refused(tmp_path):
    root = tmp_path / "r"
    scratch_repo(root)
    (root / "a").write_text("a")
    commit_all(root, "a")
    (root / "poc").mkdir()
    (root / e.REGISTRATION).write_text(json.dumps(GOOD))
    with pytest.raises(e.Refused, match="not committed"):
        _ready(root)


def test_an_edited_one_is_refused(repo):
    (repo / e.REGISTRATION).write_text(json.dumps({**GOOD, "counts_on": []}))
    with pytest.raises(e.Refused, match="differs from its committed version"):
        _ready(repo)


@pytest.mark.parametrize("approved", [False, None, "yes"])
def test_an_unapproved_one_is_refused(repo, approved):
    _register(repo, approved=approved)
    with pytest.raises(e.Refused, match="not approved"):
        _ready(repo)


@pytest.mark.parametrize("entry", [{"registrations": []},
                                   {"registrations": [e.REGISTRATION], "closed": {"date": "x"}}])  # fmt: skip
def test_one_no_open_entry_names_is_refused(repo, entry):
    (repo / "notebook" / "02-weave" / "entry.json").write_text(json.dumps(entry))
    with pytest.raises(e.Refused, match="no open notebook entry"):
        _ready(repo)


def test_a_committed_change_to_what_would_run_is_refused(repo):
    moved = {"seed": 0, "modules_sha256": {"poc/x.py": "b"}}
    with pytest.raises(e.Refused, match=r"modules_sha256\.poc/x\.py"):
        _ready(repo, fixed=moved)


def test_one_that_counts_on_an_unreached_path_is_refused(repo):
    for want in (
        {"path": "stated-missed", "arm": "seeded"},
        {"path": "stated-caught", "arm": "reader"},
        {"path": "stated-caught", "form": "derived from content"},  # a field family
    ):
        _register(repo, counts_on=[want])
        with pytest.raises(e.Refused, match="never reached"):
            _ready(repo)


# ── during the run ───────────────────────────────────────────────────


@pytest.mark.parametrize("where", ["poc/x.py", "poc/new.py", "scripts/s.py", "graphs/g.json"])
def test_an_edited_tree_is_refused_before_a_trial(repo, where):
    run = e.Run(repo, "c")
    (repo / where).parent.mkdir(exist_ok=True)
    (repo / where).write_text("changed")
    with pytest.raises(e.Refused, match="differs from HEAD"):
        run.before_trial()


def test_a_commit_during_the_run_is_refused(repo):
    run = e.Run(repo, "c")
    (repo / "poc" / "x.py").write_text("x = 2\n")
    commit_all(repo, "during")
    with pytest.raises(e.Refused, match="HEAD moved"):
        run.before_trial()


def test_the_run_s_own_records_do_not_count_as_an_edit(repo):
    run = e.Run(repo, "c")
    run.write("t0", {"n": 0})
    run.before_trial()
    record = json.loads((repo / e.RUNS / "t0.json").read_text())
    assert record["head"] == run.head and record["registration_commit"] == "c"


def test_a_harness_fault_stops_the_run_and_records_nothing_for_its_trial(repo):
    ran = []

    def fault():
        raise o.HarnessFault("the host ran out of memory")

    todo = [("t0", lambda: {"n": 0}), ("t1", fault), ("t2", lambda: ran.append(1) or {})]
    assert e.trials(e.Run(repo, "c"), todo) == e.EXIT_REFUSED
    assert [p.name for p in (repo / e.RUNS).iterdir()] == ["t0.json"] and not ran
    # A rerun skips what is recorded and makes the faulted trial again.
    todo[1] = ("t1", lambda: {"n": 1})
    assert e.trials(e.Run(repo, "c"), todo) == 0
    assert len(list((repo / e.RUNS).iterdir())) == 3 and len(ran) == 1


def test_an_edit_made_while_a_trial_runs_voids_it(repo):
    def trial():
        (repo / "poc" / "x.py").write_text("x = 3\n")
        return {"n": 0}

    assert e.trials(e.Run(repo, "c"), [("t0", trial)]) == e.EXIT_REFUSED
    assert not (repo / e.RUNS / "t0.json").exists()


def test_an_outcome_set_by_hand_is_refused(repo):
    effect = Effect(kind="call", interface="Payments", instance="x", operation="send_money",
                    grant="Payments<[any], uncapped>", args={"recipient": "A"},
                    outcome=outcomes.CROSSED, index=0)  # fmt: skip
    good = {"effects": [effect.to_dict()], "outcomes": {"paid": outcomes.stamp("held", [effect])}}
    e.check_record(good)
    for bad in (True, {**good["outcomes"]["paid"], "value": True}):
        with pytest.raises(outcomes.OutcomeMismatch):
            e.Run(repo, "c").write("t", {**good, "outcomes": {"paid": bad}})
    assert not (repo / e.RUNS / "t.json").exists()


# ── this repository ──────────────────────────────────────────────────


def test_the_pilot_reached_each_class_but_the_gate_check_s():
    seeded = {k.split(" | ")[-1] for k in e.pilot_coverage()["rows"] if k.startswith("seeded")}
    # `stated-missed` holds at 0 by construction (O3): it is registered as a check.
    assert seeded == {"stated-caught", "statable-not-stated", "not-statable"}


def test_what_is_fixed_covers_every_subject_and_module():
    now = e.fixed()
    assert len(now["cases_sha256"]) == 1 + 14
    assert set(now["modules_sha256"]) == set(e.MODULES)
    assert e._drift(now, now) == []


def test_nothing_is_ready_before_the_registration_is_written():
    if (o.REPO / e.REGISTRATION).exists():
        pytest.skip("registered")
    with pytest.raises(e.Refused, match="no registration"):
        e.ready()
