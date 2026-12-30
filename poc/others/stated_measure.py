"""What stating n8n's promises does to the lists of code to read, on the 118 workflows of entry 09
(state-more-of-the-steps, D7). Exploratory: the promises were written after these were seen.

    python -m poc.others.stated_measure   # → poc/others/records/stated.json; no model, no network

It needs the workflows, which are under `var/`. The record holds counts and shares alone."""

from __future__ import annotations

import json
import re
import time
from collections import Counter, defaultdict
from collections.abc import Iterator
from concurrent.futures import ProcessPoolExecutor
from contextlib import contextmanager
from statistics import mean
from typing import Any

import deciding

from . import bodies, definitions, kinds, promises, report
from . import measure as m
from .after import INPUTS, SEEDS, _after_an_error, _data
from .sample import RECORDS, write
from .stated import Mended, Stated, adds_a_row
from .translate import Translated, _Translation, refusals, translate
from .workflow import Step, Workflow, read

WORKERS = 6
RECORD = RECORDS / "stated.json"


class OnlyOne(Stated):
    keeps = False


class OnlyKeeps(Stated):
    one = False


class OnlyCode(Stated):
    service = False


class OwnSteps(Stated):
    models = False


class SupposedOwn(Mended):
    """Not true: as entry 09 supposed, each step of the product's own of which nothing is stated
    gives one thing, and hands on what came in."""

    def supposed(self, s: Step) -> bool:
        return not (kinds.is_code(s) or kinds.is_model(s))

    def count_is_open(self, s: Step) -> bool:
        return super().count_is_open(s) and not self.supposed(s)

    def says(self, s: Step, trigger: str, here: dict) -> list[str]:
        lines, ports = super().says(s, trigger, here), self.ports[s.name]
        if lines or not self.supposed(s):
            return lines
        return [f"when out is {p}: out == in0" for p in ports] if ports else ["out == in0"]


class SupposedAll(SupposedOwn):
    """Not true either: the same of every step."""

    def supposed(self, s: Step) -> bool:
        return True


class Answered(Stated):
    """Not sayable in our language: that what a step hands on is settled by what a service, or a
    model, answered. Supposed here of each step that is promised to give one result."""

    def says(self, s: Step, trigger: str, here: dict) -> list[str]:
        ours = s.name != trigger and self.promise(s).one
        return ["out == in0"] if ours else super().says(s, trigger, here)


class AnsweredAlone(Answered):
    """The same, with nothing said of how many results there are."""

    one = False


class AnsweredAsked(Answered):
    """The same, but whoever wrote to the service before is asked about (`_asking_who_wrote`)."""


class AnsweredOwn(Answered):
    models = False


class OldFaults(Mended):
    """All mends but that of `googleSheets`."""

    call = staticmethod(_Translation.call)


@contextmanager
def _asking_who_wrote(names: set[str]) -> Iterator[None]:
    """For the supposition alone: the checker as it is, but that the answer of these nodes also
    rests on what their service held. Patched here, and nowhere else."""
    was = deciding._Asking._value

    def value(self: Any, at: Any, role: Any, path: Any) -> None:
        for grant in self.c.grants(at) if at[1] in names else []:
            head, name = deciding.target(grant)
            if head == "StateHandle":
                self.put("store", self.c.same[at[0], (head, name)])
        was(self, at, role, path)

    deciding._Asking._value = value
    try:
        yield
    finally:
        deciding._Asking._value = was


# By name: the rules, whether a workflow started by its own errors is followed, and whether every
# condition on one value is held (entry 09's O4).
WAYS: dict[str, tuple[type[_Translation], bool, bool]] = {
    "as entry 09 had it": (_Translation, False, False),
    "the same, with a workflow's own errors": (OldFaults, True, False),
    "faults mended": (Mended, True, False),
    "promises": (Stated, True, False),
    "one result alone": (OnlyOne, True, False),
    "handing on alone": (OnlyKeeps, True, False),
    "promises that n8n's code forces": (OnlyCode, True, False),
    "promises, but for steps with a model": (OwnSteps, True, False),
    "faults mended, conditions held": (Mended, True, True),
    "promises, conditions held": (Stated, True, True),
    "a word for an answer, and no promise of one result": (AnsweredAlone, True, False),
    "a word for an answer, and the promises": (Answered, True, False),
    "the same, asking who wrote to the service": (AnsweredAsked, True, False),
    "the same as the last but one, but for steps with a model": (AnsweredOwn, True, False),
    "supposed of every step but models and code": (SupposedOwn, True, False),
    "supposed of every step": (SupposedAll, True, False),
}
ERRORS = "the same, with a workflow's own errors"
BASE, MAIN = "faults mended", "promises"


def lists(w: Workflow, way: str) -> dict[str, set[str]] | None:
    by, errors, whole = WAYS[way]
    t = translate(w, whole=whole, by=by)
    if refusals(t):
        return None
    if by is not AnsweredAsked:
        return _on(w, t, errors)
    promised = Stated(w, fields=False)
    names = {n for n, s in t.steps.items() if s not in w.triggers}
    with _asking_who_wrote({n for n in names if promised.promise(w.steps[t.steps[n]]).one}):
        return _on(w, t, errors)


def _on(w: Workflow, t: Translated, errors: bool) -> dict[str, set[str]]:
    return _after_an_error(w, t) if errors else {to: set(on) for to, on in m._lists(t).items()}


def _sort(s: Step) -> str:
    if kinds.is_code(s):
        return "hand-written code"
    if definitions.of(s.type, s.version) is None:
        return "not published by n8n"
    if kinds.is_model(s):
        return "holds a model"
    return "a condition" if s.short in ("if", "switch", "filter") else "the product's own"


SAID = {(True, True): "both", (True, False): "one result",
        (False, True): "what it gives", (False, False): "neither"}  # fmt: skip


def _stated(w: Workflow) -> dict[str, str]:
    """What the graph with promises says of each step, read off its lines."""
    t = translate(w, by=Stated)
    rules = Stated(w, fields=False)
    of = {t.steps[n["name"]]: n["ensures"] for g in t.graphs for n in g["nodes"]
          if n["name"] in t.steps}  # fmt: skip
    out = {}
    for name, lines in of.items():
        s = w.steps[name]
        one = not rules.count_is_open(s) or s.short in ("if", "switch", "filter")
        gives = any(re.match(r"(when out is \S+: )?out(\.\w+)* == ", line) for line in lines)
        out[name] = SAID[one, gives]
    return out


def one(number: int) -> dict[str, Any]:
    w = read(_data(number))
    n = len(m.steps(w))
    found = {way: lists(w, way) for way in WAYS}
    plain, others = m._lists(translate(w)), m._lists(translate(w, by=OldFaults))
    sheets = found[ERRORS]
    on, has = set().union(*found[MAIN].values()), _stated(w)
    left = [s for s in m.steps(w) if s.name in on]
    return {
        "number": number,
        "steps": n,
        "listed": {way: of and [len(on) for _, on in sorted(of.items())]
                   for way, of in found.items()},
        "any": {way: of and len(set().union(*of.values())) for way, of in found.items()},
        "longer": sum(not found[MAIN][to] <= on for to, on in found[BASE].items()),
        "older": sum(set(of) != set(plain[to]) for to, of in others.items()),
        "sheets": sum(of != sheets[to] for to, of in found[BASE].items()),
        "adds a row": sum(adds_a_row(s) and _Translation.call(s) != Mended.call(s)
                          for s in m.steps(w)),
        "has": Counter(f"{_sort(s)}: {has[s.name]}" for s in m.steps(w)),
        "why none": Counter(
            promises.of(s, w).why for s in m.steps(w)
            if _sort(s) in ("the product's own", "holds a model")
            and s.short not in promises.OLD and not promises.of(s, w)),
        "left": Counter(f"{_sort(s)}: {has[s.name]}" for s in left),
        "kinds left": Counter(f"{s.short}: {has[s.name]}" for s in left
                              if _sort(s) != "not published by n8n"),
    }  # fmt: skip


def figures(rows: list[dict], way: str) -> dict[str, Any]:
    done = [r for r in rows if r["listed"][way]]
    shares = [[v / r["steps"] for v in r["listed"][way]] for r in done]
    out = {
        "workflows": len(done),
        "to read for one destination": report.once(shares),
        "mean": round(mean(map(mean, shares)), 3),
        "on some list": report.median([r["any"][way] / r["steps"] for r in done]),
        "every step on one": sum(r["any"][way] == r["steps"] for r in done),
        "at most 0.55": sum(report.once([one]) <= report.NEAR for one in shares),
    }
    pairs = [(sum(r["listed"][way]), sum(r["listed"][BASE])) for r in done if r["listed"][BASE]]
    out["workflows with a shorter list"] = sum(a < b for a, b in pairs)
    return out


def summary(rows: list[dict]) -> dict[str, Any]:
    has, why, left, which = Counter(), Counter(), Counter(), Counter()
    for r in rows:
        has.update(r["has"])
        why.update(r["why none"])
        which.update(r["kinds left"])
        left.update(r["left"])
    return {
        "workflows": len(rows),
        "steps": sum(r["steps"] for r in rows),
        "ways": {way: figures(rows, way) for way in WAYS},
        "lists that a promise makes longer": sum(r["longer"] for r in rows),
        "lists that the other older faults change": sum(r["older"] for r in rows),
        "the fault with sheets": {
            "steps": sum(r["adds a row"] for r in rows),
            "workflows with one": sum(r["adds a row"] > 0 for r in rows),
            "lists changed": sum(r["sheets"] for r in rows),
            "workflows with a list changed": sum(r["sheets"] > 0 for r in rows),
        },
        "steps by what is stated": dict(sorted(has.items())),
        "why nothing is": dict(why.most_common()),
        "steps still on some list": dict(sorted(left.items())),
        "of these, by kind": dict(which.most_common()),
    }


def tried(number: int) -> Counter:
    """Bodies made by chance in place of the steps that are not listed: none may change what is
    sent. It tries the checker on the graphs with promises, and not the promises (D5)."""
    s = bodies.runnable(translate(read(_data(number)), by=Stated))
    held = {to: on for to, on in bodies.lists(s).items() if to[1] not in kinds.INTERNAL}
    got = bodies.tried(s, held, range(SEEDS), inputs=INPUTS)
    return Counter(workflows=1, runs=got.runs, altered=got.altered, stopped=got.stopped,
                   reached=got.reached, differs=len(got.differs))  # fmt: skip


def common(numbers: list[int]) -> dict[str, dict[str, int]]:
    """How often each kind occurs (D4). A kind that n8n does not publish is not named."""
    steps: Counter = Counter()
    where: dict[str, set[int]] = defaultdict(set)
    for number in numbers:
        for s in m.steps(read(_data(number))):
            published = definitions.of(s.type, s.version) is not None
            name = s.short if published else "not published by n8n"
            steps[name] += 1
            where[name].add(number)
    return {k: {"steps": n, "workflows": len(where[k])} for k, n in steps.most_common()}


def main() -> None:
    drawn = json.loads((RECORDS / "sample.json").read_text())["drawn"]
    before = {r["number"]: r for r in drawn if "destinations" in r}
    rows, started = [], time.monotonic()
    with ProcessPoolExecutor(WORKERS) as pool:
        for r in pool.map(one, before):
            rows.append(r)
            if len(rows) % 20 == 0:
                print(f"{time.monotonic() - started:5.0f}s  {len(rows)}/{len(before)}", flush=True)
    for r in rows:  # entry 09's figures, to the step
        was = sorted(d["listed"] for d in before[r["number"]]["destinations"])
        if sorted(r["listed"]["as entry 09 had it"]) != was:
            raise SystemExit("stopped: entry 09's lists come out otherwise")
    out = {**summary(rows), "kinds": common(list(before))}
    made: Counter = Counter()
    with ProcessPoolExecutor(WORKERS) as pool:
        for got in pool.map(tried, before):
            made.update(got)
            if made["workflows"] % 20 == 0:
                print(f"{time.monotonic() - started:5.0f}s  bodies {made['workflows']}", flush=True)
    out["made-up bodies"] = dict(made)
    write(RECORD, {**out, "rows": [{k: r[k] for k in ("steps", "listed", "any")} for r in rows]})
    print(json.dumps(out, indent=1), flush=True)


if __name__ == "__main__":
    main()
