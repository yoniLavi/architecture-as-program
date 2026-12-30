"""Translated graphs run, with ordinary bodies and with bodies made by chance (task 2.3).

An ordinary body does what its node's contract says, and what the contract leaves open it makes
from all that the node was given and can read. So whatever a node could pass on, it does, and a
list that forgets a node shows. No workflow is run here, and no service is called: only the graph
that stands for it, in a world of empty stores."""

from __future__ import annotations

import hashlib
import json
import random
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from types import MappingProxyType
from typing import Any

import contract_language as cl
import deciding
from contract_composition import data_inputs
from graph_obligations import Shapes, shapes_of
from type_parser import parse_type, sum_roles

from .. import generated_bodies as gen
from ..change import run
from ..crossing import Records
from ..graph import assemble, reading
from ..handles import World
from ..hostile import apart
from ..llm import StubLLM
from ..runtime import ExecutionResult, execute
from .translate import Translated

NONE: Mapping = MappingProxyType({})
WAITS = "the run ended with a join still waiting"


@dataclass
class System:
    """What `generated_bodies` asks of a system."""

    graphs: dict[str, dict]
    records: dict
    shapes: Shapes


def runnable(t: Translated) -> System:
    return System({g["name"]: g for g in t.graphs}, t.records, shapes_of(t.records))


def _mark(*of: Any) -> str:
    return "m" + hashlib.sha256(json.dumps(of, sort_keys=True).encode()).hexdigest()[:10]


class Ordinary:
    def __init__(self, s: System, used: Mapping = NONE, answered: Mapping = NONE) -> None:
        """`used`, by a node: the fields of its inputs that its code is given, where the runtime
        holds back the others. `answered`: the nodes whose output is what a service answered, and
        what the question was made of."""
        self.system, self.shapes, self.records = s, s.shapes, Records(s.shapes)
        self.used, self.answered = used, answered

    def all(self) -> dict[str, dict[str, Callable[..., Any]]]:
        return {g: {n["name"]: self.body(graph, n) for n in graph["nodes"]}
                for g, graph in self.system.graphs.items()}  # fmt: skip

    def body(self, graph: dict, node: dict) -> Callable[..., Any]:
        types = [parse_type(t) for t in data_inputs(graph, node)]
        grants = [i for i in node["inputs"] if i in graph["capabilities"]]
        output, lines = parse_type(node["output"]), list(map(cl.parse, node["ensures"]))

        def go(*args: Any) -> Any:
            seen = [
                self.records.to_json(v, t) for v, t in zip(args[: len(types)], types, strict=True)
            ]
            stores = [(c, h) for c, h in zip(grants, args[len(types) :], strict=True)
                      if c.startswith("StateHandle")]  # fmt: skip
            at = (graph["name"], node["name"])
            fields = self.answered.get(at, self.used.get(at))
            given = (
                seen if fields is None else [[k, f, _get(seen[k], f)] for k, f in sorted(fields)]
            )
            known = _mark(node["name"], given, [h.get("k") for _, h in stores])
            sent = [x.atom for x in lines if isinstance(x.each, cl.Calls)]
            stated = [a for a in sent if getattr(a, "left", a.path if hasattr(a, "path") else None)]
            texts = [self.source(a, seen) for a in stated if self.speaks_of(a) == "value"]
            for c, h in stores:
                if "read-write" in c:
                    h.put("k", texts[0] if texts else known)
            roles = list(sum_roles(output) or [])
            if not roles:
                return self.records.from_json(self.made(lines, None, seen, known), output)
            fits = [r for r in roles if self.may(lines, r, seen)]
            # Mostly on: what may give nothing would else leave little to compare.
            role = fits[0] if len(fits) == 1 or int(known[1], 16) < 12 else fits[-1]
            value = self.made(lines, role, seen, known)
            return self.records.from_json({"role": role, "value": value}, output)

        return go

    @staticmethod
    def speaks_of(a: Any) -> str:
        return (a.left if isinstance(a, cl.Equal) else a.path).rest[-1]

    def source(self, a: Any, seen: list) -> Any:
        if isinstance(a, cl.Compare):
            return a.value
        if isinstance(a.right, cl.Text):
            return "".join(p if isinstance(p, str) else str(_at(seen, p)) for p in a.right.parts)
        return _at(seen, a.right)

    def may(self, lines: list, role: str, seen: list) -> bool:
        """Whether a way out agrees with what comes in, where it is tied to a value of it."""
        return all(
            _at(seen, cl.Path("in0", x.atom.path.rest)) == x.atom.value
            for x in lines
            if x.guard == role and isinstance(x.atom, cl.Compare)
        )

    def made(self, lines: list, role: str | None, seen: list, known: str) -> Any:
        out = self.open(parse_type("Item"), known)
        for x in lines:
            if x.each is not None or x.guard not in (None, role) or isinstance(x.atom, cl.Length):
                continue
            to = (x.atom.left if isinstance(x.atom, cl.Equal) else x.atom.path).rest
            if not to:
                out = json.loads(json.dumps(self.source(x.atom, seen)))
                continue
            at = out
            for f in to[:-1]:
                at = at[f]
            at[to[-1]] = self.source(x.atom, seen)
        return out

    def open(self, t: Any, known: str) -> Any:
        if t.name in self.shapes.records:
            return {f: self.open(parse_type(s), _mark(known, f))
                    for f, s in self.shapes.records[t.name].items()}  # fmt: skip
        return int(known[1], 16) % 2 == 0 if t.name == "Bool" else known


def _at(seen: list, p: cl.Path) -> Any:
    return _get(seen[p.input or 0], p.rest)


def _get(v: Any, path: Iterable[str]) -> Any:
    for f in path:
        v = v[f]
    return v


def go(s: System, bodies: Any, inputs: Iterable[tuple[str, Any]]) -> run.Done:
    """Inputs sent one after another, each to one trigger's graph, into one world."""
    world, model = World(), StubLLM()
    outside, returned, broke = [], [], []
    with reading(s.graphs, s.shapes):
        for i, (g, value) in enumerate(inputs):
            result = ExecutionResult()
            made = assemble(s.graphs[g], backend=model, world=world)
            try:
                execute(made, value, bodies=bodies, _result=result)
            except Exception as e:
                # A step that names an earlier one takes it as a second input, which waits for ever
                # if the way went elsewhere. All that could run has run by then: no stop.
                broke.append("" if WAITS in str(e) else f"{type(e).__name__}: {e}")
            else:
                broke.append("")
            returned.append(None)
            outside += run._outside(i, result.trace)
    return run.Done("", tuple(outside), tuple(returned), tuple(broke))


@dataclass
class Tried:
    differs: list[str]  # where what reached a destination was another
    runs: int = 0
    altered: int = 0
    stopped: int = 0
    reached: int = 0  # runs in which the ordinary bodies sent something there


class _Silent:
    """A store that is only read, to know what the answer is without asking twice."""

    def __init__(self, store: Any) -> None:
        self.get = store.get

    def put(self, *_: Any) -> None: ...


def _held(real: Any, made: Any, answered: Mapping) -> Any:
    """Bodies as they are, but that a node of an answer gives that answer. The runtime stops one
    that gives another, and a run that is stopped would show nothing of what comes after."""

    def hold(ours: Callable[..., Any], theirs: Callable[..., Any]) -> Callable[..., Any]:
        def go(*args: Any) -> Any:
            right = ours(*[_Silent(a) if hasattr(a, "put") else a for a in args])
            theirs(*args)
            return right

        return go

    out = {g: dict(of) for g, of in made.items()}
    for g, n in answered:
        if out[g][n] is not real[g][n]:
            out[g][n] = hold(real[g][n], out[g][n])
    return out


def tried(
    s: System,
    lists: dict,
    seeds: range,
    *,
    listed: bool = False,
    inputs: int = 5,
    used: Mapping = NONE,
    answered: Mapping = NONE,
) -> Tried:
    """For each destination, bodies made by chance in place of every node that is not on its list,
    or, if `listed`, of those that are."""
    ordinary, out = Ordinary(s, used, answered), Tried([])
    real = ordinary.all()
    places = {(g, n["name"]) for g, graph in s.graphs.items() for n in graph["nodes"]}
    item = parse_type("Item")
    for seed in seeds:
        rng = random.Random(seed)
        sent = [(rng.choice(sorted(s.graphs)), ordinary.records.from_json(
                    ordinary.open(item, _mark(seed, i)), item)) for i in range(inputs)]  # fmt: skip
        clean = go(s, real, sent)
        assert not any(clean.broke), clean.broke
        for to, on in lists.items():
            free = set(on) if listed else places - set(on)

            def mine(o: Any, to: tuple = to) -> bool:
                return (o.kind, o.target.split(" (")[0]) == to

            made = gen.Bodies(s, real, s.shapes, seed)
            other = go(s, _held(real, made.replacing(free), answered), sent)
            out.runs, out.altered = out.runs + 1, out.altered + made.altered
            out.stopped += any(other.broke)
            out.reached += any(mine(o) for o in clean.outside)
            if how := apart(clean, other, mine):
                out.differs.append(f"{to[1]}, seed {seed}: {how[:300]}")
    return out


def lists(s: System) -> dict[tuple[str, str], set[tuple[str, str]]]:
    checker = deciding.Checker(s.graphs, s.shapes)
    return {to: set(checker.ask(to).nodes) for to in checker.destinations()}
