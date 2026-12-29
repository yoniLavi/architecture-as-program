"""The share of a workflow's steps that would have to be read, for each destination (D4). What is
returned holds nothing of the workflow but its size and figures (D8)."""

from __future__ import annotations

import copy
import hashlib
import json
from typing import Any

import deciding
from graph_obligations import shapes_of

from . import kinds
from .translate import MEMORY, Translated, refusals, translate
from .workflow import Refused, Step, Workflow, read

FLOOR = 8  # steps


def digest(data: dict) -> str:
    """Of what the figures rest on, so that a workflow that was changed since is seen to be."""
    of = {k: data.get(k) for k in ("nodes", "connections")}
    return hashlib.sha256(json.dumps(of, sort_keys=True).encode()).hexdigest()


def steps(w: Workflow) -> list[Step]:
    return [s for s in w.steps.values() if not s.trigger]


def _outward(w: Workflow) -> dict[str, set[str]]:
    """Each service that something may be sent to, and the steps that may, by kind alone."""
    from .translate import _Translation

    found: dict[str, set[str]] = {}
    t = _Translation(w, False, itself=True)
    for s in steps(w):
        for g in t.grants(s)[0]:
            if g.endswith("read-write>") and MEMORY not in g:
                found.setdefault(g, set()).add(s.name)
    return found


def eligible(data: dict) -> bool:
    """D5: at least eight steps that run, of which one or more act outside."""
    try:
        w = read(data, loops=True)
    except Refused:
        return False
    return len(steps(w)) >= FLOOR and bool(_outward(w))


def wiring(w: Workflow) -> dict[str, int]:
    """For each destination, how many steps lead to it by the edges, those that act there
    included. It needs no translation, so a refused workflow has it too."""
    return {
        g.split("'")[1]: len({s.name for s in steps(w) if s.name in at or w.after(s.name) & at})
        for g, at in _outward(w).items()
    }


def _reason(refused: str) -> str:
    if "not exclusive" in refused:
        return "two streams that may both arrive"
    if "mutually exclusive" in refused:
        return "a step that waits for ways that exclude each other"
    return refused if refused in ("a loop",) else "other"


def _lists(t: Translated, bare: bool = False) -> dict[tuple, set[str]]:
    graphs = copy.deepcopy(t.graphs) if bare else t.graphs
    for g in graphs if bare else []:
        for n in g["nodes"]:
            n["ensures"] = []
    checker = deciding.Checker({g["name"]: g for g in graphs}, shapes_of(t.records))
    return {
        to: {t.steps[n] for _, n in checker.ask(to).nodes if n in t.counted}
        for to in checker.destinations()
        if to[1] != MEMORY
    }


CAUSES = ("hand-written code", "a model", "an answer from outside", "a condition we cannot hold",
          "another way to go", "how many", "a value worked out")  # fmt: skip


def cause(s: Step, held_if_whole: bool) -> str:
    """What puts a step on a list, by its kind: the first of these that fits."""
    if kinds.is_code(s):
        return CAUSES[0]
    if kinds.is_model(s) or s.helpers:
        return CAUSES[1]
    if s.short in ("if", "switch", "filter"):
        return CAUSES[3] if held_if_whole else CAUSES[4]
    if s.short in kinds.MANY or s.short == "merge":
        return CAUSES[5]
    if s.short in kinds.EACH or s.short in ("set", "wait"):
        return CAUSES[6]
    return CAUSES[2]


def measure(data: dict) -> dict[str, Any]:
    w = read(data, loops=True)
    n, leads = len(steps(w)), wiring(w)
    out: dict[str, Any] = {
        "steps": n,
        "code": sum(kinds.is_code(s) for s in steps(w)),
        "unreached": w.unreached,
        "leads": sorted(leads.values()),
    }
    try:
        w = read(data)
        t, full = translate(w), translate(w, whole=True)
        if wrong := refusals(t) or refusals(full):
            raise Refused(wrong[0])
    except Refused as e:
        return {**out, "refused": _reason(str(e))}
    plain, held, bare = _lists(t), _lists(full), _lists(t, bare=True)
    rows = []
    for to, on in sorted(plain.items()):
        by = dict.fromkeys(CAUSES, 0)
        for name in on:
            by[cause(w.steps[name], name not in held[to])] += 1
        rows.append(
            {
                "web": to[1].startswith("web"),
                "leads": leads[to[1]],
                "wired": len(bare[to]),
                "listed": len(on),
                "if_held": len(held[to]),
                "code": sum(kinds.is_code(w.steps[name]) for name in on),
                "causes": {k: v for k, v in by.items() if v},
            }
        )
    return {**out, "destinations": rows}
