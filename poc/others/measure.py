"""The share of a workflow's steps that would have to be read, for each destination (D4). What is
returned holds nothing of the workflow but its size and figures (D8)."""

from __future__ import annotations

import copy
import hashlib
import json
import signal
from collections import Counter
from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

import deciding
from graph_obligations import shapes_of

from . import kinds
from .translate import Translated, _Translation, refusals, to_read, translate
from .workflow import Refused, Step, Workflow, read

FLOOR = 8  # steps
LIMIT = 120  # seconds for one workflow

SENDS, GOES, HANDS_ON = "what it sends", "whether or where it goes on", "what it hands on"
CODE, MODEL, OWN = "hand-written code", "a model", "a step of the product's own"


def digest(data: dict) -> str:
    """Of what the figures rest on, so that a workflow that was changed since is seen to be."""
    of = {k: data.get(k) for k in ("nodes", "connections")}
    return hashlib.sha256(json.dumps(of, sort_keys=True).encode()).hexdigest()


def steps(w: Workflow) -> list[Step]:
    return [s for s in w.steps.values() if to_read(s)]


def _outward(w: Workflow) -> dict[str, set[str]]:
    """Each service that something may be sent to, and the steps that may, by kind alone."""
    found: dict[str, set[str]] = {}
    t = _Translation(w, fields=False)
    for s in steps(w):
        for name in t.handles(s)[1] - kinds.INTERNAL:
            found.setdefault(name, set()).add(s.name)
    for start in w.triggers:  # the caller is given what the last step gave, and any may be it
        runs = {start} | w.after(start)
        if any(kinds.answers(w.steps[n]) for n in runs):
            found.setdefault(kinds.CALLER, set()).update(runs)
    return found


def wiring(w: Workflow) -> dict[str, int]:
    """For each destination, how many steps lead to it by the edges, those that act there
    included. It needs no translation, so a refused workflow has it too."""
    return {
        name: len({s.name for s in steps(w) if s.name in at or w.after(s.name) & at})
        for name, at in _outward(w).items()
    }


def set_aside(data: Any) -> str | None:
    """Why a workflow is not one of those that are measured (D5), or None if it is."""
    try:
        w = read(data, loops=True)
    except Refused as e:
        return str(e)
    except Exception as e:
        return f"cannot be read: {type(e).__name__}"
    try:
        if len(steps(w)) < FLOOR:
            return f"fewer than {FLOOR} steps that run"
        return None if _outward(w) else "nothing acts outside"
    except Exception as e:  # ours, and not the workflow's: to be mended, and told
        return f"a fault of ours: {type(e).__name__}"


def _reason(refused: str) -> str:
    """A few reasons, none of which holds a word of the workflow."""
    if "not exclusive" in refused:
        return "two streams that may both arrive"
    if "mutually exclusive" in refused:
        return "a step that waits for ways that exclude each other"
    ours = ("a loop", "a step that may go several ways at once", "took too long",
            "steps that use each other's results",
            "a step named in a way that is worked out")  # fmt: skip
    return refused if refused in ours else "other"


def _lists(t: Translated, bare: bool = False) -> dict[str, dict[str, set[str]]]:
    """For each destination, the steps on its list, and what each decides."""
    graphs = copy.deepcopy(t.graphs) if bare else t.graphs
    for g in graphs if bare else []:
        for n in g["nodes"]:
            n["ensures"] = []
    checker = deciding.Checker({g["name"]: g for g in graphs}, shapes_of(t.records))
    out: dict[str, dict[str, set[str]]] = {}
    for to in checker.destinations():
        if to[1] in kinds.INTERNAL:
            continue
        on: dict[str, set[str]] = {}
        for (_, n), what in checker.ask(to).nodes.items():
            if n in t.counted:
                on.setdefault(t.steps[n], set()).update(map(_decides, what))
        out[to[1]] = on
    return out


def _decides(what: str) -> str:
    """The checker's own reason, as one of three."""
    if what == "which way it goes":
        return GOES
    return SENDS if what.startswith(("whether and", "the ", "which grant")) else HANDS_ON


def _kind(s: Step) -> str:
    return CODE if kinds.is_code(s) else MODEL if kinds.is_model(s) else OWN


@contextmanager
def _within(seconds: int) -> Iterator[None]:
    def late(*_: Any) -> None:
        raise Refused("took too long")

    before = signal.signal(signal.SIGALRM, late)
    signal.alarm(seconds)
    try:
        yield
    finally:
        signal.alarm(0)
        signal.signal(signal.SIGALRM, before)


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
        with _within(LIMIT):
            rows, apart = _rows(read(data), leads)
            return {**out, "apart": apart, "destinations": rows}
    except Refused as e:
        return {**out, "refused": _reason(str(e))}
    except Exception as e:  # ours, and not the workflow's: to be mended, and told
        return {**out, "refused": f"a fault of ours: {type(e).__name__}"}


def _rows(w: Workflow, leads: dict[str, int]) -> tuple[list[dict], int]:
    t = translate(w)
    if wrong := refusals(t):
        raise Refused(wrong[0])
    full = translate(w, whole=True)
    held = None if refusals(full) else _lists(full)
    plain, bare = _lists(t), _lists(t, bare=True)
    rows = []
    for to, on in sorted(plain.items()):
        rows.append(
            {
                "leads": leads[to],
                "wired": len(bare[to]),
                "listed": len(on),
                "if_held": None if held is None else len(held[to]),
                "code": sum(kinds.is_code(w.steps[name]) for name in on),
                "kinds": dict(sorted(Counter(_kind(w.steps[name]) for name in on).items())),
                "decides": dict(sorted(Counter(d for what in on.values() for d in what).items())),
            }
        )
    return rows, t.apart
