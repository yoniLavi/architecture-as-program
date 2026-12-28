"""Bodies written for whole outputs, run in graphs that ask for remaining types: each hands over
only what is left of what it returned, and what it tries to send that the runtime now sends goes
nowhere (`tests/test_remaining_systems.py`)."""

from __future__ import annotations

import copy
from collections.abc import Callable, Mapping
from typing import Any

import outward_calls as oc

from poc.change.architect import System
from poc.graph import load_shapes, reading
from poc.nodes import REGISTRY
from poc.remaining import Left, Plan, plan_of
from poc.values import Variant


class _Muted:
    """A handle whose outward calls do nothing, over the handle to read by, if one is kept."""

    def __init__(self, grant: str, kept: Any) -> None:
        self._silent = {op for _, op, _ in oc.of([grant])}
        self._kept = kept

    def __getattr__(self, name: str) -> Any:
        return (lambda *a, **k: None) if name in self._silent else getattr(self._kept, name)


def handing_over(plan: Plan, whole: Callable[..., Any]) -> Callable[..., Left]:
    count = len(plan.node["inputs"]) - len(plan.held)

    def body(*args: Any) -> Left:
        kept = dict(zip(plan.kept, args[count:], strict=True))
        handles = [kept[g] if plan.kept.get(g) == g else _Muted(g, kept.get(g)) for g in plan.held]
        out = whole(*args[:count], *handles)
        role, value = (out.role, out.value) if isinstance(out, Variant) else (None, out)
        fields = {}
        for path in plan.remaining.left[role]:
            at = value
            for part in path:
                at = getattr(at, part)
            fields[".".join(path)] = at
        return Left(fields, role if plan.roles else None)

    return body


def asking(system: System, bodies: Mapping[str, Mapping[str, Any]]) -> tuple[System, dict, dict]:
    """The system with every graph asking for remaining types, bodies that serve it, and the plan
    of each node that has one."""
    graphs = {n: {**copy.deepcopy(g), "remaining_types": True} for n, g in system.graphs.items()}
    after = System(graphs, system.records)
    shapes = after.shapes or load_shapes()
    serve: dict[str, dict] = {g: dict(b) for g, b in bodies.items()}
    plans: dict[tuple[str, str], Plan] = {}
    with reading(graphs, shapes):
        for g in graphs.values():
            for n in g["nodes"]:
                whole = serve.get(g["name"], {}).get(n["name"]) or REGISTRY.get(n["name"])
                if n["name"] in graphs or whole is None or not (plan := plan_of(g, n, shapes)):
                    continue
                plans[g["name"], n["name"]] = plan
                serve.setdefault(g["name"], {})[n["name"]] = handing_over(plan, whole)
    return after, serve, plans
