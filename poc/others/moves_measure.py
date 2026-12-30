"""What the two statements would do to the lists of code to read, on the 118 workflows of entry 09
(shorten-lists-by-two-statements, D7). Exploratory: these workflows had been seen.

    python -m poc.others.moves_measure   # → poc/others/records/moves.json; no model, no network

The checker is not changed: what it would ask, had it the statements, is patched in here and
nowhere else. The record holds counts and shares alone."""

from __future__ import annotations

import json
import random
import time
from collections import Counter
from collections.abc import Iterator
from concurrent.futures import ProcessPoolExecutor
from contextlib import contextmanager
from statistics import mean
from typing import Any

import deciding

from . import bodies, kinds, moves, report
from . import measure as m
from .after import INPUTS, SEEDS, _after_an_error, _data
from .promises import FILE
from .sample import RECORDS, write
from .stated import Mended, Stated
from .stated_measure import _sort
from .translate import _Translation, refusals, translate
from .workflow import Fields, Step, Workflow, read

WORKERS = 6
RECORD = RECORDS / "moves.json"
Place = tuple[str, str]
Named = set[tuple[int, Fields]]


class Noted(_Translation):
    """Notes, beside the graphs, what the two statements would say of each node."""

    uses = answers = False
    by_model = True  # whether a model's answer counts as one (D6)
    by_service = True  # whether the receipt for what a service was told to do counts as one
    used: dict[Place, Named]
    answered: dict[Place, Named]

    def _gather(self) -> None:
        if self.uses or self.answers:  # a field that an expression works with is a field too
            for s in self.w.steps.values():
                found = moves.says_uses(s, self.helped(s))
                for _, f in () if isinstance(found, str) else sorted(found, key=str):
                    if f and f != (FILE,):
                        self.fields.add(f)
        super()._gather()

    def graph(self, trigger: str) -> dict:
        self.name = f"W{self.w.triggers.index(trigger)}"
        return super().graph(trigger)

    def says(self, s: Step, trigger: str, here: dict) -> list[str]:
        if s.name != trigger and not s.off:
            found = moves.says_uses(s, self.helped(s))
            if not isinstance(found, str):
                at, named = (self.name, self.node[s.name]), self.named(found, here)
                if self.uses:
                    self.used[at] = named
                if self.answers and self.is_answer(s) and all(n in here for n, _ in found):
                    self.answered[at] = named
        return super().says(s, trigger, here)

    def is_answer(self, s: Step) -> bool:
        one = isinstance(self, Stated) and bool(self.promise(s).one)
        counts = self.by_model if kinds.is_model(s) else self.by_service
        return counts and not moves.says_answer(s, self.helped(s), one)

    def named(self, found: set[moves.Read], here: dict) -> Named:
        """As the graph calls them: an input, and a field of it."""
        out: Named = set()
        for step, f in found:
            if step not in here:
                continue  # it cannot have run, and there is nothing to use
            if f == (FILE,):
                out.add((here[step], ("files",)))
            n = next(n for n in range(len(f), -1, -1) if n == 0 or f[:n] in self.fields.names)
            if f == (FILE,) and n == 0:
                continue  # no step names a file, so that all of them are `files`
            out.add((here[step], tuple(self.fields.names[f[:j]] for j in range(1, n + 1))))
        return out


@contextmanager
def _asking(used: dict[Place, Named], answered: dict[Place, Named]) -> Iterator[None]:
    """The checker as it would be: of a listed node it asks what decides the fields that are used,
    and of an answer what decides the question and what the service held (D3, D5)."""
    asks = deciding._Asking
    was = asks.decides, asks._value

    def decides(self: Any, at: Place, what: str) -> None:
        if at not in used or at in self.found.nodes:
            return was[0](self, at, what)
        put = self.put
        self.put = lambda *q: None if q[0] == "input" and q[1] == at else put(*q)
        try:
            was[0](self, at, what)
        finally:
            del self.put
        for k, f in used[at]:
            self.put("input", at, k, f)

    def value(self: Any, at: Place, role: str | None, path: Fields) -> None:
        if at not in answered:
            return was[1](self, at, role, path)
        whole = self.left(at)
        for r in whole.left if role is None else [role]:
            fixed = [f for f in whole.fixed[r] if deciding._touch(f, path)]
            if not fixed or any(deciding._touch(f, path) for f in whole.left[r]):
                for k, f in answered[at]:
                    self.put("input", at, k, f)
                for grant in self.c.grants(at):
                    head, name = deciding.target(grant)
                    if head == "StateHandle":
                        self.put("store", self.c.same[at[0], (head, name)])
            for f in fixed:
                self._through(at, r, whole.fixed[r][f], path[len(f) :])

    asks.decides, asks._value = decides, value
    try:
        yield
    finally:
        asks.decides, asks._value = was


def _way(by: type[_Translation], **said: bool) -> type[_Translation]:
    return type("Way", (Noted, by), said)


BASE, PROMISED = "nothing new", "promises"
USES, GOT, BOTH = "what a step uses", "what was answered", "both"
WAYS: dict[str, type[_Translation]] = {
    BASE: Mended,
    PROMISED: Stated,
    f"{USES}, without the promises": _way(Mended, uses=True),
    f"{USES}, with the promises": _way(Stated, uses=True),
    f"{GOT}, with the promises": _way(Stated, answers=True),
    f"{BOTH}, with the promises": _way(Stated, uses=True, answers=True),
    f"{BOTH}, with what our language can say": _way(
        Stated, uses=True, answers=True, by_service=False
    ),
    f"{BOTH}, but for a model's answer": _way(Stated, uses=True, answers=True, by_model=False),
}
ALL = f"{BOTH}, with the promises"


def lists(w: Workflow, way: str) -> dict[str, set[str]] | None:
    by = WAYS[way]
    used: dict = {}
    answered: dict = {}
    if issubclass(by, Noted):
        by = type("Way", (by,), {"used": used, "answered": answered})
    t = translate(w, by=by)
    if refusals(t):
        return None
    with _asking(used, answered):
        return _after_an_error(w, t)


HELD, NO_USES, NO_ANSWER = "both held", "uses not held", "answers not held"
LEFT_OUT, OUT_OF = "a listed step left out", 5


def tried(number: int) -> Counter:
    """Bodies made by chance in place of the steps that are not listed, with both statements held
    as the runtime would hold them. None may change what is sent. With one of them not held some
    must, so the runtime has to hold them. It shows that the lists follow from the statements, and
    not that the statements are true of n8n: that is `trial_moves.py`."""
    used: dict = {}
    answered: dict = {}
    by = type("Way", (WAYS[ALL],), {"used": used, "answered": answered})
    s = bodies.runnable(translate(read(_data(number)), by=by))
    with _asking(used, answered):
        held = {to: on for to, on in bodies.lists(s).items() if to[1] not in kinds.INTERNAL}
    out = Counter(workflows=1)
    for how, u, a in ((HELD, used, answered), (NO_USES, {}, answered), (NO_ANSWER, used, {})):
        got = bodies.tried(s, held, range(SEEDS), inputs=INPUTS, used=u, answered=a)
        for k, n in vars(got).items():
            out[f"{how}: {k}"] += len(n) if k == "differs" else n
    # How often it sees a list that is one step too short.
    on = sorted((to, at) for to, of in held.items() for at in of)
    for to, at in random.Random(number).sample(on, min(OUT_OF, len(on))):
        got = bodies.tried(s, {to: held[to] - {at}}, range(SEEDS), inputs=INPUTS, used=used,
                           answered=answered)  # fmt: skip
        out[f"{LEFT_OUT}: tried"] += 1
        out[f"{LEFT_OUT}: seen"] += bool(got.differs)
    return out


def one(number: int) -> dict[str, Any]:
    w = read(_data(number))
    steps = m.steps(w)
    found = {way: lists(w, way) for way in WAYS}
    rules = Stated(w, fields=False)
    uses, got, models = Counter(), Counter(), 0
    for s in steps:
        helped = rules.helped(s)
        of = moves.says_uses(s, helped)
        uses[of if isinstance(of, str) else "said"] += 1
        why = moves.says_answer(s, helped, bool(rules.promise(s).one))
        got[why or "said"] += 1
        models += not why and kinds.is_model(s)
    on = set().union(*(found[ALL] or {}).values())
    return {
        "steps": len(steps),
        "listed": {way: of and [len(x) for _, x in sorted(of.items())]
                   for way, of in found.items()},
        "any": {way: of and len(set().union(*of.values())) for way, of in found.items()},
        "longer": sum(not x <= found[BASE][to] for way in WAYS if found[way] and found[BASE]
                      for to, x in found[way].items()),
        "uses": uses, "got": got, "models": models,
        "left": Counter(_sort(s) for s in steps if s.name in on),
        "answers": bool(got["said"]),
    }  # fmt: skip


def figures(rows: list[dict], way: str) -> dict[str, Any]:
    done = [r for r in rows if r["listed"][way]]
    shares = [[v / r["steps"] for v in r["listed"][way]] for r in done]
    return {
        "workflows": len(done),
        "to read for one destination": report.once(shares),
        "mean": round(mean(map(mean, shares)), 3),
        "on some list": report.median([r["any"][way] / r["steps"] for r in done]),
        "entries on lists": sum(sum(r["listed"][way]) for r in done),
        "workflows with a shorter list": sum(
            sum(r["listed"][way]) < sum(r["listed"][BASE]) for r in done),
    }  # fmt: skip


def main() -> None:
    drawn = json.loads((RECORDS / "sample.json").read_text())["drawn"]
    numbers = [r["number"] for r in drawn if "destinations" in r]
    rows, started = [], time.monotonic()
    with ProcessPoolExecutor(WORKERS) as pool:
        for r in pool.map(one, numbers):
            rows.append(r)
            if len(rows) % 20 == 0:
                print(f"{time.monotonic() - started:5.0f}s  {len(rows)}/{len(numbers)}", flush=True)
    before = json.loads((RECORDS / "stated.json").read_text())["rows"]
    for r, b in zip(rows, before, strict=True):  # entry 10's lists, to the step
        for ours, theirs in ((BASE, "faults mended"), (PROMISED, "promises")):
            if r["listed"][ours] != b["listed"][theirs]:
                raise SystemExit("stopped: entry 10's lists come out otherwise")
    total = {k: sum((r[k] for r in rows), Counter()) for k in ("uses", "got", "left")}
    out = {
        "conditions": moves.conditions(),
        "workflows": len(rows),
        "steps": sum(r["steps"] for r in rows),
        "ways": {way: figures(rows, way) for way in WAYS},
        "lists made longer": sum(r["longer"] for r in rows),
        "what a step uses": dict(total["uses"].most_common()),
        "what was answered": dict(total["got"].most_common()),
        "answers of a model": sum(r["models"] for r in rows),
        "workflows with an answer": sum(r["answers"] for r in rows),
        "steps still on some list": dict(total["left"].most_common()),
    }
    made: Counter = Counter()
    with ProcessPoolExecutor(WORKERS) as pool:
        for got in pool.map(tried, numbers):
            made.update(got)
            if made["workflows"] % 20 == 0:
                print(f"{time.monotonic() - started:5.0f}s  bodies {made['workflows']}", flush=True)
    out["made-up bodies"] = dict(made)
    write(RECORD, {**out, "rows": [{k: r[k] for k in ("steps", "listed", "any")} for r in rows]})
    print(json.dumps(out, indent=1), flush=True)


if __name__ == "__main__":
    main()
