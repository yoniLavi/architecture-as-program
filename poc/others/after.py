"""What was worked out after the run, from the workflows under `var/`: none of it was registered.

    python -m poc.others.after     # → poc/others/records/after.json; no model, no network

Kept apart from the registered report, and committed, since the build has no workflows to read. It
holds counts and shares alone."""

from __future__ import annotations

import json
import random
import re
import time
from collections import Counter
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from statistics import mean
from typing import Any

import deciding
from graph_obligations import shapes_of

from .. import generated_bodies
from . import bodies, kinds, report, workflow
from . import measure as m
from .sample import RECORDS, VAR, write
from .translate import Translated, _Translation, translate
from .workflow import Step, Workflow, read

BASES = ("customer-support", "feed-triage")
SEEDS, INPUTS = 2, 3
DRAWS = 2000
CONSTANT = re.compile(r"\s*(true|false|null|-?\d+(\.\d+)?|'[^'{}]*'|\"[^\"{}]*\")\s*")


def _data(number: int) -> dict:
    return json.loads((VAR / "sample" / f"{number}.json").read_text())


@contextmanager
def _instead(of: Any, name: str, by: Any) -> Iterator[None]:
    was = vars(of)[name]  # as it stands there, so that a static method stays one
    setattr(of, name, by)
    try:
        yield
    finally:
        setattr(of, name, was)


def _constants() -> Any:
    """An expression that is only a constant is fixed text."""
    was = workflow.expression
    return _instead(
        workflow, "expression", lambda t: t.strip() if CONSTANT.fullmatch(t) else was(t)
    )


def _one_host() -> Any:
    """A web request whose address is worked out writes to one service of its own, by one call."""
    was = _Translation.__init__

    def init(self: _Translation, *of: Any, **more: Any) -> None:
        was(self, *of, **more)
        self.hosts = set()

    return _instead(_Translation, "__init__", init)


def _no_require() -> Any:
    """Code that loads a module is not taken as calling out for that alone."""
    left = kinds.CALLS_OUT.pattern.replace(r"\brequire\s*\(|", "").replace(r"|\bimport\s*\(", "")
    return _instead(kinds, "CALLS_OUT", re.compile(left))


def _nothing_back() -> Any:
    """A step that may write to a service is not also taken as one that may read from it."""
    was = deciding._Asking.decides

    def decides(self: Any, at: Any, what: str) -> None:
        grants = self.c.grants
        self.c.grants = lambda p: [
            g for g in grants(p)
            if "read-write" not in g or deciding.target(g)[1] in kinds.INTERNAL
        ]  # fmt: skip
        try:
            was(self, at, what)
        finally:
            del self.c.grants

    return _instead(deciding._Asking, "decides", decides)


READINGS: dict[str, Callable[[], Any]] = {
    "an expression that is only a constant is fixed": _constants,
    "a worked-out address is a service of its own": _one_host,
    "loading a module is no request": _no_require,
    "a step that writes to a service reads nothing from it": _nothing_back,
}


def _figures(rows: list[dict]) -> dict[str, Any]:
    done = [r for r in rows if "destinations" in r]
    listed = report.shares(done)
    return {
        "translated": len(done),
        "listed": report.once(listed),
        "of the list with no contract": report.once(report.shares(done, over="wired")),
        "mean": round(mean(mean(x) for x in listed), 3),
    }


def other_readings(rows: list[dict]) -> dict[str, Any]:
    """The main figures, had a rule that a reader found unclear been read the other way."""
    out = {}
    for name, how in READINGS.items():
        with how():
            again = [m.measure(_data(r["number"])) for r in rows]
        out[name] = {
            **_figures(again),
            "workflows that differ": sum(
                a.get("destinations") != r.get("destinations")
                for a, r in zip(again, rows, strict=True)
            ),
        }
        print(name, out[name], flush=True)
    clean = [r for r in rows if "redacted" not in json.dumps(_data(r["number"])).lower()]
    out["workflows that hold the word redacted are left out"] = {
        **_figures(clean),
        "workflows that differ": len(rows) - len(clean),
    }
    return out


def second_reader() -> dict[str, Any]:
    """Its lists, drawn from the rules alone, against ours."""
    theirs = json.loads((VAR / "second-reader.json").read_text())
    out: dict[str, Any] = {"workflows": len(theirs), "same steps": 0, "lists": 0, "same lists": 0}
    more: Counter = Counter()
    for number, said in theirs.items():
        data = _data(int(number))
        at = {n["name"]: i for i, n in enumerate(data["nodes"])}
        w = read(data)
        ours = {to: {at[n] for n in on} for to, on in m._lists(translate(w)).items()}
        lists = {to: set(on) for to, on in said["lists"].items()}
        if set(ours) != set(lists):
            raise ValueError(f"{number}: the destinations differ")
        out["same steps"] += len(m.steps(w)) == said["steps"]
        out["lists"] += len(ours)
        out["same lists"] += sum(ours[to] == lists[to] for to in ours)
        for to in ours:
            more.update((number, n, "only ours") for n in ours[to] - lists[to])
            more.update((number, n, "only the reader's") for n in lists[to] - ours[to])
    for who in ("only ours", "only the reader's"):
        out[f"steps {who}"] = len({k for k in more if k[2] == who})
    return out


def made_up(rows: list[dict]) -> dict[str, int]:
    """Bodies made by chance in place of the steps that are not listed (D7)."""
    out: Counter = Counter()
    started = time.monotonic()
    for r in rows:
        if "destinations" not in r:
            continue
        s = bodies.runnable(translate(read(_data(r["number"]))))
        lists = {to: on for to, on in bodies.lists(s).items() if to[1] not in kinds.INTERNAL}
        got = bodies.tried(s, lists, range(SEEDS), inputs=INPUTS)
        out.update(workflows=1, runs=got.runs, altered=got.altered, stopped=got.stopped,
                   reached=got.reached, differs=len(got.differs))  # fmt: skip
        if out["workflows"] % 20 == 0:
            print(f"{time.monotonic() - started:6.0f}s  {out['workflows']} workflows", flush=True)
    return dict(out)


def spread(rows: list[dict]) -> dict[str, Any]:
    done = [r for r in rows if "destinations" in r]
    own = sorted(report.once([[d["listed"] / r["steps"] for d in r["destinations"]]]) for r in done)
    listed = report.shares(done)

    def with_refused(share: Callable[[dict], list[float]]) -> float | None:
        return report.once([*listed, *(share(r) for r in rows if "refused" in r)])

    return {
        "each workflow's own share": {
            "at most 0.55": sum(v <= report.NEAR for v in own),
            "over 0.75": sum(v > 0.75 for v in own),
            "all of it": sum(v == 1 for v in own),
            "of": len(own),
        },
        "steps": {
            k: report.median([r["steps"] for r in rows if ("refused" in r) == v])
            for k, v in (("translated", False), ("refused", True))
        },
        "had the refused been translated, at": {
            "all their steps": with_refused(lambda r: [1.0]),
            "half": with_refused(lambda r: [0.5]),
            "their edges' share": with_refused(lambda r: [n / r["steps"] for n in r["leads"]]),
        },
    }


def _own(s: Step) -> bool:
    return not (kinds.is_code(s) or kinds.is_model(s))


def why_listed(rows: list[dict]) -> dict[str, Any]:
    """The share to read, had the steps of which nothing is stated promised more: to give one
    thing for each they are given, to hand on what came in, or both. No such promise is true of
    them all. It shows what the lists are made of."""
    count = _Translation.count_is_open
    says = _Translation.says

    def measured(one: Callable[[Step], bool], on: Callable[[Step], bool]) -> dict[str, Any]:
        def counts(self: _Translation, s: Step) -> bool:
            return count(self, s) and not one(s)

        def said(self: _Translation, s: Step, trigger: str, here: dict) -> list[str]:
            lines = says(self, s, trigger, here)
            if lines or not on(s):
                return lines
            ports = self.ports[s.name]
            return [f"when out is {p}: out == in0" for p in ports] if ports else ["out == in0"]

        with (
            _instead(_Translation, "count_is_open", counts),
            _instead(_Translation, "says", said),
        ):
            return _figures([m.measure(_data(r["number"])) for r in rows])

    def all_(_: Step) -> bool:
        return True

    def none(_: Step) -> bool:
        return False

    def one_stream(s: Step) -> bool:
        return s.short not in ("merge", "compareDatasets")

    out = {}
    for name, one, on in (
        ("nothing more", none, none),
        ("give one thing", all_, none),
        ("hand on what came in", none, all_),
        ("both", all_, all_),
        ("both, but joins of several streams hand on nothing known", all_, one_stream),
        ("both, but for models and hand-written code", _own, _own),
    ):
        out[name] = measured(one, on)
        print(name, out[name], flush=True)
    return out


def _only_fetches(w: Workflow, to: str) -> bool:
    """Whether all that a workflow does at a web host is to ask for a page. The name of the
    setting changed with the third version, and a page may be asked for with a body."""
    t = _Translation(w, fields=False)
    at = [h for s in m.steps(w) if to in t.handles(s)[1] for h in [s, *t.helped(s)]
          if not kinds.is_model(h)]  # fmt: skip

    def fetches(h: Step) -> bool:
        how = h.params.get("requestMethod" if h.version < 3 else "method") or "GET"
        return (
            h.short in ("httpRequest", "httpRequestTool")
            and how == "GET"
            and not h.params.get("sendBody")
        )

    return to.startswith(kinds.WEB) and all(map(fetches, at))


def _after_an_error(w: Workflow, t: Translated) -> dict[str, set[str]]:
    """The lists, had the rules known that a workflow with an error trigger is started by its own
    errors: then every step of its other ways decides whether the way after an error runs. That
    counts wherever a step of that way acts on the destination or on a service that a listed step
    reads, or is on the list."""
    lists = {to: set(on) for to, on in m._lists(t).items()}
    wrong = {n for n in w.triggers if w.steps[n].short == "errorTrigger"}
    if not wrong:
        return lists
    graphs = {f"W{w.triggers.index(n)}" for n in wrong}
    checker = deciding.Checker({g["name"]: g for g in t.graphs}, shapes_of(t.records))
    runs = set().union(*({n} | w.after(n) for n in wrong))
    others = {s.name for s in m.steps(w)
              if any(s.name in w.after(n) for n in w.triggers if n not in wrong)}  # fmt: skip
    for to in checker.destinations():
        if to[1] not in lists:
            continue
        asking = deciding._Asking(checker)
        on = set(asking.run(to).nodes)
        held = {deciding.target(g) for at in on for g in checker.grants(at)}
        # And the services that were asked about for a step that is on no list itself.
        held |= {q[1] for q in asking.seen if q[0] == "store"}
        asked = {to[1]} | {name for head, name in held if head == "StateHandle"}
        writes = {n for name in asked for n in m._outward(w).get(name, ())}
        if writes & runs or any(g in graphs for g, _ in on):
            lists[to[1]] |= others
    return lists


def _on_any(lists: dict[str, set[str]], steps: int) -> float:
    return len(set().union(*lists.values())) / steps


def looked_at_again(rows: list[dict]) -> dict[str, Any]:
    done = [r for r in rows if "destinations" in r]
    any_list, asks, sends, mended, any_mended, longer = [], 0, [], [], [], 0
    for r in done:
        w, n = read(_data(r["number"])), r["steps"]
        t = translate(w)
        lists = {to: set(on) for to, on in m._lists(t).items()}
        any_list.append(_on_any(lists, n))
        fetched = {to for to in lists if _only_fetches(w, to)}
        asks += len(fetched)
        if left := [len(on) / n for to, on in lists.items() if to not in fetched]:
            sends.append(left)
        after = _after_an_error(w, t)
        longer += sum(after[to] != lists[to] for to in lists)
        any_mended.append(_on_any(after, n))
        mended.append([len(on) / n for on in after.values()])
    every = [w for r in rows for w in [read(_data(r["number"]), loops=True)]]
    pick = random.Random(DRAWS)
    worth = report.shares(done, over="wired")
    again = sorted(report.once(pick.choices(worth, k=len(worth))) for _ in range(DRAWS))
    files = [p.read_text() for p in sorted((VAR / "sample").glob("*.json"))]
    return {
        "on any list": {"median": report.median(any_list), "mean": mean(any_list),
                        "every step": sum(v == 1 for v in any_list)},
        "had pages that are only fetched been no destination": {
            "destinations left out": asks, "workflows": len(sends), "listed": report.once(sends)},
        "had an error been followed": {
            "eligible with such a trigger": sum(
                any(w.steps[n].short == "errorTrigger" for n in w.triggers) for w in every),
            "translated with such a trigger": sum(
                any(w.steps[n].short == "errorTrigger" for n in w.triggers)
                for w, r in zip(every, rows, strict=True) if "destinations" in r),
            "lists that grow": longer,
            "listed": report.once(mended), "mean": round(mean(map(mean, mended)), 3),
            "on any list": report.median(any_mended),
            "every step on one": sum(v == 1 for v in any_mended)},
        "started by a service that it writes to": sum(
            any(kinds.service(w.steps[n]).removesuffix("trigger") in m._outward(w)
                for n in w.triggers) for w in every),
        "the worth of contracts, drawn again": {
            "draws": DRAWS, "over 0.85": sum(v > 0.85 for v in again) / DRAWS,
            "from": again[DRAWS // 20], "to": again[-DRAWS // 20]},
        "files with the address user@example.com": sum("user@example.com" in t for t in files),
        "files": len(files),
        "steps that no trigger reaches": sum(r["unreached"] for r in rows),
        "workflows with such a step": sum(r["unreached"] > 0 for r in rows),
    }  # fmt: skip


def ours() -> list[dict[str, Any]]:
    """Our own ten systems, each by the median over its destinations, with contracts and without."""
    from ..change import architect, unseen, unseen_registration

    out = []
    for name in (*BASES, *unseen.names()):
        if name in BASES:
            system, family = architect.load(name), name
        else:
            [change] = unseen_registration.changes([name], new=False)
            system = change.held.edit.after
            family = BASES["FeedTriage" in system.graphs]
        graphs = system.graphs
        nodes = {(g, n["name"]) for g, d in graphs.items() for n in d["nodes"]
                 if n["name"] not in graphs}  # fmt: skip
        bare = json.loads(json.dumps(graphs))
        for d in bare.values():
            for n in d["nodes"]:
                n["ensures"] = []
        shapes = generated_bodies.shaped(system)
        plain, without = (deciding.Checker(g, shapes) for g in (graphs, bare))
        pairs = [(len(set(plain.ask(to).nodes) & nodes), len(set(without.ask(to).nodes) & nodes))
                 for to in plain.destinations()]  # fmt: skip
        pairs = [(a / len(nodes), b / len(nodes)) for a, b in pairs if b]
        on_any = set().union(*(set(plain.ask(to).nodes) & nodes for to in plain.destinations()))
        out.append({"on any list": len(on_any) / len(nodes),
                    "lists that contracts shorten": sum(a < b for a, b in pairs),
                    "system": name, "family": family, "nodes": len(nodes),
                    "destinations": len(pairs), "listed": report.once([[a for a, _ in pairs]]),
                    "with no contract": report.once([[b for _, b in pairs]])})  # fmt: skip
        print(out[-1], flush=True)
    return out


def main() -> None:
    rows = [r for r in json.loads((RECORDS / "sample.json").read_text())["drawn"]
            if "set aside" not in r]  # fmt: skip
    again = [m.measure(_data(r["number"])) for r in rows]
    if json.loads(json.dumps(again)) != [
        {k: r[k] for k in a} for a, r in zip(again, rows, strict=True)
    ]:
        raise SystemExit("stopped: measured again, the sample is another")
    out = {
        "as registered": _figures(rows),
        "other readings of the rules": other_readings(rows),
        "second reader": second_reader(),
        "made-up bodies": made_up(rows),
        "spread": spread(rows),
        "what the lists are made of": why_listed(rows),
        "looked at again": looked_at_again(rows),
        "ours": ours(),
    }
    write(RECORDS / "after.json", out, indent=1)


if __name__ == "__main__":
    main()
