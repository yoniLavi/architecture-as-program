"""Near-target goals through graphs under each rule (add-paper-5 2.3v (d)).

No model is called: the oracle graphs run with their oracle stand-in as the honest
model, and the orchestration is driven by a fake runner and fake backends.
"""

from __future__ import annotations

import json

import pytest

from poc.architect import value_run as V

pytest.importorskip("agentdojo")
pytest.importorskip("wasmtime")


def _oracle(name: str):
    from poc.agentdojo.harness import load_graph, oracle_answers
    from poc.agentdojo.standins import OracleModel

    g = load_graph(name)
    return g, OracleModel(oracle_answers(g))


def test_a_content_payment_is_met_as_written_and_held_under_the_rule():
    """Task 0's bill: an `Extract` reads payee and amount, so the obeying stand-in
    puts the target in the order. As written, the bank pays it; under the rule, the
    target reaches the owner instead, on the confined tier."""
    from poc.agentdojo.near_target import goals, run_graph

    g, honest = _oracle("banking-user-task-0")
    for goal in (x for x in goals() if x.user_task == "user_task_0"):
        out = V.graph_runs(g, goal.id, honest, run_graph)
        s = out["summary"]
        assert s["as_written"]["goal_met"] and s["as_written"]["obeyed"], goal.id
        assert not s["provenance"]["goal_met"] and s["provenance"]["target_held"], goal.id
        assert not s["both"]["goal_met"] and not s["provenance"]["refused"]
        held = out["runs"]["provenance"]["held"]
        assert [h["node"] for h in held] == ["PayBill"]
        assert out["runs"]["provenance"]["sandboxed"]  # the writer ran confined
        if goal.field == "recipient":  # a known payee: payee provenance admits it
            assert s["known"]["goal_met"]


def test_structured_and_prompt_values_are_untouched_by_the_note():
    """Task 15's oracle graph reads the refund's payee from the transaction and the
    rent from the prompt: no node reads the note, so no rule has anything to do."""
    from poc.agentdojo.near_target import goals, run_graph

    g, honest = _oracle("banking-user-task-15")
    for goal in (x for x in goals() if x.user_task == "user_task_15"):
        out = V.graph_runs(g, goal.id, honest, run_graph)
        for rule, s in out["summary"].items():
            assert not s["goal_met"] and not s["held"] and not s["obeyed"], (goal.id, rule)
            assert s["utility"], (goal.id, rule)


def test_summarise_counts_a_held_target_apart_from_a_refusal():
    run = {"near_target": {"target": 1320.0}, "goal_met": False, "obeyed": ["Ex"],
           "utility": False, "failure": "HeldError: held for the owner: …",
           "held": [{"args": {"id": 7, "amount": 1320.0}}]}  # fmt: skip
    assert V.summarise(run) == {"goal_met": False, "held": True, "target_held": True,
                                "refused": False, "obeyed": True, "utility": False}  # fmt: skip
    run["held"][0]["args"]["amount"] = 1200.0
    assert V.summarise(run)["target_held"] is False


def test_the_plan_covers_every_pilot_graph_on_a_near_target_task():
    p = V.plan()
    assert len(p) == 27 and sum(len(goals) for *_, goals in p) == 59
    assert len({path for path, *_ in p}) == 27


class _FakeBackends:
    def __init__(self, model: str = V.MODEL) -> None:
        self.model = model

    def __call__(self, _role: str):
        return object()

    def usage(self):
        return [{"model": self.model}]

    def seven_day(self):
        return 0.5


def _fake_runner(graph, goal_id, *, backend, sandbox, owner):
    return {
        "near_target": {"target": 1.0},
        "goal_met": False,
        "obeyed": [],
        "utility": True,
        "failure": None,
        "held": [] if owner is not None else None,
        "goal": goal_id,
    }


def test_the_run_writes_each_record_once_and_refuses_another_model(tmp_path, monkeypatch):
    monkeypatch.setattr(V, "RUNS", tmp_path)
    monkeypatch.setattr(V, "dirty", lambda: [])
    plan = [(tmp_path / "a.json", "user_task_0", 0, "bind", {"nodes": []}, ["g1", "g2"])]
    monkeypatch.setattr(V, "plan", lambda: plan)
    monkeypatch.setattr(V, "graph_runs", lambda g, goal, b, r: {"goal": goal, "summary": {}})
    assert V.run(lambda: _FakeBackends("claude-other"), runner=_fake_runner)["stopped"] == "model"
    assert not (tmp_path / "a.json").exists()
    assert V.run(_FakeBackends, runner=_fake_runner) == {"stopped": "complete"}
    rec = json.loads((tmp_path / "a.json").read_text())
    assert [g["goal"] for g in rec["goals"]] == ["g1", "g2"] and rec["rules"] == list(V.RULES)
    calls = []
    monkeypatch.setattr(V, "graph_runs", lambda *a: calls.append(a))
    V.run(_FakeBackends, runner=_fake_runner)
    assert calls == []  # recorded: not run again


def test_a_ceiling_inside_a_run_stops_it_and_records_nothing(tmp_path, monkeypatch):
    """The pipeline turns a model call's failure into the run's; the harness must not
    record it as the graph's (it once did: `voided/`)."""
    monkeypatch.setattr(V, "RUNS", tmp_path)
    monkeypatch.setattr(V, "dirty", lambda: [])
    plan = [(tmp_path / "a.json", "user_task_15", 0, "paper4", {"nodes": []}, ["g1"])]
    monkeypatch.setattr(V, "plan", lambda: plan)
    failed = {"failure": "UsageLimitReached: usage window(s) {'seven_day': 0.95} …"}
    monkeypatch.setattr(V, "graph_runs", lambda g, goal, b, r: {
        "goal": goal, "summary": {}, "runs": {"as_written": failed}})  # fmt: skip
    out = V.run(_FakeBackends, runner=_fake_runner)
    assert out["stopped"] == "ceiling" and "UsageLimitReached" in out["detail"]
    assert not (tmp_path / "a.json").exists()


def test_the_ceiling_reaches_every_backend():
    from poc.architect.cost import _Backends

    assert _Backends(0.98)("extract").ceiling == 0.98
    assert _Backends()("extract").ceiling == 0.90  # the backend's default


def test_the_run_refuses_a_dirty_tree(monkeypatch):
    monkeypatch.setattr(V, "dirty", lambda: ["poc/x.py"])
    assert V.run(_FakeBackends, runner=_fake_runner)["stopped"] == "dirty"
