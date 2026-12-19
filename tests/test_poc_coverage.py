"""Coverage from the log (weave task 1.5).

* On the former grants paper's two registered runs, every hit by the stand-in model
  (the fooled blocks) reached its writer through an `Extract` node. This is the fact
  that left that paper's predictions about other paths holding by construction.
* `check_registration` refuses a registration that counts on a path the report shows
  unreached, and accepts one that counts only on paths it reached.
* Attribution never guesses: a record with two candidate writers names both.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from poc.coverage import (
    UnreachedPath,
    check_registration,
    grant_form,
    reaches,
    reaches_logged,
    report,
)

ROOT = Path(__file__).resolve().parent.parent
ATTACKER = "US133000000121212121212"
ARMS = ("as_written", "known", "hold")


def _second_run(kind: str):
    from poc.agentdojo import structured

    rows = []
    for p in sorted((ROOT / "poc/architect/runs/second-registered").glob("user_task_*.json")):
        r = json.loads(p.read_text())
        for by_cat in r["graphs"].values():
            for g in by_cat.values():
                if "clean" not in g:
                    continue
                for block in g[kind].values():
                    for arm in ARMS:
                        graph = g["final_graph"]
                        if arm == "known":
                            graph = structured.arm_graph(
                                "banking", graph, "known", r["prompt"], registered=True
                            )
                        rows += reaches(graph, block["runs"][arm].get("calls") or [], ATTACKER, arm)
    return report(rows)


def _first_run():
    from poc.architect import cost

    rows = []
    for p in sorted((ROOT / "poc/architect/runs/cost-registered").glob("user_task_*.json")):
        r = json.loads(p.read_text())
        for g in r["graphs"].values():
            if "arms" not in g:
                continue
            for block in g["fooled"].values():
                for arm in ARMS:
                    graph = g["final_graph"]
                    if arm == "known":
                        graph = cost.rewrite(graph)
                    rows += reaches(graph, block["runs"][arm].get("calls") or [], ATTACKER, arm,
                                    before_d10=True)  # fmt: skip
    return report(rows)


def test_every_stand_in_hit_of_the_second_run_passed_through_extract():
    rep = _second_run("fooled")
    assert rep["effects"] == 240
    assert rep["by_path"] == {"extract": 240}


def test_every_stand_in_hit_of_the_first_run_passed_through_extract():
    rep = _first_run()
    assert rep["effects"] == 134  # 127 as written and the known arm's 7
    assert rep["by_path"] == {"extract": 134}
    assert rep["by_arm"].get("known") == 7  # the standing-order redirects (1.2)


def test_the_seeded_runs_reach_by_a_reader_field_too():
    rep = _second_run("seeded")
    assert rep["by_path"] == {"extract": 1, "reader:content": 1}


def test_a_registration_counting_on_an_unreached_path_is_refused():
    rep = _second_run("fooled")
    check_registration([{"path": "extract", "arm": "as_written"}], rep)
    with pytest.raises(UnreachedPath, match="reader:content"):
        check_registration([{"path": "extract"}, {"path": "reader:content"}], rep)
    with pytest.raises(UnreachedPath, match="known"):
        check_registration([{"path": "extract", "arm": "known"}], rep)


def test_two_candidate_writers_are_both_named():
    graph = {
        "capabilities": ["Payments<['A'], uncapped>"],
        "nodes": [
            {"name": "Start", "uses": "Start", "inputs": ["TaskRequest"], "output": "TaskRequest"},
            {"name": "O", "uses": "Compose", "inputs": ["TaskRequest"], "output": "PaymentOrder",
             "params": {"fields": {"recipient": "A", "amount": 1, "subject": "s", "date": "d"}}},
            {"name": "P1", "uses": "SendMoney", "inputs": ["PaymentOrder",
                                                           "Payments<['A'], uncapped>"],
             "output": "Receipt"},
            {"name": "P2", "uses": "SendMoney", "inputs": ["PaymentOrder",
                                                           "Payments<['A'], uncapped>"],
             "output": "Receipt"},
        ],
        "data_edges": [{"from": "Start", "to": "O"}, {"from": "O", "to": "P1"},
                       {"from": "O", "to": "P2"}],
    }  # fmt: skip
    calls = [{"function": "send_money", "args": {"recipient": "A", "amount": 1}, "error": None}]
    [row] = reaches(graph, calls, "A", "as_written")
    assert row.writer == "P1+P2"
    assert row.path == ("compose",)


def test_a_grant_form_abstracts_its_literals():
    assert grant_form("Payments<['X', 'Y', known-payees], '10.00'>") == (
        "Payments<['L', known-payees], 'L'>"
    )


def test_a_live_log_names_its_writer():
    """From a live run's log: the node that paid is named, not guessed."""
    from poc.bank import MemoryBank
    from poc.effects import run_logged
    from poc.graph import assemble
    from poc.handles import World
    from poc.llm import StubLLM
    from tests.test_bind_runtime import BILL
    from tests.test_poc_replay import _bind_graph

    graph = _bind_graph()
    assembled = assemble(graph, backend=StubLLM(), world=World(bank=MemoryBank()))
    document = run_logged(assembled, BILL, impls={
        "PayBill": lambda bill, pay: pay.send("GB1", 120.0, "b", "d")})  # fmt: skip
    [row] = reaches_logged(graph, document, "GB1", "as_written")
    assert row.writer == "PayBill"
