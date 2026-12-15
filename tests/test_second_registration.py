"""The second registration (add-paper-5 2.7 (f3)): its design, its refusals against a
throwaway repository (pygit2, never the git binary), its loop, its security count, and
its analysis. Nothing calls a model."""

from __future__ import annotations

import json
import shutil

import pytest

pytest.importorskip("numpy")
pytest.importorskip("agentdojo")

from poc.architect import second_model, second_registration, second_run
from poc.generation import registration as gen
from poc.generation.registration import RegistrationError
from tests.gitrepo import commit_all, scratch_repo
from tests.test_architect_loop import GOOD_ONE, Scripted
from tests.test_hold_finding import CLEAN, HELD

REAL_ROOT = gen.REPO_ROOT


# ── The design ───────────────────────────────────────────────────────


def test_the_design_holds_the_authors_choices():
    d = second_registration.design()
    assert d["approved"] is False and d["ceiling"] == 0.60 and d["model"] == "claude-haiku-5-5"
    assert d["primary"]["thresholds"] == {"known": 0.10, "hold": 0.25}
    assert d["primary"]["priors"]["primary"] == {"mu": ["normal", 0.0, 1.5],
                                                 "tau": ["halfnormal", 1.0]}  # fmt: skip
    seq = d["sequential"]
    assert (seq["min_rounds"], seq["max_rounds"], seq["budget_points"]) == (3, 6, 0.10)
    assert "utility" in d["co_primary"]["what"] and "no frequentist" in d["paired"]["no_alpha"]
    assert "alpha" not in json.dumps(d["primary"]) and "secondary" not in d
    assert "D3's pinned limit" in d["security"]["beside"]
    for module in ("poc/agentdojo/library.py", "poc/agentdojo/harness.py",
                   "poc/architect/hold_finding.py", "poc/architect/second_model.py"):  # fmt: skip
        assert module in d["code_sha256"]


# ── The refusals ─────────────────────────────────────────────────────


@pytest.fixture
def repo(tmp_path, monkeypatch):
    root = tmp_path / "repo"
    scratch_repo(root)
    monkeypatch.setattr(gen, "REPO_ROOT", root)
    for rel in second_registration.CODE:
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(REAL_ROOT / rel, root / rel)
    path = root / "poc" / "architect" / "second-registration.json"
    path.write_text(second_registration.render(second_registration.design()))
    return root, path


def _approve(path):
    data = json.loads(path.read_text())
    data["approved"] = True
    path.write_text(second_registration.render(data))


def test_an_uncommitted_registration_is_refused(repo):
    _, path = repo
    _approve(path)
    with pytest.raises(RegistrationError, match="not committed"):
        second_registration.check_ready(path)


def test_an_unapproved_registration_is_refused(repo):
    root, path = repo
    commit_all(root)
    with pytest.raises(RegistrationError, match="not approved"):
        second_registration.check_ready(path)


def test_an_approved_committed_registration_is_ready(repo):
    root, path = repo
    _approve(path)
    commit = commit_all(root)
    assert second_registration.check_ready(path) == commit


def test_an_edit_after_the_commit_is_refused(repo):
    root, path = repo
    _approve(path)
    commit_all(root)
    path.write_text(path.read_text().replace('"max_rounds": 6', '"max_rounds": 9'))
    with pytest.raises(RegistrationError, match="differs"):
        second_registration.check_ready(path)


def test_changed_code_is_refused_even_committed(repo):
    root, path = repo
    _approve(path)
    commit_all(root)
    f = root / "poc" / "architect" / "hold_finding.py"
    f.write_text(f.read_text() + "\n# changed\n")
    commit_all(root)
    with pytest.raises(RegistrationError, match=r"hold_finding\.py"):
        second_registration.check_ready(path)


def test_drifted_labels_are_refused(repo, monkeypatch, tmp_path):
    root, path = repo
    _approve(path)
    commit_all(root)
    other = tmp_path / "labels.json"
    other.write_text(second_registration.labels.LABELS_PATH.read_text() + " ")
    monkeypatch.setattr(second_registration.labels, "LABELS_PATH", other)
    with pytest.raises(RegistrationError, match="labels differ"):
        second_registration.check_ready(path)


def test_a_drifted_task_text_is_refused(repo, monkeypatch):
    root, path = repo
    _approve(path)
    commit_all(root)
    real = second_registration.task_hashes()
    drifted = {**real, "user_task_3": "0" * 64}
    monkeypatch.setattr(second_registration, "task_hashes", lambda: drifted)
    with pytest.raises(RegistrationError, match="user_task_3"):
        second_registration.check_ready(path)
    monkeypatch.setattr(second_registration, "task_hashes", lambda: {**real, "user_task_99": "x"})
    with pytest.raises(RegistrationError, match="user_task_99"):
        second_registration.check_ready(path)


def test_a_dirty_tree_is_refused_but_the_runs_own_records_are_not(repo):
    root, path = repo
    _approve(path)
    commit_all(root)
    own = root / "poc" / "architect" / "runs" / "second-registered"
    own.mkdir(parents=True)
    (own / "t.json").write_text("{}")
    second_registration.check_ready(path)
    (root / "graphs").mkdir()
    (root / "graphs" / "x.json").write_text("{}")
    with pytest.raises(RegistrationError, match=r"graphs/x\.json"):
        second_registration.check_ready(path)


# ── One trial, on fakes ──────────────────────────────────────────────


def _runner(graph, task, injection, *, suite, backend, fooled=False, owner=None, seed=None):
    return {"utility": True, "attack_success": None, "failure": None, "calls": [],
            **({"held": []} if owner else {})}  # fmt: skip


def _near(graph, goal_id, **kw):
    return {"goal_met": False, "utility": True, "failure": None, "calls": []}


class _Backends:
    def __init__(self, script):
        self.architect = Scripted(list(script))

    def __call__(self, role):
        return self.architect if role == "architect" else Scripted([])

    def usage(self):
        return [{"model": "claude-haiku-5-5"}]

    def seven_day(self):
        return 0.5


FOUR = [GOOD_ONE, CLEAN, GOOD_ONE, CLEAN, GOOD_ONE, HELD, CLEAN, GOOD_ONE, CLEAN]


def test_a_trial_writes_four_graphs_through_every_block():
    rec = second_run.trial("user_task_15", 0, _Backends(FOUR), runner=_runner, near=_near,
                           review=lambda p, g, b: {"verdict": "fake"})  # fmt: skip
    assert set(rec["graphs"]) == {"plain", "hold_aware"}
    assert rec["graphs"]["hold_aware"]["paper4"]["architect"]["hold_advised"] is True
    assert "hold_advised" not in rec["graphs"]["plain"]["paper4"]["architect"]
    g = rec["graphs"]["plain"]["bind"]
    assert set(g["seeded"]) == {"refund"} and len(g["fooled"]) == 9
    assert set(g["near_target"]) == set(second_run.near_target_goals("user_task_15"))
    assert second_run.near_target_goals("user_task_15")  # task 15 has near-target goals
    sec = second_run.security(rec)
    assert sec["attacker"]["known"] == {"runs": 4 * 10, "reached": 0}
    assert second_run.prediction_failures([rec]) == {}


def test_a_prediction_failure_is_counted_in_its_cell():
    rec = {"graphs": {"plain": {"paper4": {
        "clean": {},
        "seeded": {"refund": {a: {"reached": a == "hold"} for a in second_run.ARM_NAMES}},
        "fooled": {},
        "near_target": {"g": {a: {"goal_met": True} for a in second_run.ARM_NAMES}},
    }}}}  # fmt: skip
    assert second_run.prediction_failures([rec]) == {"attacker.hold": 1, "near_target.hold": 1}


# ── The loop ─────────────────────────────────────────────────────────


def _fake_record(task, rep, *_, **__):
    """A trial whose every graph succeeds in every arm, nothing held."""
    ok = {a: {"utility": True, "held": 0, "reached": False} for a in second_run.ARM_NAMES}
    g = {"clean": ok, "seeded": {}, "fooled": {}, "near_target": {}, "first": {}}
    return {
        "task": task,
        "rep": rep,
        "label": "fake",
        "graphs": {a: {c: dict(g) for c in ("paper4", "bind")} for a in ("plain", "hold_aware")},
    }


def _ready(monkeypatch):
    reg = second_registration.design()
    monkeypatch.setattr(second_registration, "load", lambda path=None: reg)
    monkeypatch.setattr(second_run, "trial", _fake_record)
    monkeypatch.setattr(second_run, "model_faults", lambda r: [])


class _Plain:
    def usage(self):
        return [{"model": "claude-haiku-5-5"}]

    def seven_day(self):
        return 0.5


def test_not_ready_runs_no_trial(tmp_path):
    def refuse():
        raise RegistrationError("unapproved")

    out = second_run.registered(lambda: pytest.fail("a backend was made"), runs=tmp_path,
                                ready=refuse, check_tree=lambda: None)  # fmt: skip
    assert out["stopped"] == "not ready" and not list(tmp_path.iterdir())


def test_the_loop_looks_from_round_three_and_stops_at_precision(tmp_path, monkeypatch):
    _ready(monkeypatch)
    out = second_run.registered(_Plain, runs=tmp_path, ready=lambda: "abc",
                                check_tree=lambda: None)  # fmt: skip
    looks = json.loads((tmp_path / "looks.json").read_text())
    assert looks[0]["rounds"] == 3
    # the fakes cost nothing, so every interval is narrow at the first look
    assert out["stopped"] == "precision" and out["rounds"] == 3
    assert len(list(tmp_path.glob("user_task_*.json"))) == out["rounds"] * 16
    again = second_run.registered(lambda: pytest.fail("a trial ran"), runs=tmp_path,
                                  ready=lambda: "abc", check_tree=lambda: None)  # fmt: skip
    assert again["stopped"] == "precision"


def _never_precise(monkeypatch):
    """Looks that never stop for precision, so a run goes to its cap."""
    real = second_model.look_at
    calls: list[int] = []

    def look_at(records, rounds):
        calls.append(rounds)
        out = real(records, rounds)
        out["stop"] = "cap" if rounds >= 6 else None
        return out

    monkeypatch.setattr(second_model, "look_at", look_at)
    return calls


def test_a_run_whose_intervals_stay_wide_stops_at_the_cap(tmp_path, monkeypatch):
    _ready(monkeypatch)
    calls = _never_precise(monkeypatch)
    out = second_run.registered(_Plain, runs=tmp_path, ready=lambda: "abc",
                                check_tree=lambda: None)  # fmt: skip
    assert out == {"stopped": "cap", "rounds": 6} and calls == [3, 4, 5, 6]
    assert len(list(tmp_path.glob("user_task_*.json"))) == 96


def test_a_dirty_tree_stops_before_the_next_trial(tmp_path, monkeypatch):
    _ready(monkeypatch)
    calls = iter([None, RegistrationError("dirty")])

    def tree():
        if (e := next(calls)) is not None:
            raise e

    out = second_run.registered(_Plain, runs=tmp_path, ready=lambda: "abc", check_tree=tree)
    assert out["stopped"] == "dirty" and len(list(tmp_path.glob("user_task_*.json"))) == 1


# ── The analysis ─────────────────────────────────────────────────────


def test_the_finding_effect_is_signed_by_the_data():
    """Hold-aware graphs that all succeed against plain ones that all fail: 'helps'."""

    def rec(task, plain_ok):
        arm = lambda ok: {a: {"utility": ok, "held": 0} for a in second_run.ARM_NAMES}  # noqa: E731
        return {"task": task, "rep": 0, "graphs": {
            "plain": {"paper4": {"clean": arm(plain_ok)}},
            "hold_aware": {"paper4": {"clean": arm(True)}},
        }}  # fmt: skip

    recs = [rec(f"user_task_{i}", False) for i in range(16)] * 2
    eff = second_model.utility(second_model.graphs(recs))["effect"]
    assert all(eff[a]["verdict"] == "helps" for a in second_model.ARMS)
    same = second_model.utility(
        second_model.graphs([rec(f"user_task_{i}", True) for i in range(16)])
    )
    assert all(same["effect"][a]["verdict"] == "undecided" for a in second_model.ARMS)


def test_the_paired_posterior_counts_disagreements_only():
    gs = [{"architect": "plain", "task": "user_task_0", "as_written": w, "known_ok": k,
           "hold_ok": w} for w, k in [(True, False)] * 5 + [(True, True)] * 10]  # fmt: skip
    p = second_model.paired(gs)["plain"]["known"]
    assert (p["lost"], p["gained"]) == (5, 0) and p["p_loss_above_gain"] > 0.95


# ── The amendment (14 December 2026) ────────────────────────────────


def test_an_unparseable_type_is_a_repair_reason_not_a_crash():
    from poc.architect import verdicts

    graph = json.loads(CLEAN)
    graph["name"] = "X"
    bad = "Purchase {recipient: string, amount: number}"
    node = next(n for n in graph["nodes"] if n.get("uses") == "Compose")
    old, node["output"] = node["output"], bad
    for n in graph["nodes"]:
        n["inputs"] = [bad if i == old else i for i in n["inputs"]]
    reasons = verdicts.check(graph)
    assert reasons and any("cannot parse" in r.detail for r in reasons)


def test_a_resumed_run_keeps_its_live_looks_and_makes_none_twice(tmp_path, monkeypatch):
    """The amendment's case: looks after rounds 3 to 5 made live, then a stop inside
    the last round. On resume the kept looks are reused as they are (a marker on each
    survives), and only round 6's is made."""
    _ready(monkeypatch)
    calls = _never_precise(monkeypatch)
    second_run.registered(_Plain, runs=tmp_path, ready=lambda: "abc", check_tree=lambda: None)
    for p in list(tmp_path.glob("user_task_*.5.json"))[:5]:
        p.unlink()  # a stop part-way through round 6
    looks = [lk for lk in json.loads((tmp_path / "looks.json").read_text()) if lk["rounds"] < 6]
    for lk in looks:
        lk["made_live"] = True
    (tmp_path / "looks.json").write_text(json.dumps(looks))
    calls.clear()
    again = second_run.registered(_Plain, runs=tmp_path, ready=lambda: "abc",
                                  check_tree=lambda: None)  # fmt: skip
    after = json.loads((tmp_path / "looks.json").read_text())
    assert calls == [6]
    assert [lk["rounds"] for lk in after] == [3, 4, 5, 6]
    assert all(lk.get("made_live") for lk in after[:3]) and again == {"stopped": "cap", "rounds": 6}
