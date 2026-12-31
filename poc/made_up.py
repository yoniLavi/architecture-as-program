"""The checker of lists, tried on made-up graphs (add-paper-5, D8). No model is asked.

    uv run --group poc python -m poc.made_up run       # → poc/made_up.json, some minutes

A graph is made from a seed: nodes in lines, forks, joins, fans and a graph within the graph, with
grants, contracts, `given`, answers and binds picked by chance. Those that the validator refuses are
dropped. Its code is made by chance too, and keeps its contract. For each destination, the code of
every node that is *not* on the list is then changed, all at once, and what is sent there has to be
the same up to the first stop. Some of the changed code breaks its contract on purpose.

The code runs as plain Python and keeps to its handles: this tries the rule, the checker and what
the runtime checks, and not the isolation. Made graphs have no `each`, no default, no clock, no
model with tools and no other name for a grant in a graph within.

**That a trial finds nothing says little unless it could have found something.** So each of the
checker's questions is left out in turn (`LEFT_OUT`), and the trial has to notice."""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import sys
import time
from collections import Counter
from collections.abc import Callable, Iterator, Sequence
from concurrent.futures import ProcessPoolExecutor
from contextlib import contextmanager
from functools import cache
from pathlib import Path
from typing import Any
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import contract_language as cl  # noqa: E402
import deciding  # noqa: E402
import outward_calls as oc  # noqa: E402
import remaining_type as rt  # noqa: E402
from contract_composition import roles  # noqa: E402
from graph_obligations import shapes_of  # noqa: E402

from . import (  # noqa: E402
    contracts,
    remaining,
    runtime,
)
from . import graph as graphs_  # noqa: E402
from .bank import MemoryBank  # noqa: E402
from .crossing import Records  # noqa: E402
from .graph import assemble, reading, validate_graph_dicts  # noqa: E402
from .handles import CapabilityError, World  # noqa: E402
from .llm import LLMResponse  # noqa: E402
from .polite import lower_priority  # noqa: E402
from .runtime import ExecutionResult, execute  # noqa: E402
from .services import MemoryServices  # noqa: E402
from .values import Variant  # noqa: E402

RECORD = Path(__file__).with_name("made_up.json")
SEEDS, PART = 6000, 50
SEEDS_LEFT_OUT = 2500  # at most, for each question that is left out
ENOUGH = 5  # graphs that show it, and the search for that question ends
AT_ONCE = 5
OTHERS = 6  # other codes for the nodes not listed; the last two of them break their contracts

SHAPES = shapes_of({
    "enums": {"Kind": ["bug", "praise", "other"]},
    "records": {"Note": {"text": "String", "to": "String", "kind": "Kind",
                         "items": "List<String>"}},
    "texts": {},
})  # fmt: skip
FIELDS = ("text", "to", "kind", "items")
# Few values, which serve as texts, keys and addresses alike, so that what one node writes is what
# another asks for.
TEXTS = [f"http://a.example/{i}" for i in range(4)]
KINDS = ["bug", "praise", "other"]
QUEUE = "EventEmitter<'queue'>"
READS, WRITES = "StateHandle<'store', read>", "StateHandle<'store', read-write>"
MODEL, WEB = "LLMClient<inference>", "HTTPClient<['a.example']>"
PAY, BOOK = "Payments<[any], '100'>", "DBHandle<'transactions', read>"
TALK, POST = "ResponseChannel<user>", "WebpagePost<[any]>"
GRANTS = [QUEUE, READS, WRITES, WRITES, MODEL, WEB, PAY, BOOK, TALK, POST]
# Whose answer is read by which: put together more often than chance would.
PAIRS = [(WRITES, READS), (PAY, BOOK), (PAY, BOOK), (POST, WEB), (POST, WEB), (PAY, POST)]
ANSWERED = {"get": "", "infer": "", "read": "", "fetch": ".body", "send": ".session_id"}
FIXED = {"amount": 1, "date": "2026-01-01"}  # what the bank takes only in a form of its own


class Note(dict):
    """A note as the runtime takes it: a bind reads a mapping, and code reads fields."""

    def __getattr__(self, name: str) -> Any:
        if name not in self:
            raise AttributeError(name)
        return self[name]


def plain(note: Any) -> list:
    """What a node was given, in full."""
    more = [f for f in note if f not in FIELDS] if isinstance(note, dict) else []
    fields = [note[f] if isinstance(note, dict) else getattr(note, f) for f in (*FIELDS, *more)]
    return [list(v) if isinstance(v, tuple) else getattr(v, "value", v) for v in fields]


def chance(*of: Any) -> int:
    """A number that follows from what it is given, so that code by chance can be run again."""
    return int(hashlib.sha256(json.dumps(of, default=str).encode()).hexdigest()[:12], 16)


# ── Graphs ───────────────────────────────────────────────────────────


def _source(r: random.Random, inputs: int) -> str:
    c, k = r.random(), r.randrange(inputs)
    if c < 0.6:
        return f"in{k}.{r.choice(['text', 'to'])}"
    return repr(r.choice(TEXTS)) if c < 0.9 else f'"{{in{k}.text}}"'


def _contract(r: random.Random, grants: list[str], inputs: int, fork: bool) -> list[str]:
    lines, once = [], []
    for side, ops in (("sent", oc.of(grants)), ("asked", oc.asked(grants))):
        for kind, op, args in ops:
            name, c = f"{side}.{kind}.{op}", r.random()
            rare = side == "sent" and op in ("delete", "get")  # one of two that a grant gives
            if c < 0.08:
                continue
            if c < 0.27 or (rare and c < 0.7):
                lines.append(f"len({name}) == 0")
                continue
            if c < 0.9:  # else how often is left open, and with what is not
                lines.append(f"len({name}) == 1")
                once.append((kind, op))
            for a in args:
                if a == "date":
                    lines.append(f"each {name}: it.date == '{FIXED['date']}'")
                elif a == "amount":
                    lines.append(f"each {name}: it.amount == 1")
                elif r.random() < (0.5 if a == "recipient" else 0.93):
                    lines.append(f"each {name}: it.{a} == {_source(r, inputs)}")
    once = [(k, o) for k, o in once if (k, o) in oc.ANSWERS and o in ANSWERED]
    for form in ("a", "b") if fork else (None,):
        when = f"when out is {form}: " if form else ""
        for f in ("text", "to", "items") if fork else FIELDS:
            c = r.random()
            fit = [x for x in once if (x[1] == "read") == (f == "items")] if f != "kind" else []
            if fit and c < 0.5:
                kind, op = r.choice(fit)
                lines.append(f"{when}out.{f} == got.{kind}.{op}{ANSWERED[op]}")
            elif c < 0.77:
                lines.append(f"{when}out.{f} == in{r.randrange(inputs)}.{f}")
            elif c < 0.82 and f in ("text", "to"):
                lines.append(f"{when}out.{f} == {r.choice(TEXTS)!r}")
    if fork:
        if r.random() < 0.7:
            lines += ["when out is a: out.kind == 'bug'",
                      "when out is b: out.kind in ['praise', 'other']"]  # fmt: skip
        if r.random() < 0.8:
            lines.append("out.kind == in0.kind")
    return lines


def _node(
    r: random.Random,
    name: str,
    *,
    inputs: int = 1,
    fork: bool = False,
    supplied: bool = False,
    must: Sequence[str] = (),
    likely: Sequence[str] = (),
) -> dict:
    """`supplied`: whether the runtime supplies what the contracts of this graph fix."""
    grants = list(dict.fromkeys([
        *must, *(g for g in likely if r.random() < 0.55),
        *r.sample(GRANTS, r.choice([0, 0, 0, 1, 1, 2])),
    ]))  # fmt: skip
    if READS in grants and WRITES in grants:
        grants.remove(READS)
    node: dict[str, Any] = {
        "name": name, "inputs": ["Note"] * inputs + grants,
        "output": "a: Note | b: Note" if fork else "Note",
        "ensures": _contract(r, grants, inputs, fork),
    }  # fmt: skip
    bound = PAY in grants and not supplied and r.random() < 0.4
    if bound:
        node["bind"] = {PAY: {"payee": "in0.to", "uses": 1}}
    if r.random() < 0.6:
        given = [f"in{k}.{f}" for k in range(inputs) for f in FIELDS if r.random() < 0.35]
        named = ["in0.to"] if bound else []
        if not supplied or r.random() < 0.5:
            named += [str(p) for s in node["ensures"] for p in cl.parse(s).paths
                      if p.input is not None]  # fmt: skip
        node["given"] = list(dict.fromkeys([*given, *named]))
    return node


def make(r: random.Random, name: str = "G", within: bool = False) -> tuple[dict, list[dict]]:
    """A graph, and those that it runs."""
    supplied = r.random() < 0.35
    nodes, edges, inner = [], [], []
    likely = [] if r.random() < 0.2 else r.choice(PAIRS)

    def add(node: dict) -> str:
        nodes.append(node)
        return node["name"]

    def leaf(at: str, **more: Any) -> str:
        return add(_node(r, name + at, supplied=supplied, likely=likely, **more))

    def edge(a: str, b: str, k: int | None = None) -> None:
        edges.append({"from": a, "to": b, **({} if k is None else {"to_input": k})})

    last = leaf("A")
    for i in range(1, r.choice([2, 2, 3])):
        shape = r.choice(["line", "fork", "join", "fan", *([] if within else ["graph"] * 2)])
        if shape == "line":
            edge(last, new := leaf(f"L{i}"))
            last = new
        elif shape == "fan":  # one of the two ends there, and acts beside the way
            edge(last, leaf(f"S{i}"))
            edge(last, new := leaf(f"T{i}"))
            last = new
        elif shape == "fork":
            edge(last, fork := leaf(f"F{i}", fork=True))
            edge(fork + ".a", way := leaf(f"X{i}"))
            merge = leaf(f"M{i}")
            nodes[-1]["merge"] = True
            edge(way, merge)
            edge(fork + ".b", merge)
            last = merge
        elif shape == "join":
            one, two = leaf(f"X{i}"), leaf(f"Y{i}")
            edge(last, one)
            edge(last, two)
            join = leaf(f"J{i}", inputs=2)
            edge(one, join, 0)
            edge(two, join, 1)
            last = join
        else:
            child, _ = make(r, f"Sub{i}", within=True)
            onward = {e["from"].split(".")[0] for e in child["data_edges"]}
            if len({n["name"] for n in child["nodes"]} - onward) != 1:
                continue  # which of its ends answers is not settled
            held = child["capabilities"]
            inner.append(child)
            node = {"name": child["name"], "inputs": ["Note", *held], "output": "Note",
                    "ensures": []}  # fmt: skip
            if PAY in held and not supplied and r.random() < 0.8:
                node["bind"] = {PAY: {"payee": "in0.to", "uses": 1}}
            edge(last, add(node))
            last = node["name"]
    if not within:
        edge(last, leaf("Z", must=[QUEUE]))
    caps = list(dict.fromkeys(i for n in nodes for i in n["inputs"] if i != "Note"))
    graph = {"name": name, "parameters": ["Note", *caps], "capabilities": caps, "nodes": nodes,
             "data_edges": edges, **({"remaining_types": True} if supplied else {})}  # fmt: skip
    return graph, inner


# ── Code by chance ───────────────────────────────────────────────────


def code(graph: dict, node: dict, seed: int, breaks: bool) -> Callable[..., Any]:
    """Code for a node that keeps its contract, and beyond that does what the seed says: how often
    it calls, in which order, with what, and what it returns. All of it goes by what it is given
    and answered. One that `breaks` strays from the contract here and there."""
    grants = [i for i in node["inputs"] if i in graph["capabilities"]]
    inputs, name = len(node["inputs"]) - len(grants), node["name"]
    lines = [x for x in map(cl.parse, node["ensures"]) if x.guard is None]
    left = rt.of(graph, node, SHAPES)
    partly = bool(graph.get("remaining_types")) and remaining.plan_of(graph, node, SHAPES)
    held = list(left.grants) if partly and left.calls is not None else grants
    ops = {"sent": oc.of(held), "asked": oc.asked(held)}
    calls = [(g, side, kind, op, args) for side, f in (("sent", oc.of), ("asked", oc.asked))
             for g in held for kind, op, args in f([g])]  # fmt: skip
    forms = list(roles(node["output"]))

    def body(*args: Any) -> Any:
        data, handles = args[:inputs], dict(zip(held, args[inputs:], strict=True))
        sides = contracts.Sides(tuple(data))
        seen: list = [[plain(d) for d in data]]
        stray = breaks and chance(seed, name, "stray", seen) % 3 == 0
        count, form = 0, forms[0]

        def any_of(f: str) -> Any:
            nonlocal count
            count += 1
            n = chance(seed, name, seen, count)
            if f == "kind":
                if any("when" in x and "kind" in x for x in node["ensures"]):
                    return "bug" if form == "a" else KINDS[1 + n % 2]
                return KINDS[n % 3]
            if f == "items":
                return tuple(TEXTS[(n >> 2 * i) % 4] for i in range(n % 3))
            return TEXTS[n % 4]

        def strays(what: str) -> bool:
            return stray and chance(seed, name, what, seen) % 4 == 0

        def worth(source: rt.Source) -> Any:
            return (
                source.value if isinstance(source, rt.Literal) else contracts.worth(source, sides)
            )

        todo = []
        for g, side, kind, op, declared in calls:
            times = rt._times(lines, ops[side], kind, op, side)
            if times is None:
                times = 0 if op == "delete" else chance(seed, name, op, seen) % 3
            if strays("again " + op) and op != "delete":
                times += 1
            todo += [(g, side, kind, op, declared)] * times
        todo.sort(key=lambda c: chance(seed, name, c[2], c[3]))
        got: dict = {}
        for g, side, kind, op, declared in todo:
            said, sent = rt.arguments(lines, kind, op, side), {}
            for a in declared:
                if a in FIXED:
                    sent[a] = FIXED[a]
                elif a not in said or strays(op + a):
                    sent[a] = any_of(a)
                else:
                    sent[a] = worth(said[a])
            tries = [sent]
            if "recipient" in sent and "recipient" not in said:
                # A bind tells who is meant by refusing all others, so the code tries them.
                tries += [{**sent, "recipient": x} for x in TEXTS]
            for n, sent in enumerate(tries, 1):
                try:
                    got[kind, op] = getattr(handles[g], op)(**sent)
                    break
                except CapabilityError:
                    if n == len(tries):
                        raise
            seen.append([op, str(got[kind, op])])

        if len(forms) > 1:
            form = forms[chance(seed, name, "form", seen) % len(forms)]
            if left.route is not None and not strays("form"):
                by = worth(left.route.by)
                form = next(x for x, values in left.route.admits.items() if by in values)

        def answer(path: cl.Path) -> Any:
            kind, op, below = path.answered  # type: ignore[misc]
            value = next(v for (k, o), v in got.items() if o == op and kind in (None, k))
            for b in below:
                value = getattr(value, b)
            return tuple(value) if isinstance(value, list) else value

        answers = left.got.get(form, {})
        if partly:
            own = {".".join(f): answer(answers[f]) if f in answers and not strays(f[0])
                   else any_of(f[0]) for f in left.left[form]}  # fmt: skip
            asks = len(left.left) > 1 and (left.chooses or any(left.left.values()))
            return remaining.Left(own, form if asks else None)
        whole = {}
        for f in FIELDS:
            source = left.fixed[form].get((f,))
            if strays(f):
                whole[f] = any_of(f)
            elif source is not None:
                whole[f] = worth(source)
            elif (f,) in answers:
                whole[f] = answer(answers[f,])
            else:
                whole[f] = any_of(f)
            whole[f] = getattr(whole[f], "value", whole[f])
        if strays("another field"):
            whole["more"] = any_of("more")
        note = Note(whole)
        return Variant(form, note) if form else note

    return body


# ── Runs ─────────────────────────────────────────────────────────────


class Model:
    """Answers by what it is asked, always the same."""

    def generate(self, request: Any) -> LLMResponse:
        return LLMResponse(text=TEXTS[chance(request.system, request.prompt, request.task) % 4])


class Site(MemoryServices):
    """Services at which a page shows what was last posted to it."""

    def __init__(self, web: dict[str, str]) -> None:
        super().__init__()
        self.web = web

    def write(self, tool: str, args: dict) -> Any:
        if tool == "post_webpage":
            self.web[args["url"]] = args["content"]
        return super().write(tool, args)


Sent = tuple[tuple[str, str], str, str]  # where to, by its name in the graph; the call; with what


def run(graphs: list[dict], bodies: dict, inputs: list[dict]) -> tuple[list[list[Sent]], str]:
    """What was sent for each input, up to the first at which the run stopped, and why it did."""
    known = {g["name"]: g for g in graphs}
    web = {t: TEXTS[(2 * i + 1) % 4] for i, t in enumerate(TEXTS)}
    world = World(web=web, bank=MemoryBank(), services=Site(web))
    for i, t in enumerate(TEXTS):
        world.store("store").put(t, TEXTS[(i + 1) % 4])
    out: list[list[Sent]] = []
    with reading(known, SHAPES):
        made = assemble(graphs[0], backend=Model(), world=world)
        if WEB in made.handles:
            made.handles[WEB]._responses = web  # the pages as they are, and not as they were
        for value in inputs:
            result, stop = ExecutionResult(), ""
            try:
                execute(made, Note(value), graphs=known, bodies=bodies,
                        _result=result)  # fmt: skip
            except Exception as e:  # any error stops the run
                stop = f"{type(e).__name__}: {e}"
            out.append([
                (deciding.target(e.grant), e.operation, json.dumps(dict(e.args), sort_keys=True,
                                                                   default=str))
                for entry in result.trace.walk() for e in entry.effects
                if e.kind == "call" and e.outcome == "crossed" and e.grant
                and e.operation in oc.granted(e.grant)[1]
            ])  # fmt: skip
            if stop:
                return out, stop
    return out, ""


def differ(ours: tuple[list, str], theirs: tuple[list, str], names: set) -> bool:
    """Whether what arrived at a destination is not the same up to the first stop: for each input,
    one is a beginning of the other, and only one that stopped may be shorter."""
    (a, a_stops), (b, b_stops) = ours, theirs
    for i, (x, y) in enumerate(zip(a, b, strict=False)):
        x, y = [s for s in x if s[0] in names], [s for s in y if s[0] in names]
        n, x_last, y_last = min(len(x), len(y)), i == len(a) - 1, i == len(b) - 1
        if x[:n] != y[:n]:
            return True
        if len(x) < len(y) and not (a_stops and x_last):
            return True
        if len(y) < len(x) and not (b_stops and y_last):
            return True
    return False


def constructs(graphs: list[dict]) -> set[str]:
    nodes = [n for g in graphs for n in g["nodes"]]
    found = {
        "a node that is given only some fields": any("given" in n for n in nodes),
        "a value that is what a call answered": any(" == got." in x for n in nodes
                                                    for x in n["ensures"]),
        "a call bound to a value": any("bind" in n for n in nodes),
        "a fork and a merge": any(n.get("merge") for n in nodes),
        "a join": any("to_input" in e for g in graphs for e in g["data_edges"]),
        "a graph within the graph": len(graphs) > 1,
        "code that supplies only what is left": any(g.get("remaining_types") for g in graphs),
    }  # fmt: skip
    return {k for k, v in found.items() if v}


def trial(seed: int, tally: Counter, first: bool = False) -> list[dict]:
    """One made-up graph, for every destination. Each difference found, with what is needed to see
    it again; or only the `first`."""
    r = random.Random(seed)
    top, inner = make(r)
    graphs = [top, *inner]
    tally["graphs made"] += 1
    if validate_graph_dicts(graphs, SHAPES):
        return []
    tally["graphs that are valid"] += 1
    with_it = constructs(graphs)
    tally.update(f"with {c}" for c in with_it)
    checker = deciding.Checker({g["name"]: g for g in graphs}, SHAPES)
    inputs = [{"text": r.choice(TEXTS), "to": r.choice(TEXTS), "kind": r.choice(KINDS),
               "items": [r.choice(TEXTS)]} for _ in range(3)]  # fmt: skip
    places = {at for at in checker.node if at[1] not in checker.graphs}

    def bodies(changed: set, other: int, breaks: bool = False) -> dict:
        return {g["name"]: {
            n["name"]: code(g, n, other if (g["name"], n["name"]) in changed else seed,
                            breaks and (g["name"], n["name"]) in changed)
            for n in g["nodes"] if (g["name"], n["name"]) in places} for g in graphs}  # fmt: skip

    ordinary, found = run(graphs, bodies(set(), 0), inputs), []
    tally["graphs whose ordinary run stops"] += bool(ordinary[1])
    called = {to: {own for (_, own), whole in checker.same.items() if whole == to}
              for to in checker.destinations()}  # fmt: skip
    for to, names in called.items():
        asked = checker.ask(to)
        free = places - set(asked.nodes)
        if not free:
            tally["destinations for which every node is listed"] += 1
            continue
        reached = any(s[0] in names for step in ordinary[0] for s in step)
        tally["lists tried"] += 1
        tally["lists tried at which something arrived"] += reached
        tally["lists tried that rest on an answer"] += bool(asked.answers)
        for k in range(1, OTHERS + 1):
            other = run(graphs, bodies(free, seed * 1000 + k, k > OTHERS - 2), inputs)
            tally["runs"] += 1
            tally["runs that stopped"] += bool(other[1])
            tally["runs that changed what was sent somewhere"] += other[0] != ordinary[0]
            # What says that something could have been found: the same comparison, elsewhere.
            tally["runs that differ at another destination as the claim rules out here"] += any(
                differ(ordinary, other, n) for d, n in called.items() if d != to)  # fmt: skip
            went = not (ordinary[1] or other[1])
            tally["runs in which neither stopped"] += went
            tally["runs in which neither stopped and something arrived"] += went and reached
            if differ(ordinary, other, names):
                tally["runs that differ"] += 1
                found.append({"seed": seed, "other": k, "destination": list(to)})
                if first:
                    return found
                break
    return found


# ── With one question left out ───────────────────────────────────────


def _quiet(*starts: str) -> Callable:
    whole = deciding._Asking.decides

    def decides(self: Any, at: tuple, what: str) -> None:
        if not what.startswith(starts):
            whole(self, at, what)

    return decides


def _unasked(self: Any, at: tuple, role: str | None, answer: cl.Path) -> bool:
    """`answered`, but for asking what the question is made of."""
    with mock.patch.object(deciding._Asking, "source", lambda *_: None):
        return _ANSWERED(self, at, role, answer)


_ANSWERED = deciding._Asking.answered
_HOLDS = contracts.holds
_NOTHING = {"new": lambda *_, **__: None}
# What is left out: where it is, and what stands in its place. The first is no question, and must
# change nothing.
LEFT_OUT: dict[str, tuple[Any, str, Any]] = {
    "nothing (a control)": (deciding._Asking, "decides", _quiet("no such reason")),
    "who may have written to a store": (deciding._Asking, "_store", _NOTHING["new"]),
    "who may have acted on a service": (deciding._Asking, "_services", _NOTHING["new"]),
    "who may have posted a page": (deciding._Asking, "_pages", _NOTHING["new"]),
    "which way a fork goes": (deciding._Asking, "_branch", _NOTHING["new"]),
    "what a call is bound to": (deciding._Asking, "_bound", _NOTHING["new"]),
    "whether a node's own call comes before its question": (
        deciding._Asking, "may_change", lambda *_: False),
    "what a question is made of": (deciding._Asking, "answered", _unasked),
    "whether and how often a node calls": (deciding._Asking, "decides", _quiet("whether and how")),
    "what a node calls with": (deciding._Asking, "decides", _quiet(*(
        f"the `{a}` of" for a in ("event", "key", "value", "url", "text", "recipient", "subject",
                                  "content")))),
    "in which order a node calls": (deciding._Asking, "decides", _quiet("the order of")),
    "what a node returns that nothing fixes": (deciding._Asking, "decides", _quiet("`", "its")),
    "the runtime: to blank what a node is not given": (graphs_, "_given", _NOTHING["new"]),
    "the runtime: to compare a value with what was answered": (
        contracts, "holds", lambda line, sides: bool(line.answer) or _HOLDS(line, sides)),
    "the runtime: to hold an output to its type": (Records, "held", lambda _, value, __: value),
}  # fmt: skip


@contextmanager
def without(question: str | None) -> Iterator[None]:
    if question is None:
        yield
        return
    where, name, instead = LEFT_OUT[question]
    with mock.patch.object(where, name, instead):
        yield


def part(job: tuple[str | None, int, int]) -> tuple[Counter, list[dict]]:
    question, a, b = job
    tally: Counter = Counter()
    found = []
    with without(question):
        for seed in range(a, b):
            found += trial(seed, tally)
    return tally, found


def noticed(question: str, seeds: int) -> dict:
    """With one question left out, the first graphs that show it, up to `ENOUGH` of them."""
    tally: Counter = Counter()
    found: list[dict] = []
    with without(question):
        for seed in range(seeds):
            found += trial(seed, tally, first=True)
            if len(found) >= ENOUGH:
                break
    return {"graphs tried": tally["graphs that are valid"], "runs": tally["runs"],
            "graphs that show it": len(found), "which": found}  # fmt: skip


def _worker() -> None:
    """Each graph is validated once, by `trial`, and not again at every run of it. A line of a
    contract is parsed once."""
    lower_priority(background=False)
    graphs_.validate_graph_dict = lambda *_, **__: []  # type: ignore[assignment]
    runtime._check_composition = lambda *_, **__: None  # type: ignore[assignment]
    cl.parse = cache(cl.parse)


def measure(seeds: int, seeds_left_out: int, at_once: int = AT_ONCE) -> dict:
    jobs = [(None, a, min(a + PART, seeds)) for a in range(0, seeds, PART)]
    whole: Counter = Counter()
    differences: list[dict] = []
    began = time.time()
    with ProcessPoolExecutor(at_once, initializer=_worker) as pool:
        out = {q: pool.submit(noticed, q, seeds_left_out) for q in LEFT_OUT}
        for n, (tally, hits) in enumerate(pool.map(part, jobs), 1):
            whole += tally
            differences += hits
            if n % 10 == 0 or n == len(jobs):
                far = f"{n}/{len(jobs)} parts, {time.time() - began:.0f}s:"
                print(far, whole["runs"], "runs,", len(differences), "differ", flush=True)
        left_out = {q: x.result() for q, x in out.items()}
    return {"seeds": seeds, "seeds with a question left out, at most": seeds_left_out,
            "as built": dict(sorted(whole.items())), "differences": differences,
            "left out": left_out}  # fmt: skip


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("what", choices=["run"])
    p.add_argument("--seeds", type=int, default=SEEDS)
    p.add_argument("--left-out", type=int, default=SEEDS_LEFT_OUT)
    p.add_argument("--to", type=Path, default=RECORD)
    a = p.parse_args()
    made = measure(a.seeds, a.left_out)
    a.to.write_text(json.dumps(made, indent=1) + "\n")
    for q, x in made["left out"].items():
        print(x["graphs that show it"], "of", x["graphs tried"], "graphs, without:", q)
    print(json.dumps(made["as built"], indent=1))


if __name__ == "__main__":
    main()
