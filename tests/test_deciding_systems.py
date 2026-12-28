"""The lists of nodes to read, tried on the ten systems (say-which-code-to-read, task 3.4). Every
node that is not on a destination's list is replaced by a body made by chance, and what reaches
the destination must stay as it was. Then faults are planted in the checker, and the same bodies
must find them. The eight changes need their components, which are under `var/`."""

from __future__ import annotations

from dataclasses import dataclass
from functools import cache

import contract_language as cl
import deciding
import pytest
import remaining_type as rt

from poc import generated_bodies as gen
from poc.change import architect, cases, run, unseen, unseen_registration
from poc.hostile import apart
from poc.sandbox.host import available
from tests.remaining_bodies import asking

BASES = ("customer-support", "feed-triage")
NAMES = (*BASES, *unseen.names())


@dataclass
class _Held:
    system: architect.System
    bodies: dict
    shapes: object
    cases: list
    clean: list
    checker: deciding.Checker

    @property
    def code(self) -> set:
        return {p for p in self.checker.node if p[1] not in self.system.graphs}

    def lists(self) -> dict:
        checker = deciding.Checker(self.system.graphs, self.system.shapes)
        return {d: set(checker.ask(d).nodes) for d in checker.destinations()}

    def reaching(self, to):
        """Whether something done outside was done to this destination, by any of its names."""
        names = {own for (_, own), whole in self.checker.same.items() if whole == to}
        return lambda o: any((o.kind, o.target.split(" (")[0]) == n for n in names)


@cache
def _held(name: str, asks: bool = False) -> _Held:
    if name in BASES:
        system, bodies = architect.load(name), {}
        shown = [*cases.SHOWN[name], *cases.JUDGING[name]]
    else:
        if not available() or not (architect.ROOT / "var/change/registered" / name).exists():
            pytest.skip("needs wasmtime and the change's components, under var/")
        [change] = unseen_registration.changes([name], new=False)
        system, bodies, shown = change.held.edit.after, change.held.bodies, change.held.cases
    shapes = gen.shaped(system)
    bodies = gen.standing_in(system, bodies, shapes)
    clean = [run.run(system, bodies, c) for c in shown]
    if asks:
        system = asking(system, bodies)[0]
    return _Held(system, bodies, shapes, shown, clean,
                 deciding.Checker(system.graphs, system.shapes))  # fmt: skip


def _changed(held, places: set, to: list, *, asks=False, confined=False, stop=False, every=1):
    """Where what reaches one of `to` is another with these nodes' bodies made by chance."""
    found, bodies = [], None
    altered = crossed = stopped = 0
    for seed, (case, clean) in [*enumerate(zip(held.cases, held.clean, strict=True))][::every]:
        bodies = gen.Bodies(held.system, held.bodies, held.shapes, seed, confined=confined)
        serve = bodies.replacing(places)
        system = held.system
        if asks:
            system, serve, _ = asking(system, serve)
        other = run.run(system, serve, case)
        altered, crossed = altered + bodies.altered, crossed + bodies.crossed
        stopped += any(other.broke) and not any(clean.broke)
        for d in to:
            if how := apart(clean, other, held.reaching(d)):
                found.append(f"{case.name}, {' '.join(d)}: {how}")
                if stop:
                    return found, altered, crossed, stopped
    return found, altered, crossed, stopped


@pytest.mark.slow
@pytest.mark.parametrize("name", NAMES)
@pytest.mark.parametrize("how", ["host", "confined", "remaining types"])
def test_a_node_that_is_not_listed_changes_nothing(name, how):
    asks, confined = how == "remaining types", how == "confined"
    if confined and not available():
        pytest.skip("needs wasmtime")
    held = _held(name, asks)
    lists = held.lists()
    # All of them, in every way, were run once when this was written (the change's task 3.4).
    every = 2 if how == "host" else 4
    seen, ran, runs = 0, 0, 0
    for free in {frozenset(held.code - on) for on in lists.values()}:
        to = [d for d, on in lists.items() if not on & free]
        if not free:
            continue
        found, altered, crossed, stopped = _changed(
            held, free, to, asks=asks, confined=confined, every=every
        )
        assert found == []
        assert bool(crossed) == confined
        tried = len(held.cases[::every])
        seen, ran, runs = seen + altered, ran + tried - stopped, runs + tried
    # Or the test would say nothing: bodies that mostly stop, or that do what they did.
    assert ran > runs / 2 and seen > 10 * runs


def _without(name):
    return lambda patch: patch.setattr(deciding._Asking, name, lambda self, *_: None)


def _inputs_forgotten(patch):
    put = deciding._Asking.put

    def fault(self, *question):
        if question[0] != "input" or question[3] or question[1] not in self.found.nodes:
            put(self, *question)

    patch.setattr(deciding._Asking, "put", fault)


def _bound_as_value(patch):
    says = rt._says

    def fault(line):
        a = line.atom
        bound = isinstance(a, cl.Length) and isinstance(a.of, cl.Path) and a.op == "<="
        return (a.of, rt.Empty()) if bound else says(line)

    patch.setattr(rt, "_says", fault)


def _one_holder(patch):
    holders = deciding.Checker.holders
    patch.setattr(deciding.Checker, "holders", lambda self, to: holders(self, to)[:1])


FAULTS = {
    "a store is not followed": (_without("_store"), "feed-triage"),
    "a node's inputs are not followed": (_inputs_forgotten, "customer-support"),
    "which way it goes is not asked": (_without("_branch"), "log-questions-we-cannot-answer"),
    "whether it runs is not asked": (_without("_runs"), "log-questions-we-cannot-answer"),
    "only one holder is asked": (_one_holder, "out-of-hours-notice-for-handovers"),
    "a bound counts as a value": (_bound_as_value, "carry-over-what-didn-t-fit"),
}


@pytest.mark.parametrize("fault", FAULTS)
def test_a_fault_in_the_checker_is_found(monkeypatch, fault):
    plant, name = FAULTS[fault]
    held = _held(name)
    right = held.lists()
    plant(monkeypatch)
    wrong = held.lists()
    monkeypatch.undo()
    short = [d for d in right if right[d] - wrong[d]]
    assert short
    assert any(_changed(held, held.code - wrong[d], [d], stop=True)[0] for d in short)


@pytest.mark.parametrize("name", BASES)
def test_a_node_that_is_listed_can_change_it(name):
    """The same bodies on one listed node at a time: for every destination some node does."""
    held = _held(name)
    left = held.lists()
    for place in sorted(held.code):
        to = [d for d, on in left.items() if place in on]
        if to and (found := _changed(held, {place}, to)[0]):
            left = {
                d: on for d, on in left.items() if not any(f", {' '.join(d)}: " in x for x in found)
            }
    assert left == {}
