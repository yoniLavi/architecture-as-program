"""The comparison of contracts, held to the evaluator that runs them (close-missing-obligations 2.4, 2.5).

Nothing here restates the comparison's own rules. Each verdict is checked against
`poc.contracts` on every value of a small world: `implied` means all pass, `contradicted`
that none does, `unsatisfiable` that nothing gets there."""

from __future__ import annotations

import itertools
import random
from collections import Counter

import contract_composition as cc
import contract_language as cl

from poc import contracts
from tests.contractworlds import OPS, RECORDS, holds, small_graph

VALUES = [-1, 0, -0.0, 1, 2, 3, 0.5, True, False, "", "a", "bb", "ccc", "b", (), ("a",), (1, 2)]
LITERALS = ["-1", "0", "1", "2", "3", "true", "false", "''", "'a'", "'bb'", "'b'"]


def _atom(rng: random.Random, path: str) -> str:
    kind = rng.choice(["len", "len", "cmp", "cmp", "cmp", "in"])
    if kind == "len":
        return f"len({path}) {rng.choice(OPS)} {rng.randint(-1, 4)}"
    if kind == "cmp":
        return f"{path} {rng.choice(OPS)} {rng.choice(LITERALS)}"
    return f"{path} in [{', '.join(rng.sample(LITERALS, rng.randint(1, 3)))}]"


def _fact(line: str) -> cc.Atom:
    atom = cc.bound(cl.parse(line))
    assert atom is not None
    return atom


def _holds(line: str, value: dict) -> bool:
    return contracts.holds(contracts.parse(line), contracts.Sides((), value))


def test_every_verdict_on_one_value_agrees_with_the_evaluator():
    rng = random.Random(20261226)
    seen: Counter = Counter()
    for _ in range(40_000):
        given = [_atom(rng, "out.x") for _ in range(rng.randint(1, 3))]
        need = _atom(rng, "out.x")
        facts = [_fact(s) for s in given]
        left = [v for v in [*({"x": v} for v in VALUES), {}] if all(_holds(s, v) for s in given)]
        if cc.unsatisfiable(facts) is not None:
            seen[cc.UNSATISFIABLE] += 1
            assert not left, (given, left)
            continue
        verdict = cc.implies(facts, _fact(need))
        seen[verdict] += 1
        passing = [_holds(need, v) for v in left]
        if verdict == cc.IMPLIED:
            assert all(passing), (given, need, left)
        if verdict == cc.CONTRADICTED:
            assert not any(passing), (given, need, left)
    assert min(seen[v] for v in (cc.IMPLIED, cc.CONTRADICTED, cc.OPEN, cc.UNDECIDED,
                                 cc.UNSATISFIABLE)) > 100, seen  # fmt: skip


def test_bounds_on_lengths_and_numbers_are_decided_exactly():
    """Not only sound: where a need is left open, some value meets it and some does not."""
    rng = random.Random(3)
    worlds = {
        "len(out.x)": [{"x": "a" * n} for n in range(9)],
        "out.x": [{"x": n / 2} for n in range(-6, 13)],
    }
    for _ in range(6000):
        for path, world in worlds.items():
            given = [f"{path} {rng.choice(OPS)} {rng.randint(0, 4)}" for _ in range(2)]
            if path == "out.x":  # an order first, so that the value is a number
                given.append(f"out.x {rng.choice(['<', '<=', '>', '>='])} {rng.randint(0, 4)}")
            need = f"{path} {rng.choice(OPS)} {rng.randint(0, 4)}"
            facts = [_fact(s) for s in given]
            left = [v for v in world if all(_holds(s, v) for s in given)]
            assert (cc.unsatisfiable(facts) is not None) == (not left), given
            if left:
                passing = {_holds(need, v) for v in left}
                expected = {(True,): cc.IMPLIED, (False,): cc.CONTRADICTED}
                want = expected.get(tuple(passing), cc.OPEN)
                assert cc.implies(facts, _fact(need)) == want, (given, need)


def _run_everything(graph: dict) -> tuple[dict, dict]:
    """For each edge, every value that arrives; for each port, every value that leaves."""
    arrives: dict = {}
    leaves: dict = {("S", None): [r for r in RECORDS
                                  if all(holds(x, r, (), None) for x in graph["nodes"][0]["ensures"])]}  # fmt: skip
    for node in graph["nodes"][1:]:
        positions: list[list] = [[] for _ in node["inputs"]]
        for e in graph["data_edges"]:
            if e["to"] == node["name"]:
                source, _, role = e["from"].partition(".")
                arrives[e["from"], node["name"]] = leaves[source, role or None]
                positions[e.get("to_input", 0)] += leaves[source, role or None]
        accepted = [
            way
            for way in itertools.product(*positions)
            if all(holds(x, None, way, None) for x in node.get("requires", []))
        ]
        for role in cc.roles(node["output"]):
            leaves[node["name"], role] = [
                r
                for r in RECORDS
                if any(
                    all(holds(x, r, way, role) for x in node.get("ensures", [])) for way in accepted
                )
            ]
    return arrives, leaves


def test_every_verdict_on_small_graphs_agrees_with_every_value_that_can_arrive():
    rng = random.Random(7)
    seen: Counter = Counter()
    for _ in range(1500):
        graph = small_graph(rng)
        arrives, leaves = _run_everything(graph)
        by_name = {n["name"]: n for n in graph["nodes"]}
        for f in cc.check(graph):
            seen[f.verdict] += 1
            seen[f.verdict, graph["shape"]] += 1
            context = (f, graph["nodes"], graph["data_edges"])
            if f.verdict == cc.UNSATISFIABLE:
                gone = [leaves[f.node, r] for r in cc.roles(by_name[f.node]["output"])]
                assert not all(gone), context  # some port, at least, never delivers
            if f.source is None or f.verdict not in (cc.IMPLIED, cc.CONTRADICTED):
                continue
            passing = []
            for v in arrives[f.source, f.node]:
                position = next(e.get("to_input", 0) for e in graph["data_edges"]
                                if e["from"] == f.source and e["to"] == f.node)  # fmt: skip
                way = tuple(
                    v if i == position else {} for i in range(len(by_name[f.node]["inputs"]))
                )
                passing.append(holds(f.contract, None, way, None))
            assert all(passing) if f.verdict == cc.IMPLIED else not any(passing), context
    for verdict in (cc.IMPLIED, cc.CONTRADICTED, cc.OPEN, cc.UNSATISFIABLE):
        assert seen[verdict] > 100, seen
    for shape in ("chain", "merge", "join"):
        assert seen[cc.IMPLIED, shape] > 20 and seen[cc.CONTRADICTED, shape] > 20, seen
    assert seen[cc.UNDECIDED, "blind"] > 100, seen
