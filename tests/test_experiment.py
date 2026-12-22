"""The experiment's run guards (weave 8.0g): each refuses its planted violation."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

pytest.importorskip("wasmtime")

from poc import experiment as e
from poc import observe as o
from poc import reader
from poc.experiment_pilot import ZOO
from poc.records import RecordRefused
from tests.gitrepo import commit_all, scratch_repo

REACHED = {"rows": {"seeded-silent | free text | lib_calendar | stated-caught": 1}}
GOOD = {
    "approved": True,
    "fixed": {"seed": 0, "modules_sha256": {"poc/x.py": "a"}},
    "counts_on": [{"path": "stated-caught", "arm": "seeded-silent"}],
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
    run = _ready(repo)
    assert run.registered == GOOD and len(run.registration_commit) == 40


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
        {"path": "stated-missed", "arm": "seeded-silent"},
        {"path": "stated-caught", "arm": "reader"},
        {"path": "stated-caught", "form": "derived from content"},  # a field family
    ):
        _register(repo, counts_on=[want])
        with pytest.raises(e.Refused, match="never reached"):
            _ready(repo)


# ── during the run ───────────────────────────────────────────────────


@pytest.mark.parametrize("where", ["poc/x.py", "poc/new.py", "scripts/s.py", "graphs/g.json"])
def test_an_edited_tree_is_refused_before_a_trial(repo, where):
    run = e.Run(repo, "c", GOOD)
    (repo / where).parent.mkdir(exist_ok=True)
    (repo / where).write_text("changed")
    with pytest.raises(e.Refused, match="differs from HEAD"):
        run.before_trial()


def test_a_commit_during_the_run_is_refused(repo):
    run = e.Run(repo, "c", GOOD)
    (repo / "poc" / "x.py").write_text("x = 2\n")
    commit_all(repo, "during")
    with pytest.raises(e.Refused, match="HEAD moved"):
        run.before_trial()


def test_the_run_s_own_records_do_not_count_as_an_edit(repo):
    run = e.Run(repo, "c", GOOD)
    run.store.put("t0", {"n": 0})
    run.before_trial()
    record = json.loads((repo / e.RUNS / "t0.json").read_text())
    assert record["head"] == run.head and record["registration_commit"] == "c"


def test_a_harness_fault_stops_the_run_and_records_nothing_for_its_trial(repo):
    ran = []

    def fault():
        raise o.HarnessFault("the host ran out of memory")

    todo = [("t0", lambda: {"n": 0}), ("t1", fault), ("t2", lambda: ran.append(1) or {})]
    assert e.trials(e.Run(repo, "c", GOOD), todo) == e.EXIT_REFUSED
    assert [p.name for p in (repo / e.RUNS).iterdir()] == ["t0.json"] and not ran
    # A rerun skips what is recorded and makes the faulted trial again.
    todo[1] = ("t1", lambda: {"n": 1})
    assert e.trials(e.Run(repo, "c", GOOD), todo) == 0
    assert len(list((repo / e.RUNS).iterdir())) == 3 and len(ran) == 1


def test_an_edit_made_while_a_trial_runs_voids_it(repo):
    def trial():
        (repo / "poc" / "x.py").write_text("x = 3\n")
        return {"n": 0}

    assert e.trials(e.Run(repo, "c", GOOD), [("t0", trial)]) == e.EXIT_REFUSED
    assert not (repo / e.RUNS / "t0.json").exists()


def test_a_record_edited_planted_or_from_another_registration_is_refused(repo):
    run = e.Run(repo, "c", GOOD)
    path = run.store.put("t0", {"n": 0})
    good = path.read_text()
    for bad in (good.replace('"n": 0', '"n": 1'), json.dumps({"n": 0}), "[]", "not json"):
        path.write_text(bad)
        with pytest.raises(RecordRefused):
            run.store.get("t0")
        assert e.trials(run, [("t0", lambda: {"n": 0})]) == e.EXIT_REFUSED
    path.write_text(good)
    with pytest.raises(RecordRefused, match="another registration_commit"):
        e.Run(repo, "d", GOOD).store.get("t0")


def test_a_finished_step_is_needed_and_never_guessed(repo):
    run = e.Run(repo, "c", {**GOOD, "sets": ["B"]})
    with pytest.raises(e.Refused, match="finish the step"):
        e.report(run)


# ── this repository ──────────────────────────────────────────────────


def test_the_pilot_reached_what_the_outcomes_rest_on():
    rows = [k.split(" | ") for k in e.pilot_coverage()["rows"]]
    silent = {path for arm, _, _, path in rows if arm == "seeded-silent"}
    assert {"stated-caught", "statable-not-stated", "not-statable"} <= silent | {"stated-caught"}
    # B's prediction rests on what may be said of a payment: no pilot had reached it
    # before the payments fixture (the 8.1 reviews).
    assert "atom:relational" in silent
    # `stated-missed` holds at 0 by construction (O3): it is registered as a check.
    assert not any(path == "stated-missed" for *_, path in rows)
    assert "derived from content" in {family for _, family, *_ in rows}


def test_one_that_names_no_path_it_counts_on_is_refused(repo):
    _register(repo, counts_on=[])
    with pytest.raises(e.Refused, match="does not name the paths"):
        _ready(repo)


@pytest.mark.parametrize(
    "rel",
    ["poc/sandbox/rust/lib_common/src/lib.rs", "poc/sandbox/wasm/lib_send_money.wasm",
     "poc/agentdojo/graphs/banking-user-task-15.json", "poc/generation/contracts.json",
     "graphs/feed-triage.json", "scripts/type_parser.py", "proofs/lean/Statements.lean",
     "poc/experiment.py", "poc/llm.py", "uv.lock"],
)  # fmt: skip
def test_the_registration_fixes_everything_the_run_reads(rel):
    """The 8.1 review edited a graph's contracts and the old list of modules saw nothing."""
    from poc import repo_git

    files = repo_git.at(o.REPO).files(e.GUARDED, e.EXCEPTED)
    assert rel in files
    assert e.REGISTRATION not in files and not any(f.startswith(e.RUNS) for f in files)


def test_the_tree_s_digest_moves_with_any_tracked_file(repo):
    before = e.tree_digest(repo)
    (repo / "poc" / "untracked.txt").write_text("x")
    assert e.tree_digest(repo) == before
    (repo / "poc" / "x.py").write_text("x = 2\n")
    assert e.tree_digest(repo) != before


def test_the_end_to_end_pilot_came_through():
    from poc import experiment_pilot as pilot

    record = json.loads(pilot.RECORD.read_text())
    assert set(record["codes"].values()) == set(record["again"].values()) == {0}
    assert record["a_rerun_writes_nothing"]
    zoo = record["zoo"]
    assert zoo["recorded"] == zoo["replies"] == len(pilot.ZOO) and zoo["reports"] == 0
    assert set(zoo["reasons"]) == set(reader.REASONS)
    report = record["report"]
    assert report["readers"]["P"]["not_built"] == 1
    assert report["slack"]["DropSeen"]["pairs"] == 1
    assert report["cost"]["DropSeen"]["refusals"] == {"format": 1, "proof": 4}


@pytest.mark.parametrize("k", range(len(ZOO)))
def test_no_malformed_reply_raises_or_makes_a_report(k):
    for body in (
        reader.library_body("lib_send_email", "// x", "b"),
        reader.library_body("lib_ws_extract", "// x", "b"),
        reader.Body("t", "Heartbeat", "task", "// x"),
        reader.Body("t", "GenerateResponse", "task", "// x"),
    ):
        made, _ = reader.parse(ZOO[k], body)
        assert made == []


def test_nothing_is_ready_before_the_registration_is_written():
    if (o.REPO / e.REGISTRATION).exists():
        pytest.skip("registered")
    with pytest.raises(e.Refused, match="no registration"):
        e.ready()
