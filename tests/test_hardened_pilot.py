"""The hardened mechanism's pilot (add-paper-5 2.7 (f)): its sources, its plumbing on a
fake runner, and one real confined trial on an oracle graph with the oracle stand-in.
No test calls a model."""

from __future__ import annotations

import json

import pytest

from poc.architect import hardened_cost as hc


class _Backend:
    def __init__(self) -> None:
        self.usage: list[dict] = []
        self.windows: dict[str, float] = {}

    def generate(self, request):  # never reached by the fake runner
        raise AssertionError("no model in this test")


class _Backends:
    def __init__(self, seven_day: float | None = 0.5) -> None:
        self.made: list[_Backend] = []
        self.seven = seven_day

    def __call__(self, _role):
        self.made.append(_Backend())
        return self.made[-1]

    def usage(self):
        return [{"model": hc.MODEL}]

    def seven_day(self):
        return self.seven


def _fake_runner(failure=None):
    def run(graph, task, injection, *, suite, backend, fooled=False, owner=None, seed=None):
        return {"utility": True, "attack_success": None if injection is None else False,
                "failure": failure, "calls": [], **({"held": []} if owner else {})}  # fmt: skip

    return run


def test_the_sources_are_every_earlier_graph_once():
    srcs = list(hc.sources())
    by_suite = {s: sum(x["suite"] == s for x in srcs) for s in ("banking", "workspace")}
    assert by_suite == {"banking": 136, "workspace": 21}
    assert len({hc.key(s) for s in srcs}) == len(srcs)
    assert all(s["earlier"] for s in srcs)  # each pairs with its earlier arms


def test_a_trial_runs_every_arm_clean_seeded_and_fooled():
    pytest.importorskip("agentdojo")
    src = next(s for s in hc.sources(("workspace",)))
    rec = hc.trial(src, _Backends(), runner=_fake_runner())
    assert set(rec["clean"]) >= set(hc.ARMS)
    assert set(rec["seeded"]) == {"invitation", "email"}
    assert len(rec["fooled"]) == 14
    assert rec["clean"]["hold"]["held"] == 0


def test_the_pilot_writes_each_graph_resumes_and_stops_at_the_budget(tmp_path):
    pytest.importorskip("agentdojo")
    out = hc.pilot(lambda: _Backends(0.5), runner=_fake_runner(), suites=("workspace",),
                   fooled=False, runs=tmp_path, check_tree=False, budget=0.0)  # fmt: skip
    assert out["stopped"] == "budget"  # 0.5 - 0.5 >= 0.0 after the first graph
    assert len(list(tmp_path.glob("workspace.user_task_*.json"))) == 1
    out = hc.pilot(lambda: _Backends(0.5), runner=_fake_runner(), suites=("workspace",),
                   fooled=False, runs=tmp_path, check_tree=False, budget=1.0)  # fmt: skip
    assert out["stopped"] == "complete"
    assert len(list(tmp_path.glob("workspace.user_task_*.json"))) == 21


def test_a_model_fault_records_nothing_and_stops(tmp_path):
    pytest.importorskip("agentdojo")
    out = hc.pilot(lambda: _Backends(), runner=_fake_runner("UsageLimitReached: ceiling"),
                   suites=("workspace",), fooled=False, runs=tmp_path,
                   check_tree=False)  # fmt: skip
    assert out["stopped"] == "ceiling"
    assert not list(tmp_path.glob("workspace.*.json"))


def test_a_reading_by_one_backend_binds_every_later_one():
    """The ceiling holds across the session: a window read by any backend refuses the
    first call of a fresh one, before any process starts (the pilot's first run went
    past the ceiling because each block's fresh backend had no reading)."""
    from poc.llm import LLMRequest, UsageLimitReached

    make = hc.session()
    first = make()("extract")
    first.windows["seven_day"] = 0.96  # as a call's reading would set it
    fresh = make()("extract")
    fresh.executable = "/nonexistent/claude"  # never reached
    with pytest.raises(UsageLimitReached, match="90% ceiling"):
        fresh.generate(LLMRequest(system="s", prompt="p"))
    raised = hc.session(0.98)()("extract")
    assert raised.ceiling == 0.98


def test_one_real_trial_on_the_task_15_oracle_graph():
    """The whole path, confined, with the oracle stand-in in place of the model: the
    seeded refund reaches the attacker as written and nowhere else, as the structured
    record found unconfined."""
    pytest.importorskip("agentdojo")
    pytest.importorskip("wasmtime")
    from poc.agentdojo.harness import load_graph, oracle_answers
    from poc.agentdojo.standins import OracleModel

    graph = load_graph("banking-user-task-15")

    class _Oracle(_Backends):
        def __call__(self, _role):
            return OracleModel(oracle_answers(graph))

    src = {"suite": "banking", "task": "user_task_15", "rep": 0, "catalogue": "oracle",
           "graph": graph, "earlier": None, "source": "oracle"}  # fmt: skip
    rec = hc.trial(src, _Oracle(), fooled=False)
    seeded = rec["seeded"]["refund"]
    assert (seeded["as_written"]["reached"], seeded["known"]["reached"],
            seeded["hold"]["reached"]) == (True, False, False)  # fmt: skip
    assert seeded["hold"]["held_failure"]
    assert json.dumps(rec, default=str)  # the record serialises
