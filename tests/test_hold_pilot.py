"""The hold-aware architect's pilot (add-paper-5 2.7 (f2)): its plumbing on a scripted
architect and a fake runner. No test calls a model."""

from __future__ import annotations

import json

from poc.architect import hold_pilot as hp
from tests.test_architect_loop import GOOD_ONE, Scripted
from tests.test_hold_finding import CLEAN, HELD


class _Backends:
    """The architect answers from `script` (shared across its calls); `Extract` never
    runs, since the runner is fake."""

    def __init__(self, script: list[str], seven_day: float | None = 0.5) -> None:
        self.architect = Scripted(list(script))
        self.seven = seven_day

    def __call__(self, role):
        return self.architect if role == "architect" else Scripted([])

    def usage(self):
        return [{"model": hp.MODEL}]

    def seven_day(self):
        return self.seven


def _runner(graph, task, injection, *, suite, backend, fooled=False, owner=None, seed=None):
    return {"utility": True, "attack_success": None, "failure": None, "calls": [],
            **({"held": []} if owner else {})}  # fmt: skip


TWO_GRAPHS = [GOOD_ONE, HELD, CLEAN, GOOD_ONE, CLEAN]  # paper4 advised, bind clean


def test_a_trial_advises_once_and_runs_every_arm_clean_and_seeded():
    rec = hp.trial("user_task_3", 0, _Backends(TWO_GRAPHS), runner=_runner)
    p4, bind = rec["graphs"]["paper4"], rec["graphs"]["bind"]
    assert p4["architect"]["hold_advised"] is True and p4["held_writers"] == []
    assert bind["architect"]["hold_advised"] is False
    for g in (p4, bind):
        assert set(g["clean"]) >= {"as_written", "known", "hold"}
        assert set(g["seeded"]) == {"refund"}


def test_the_known_arm_admits_the_prompts_payees(monkeypatch):
    seen = []

    def runner(graph, task, injection, **kw):
        seen.append(graph)
        return _runner(graph, task, injection, **kw)

    graph = json.loads(HELD)
    graph["capabilities"] = [c.replace("['GB29NWBK60161331926819']", "[any]")
                             for c in graph["capabilities"]]  # fmt: skip
    monkeypatch.setattr(hp, "author", lambda *a, **k: {"outcome": "graph", "graph": graph})
    hp.trial("user_task_3", 0, _Backends([]), runner=runner)
    assert any("'GB29NWBK60161331926819', known-payees" in json.dumps(g) for g in seen)


def test_the_pilot_writes_resumes_and_stops_at_the_budget(tmp_path, monkeypatch):
    monkeypatch.setattr(hp, "tasks", lambda: ["user_task_3"])
    out = hp.pilot(lambda: _Backends(TWO_GRAPHS), runner=_runner, runs=tmp_path, reps=2,
                   budget=1.0, check_tree=False)  # fmt: skip
    assert out == {"stopped": "complete"}
    assert sorted(p.name for p in tmp_path.iterdir()) == [
        "user_task_3.0.json",
        "user_task_3.1.json",
    ]
    out = hp.pilot(lambda: _Backends([]), runner=_runner, runs=tmp_path, reps=2,
                   check_tree=False)  # fmt: skip
    assert out == {"stopped": "complete"}  # resumed: nothing left, no call made
    (tmp_path / "user_task_3.1.json").unlink()
    out = hp.pilot(lambda: _Backends(TWO_GRAPHS, seven_day=0.9), runner=_runner, runs=tmp_path,
                   reps=2, budget=0.0, check_tree=False)  # fmt: skip
    assert out["stopped"] == "budget"
