"""What stating n8n's promises does to the lists of code to read, on the 118 workflows of entry 09
(state-more-of-the-steps, D7). Exploratory: the promises were written after these were seen.

    python -m poc.others.stated_measure   # → poc/others/records/stated.json; no model, no network

It needs the workflows, which are under `var/`. The record holds counts and shares alone."""

from __future__ import annotations

import json
import time
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from statistics import mean
from typing import Any

from . import bodies, definitions, kinds, promises, report
from . import measure as m
from .after import INPUTS, SEEDS, _after_an_error, _data
from .sample import RECORDS, write
from .stated import Mended, Stated
from .translate import _Translation, refusals, translate
from .workflow import Step, Workflow, read

WORKERS = 4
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


# By name: the rules, whether a workflow started by its own errors is followed, and whether every
# condition on one value is held (entry 09's O4).
WAYS: dict[str, tuple[type[_Translation], bool, bool]] = {
    "as entry 09 had it": (_Translation, False, False),
    "faults mended": (Mended, True, False),
    "promises": (Stated, True, False),
    "one result alone": (OnlyOne, True, False),
    "handing on alone": (OnlyKeeps, True, False),
    "promises that n8n's code forces": (OnlyCode, True, False),
    "promises, but for steps with a model": (OwnSteps, True, False),
    "faults mended, conditions held": (Mended, True, True),
    "promises, conditions held": (Stated, True, True),
    "promises, had the language a word for an answer": (Answered, True, False),
    "supposed of every own step": (SupposedOwn, True, False),
    "supposed of every step": (SupposedAll, True, False),
}
BASE, MAIN = "faults mended", "promises"


def lists(w: Workflow, way: str) -> dict[str, set[str]] | None:
    by, errors, whole = WAYS[way]
    t = translate(w, whole=whole, by=by)
    if refusals(t):
        return None
    return _after_an_error(w, t) if errors else {to: set(on) for to, on in m._lists(t).items()}


def _sort(s: Step) -> str:
    if kinds.is_code(s):
        return "hand-written code"
    if kinds.is_model(s):
        return "holds a model"
    return "a condition" if s.short in ("if", "switch", "filter") else "the product's own"


def _has(s: Step, w: Workflow) -> str:
    """Which of the two promises a step has, by the old rules or the new."""
    p, t = promises.of(s, w), Stated(w, fields=False)
    one = not t.count_is_open(s) or s.short in ("if", "switch", "filter")
    if s.short in promises.OLD:
        hands = s.short in ("set", "if", "switch", "filter", "wait")
        odd = s.flag("onError") not in (None, "stopWorkflow") or s.flag("continueOnFail")
        hands = hands and not odd
    else:
        hands = bool(p.json or p.files)
    return {(True, True): "both", (True, False): "one result", (False, True): "handing on",
            (False, False): "neither"}[one, hands]  # fmt: skip


def one(number: int) -> dict[str, Any]:
    w = read(_data(number))
    n = len(m.steps(w))
    found = {way: lists(w, way) for way in WAYS}
    left = [(s, len([1 for on in found[MAIN].values() if s.name in on])) for s in m.steps(w)]
    return {
        "number": number,
        "steps": n,
        "listed": {way: of and [len(on) for _, on in sorted(of.items())]
                   for way, of in found.items()},
        "any": {way: of and len(set().union(*of.values())) for way, of in found.items()},
        "longer": sum(not found[MAIN][to] <= on for to, on in found[BASE].items()),
        "has": Counter(f"{_sort(s)}: {_has(s, w)}" for s in m.steps(w)),
        "why none": Counter(
            promises.of(s, w).why for s in m.steps(w)
            if s.short not in promises.OLD and not kinds.is_code(s) and not promises.of(s, w)),
        "left": [[_sort(s), _has(s, w), of, len(found[MAIN])] for s, of in left if of],
        "kinds left": Counter(s.short for s, of in left if of
                              and promises.KINDS.get(s.short) and not kinds.is_code(s)),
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
        for sort, what, _, _ in r["left"]:
            left[f"{sort}: {what}"] += 1
    return {
        "workflows": len(rows),
        "steps": sum(r["steps"] for r in rows),
        "ways": {way: figures(rows, way) for way in WAYS},
        "lists that a promise makes longer": sum(r["longer"] for r in rows),
        "steps by what is promised": dict(sorted(has.items())),
        "why nothing is": dict(why.most_common()),
        "steps still on some list": dict(sorted(left.items())),
        "of these, kinds that were read": dict(which.most_common(15)),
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
