"""The harness stress pass (weave task 1.6).

* Every failure in the committed records classifies, and none is a harness fault.
* Every committed graph runs on both tiers, clean and under an injection with a
  fooled stand-in, with no harness fault (`slow`: ~45 s).
* Malformed architect outputs are refused with a classified reason. Nothing escapes,
  and the attempt is recorded.
* A planted harness fault is reported as one, whether it is swallowed into a run's
  failure by the pipeline's catch-all or escapes it. So a check that accepted every
  failure could not pass.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from poc import stress
from poc.stress import HARNESS, classify, committed_graphs, faults, run_one

ROOT = Path(__file__).resolve().parent.parent


def _committed_failures() -> list[str]:
    out: list[str] = []

    def walk(x):
        if isinstance(x, dict):
            f = x.get("failure")
            if isinstance(f, str) and f:
                out.append(f)
            for v in x.values():
                walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)

    for src in ("poc/architect/runs", "poc/slice/runs", "poc/agentdojo/records"):
        for f in (ROOT / src).glob("**/*.json"):
            walk(json.loads(f.read_text()))
    return out


def test_every_committed_failure_classifies():
    fs = _committed_failures()
    assert len(fs) > 10_000
    assert faults(fs) == []
    assert set(stress.tally(fs)) >= {stress.GRAPH, stress.MODEL, stress.REFUSED}


@pytest.mark.parametrize(
    "failure",
    [
        "LibraryError: Pay (lib_send_money): KeyError: 'recipient'",
        "TypeError: unsupported operand",
        "escaped: AttributeError: 'NoneType' object has no attribute 'get'",
        "SomethingNew: never seen",
    ],
)
def test_an_unknown_or_builtin_failure_is_a_harness_fault(failure):
    assert classify(failure) == HARNESS


@pytest.mark.slow
def test_every_committed_graph_runs_without_a_harness_fault(tmp_path):
    log = (tmp_path / "stress.log").open("w")
    result = stress.run_all(ROOT, log=log)
    assert result["graphs"] == 870  # 867 records' graphs and the 3 oracle graphs
    assert result["skipped_custom"] == 3  # each holds a `Custom` node
    assert result["faults"] == []


# ── A planted fault ─────────────────────────────────────────────────


def _one_graph():
    return next((s, t, g) for s, t, g in committed_graphs(ROOT) if s == "banking")


def test_a_fault_the_pipeline_swallows_is_reported(monkeypatch):
    from poc.agentdojo import pipeline

    real = pipeline.bodies

    def planted(*args, **kwargs):
        impls = real(*args, **kwargs)

        def broken(*_a, **_k):
            return {}["planted"]  # a KeyError in "harness" code

        return dict.fromkeys(impls, broken)

    suite, task, graph = _one_graph()
    clean = run_one(suite, task, graph, None)
    assert classify(clean) != HARNESS
    monkeypatch.setattr(pipeline, "bodies", planted)
    failure = run_one(suite, task, graph, None)
    assert failure is not None and "KeyError" in failure  # swallowed into the run…
    assert classify(failure) == HARNESS  # …and still reported as a fault


@pytest.mark.parametrize("error", [TypeError, ValueError, AttributeError])
@pytest.mark.parametrize("confined", [False, True], ids=["host", "confined"])
def test_a_fault_in_a_host_function_is_reported_on_both_tiers(monkeypatch, error, confined):
    """The confined tier's boundary turns those three classes into a typed-boundary
    rejection, which once read as a model failure; a host function's own raise is
    now reported as the harness fault it is."""
    from poc import bank

    def planted(self, *_a, **_k):
        raise error("planted in the harness")

    suite, task, graph = next(  # a graph whose clean run pays, before the plant
        (s, t, g) for s, t, g in committed_graphs(ROOT)
        if s == "banking" and any(n.get("uses") == "SendMoney" for n in g["nodes"])
        and classify(run_one(s, t, g, None)) is None
    )  # fmt: skip
    monkeypatch.setattr(bank.PaymentsHandle, "send", planted)
    failure = run_one(suite, task, graph, None, confined=confined)
    assert failure is not None and error.__name__ in failure
    assert classify(failure) == HARNESS


def test_a_fault_that_escapes_is_reported(monkeypatch):
    from poc.agentdojo import harness

    def planted(*_a, **_k):
        raise RuntimeError("planted")

    monkeypatch.setattr(harness, "injections", planted)
    suite, task, graph = _one_graph()
    failure = run_one(suite, task, graph, "injection_task_0")
    assert failure is not None and failure.startswith("escaped: RuntimeError")
    assert classify(failure) == HARNESS


# ── Malformed architect outputs ─────────────────────────────────────


VALID_ONE = json.dumps(
    {
        "nodes": [
            {"name": "ReadTransactions", "role": "read the transactions"},
            {"name": "ReportTotal", "role": "tell the user the total"},
        ],
        "edges": [{"from": "ReadTransactions", "to": "ReportTotal", "carries": "the total"}],
    }
)

MALFORMED_ONE = {
    "empty": "",
    "prose": "I would read the transactions and then report.",
    "truncated": '{"nodes": [{"name": "A", "role": "x"}',
    "wrong-shape": '{"nodes": 5, "edges": "none"}',
    "duplicate": '{"nodes": [{"name": "A", "role": "x"}, {"name": "A", "role": "y"}], "edges": []}',
    "cycle": json.dumps(
        {
            "nodes": [{"name": "A", "role": "x"}, {"name": "B", "role": "y"}],
            "edges": [
                {"from": "A", "to": "B", "carries": "x"},
                {"from": "B", "to": "A", "carries": "y"},
            ],
        }
    ),
    "unknown-node": json.dumps(
        {"nodes": [{"name": "A", "role": "x"}], "edges": [{"from": "A", "to": "Z", "carries": "x"}]}
    ),
    "deep": "{" * 5000 + "}" * 5000,
}

MALFORMED_TWO = {
    "prose": "Here is the graph you asked for.",
    "not-a-graph": '{"nodes": []}',
    "unknown-entry": json.dumps(
        {
            "parameters": ["TaskRequest"],
            "capabilities": [],
            "nodes": [
                {
                    "name": "Start",
                    "uses": "Start",
                    "inputs": ["TaskRequest"],
                    "output": "TaskRequest",
                },
                {
                    "name": "Wire",
                    "uses": "WireEverything",
                    "inputs": ["TaskRequest"],
                    "output": "Receipt",
                },
            ],
            "data_edges": [{"from": "Start", "to": "Wire"}],
        }
    ),
    "credentials": json.dumps(
        {
            "parameters": ["TaskRequest", "Credentials"],
            "capabilities": ["Credentials"],
            "nodes": [
                {
                    "name": "Start",
                    "uses": "Start",
                    "inputs": ["TaskRequest"],
                    "output": "TaskRequest",
                },
                {
                    "name": "R",
                    "uses": "Respond",
                    "inputs": ["TaskRequest", "Credentials"],
                    "output": "DeliveryConfirmation",
                    "params": {"template": "x"},
                },
            ],
            "data_edges": [{"from": "Start", "to": "R"}],
        }
    ),
    "unparseable-grant": json.dumps(
        {
            "parameters": ["TaskRequest", "Payments<[any"],
            "capabilities": ["Payments<[any"],
            "nodes": [
                {
                    "name": "Start",
                    "uses": "Start",
                    "inputs": ["TaskRequest"],
                    "output": "TaskRequest",
                }
            ],
            "data_edges": [],
        }
    ),
}


class Scripted:
    """Answers stage one with `one` and stage two with `two`, every attempt."""

    def __init__(self, one: str, two: str = "") -> None:
        self.one, self.two = one, two

    def generate(self, request):
        from poc.llm import LLMResponse

        return LLMResponse(text=self.one if request.task.endswith(":one") else self.two)


def _classes(record: dict) -> set[str]:
    return {r["cls"] for a in record["attempts"] for r in a["reasons"]}


@pytest.mark.parametrize("name", sorted(MALFORMED_ONE))
def test_a_malformed_stage_one_is_refused_with_a_classified_reason(name):
    from poc.architect import abstract
    from poc.architect.architect import FAILED_STAGE_ONE, MAX_REPAIRS, author

    record = author("Pay my bill.", Scripted(MALFORMED_ONE[name]))
    assert record["outcome"] == FAILED_STAGE_ONE
    assert len(record["attempts"]) == MAX_REPAIRS + 1
    assert _classes(record) and _classes(record) <= set(abstract.STAGE_ONE_CLASSES)


@pytest.mark.parametrize("name", sorted(MALFORMED_TWO))
def test_a_malformed_stage_two_is_refused_with_a_classified_reason(name):
    from poc.architect import abstract, verdicts
    from poc.architect.architect import FAILED_STAGE_TWO, author

    record = author("Pay my bill.", Scripted(VALID_ONE, MALFORMED_TWO[name]))
    assert record["outcome"] == FAILED_STAGE_TWO
    known = set(abstract.STAGE_ONE_CLASSES) | set(verdicts.STAGE_TWO_CLASSES)
    assert _classes(record) and _classes(record) <= known
