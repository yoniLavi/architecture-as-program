"""The registered run's guards (measure-stated-contracts, group 4). No model is called."""

from __future__ import annotations

import json

import pytest

pytest.importorskip("wasmtime")

from poc import authoring_judge as j
from poc import authoring_registration as reg
from poc import authoring_report as rep
from poc import authoring_run as run
from poc import authoring_views, coverage
from poc.records import Store, digest
from tests import gitrepo

CHECK = "def c(inputs, params, sent, out, calls):\n    return True"


@pytest.fixture
def tree(tmp_path):
    """A repository that holds an approved registration and an open entry that names it."""
    made = {**reg.design(), "approved": True}
    entry = {"registrations": [reg.REGISTRATION]}
    for rel, x in ((reg.REGISTRATION, made), ("notebook/04-x/entry.json", entry)):
        path = tmp_path / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(x))
    gitrepo.scratch_repo(tmp_path)
    gitrepo.commit_all(tmp_path, "registered")
    return tmp_path


def _again(tree, change) -> None:
    path = tree / reg.REGISTRATION
    made = json.loads(path.read_text())
    change(made)
    path.write_text(json.dumps(made))
    gitrepo.commit_all(tree, "changed")


def ready(tree, current=None):
    held = json.loads((tree / reg.REGISTRATION).read_text())["fixed"]
    return reg.ready(tree, current=lambda: current or held)


def test_a_whole_registration_may_run(tree):
    assert ready(tree).registered["primary"] == "S1"


@pytest.mark.parametrize(("change", "said"), [
    (lambda r: r.update(approved=False), "not approved"),
    (lambda r: r.update(repetitions=1), "repetitions"),
    (lambda r: r.update(models=["claude-haiku-5-5"]), "models"),
    (lambda r: r["priors"]["false"].update(mu=["normal", 0, 1]), "priors"),
    (lambda r: r["outcomes"].pop("S4"), "outcomes"),
])  # fmt: skip
def test_a_registration_changed_or_unapproved_is_refused(tree, change, said):
    _again(tree, change)
    with pytest.raises(reg.Refused, match=said):
        ready(tree)


def test_an_edit_not_committed_is_refused(tree):
    path = tree / reg.REGISTRATION
    path.write_text(path.read_text() + "\n")
    with pytest.raises(reg.Refused, match="differs"):
        ready(tree)


@pytest.mark.parametrize("what", ["prompts_sha256", "purposes_sha256", "system_sha256"])
def test_a_prompt_or_purpose_that_moved_is_refused(tree, what):
    now = {**reg.design()["fixed"], what: "0" * 64}
    with pytest.raises(reg.Refused, match=what):
        ready(tree, now)


def test_the_registration_fixes_each_thing_a_model_is_shown(monkeypatch, tmp_path):
    was = reg.fixed()
    assert set(was) == {"tree_sha256", "prompts_sha256", "system_sha256", "purposes_sha256",
                        "tool_text_sha256", "views_sha256", "repairs", "most_statements"}  # fmt: skip
    moved = tmp_path / "purposes.json"
    held = json.loads(reg.purposes.WRITTEN.read_text())
    held["purposes"]["StartRun"] += " And more."
    moved.write_text(json.dumps(held))
    monkeypatch.setattr(reg.purposes, "WRITTEN", moved)
    now = reg.fixed()
    assert {k for k in was if was[k] != now[k]} == {"prompts_sha256", "purposes_sha256"}


def test_a_pilot_that_reached_nothing_is_refused(tree):
    held = json.loads((tree / reg.REGISTRATION).read_text())["fixed"]
    with pytest.raises(reg.Refused, match="never reached"):
        reg.ready(tree, current=lambda: held, pilot=lambda: {"rows": {}})


def test_each_outcome_starts_from_its_own_prior():
    from poc import belief

    medians = {k: belief.said(belief.before(p, 14))["median"] for k, p in reg.PRIORS.items()}
    assert medians == {"false": pytest.approx(0.08, abs=0.01),
                       "caught, language": pytest.approx(0.13, abs=0.01),
                       "caught, free": pytest.approx(0.42, abs=0.01)}  # fmt: skip


def test_without_an_open_entry_it_is_refused(tree):
    path = tree / "notebook/04-x/entry.json"
    path.write_text(json.dumps({"registrations": [reg.REGISTRATION], "closed": {"commit": "x"}}))
    with pytest.raises(reg.Refused, match="notebook"):
        ready(tree)


def test_the_run_asks_every_node_in_each_arm_of_each_model_three_times():
    jobs = reg.jobs()
    assert len(jobs) == len({x.name for x in jobs}) == 50 * 2 * 2 * 3 == 600
    assert {x.model for x in jobs} == {"claude-opus-5-6", "claude-sonnet-5-6"}
    assert set(reg.asked_with()) == {f"{x.set_name}:{x.key}:{x.arm}" for x in jobs}


def test_the_pilot_reached_what_the_outcomes_count_on():
    held = reg.pilot_coverage()
    coverage.check_registration(reg.COUNTS_ON, held)
    if authoring_views._path("P").exists():  # made again, where the builds were observed
        assert held == reg.reached()
    for name in [x for x in held["rows"] if x.startswith(j.LANGUAGE) and x.endswith("caught")]:
        del held["rows"][name]
    with pytest.raises(coverage.UnreachedPath):
        coverage.check_registration(reg.COUNTS_ON, held)


def test_the_pilots_verdicts_come_out_again():
    asked, judged = run.pilot_stores()
    for job in run.pilot_jobs():
        if job.set_name == "C":  # needs no build
            assert run.judge_record(asked.get(job.name))["judged"] == judged.get(job.name)["judged"]


def test_the_steps_resume_judge_and_report_what_was_asked(tmp_path, monkeypatch):
    """The three steps on the pilot nodes that compute, with a stand-in for the model."""
    asked = []

    def stand_in(job, session=None, backend=None, windows=None):
        asked.append(job.name)
        kept = {"RouteTicket": "calls(notifier.notify) <= 1", "OverdueInvoices": "total > 0"}
        text = kept[job.key] if job.arm == j.LANGUAGE else CHECK
        return {"set_name": "C", "key": job.key, "arm": job.arm, "model": job.model,
                "repetition": job.repetition, "replies": [""], "kept": [text], "refused": [],
                "malformed": None, "seconds": 1.0, "usage": []}  # fmt: skip

    monkeypatch.setattr(run, "ask", stand_in)
    jobs = [run.Job("C", k, arm, "m", r) for k in ("RouteTicket", "OverdueInvoices")
            for arm in j.ARMS for r in (1, 2)]  # fmt: skip
    store = Store(tmp_path)
    with pytest.raises(reg.Refused, match="not yet asked"):
        reg.judge_step(store, jobs)
    assert reg.ask_step(store, jobs[:3], None) == 0
    assert reg.ask_step(store, jobs, None) == 0
    assert sorted(asked) == sorted(x.name for x in jobs)  # each once, across the two
    with pytest.raises(reg.Refused, match="not yet judged"):
        reg.rows(store, jobs)
    reg.judge_step(store, jobs)
    got = rep.report({"C": run.load("C")}, reg.rows(store, jobs), groups={"primary": ("C",)})
    arm = got["primary"]["models"]["m"][j.LANGUAGE]
    assert (arm["contracts"], arm["repetitions"], arm["false"]) == (4, 2, 0.5)
    # a verdict is held to the contract it was made of
    path = store.path(f"asked/{jobs[0].name}")
    record = json.loads(path.read_text())
    record["seconds"] = 2.0
    record["sha256"] = digest(record)
    path.write_text(json.dumps(record))
    with pytest.raises(reg.Refused, match="another contract"):
        reg.rows(store, jobs)
