"""What the checks say of a graph, held to what its runs do (close-missing-obligations 3.3).

Random small graphs go through the real `assemble` and `execute`. No run may reach a node
without the port that `runs_after` said it waits for, and none may break a need that the
comparison called implied."""

from __future__ import annotations

import contextlib
import random
from collections import Counter

import contract_composition as cc
import graph_obligations as go
import pytest

from poc import contracts
from poc.graph import AssemblyError, assemble
from poc.runtime import ExecutionError, ExecutionResult, Variant, execute
from tests.contractworlds import RECORDS, holds, small_graph


def _random_graph(rng: random.Random) -> dict:
    """Steps, sums, merges of one sum's variants, and joins. Every port is used."""
    nodes = [{"name": "N0", "inputs": ["T"], "output": rng.choice(["T", "a: T | b: T"])}]
    edges: list[dict] = []

    def ports(n: dict) -> list[str]:
        return [f"{n['name']}.{r}" if r else n["name"] for r in cc.roles(n["output"])]

    for i in range(1, rng.randint(4, 8)):
        kind = rng.choice(["step", "step", "merge", "join"])
        output = rng.choice(["T", "T", "a: T | b: T"])
        node = {"name": f"N{i}", "inputs": ["T"], "output": output}
        every = [p for n in nodes for p in ports(n)]
        sums = [n for n in nodes if "|" in n["output"]]
        if kind == "merge" and sums:
            node["merge"] = True
            edges += [{"from": p, "to": node["name"]} for p in ports(rng.choice(sums))]
        elif kind == "join" and len(every) > 1:
            node["inputs"] = ["T", "T"]
            for at, p in enumerate(rng.sample(every, 2)):
                edges.append({"from": p, "to": node["name"], "to_input": at})
        else:
            edges.append({"from": rng.choice(every), "to": node["name"]})
        nodes.append(node)
    fed = {e["from"] for e in edges}
    inner = {f.split(".")[0] for f in fed}
    for n in list(nodes):
        for p in ports(n):
            if p not in fed and (n["name"] in inner or "|" in n["output"]):
                sink = f"End{len(nodes)}"
                nodes.append({"name": sink, "inputs": ["T"], "output": "T"})
                edges.append({"from": p, "to": sink})
    return {"name": "G", "parameters": ["T"], "capabilities": [], "nodes": nodes,
            "data_edges": edges}  # fmt: skip


def _run(graph: dict, rng: random.Random) -> list[str]:
    """One run, and the order of its events: a node's name when it starts, its port when it
    delivers. A run the runtime stops part-way still shows what it did."""
    events: list[str] = []

    def body(node: dict):
        def impl(*_):
            events.append(f"start {node['name']}")
            role = rng.choice(list(cc.roles(node["output"])))
            events.append(f"{node['name']}.{role}" if role else node["name"])
            return Variant(role, "v") if role else "v"

        return impl

    with contextlib.suppress(ExecutionError):
        execute(assemble(graph), "v", graphs={}, impls={n["name"]: body(n) for n in graph["nodes"]},
                _result=ExecutionResult())  # fmt: skip
    return events


def _count_runs_that_break(runs_after, seed: int = 11, graphs: int = 400) -> tuple[int, Counter]:
    rng = random.Random(seed)
    broken, seen = 0, Counter()
    while seen["graphs"] < graphs:
        graph = _random_graph(rng)
        try:
            assemble(graph)
        except AssemblyError:
            continue  # a join across exclusive branches, mostly
        seen["graphs"] += 1
        seen["merges"] += any(n.get("merge") for n in graph["nodes"])
        seen["joins"] += any(len(n["inputs"]) > 1 for n in graph["nodes"])
        runs = [_run(graph, rng) for _ in range(12)]
        for port in {e["from"] for e in graph["data_edges"]}:
            after = runs_after(graph, port)
            seen["after"] += len(after)
            for events in runs:
                delivered = events.index(port) if port in events else len(events)
                broken += any(f"start {n}" in events[:delivered] for n in after)
        started = {e[6:] for r in runs for e in r if e.startswith("start ")}
        seen["started"] += len(started)
    return broken, seen


def test_no_run_reaches_a_node_without_the_port_it_waits_for():
    broken, seen = _count_runs_that_break(go.runs_after)
    assert broken == 0
    assert min(seen["merges"], seen["joins"]) > 50 and seen["after"] > 1000, seen


def _any_edge(graph: dict, port: str) -> set[str]:
    """Wrong on a merge: one edge from the port is taken for both."""
    after: set[str] = set()
    while (
        more := {
            e["to"]
            for e in graph["data_edges"]
            if e["from"] == port or e["from"].split(".")[0] in after
        }
        - after
    ):
        after |= more
    return after


def _any_variant(graph: dict, port: str) -> set[str]:
    """Wrong on a sum: another variant of the same node is taken for the port."""
    return go.runs_after(graph, port.split(".")[0])


def _the_source_too(graph: dict, port: str) -> set[str]:
    return go.runs_after(graph, port) | {port.split(".")[0]}


@pytest.mark.parametrize("wrong", [_any_edge, _any_variant, _the_source_too])
def test_a_wrong_rule_is_found_by_the_runs(wrong):
    broken, _ = _count_runs_that_break(wrong, graphs=150)
    assert broken > 0


def test_no_run_breaks_a_need_that_was_called_implied():
    rng = random.Random(5)
    seen: Counter = Counter()
    while seen["accepted"] < 1600:
        graph = small_graph(rng)
        shape = graph.pop("shape")
        implied = {(f.node, f.contract) for f in cc.check(graph) if f.verdict == cc.IMPLIED}
        implied -= {(f.node, f.contract) for f in cc.check(graph) if f.verdict != cc.IMPLIED}
        try:
            assembled = assemble(graph)
        except AssemblyError:
            continue
        seen["accepted"] += 1

        def body(node: dict):
            def impl(*given):
                role = rng.choice(list(cc.roles(node["output"])))
                keeps = [r for r in RECORDS
                         if all(holds(x, r, given, role) for x in node.get("ensures", []))]  # fmt: skip
                value = rng.choice(keeps or RECORDS)
                return Variant(role, value) if role else value

            return impl

        impls = {n["name"]: body(n) for n in graph["nodes"]}
        for _ in range(10):
            try:
                execute(assembled, rng.choice(RECORDS), graphs={}, impls=impls)
                seen["finished"] += 1
            except contracts.ContractViolation as v:
                seen[v.kind] += 1
                assert v.kind != "requires" or (v.node, v.predicate) not in implied, (v, graph)
            except ExecutionError:
                seen["stopped"] += 1  # the join's other branch was taken
        seen["implied"] += len(implied)
        seen["implied", shape] += len(implied)
    assert seen["implied"] > 100 and seen["requires"] > 100 and seen["finished"] > 100, seen
    assert all(seen["implied", s] > 10 for s in ("chain", "merge", "join")), seen
