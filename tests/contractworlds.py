"""Small random graphs with contracts, and the values they carry, for the tests that hold the
comparison of contracts to the evaluator and to real runs."""

from __future__ import annotations

import itertools
import random
from types import SimpleNamespace

from poc import contracts

OPS = ["==", "!=", "<", "<=", ">", ">="]

# ── Small graphs, every value that can arrive ────────────────────────

SMALL = [0, 2, "a", "bb"]
RECORDS = [
    {k: v for k, v in (("a", a), ("b", b)) if v is not None}
    for a, b in itertools.product([*SMALL, None], repeat=2)
]
SMALL_LITERALS = ["0", "1", "2", "'a'", "'bb'"]


def _small_atom(rng: random.Random, path: str) -> str:
    kind = rng.choice(["len", "cmp", "cmp", "in", "present"])
    if kind == "len":
        return f"len({path}) {rng.choice(OPS)} {rng.randint(0, 3)}"
    if kind == "cmp":
        return f"{path} {rng.choice(OPS)} {rng.choice(SMALL_LITERALS)}"
    if kind == "in":
        return f"{path} in [{', '.join(rng.sample(SMALL_LITERALS, 2))}]"
    return f"present({path})"


def _contracts(rng, *, inputs: int, needs: bool = True, roles: tuple = ()) -> dict:
    """Random needs and promises for a node of `inputs` positions."""
    out: dict = {"requires": [], "ensures": []}
    for i in range(inputs):
        prefix = f"in{i}." if inputs > 1 else ""
        if needs and rng.random() < 0.6:
            out["requires"].append(_small_atom(rng, prefix + rng.choice("ab")))
    for _ in range(rng.randint(0, 2)):
        line = _small_atom(rng, rng.choice("ab"))
        if inputs and rng.random() < 0.6:
            i, whole = rng.randrange(inputs), rng.random() < 0.4
            line = (
                f"out == in{i}" if whole else f"out.{rng.choice('ab')} == in{i}.{rng.choice('ab')}"
            )
        if roles and rng.random() < 0.6:
            line = f"when out is {rng.choice(roles)}: {line}"
        out["ensures"].append(line)
    return out


def small_graph(rng: random.Random) -> dict:
    """A source, a branching node, then a step or a merge or a join, then a sink."""
    shape = rng.choice(["chain", "merge", "join", "blind"])
    nodes = [
        {"name": "S", "inputs": ["T"], "output": "T", **_contracts(rng, inputs=0)},
        {"name": "B", "inputs": ["T"], "output": "l: T | r: T",
         **_contracts(rng, inputs=1, roles=("l", "r"))},
    ]  # fmt: skip
    edges = [{"from": "S", "to": "B"}]
    if shape == "merge":
        nodes.append({"name": "M", "inputs": ["T"], "output": "T", "merge": True,
                      **_contracts(rng, inputs=1)})  # fmt: skip
        edges += [{"from": "B.l", "to": "M"}, {"from": "B.r", "to": "M"}]
    elif shape == "join":
        nodes.append({"name": "M", "inputs": ["T", "T"], "output": "T",
                      **_contracts(rng, inputs=2)})  # fmt: skip
        edges += [
            {"from": "B.l", "to": "M", "to_input": 0},
            {"from": "S", "to": "M", "to_input": 1},
        ]
    else:
        nodes.append({"name": "M", "inputs": ["Untrusted<T>" if shape == "blind" else "T"],
                      "output": "T", **_contracts(rng, inputs=1)})  # fmt: skip
        edges.append({"from": "B.l", "to": "M"})
    if shape != "merge":  # the branch not taken goes somewhere, or the validator refuses it
        nodes.append({"name": "R", "inputs": ["T"], "output": "T"})
        edges.append({"from": "B.r", "to": "R"})
    nodes.append({"name": "K", "inputs": ["T"], "output": "T", **_contracts(rng, inputs=1)})
    edges.append({"from": "M", "to": "K"})
    return {"name": "G", "parameters": ["T"], "capabilities": [], "nodes": nodes,
            "data_edges": edges, "shape": shape}  # fmt: skip


def holds(line: str, value, inputs: tuple, variant: str | None, join: bool = False) -> bool:
    sides = {f"in{i}": v for i, v in enumerate(inputs)}
    subject = SimpleNamespace(**sides) if join else value
    return contracts.parse(line).holds(
        subject, SimpleNamespace(**sides, out=value, variant=variant, sent=[])
    )
