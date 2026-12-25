"""The experiment's run guards (weave 8.0g): each refuses its planted violation."""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

pytest.importorskip("wasmtime")

from poc import experiment as e
from poc import observe as o
from poc import reader, sets
from poc.experiment_pilot import ZOO
from poc.records import RecordRefused
from tests.gitrepo import commit_all, scratch_repo

REACHED = {"rows": {"seeded-silent | free text | lib_calendar | stated-caught": 1}}
GOOD = {
    "approved": True,
    "fixed": {"seed": 0, "modules_sha256": {"poc/x.py": "a"}},
    "counts_on": [{"path": "stated-caught", "arm": "seeded-silent"}],
    "outcomes": {"O1": "x"},
    "belief": {"claims": {}},
    "sets": ["B", "F1", "F2"],
    "p0_nodes": ["DropSeen"],
    "readers": ["claude-sonnet-5-5"],
    "development": {
        "nodes": ["DropSeen"], "models": ["claude-opus-5-5"], "repetitions": 1, "attempts": 1,
    },
    "ceiling": 0.9,
    "mutants": {"B": "x", "F1": "x", "F2": "x"},
}  # fmt: skip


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


@pytest.mark.parametrize(
    ("changes", "said"),
    [
        ({"ceiling": 90}, "ceiling is a share"),  # it would never stop the run
        ({"ceiling": 1.5}, "ceiling is a share"),
        ({"readers": ["sonnet"]}, "readers names models"),
        ({"readers": None}, "readers names models"),
        ({"development": None}, "development"),
        ({"development": {**GOOD["development"], "attempts": 0}}, "whole repetitions"),
        ({"development": {**GOOD["development"], "nodes": ["Nope"]}}, "proved nodes"),
        ({"sets": ["B"]}, "registered sets"),
        ({"mutants": {"B": "x"}}, "each set's listing"),
        ({"outcomes": {}}, "outcomes, belief and fixed"),
    ],
)
def test_an_incomplete_registration_is_refused_before_anything_runs(repo, changes, said):
    _register(repo, **changes)
    with pytest.raises(e.Refused, match=said):
        _ready(repo)


def test_a_changed_tool_is_refused(repo):
    then = {"toolchain": {"rustc": "1.98.1"}}
    _register(repo, fixed=then)
    with pytest.raises(e.Refused, match=r"toolchain\.rustc"):
        _ready(repo, fixed={"toolchain": {"rustc": "1.99.0"}})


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


PLAN = {
    **GOOD,
    "sets": [],
    "readers": ["m"],
    "p0_nodes": [],
    "development": {"nodes": [], "models": [], "repetitions": 0, "attempts": 1},
}


def _report(run, names):
    return e.report(run, read_bodies=lambda: [reader.Body(n, "x", "", "") for n in names])


def test_a_report_over_part_of_a_step_is_refused(repo):
    """The second 8.1 review: one of two bodies judged gave a report over one."""
    run = e.Run(repo, "c", PLAN)
    done = {"domain": "B", "defects": [], "built": False, "reports": 0}
    for name in ("read/a.m", "read/b.m", "judge/a"):
        run.store.put(name, done)
    with pytest.raises(e.Refused, match="judge: 1 of 2 not recorded, as b"):
        _report(run, ["a", "b"])
    run.store.put("judge/b", done)
    assert _report(run, ["a", "b"])["readers"]["B"]["bodies"] == 2
    run.store.put("judge/c", done)
    with pytest.raises(e.Refused, match="records of nothing registered, as c"):
        _report(run, ["a", "b"])
    run.store.put("read/c.m", done)
    slack = {**PLAN, "development": {**PLAN["development"], "nodes": ["DropSeen"]}}
    for plan, said in (
        ({**PLAN, "sets": ["B"]}, "seeded/B.classified is not recorded"),
        (slack, "slack: 1 of 1 not recorded, as DropSeen"),
    ):
        with pytest.raises(e.Refused, match=said):
            _report(e.Run(repo, "c", plan), ["a", "b", "c"])


def test_a_defect_is_classed_on_its_silent_witnesses_alone(repo, monkeypatch):
    """Two reports of one part, one shown silently and one only by a stop, which a
    statement catches: the defect is silent, and nothing covers it (second 8.1 review)."""
    from poc import adjudicate, vocabulary

    run = e.Run(repo, "c", PLAN)
    body = reader.library_body("lib_send_email", "// x", "b")
    site = body.uses[0]
    run.store.put("read/b.m", {"reply": "two"})
    reports = [reader.Report(f"r{i}", "crossings.count", "N1", o.Case(site, (str(i),), "h"))
               for i in range(2)]  # fmt: skip
    ref = o.Observation(output=1, returned={"tag": "ok", "value": 1})
    sent = [{"operation": "email.send", "args": {}, "scoped": [], "outcome": "answered"}] * 2
    quiet = o.Observation(output=1, returned={"tag": "ok", "value": 1}, crossings=sent)
    stop = o.Observation(refusal="capability")
    verdicts = [adjudicate.Verdict(True, False, (), ref, got) for got in (quiet, stop)]
    monkeypatch.setattr(e.reader, "parse", lambda reply, body: (reports, []))
    monkeypatch.setattr(e.adjudicate, "adjudicate", lambda r, *_: verdicts[reports.index(r)])
    monkeypatch.setattr(e.adjudicate, "distinct", lambda found: [[0, 1]])
    monkeypatch.setattr(e.adjudicate, "baseline", lambda *a: {"differ": 0, "share": 0.0})
    monkeypatch.setattr(e, "_node", lambda *a: (None, []))
    classes = {"r0": vocabulary.NOT, "r1": vocabulary.CAUGHT}
    monkeypatch.setattr(e.adjudicate, "classify", lambda node, views, report, verdict: {
        "class": classes[report.claim], "kinds": [], "stated": None})  # fmt: skip
    assert e.judge(run, read_bodies=lambda: [body], reference=lambda b: Path("x"),
                   build=lambda *_: (Path("y"), "")) == 0  # fmt: skip
    (defect,) = run.store.get("judge/b")["defects"]
    assert (defect["side"], defect["class"]) == ("silent", vocabulary.NOT)
    assert defect["readers"] == ["m"] and len(defect["claims"]) == 2


def test_the_author_s_judgements_are_asked_for_kept_and_counted(repo, monkeypatch):
    run = e.Run(repo, "c", PLAN)
    body = reader.library_body("lib_send_email", "// the body", "a")
    shown = {"part": "p", "case": "the case", "reference": "1", "body": "2"}
    run.store.put("judge/a", {"defects": [
        {"parts": ["p"], "claims": ["it is wrong"], "shown": [shown]}] * 2})  # fmt: skip
    monkeypatch.setattr(e, "calibration", lambda registered: ["a", "b"])
    monkeypatch.setattr(e, "bodies", lambda run: [body])
    assert e.calibrated(run) == {"bodies": ["a", "b"], "judged": False}
    text = e.sheet(run).read_text()
    assert "// the body" in text and "it is wrong" in text and "`the case`" in text
    assert "first attempt held no core" in text  # b's
    answers = repo / e.RUNS / e.ANSWERS
    assert json.loads(answers.read_text()) == {"a": {"0": "", "1": ""}}
    assert e.calibrated(run)["left"] == 2
    answers.write_text(json.dumps({"a": {"0": e.DEFECT, "1": e.FINE}}))
    e.sheet(run)  # again: never over the author's own
    made = e.calibrated(run)
    assert (made["judged"], made["defects"], made["acceptable"]) == (True, 1, 1)


def test_the_calibration_sample_is_known_before_a_body_is_written():
    plan = {
        "p0_nodes": ["DropSeen"],
        "development": {"nodes": ["SendMoney", "DropSeen"], "models": ["m"], "repetitions": 5},
    }
    names = e.calibration(plan)
    assert len(names) == e.CALIBRATION == len(set(names)) and names == e.calibration(plan)
    pool = {b.id for b in reader.p0_bodies("DropSeen")[0]} | {
        f"SendMoney.m.{k}" for k in range(1, 6)
    }
    assert set(names) <= pool


def test_the_toolchain_is_named_and_an_absent_tool_is_said_to_be():
    said = e.toolchain(o.REPO)
    assert set(said) == {"rustc", "cargo", "wasm-tools", "charon", "aeneas"}
    assert e.version("no-such-program") == "absent"
    assert all(said.values())
    assert e.toolchain(Path("/nowhere"))["charon"] == "absent"


# ── this repository ──────────────────────────────────────────────────


def test_the_pilot_reached_what_the_outcomes_rest_on():
    rows = [k.split(" | ") for k in e.pilot_coverage()["rows"]]
    silent = {path for arm, _, _, path in rows if arm == "seeded-silent"}
    assert {"statable-not-stated", "not-statable"} <= silent
    # No pilot graph states anything a silent defect breaks: nothing may count on it.
    assert "stated-caught" not in silent
    assert "stated-caught" in {path for arm, _, _, path in rows if arm == "seeded-loud"}
    # B's prediction rests on what may be said of a payment: no pilot had reached it
    # before the payments fixture (the 8.1 reviews).
    assert "atom:relational" in silent
    # `stated-missed` holds at 0 by construction (O3): it is registered as a check.
    assert not any(path == "stated-missed" for *_, path in rows)
    assert "derived from content" in {family for _, family, *_ in rows}


def test_one_that_names_no_path_it_counts_on_is_refused(repo):
    _register(repo, counts_on=[])
    with pytest.raises(e.Refused, match="names the paths its outcomes count on"):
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


def test_what_is_written_is_complete_unapproved_and_counts_on_what_was_reached(monkeypatch):
    from poc import coverage

    # The mutant listings need the pinned tool, which CI does not have.
    monkeypatch.setattr(e, "listings", lambda: dict.fromkeys(sets.REGISTERED, "x"))
    made = json.loads(json.dumps(e.design()))
    assert e.incomplete(made) == [] and made["approved"] is False
    coverage.check_registration(made["counts_on"], e.pilot_coverage())
    assert set(made["outcomes"]) >= {"O1", "O1b", "O1s", "O2", "O3", "O4", "O5", "O6"}


def test_nothing_is_ready_before_the_registration_is_written(monkeypatch):
    monkeypatch.setattr(e, "REGISTRATION", "poc/no-such-registration.json")
    with pytest.raises(e.Refused, match="no registration"):
        e.ready()


def test_the_command_s_run_is_one_the_sets_know():
    """Run as `python -m poc.experiment`, the file was a second copy of itself, whose `Run`
    the guard on B and F refused. The first registered run stopped on it."""
    import runpy

    with pytest.raises(SystemExit) as stopped, pytest.MonkeyPatch.context() as patch:
        patch.setattr("sys.argv", ["poc.experiment", "check"])
        patch.setattr(e, "main", lambda: 7)  # the module's own, not the copy's
        runpy.run_module("poc.experiment", run_name="__main__")
    assert stopped.value.code == 7


def test_a_registered_call_may_run_past_the_backend_s_own_limit():
    """At 600s, 7 of the third registration's first 24 developer trials were lost."""
    backend = e._cli(0.9)("claude-opus-5-6")
    assert backend.timeout == e.CALL_TIMEOUT_S > type(backend)().timeout
    assert (backend.model, backend.ceiling) == ("claude-opus-5-6", 0.9)


# ── a step carried over from an earlier registration (24 December 2026) ──


def _carrying(repo) -> tuple[str, Path]:
    """A seeded record made under the first registration, and a second that carries it."""
    first = _ready(repo)
    first.store.put("seeded/B.seeds", {"n": 1})
    _register(repo, carried={"seeded": first.registration_commit})
    return first.registration_commit, repo


def test_a_finished_step_is_carried_and_says_whose_it_is(repo):
    first, _ = _carrying(repo)
    run = _ready(repo)
    record = run.store.get("seeded/B.seeds")
    assert record["n"] == 1 and record["registration_commit"] == first != run.registration_commit
    assert e.trials(run, [("seeded/B.seeds", lambda: pytest.fail("made again"))]) == 0


def test_a_carried_step_is_never_made_or_mixed(repo):
    _carrying(repo)
    run = _ready(repo)
    with pytest.raises(e.Refused, match="carried"):
        run.store.put("seeded/B.observed", {"n": 2})
    with pytest.raises(RecordRefused, match="not here"):
        run.store.get("seeded/B.observed")
    # Any other step's records are still this registration's alone.
    Path(repo / e.RUNS / "develop").mkdir()
    (repo / e.RUNS / "develop" / "x.json").write_text(
        (repo / e.RUNS / "seeded" / "B.seeds.json").read_text()
    )
    with pytest.raises(RecordRefused, match="another registration_commit"):
        run.store.get("develop/x")


def test_a_step_is_not_carried_past_a_change_to_what_it_reads(repo):
    _carrying(repo)
    (repo / "poc" / "developer.py").write_text("changed = 1\n")
    commit_all(repo, "unread")
    _ready(repo)
    (repo / "poc" / "x.py").write_text("x = 9\n")
    commit_all(repo, "read")
    with pytest.raises(e.Refused, match=r"cannot be carried from .*poc/x\.py"):
        _ready(repo)


def test_a_step_is_not_carried_past_a_change_to_its_cases_or_tools(repo):
    first, _ = _carrying(repo)
    fixed = {**GOOD["fixed"], "seed": 1}
    _register(repo, carried={"seeded": first}, fixed=fixed)
    with pytest.raises(e.Refused, match=r"cannot be carried from .*fixed\.seed"):
        _ready(repo, fixed=fixed)


@pytest.mark.parametrize("carried", [{"develop": "a" * 40}, {"seeded": "HEAD"}, []])
def test_only_a_step_known_to_be_separable_is_carried(repo, carried):
    _register(repo, carried=carried)
    with pytest.raises(e.Refused, match="carried names"):
        _ready(repo)


def test_the_seeded_half_opens_nothing_it_is_said_not_to_read():
    """`UNREAD` is what lets its records stand, so it is watched and not asserted."""
    code = """
import sys
opened = set()
sys.addaudithook(lambda ev, a: opened.add(str(a[0])) if ev == "open" else None)
from poc import observe_typed as t, seeder, sets, vocabulary as v
for name, s in ((n, sets.SETS[n]) for n in sets.FIRST):
    for u in s.units():
        for p in (seeder.RUST / u).rglob("*.rs"):
            p.read_text()
    for subject, made in sets.cases(name).items():
        for g in sets.groups(name, made):
            views = [v.View(sets.inputs_of(made[i]), sets.observe(made[i], t.shipped(subject)))
                     for i in g.index[:2]]
            v.judge(g.node, views, views, content=g.content)
print("\\n".join(sorted(opened)))
"""
    env = {**os.environ, "PYTHONPATH": os.pathsep.join([str(o.REPO), str(o.REPO / "scripts")])}
    done = subprocess.run([sys.executable, "-c", code], cwd=o.REPO, env=env,
                          capture_output=True, text=True, check=True)  # fmt: skip
    opened = {p.removeprefix(f"{o.REPO}/") for p in done.stdout.splitlines()}
    assert any(p.endswith("caps.wit") or p.endswith(".wasm") or p.startswith("graphs/")
               for p in opened)  # fmt: skip
    unread = [u.removesuffix(".py") for u in e.UNREAD["seeded"]]

    def is_unread(path: str) -> bool:
        source = re.sub(r"__pycache__/(\w+)\.cpython.*", r"\1.py", path)
        return any(source == f"{u}.py" or source.startswith(f"{u}/") for u in unread)

    assert is_unread("poc/__pycache__/developer.cpython-313.pyc") and is_unread("proofs/x")
    read = sorted(p for p in opened if is_unread(p))
    assert not read
