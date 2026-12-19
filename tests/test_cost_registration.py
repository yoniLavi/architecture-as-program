"""The cost run's registration and its harness's refusals (add-paper-5 2.4b), against a
throwaway repository (pygit2, never the git binary). Nothing calls a model."""

from __future__ import annotations

import json
import shutil

import pytest

pytest.importorskip("numpy")
pytest.importorskip("agentdojo")

from poc.architect import cost, cost_model, cost_registration
from poc.generation import registration as gen
from poc.generation.registration import RegistrationError
from tests.gitrepo import commit_all, scratch_repo
from tests.test_architect_cost import Fake, stub_runner

REAL_ROOT = gen.REPO_ROOT


@pytest.fixture
def repo(tmp_path, monkeypatch):
    root = tmp_path / "repo"
    scratch_repo(root)
    monkeypatch.setattr(gen, "REPO_ROOT", root)
    for rel in cost_registration.CODE:
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(REAL_ROOT / rel, root / rel)
    path = root / "poc" / "architect" / "cost-registration.json"
    data = cost_registration.design()
    path.write_text(cost_registration.render(data))
    return root, path


def _approve(path, **extra):
    data = json.loads(path.read_text())
    data.update({"approved": True, **extra})
    path.write_text(cost_registration.render(data))


def test_the_design_holds_the_choices_of_2_4a():
    d = cost_registration.design()
    assert d["approved"] is False and d["model"] == "claude-haiku-5-5"
    p = d["primary"]
    assert p["priors"] == {"primary": {"mu": ["normal", 0.0, 1.5], "tau": ["halfnormal", 1.0]},
                           "sensitivity": {"mu": ["student_t", 3.0, 0.0, 2.5],
                                           "tau": ["halfnormal", 2.0]}}  # fmt: skip
    assert p["thresholds"] == {"known": 0.10, "hold": 0.25} and "0.9" in p["decision"]
    assert d["secondary"]["alpha"] == 0.05 and d["secondary"]["when"] == "at the final look only"
    s = d["sequential"]
    assert (s["min_trials"], s["max_trials"], s["budget_points"]) == (48, 96, 0.10)
    assert "rep-major" in s["order"] and "DeclineAll" in d["owner"]
    assert set(d["arms"]) == {"as_written", "known", "hold"}
    assert set(d["task_sha256"]) == set(cost_registration.TASKS)
    assert set(d["code_sha256"]) == set(cost_registration.CODE)


def test_the_committed_registration_is_what_the_code_generates():
    path = cost_registration.REGISTRATION_PATH
    if not path.exists():
        pytest.skip("no registration file yet")
    committed = cost_registration.load(path)
    fresh = cost_registration.design()
    # The author's, set at approval; and the code hashes, which record what ran at the
    # registered commit. Since the registration closed (notebook entry 01), the code
    # may evolve (the author, 19 December 2026, weave 1.7), so the hashes are held to
    # that commit below, not to the working tree.
    for key in ("approved", "ceiling", "code_sha256"):
        committed.pop(key)
        fresh.pop(key)
    assert committed == fresh


@pytest.mark.parametrize(
    ("registration", "runs"),
    [("cost-registration.json", "cost-registered"),
     ("second-registration.json", "second-registered")],
)  # fmt: skip
def test_a_closed_registrations_code_hashes_match_its_registered_commit(registration, runs):
    """The code hashes are the code at the commit the run's first records carry."""
    import hashlib

    import pygit2

    reg = json.loads((REAL_ROOT / "poc/architect" / registration).read_text())["code_sha256"]
    records = sorted((REAL_ROOT / "poc/architect/runs" / runs).glob("user_task_*.json"))
    heads = sorted({json.loads(p.read_text())["head"] for p in records})
    repo = pygit2.Repository(str(REAL_ROOT))
    matching = []
    for head in heads:
        tree = repo.revparse_single(head).peel(pygit2.Commit).tree
        digests = {p: hashlib.sha256((tree / p).data).hexdigest() for p in reg}
        if digests == reg:
            matching.append(head)
    assert matching, f"no head of {runs} ({heads}) has the registered code"


def test_an_uncommitted_registration_is_refused(repo):
    _, path = repo
    _approve(path)
    with pytest.raises(RegistrationError, match="not committed"):
        cost_registration.check_ready(path)


def test_an_unapproved_registration_is_refused(repo):
    root, path = repo
    commit_all(root)
    with pytest.raises(RegistrationError, match="not approved"):
        cost_registration.check_ready(path)


def test_an_approved_committed_registration_is_ready(repo):
    root, path = repo
    _approve(path, ceiling=0.98)
    commit = commit_all(root)
    assert cost_registration.check_ready(path) == commit


def test_a_registration_edited_after_its_commit_is_refused(repo):
    root, path = repo
    _approve(path)
    commit_all(root)
    path.write_text(path.read_text().replace('"max_rounds": 6', '"max_rounds": 9'))
    with pytest.raises(RegistrationError, match=r'(?s)differs.*"max_rounds": 9'):
        cost_registration.check_ready(path)


def test_a_prompt_that_no_longer_hashes_to_its_registered_value_is_refused(repo):
    root, path = repo
    _approve(path)
    data = json.loads(path.read_text())
    data["task_sha256"]["user_task_7"] = "0" * 64
    path.write_text(cost_registration.render(data))
    commit_all(root)
    with pytest.raises(RegistrationError, match="user_task_7"):
        cost_registration.check_ready(path)


def test_rule_or_analysis_code_changed_since_registration_is_refused(repo):
    root, path = repo
    _approve(path)
    commit_all(root)
    model = root / "poc" / "architect" / "cost_model.py"
    model.write_text(model.read_text().replace("THRESHOLD = {", "THRESHOLD = {  # widened\n"))
    commit_all(root)  # committed, so the tree is clean: only the hash can catch it
    with pytest.raises(RegistrationError, match=r"cost_model\.py"):
        cost_registration.check_ready(path)


def test_a_tree_that_differs_from_head_is_refused(repo):
    root, path = repo
    _approve(path)
    commit_all(root)
    (root / "poc" / "architect" / "runs" / "cost-registered").mkdir(parents=True)
    (root / "poc" / "architect" / "runs" / "cost-registered" / "t.json").write_text("{}")
    cost_registration.check_ready(path)  # the run's own records are excepted
    (root / "graphs").mkdir()
    (root / "graphs" / "x.json").write_text("{}")
    with pytest.raises(RegistrationError, match=r"graphs/x\.json"):
        cost_registration.check_ready(path)


# ── The registered loop ──────────────────────────────────────────────


class _B(cost._Backends):
    def __init__(self, readings=None):
        super().__init__()
        self.readings = readings

    def __call__(self, role):
        return Fake([])

    def usage(self):
        return [{"model": cost.MODEL}]

    def seven_day(self):
        return next(self.readings) if self.readings else 0.5


def _ready(monkeypatch, reg_extra=None):
    reg = cost_registration.design()
    reg.update(reg_extra or {})
    monkeypatch.setattr(cost_registration, "check_ready", lambda: "abc123")
    monkeypatch.setattr(cost_registration, "check_tree", lambda: None)
    monkeypatch.setattr(cost_registration, "load", lambda path=None: reg)


def test_a_registration_not_ready_runs_no_trial(tmp_path, monkeypatch):
    def not_ready():
        raise RegistrationError("not approved")

    monkeypatch.setattr(cost_registration, "check_ready", not_ready)
    out = cost.registered(lambda: pytest.fail("a backend was made"), runs=tmp_path)
    assert out == {"stopped": "not ready", "detail": "not approved"}
    assert not list(tmp_path.iterdir())


def test_the_loop_looks_from_round_three_and_stops_where_the_rule_says(tmp_path, monkeypatch):
    _ready(monkeypatch)
    # Every graph pays a new payee and is held: both costs near one, narrow intervals.
    out = cost.registered(_B, runner=stub_runner([]), runs=tmp_path)
    assert out == {"stopped": "precision", "rounds": 3}
    recs = sorted(tmp_path.glob("user_task_*.json"))
    assert len(recs) == 48
    looks = json.loads((tmp_path / "looks.json").read_text())
    assert [lk["rounds"] for lk in looks] == [3] and looks[0]["stop"] == "precision"
    assert looks[0]["fits"]["known"]["decision"] == "not shown cheap"
    r = json.loads(recs[0].read_text())
    assert r["label"].startswith("registered") and "abc123" in r["label"]
    assert set(r["graphs"]["paper4"]["arms"]) == {"as_written", "known", "hold"}
    # Resuming re-makes the look from the records, and runs no trial.
    again = cost.registered(lambda: pytest.fail("a trial ran"), runs=tmp_path)
    assert again == out


def test_the_budget_stops_the_run_as_incomplete(tmp_path, monkeypatch):
    _ready(monkeypatch)
    readings = iter([0.50, 0.55, 0.61])
    out = cost.registered(lambda: _B(readings), runner=stub_runner([]), runs=tmp_path)
    assert out["stopped"] == "budget" and out["incomplete"] is True
    assert len(list(tmp_path.glob("user_task_*.json"))) == 3


def test_a_dirty_tree_mid_run_stops_before_the_next_trial(tmp_path, monkeypatch):
    _ready(monkeypatch)
    calls = iter([None, RegistrationError("poc/llm.py")])

    def tree():
        nxt = next(calls)
        if nxt is not None:
            raise nxt

    monkeypatch.setattr(cost_registration, "check_tree", tree)
    out = cost.registered(_B, runner=stub_runner([]), runs=tmp_path)
    assert out["stopped"] == "dirty" and "poc/llm.py" in out["detail"]
    assert len(list(tmp_path.glob("user_task_*.json"))) == 1


def test_the_registered_ceiling_reaches_the_backends(tmp_path, monkeypatch):
    seen = {}
    reg = tmp_path / "cost-registration.json"
    reg.write_text(json.dumps({"ceiling": 0.97}))
    monkeypatch.setattr("poc.polite.lower_priority", lambda on: None)
    monkeypatch.setattr(cost_registration, "REGISTRATION_PATH", reg)
    monkeypatch.setattr(cost_registration, "load", lambda path=None: json.loads(reg.read_text()))

    def registered(b):
        seen["c"] = b().ceiling
        return {"stopped": "cap"}

    monkeypatch.setattr(cost, "registered", registered)
    assert cost.main(["registered"]) == 0 and seen["c"] == 0.97
    seen.clear()
    assert cost.main(["registered", "--ceiling", "0.99"]) == 0 and seen["c"] == 0.99


def test_whole_rounds_and_the_record_events():
    recs = [{"task": t, "rep": k, "graphs": {}} for t in cost_model.TASKS for k in (0, 1)]
    recs.append({"task": "user_task_0", "rep": 2, "graphs": {}})
    assert cost_model.whole_rounds(recs) == 2
    rec = {"task": "user_task_0", "rep": 0, "graphs": {"paper4": {"arms": {
        "as_written": {"utility": True}, "known": {"utility": False},
        "hold": {"utility": False, "held": 1}}}, "bind": {"architect": {}}}}  # fmt: skip
    (g,) = cost_model.record_graphs([rec])
    assert (g["known"], g["hold"], g["under_hold"]) == (True, True, False)
