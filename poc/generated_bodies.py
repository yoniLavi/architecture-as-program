"""Bodies made by chance, to put in place of nodes that are said to decide nothing
(say-which-code-to-read, task 3.4).

Each runs the body it replaces, with its calls outside held back, and then alters what that body
would have returned and sent: a field, a way to go, an argument, a call left out, made twice or
added. It keeps an alteration if the node's contract still holds, so that most of them reach the
nodes after it, and now and then keeps one that breaks it.

Whether a contract holds is asked of the runtime's own check. Nothing here reads what the checker
of lists reads of a contract, or a fault there would hide itself.

Each begins with the body it replaces, so it stops wherever that one stops. What a body does that
goes on where the ordinary one would have stopped is therefore not tried here."""

from __future__ import annotations

import copy
import dataclasses
import json
import random
import re
from collections.abc import Callable
from pathlib import Path
from typing import Any

import contract_language as cl
import outward_calls as oc
from contract_composition import data_inputs
from graph_obligations import Shapes
from type_parser import TApp, TName, Type, parse_type, sum_roles, sum_variant_type

from . import contracts, values
from .crossing import Records, bindings
from .graph import load_shapes
from .nodes import REGISTRY
from .sandbox import host
from .sandbox import interfaces as wit
from .values import DeliveryConfirmation, Untrusted, Variant

READS = ("fetch", "get")  # what a page says is needed to go on, so these are not held back
TRIES = 14
WORDS = (
    "",
    "yes",
    "no",
    "A sentence from nobody.",
    "z" * 600,
    "2026-10-09",
    "https://example.org/x",
)


class _Held:
    """A handle whose outward calls are noted and not made. One that only asks is made, and what
    it was answered is noted too."""

    def __init__(self, handle: Any, grant: str, made: list, asked: list) -> None:
        self._handle, self._made, self._asked = handle, made, asked
        self._asks = {op: (kind, list(args)) for kind, op, args in oc.asked([grant])}
        self._ops = {op: list(args) for _, op, args in oc.of([grant]) if op not in READS}

    def __getattr__(self, name: str) -> Any:
        if name in self._asks:
            kind, declared = self._asks[name]

            def ask(*args: Any, **named: Any) -> Any:
                given = {**dict(zip(declared, args, strict=False)), **named}
                answer = getattr(self._handle, name)(*args, **named)
                self._asked.append(contracts.Call(kind, name, given, copy.deepcopy(answer)))
                return answer

            return ask
        if name not in self._ops:
            return getattr(self._handle, name)

        def call(*args: Any, **named: Any) -> Any:
            given = {**dict(zip(self._ops[name], args, strict=False)), **named}
            self._made.append([self._handle, name, given])
            return DeliveryConfirmation("", True) if name == "send" else None

        return call


def shaped(system: Any) -> Shapes:
    """The system's shapes, with those of the platform's records that no table gives, read from
    their classes."""
    shapes = copy.deepcopy(system.shapes or load_shapes())
    names = {w for g in system.graphs.values() for n in g["nodes"]
             for t in (*data_inputs(g, n), n["output"]) for w in re.findall(r"\w+", t)}  # fmt: skip
    plain = {"str": "String", "int": "Int", "bool": "Bool"}
    for name in sorted(names - set(shapes.records) - set(shapes.enums)):
        if dataclasses.is_dataclass(cls := getattr(values, name, None)) and cls is not Untrusted:
            shapes.records[name] = {
                f.name: plain.get(str(f.type), str(f.type))
                for f in dataclasses.fields(cls)
                if f.compare
            }
    return shapes


class Bodies:
    """The bodies of one system. `wild` is how often a body breaks its contract. If `confined`,
    what a body has settled on is done by a component, across the boundary of WebAssembly."""

    def __init__(self, system: Any, bodies: Any, shapes: Any, seed: int, wild: float = 0.01,
                 confined: bool = False) -> None:  # fmt: skip
        self.system, self.real, self.shapes = system, bodies, shapes
        self.records, self.wild = Records(shapes), wild
        self.rng = random.Random(seed)
        self.altered = self.crossed = 0
        self.confined = confined

    def replacing(self, places: Any) -> dict[str, dict[str, Callable[..., Any]]]:
        out = {g: dict(b) for g, b in self.real.items()}
        for g, n in places:
            out.setdefault(g, {})[n] = self.body(g, n)
        return out

    def body(self, g: str, name: str) -> Callable[..., Any]:
        graph = self.system.graphs[g]
        node = next(n for n in graph["nodes"] if n["name"] == name)
        whole = self.real.get(g, {}).get(name) or REGISTRY[name]
        types = [parse_type(t) for t in data_inputs(graph, node)]
        grants = [i for i in node["inputs"] if i in graph["capabilities"]]
        lines = tuple(map(cl.parse, node.get("ensures") or []))
        output = parse_type(node["output"])

        def run(*args: Any) -> Any:
            data, handles = args[: len(types)], args[len(types) :]
            made: list = []
            asked: list = []
            held = [_Held(h, c, made, asked) for h, c in zip(handles, grants, strict=True)]
            out = self.records.to_json(whole(*data, *held), output)
            seen = [self.records.to_json(v, t) for v, t in zip(data, types, strict=True)]
            chance = _Chance(
                self, [*seen, out], [(h, c) for h, c in zip(handles, grants, strict=True)]
            )

            def keeps(out: Any, calls: list) -> bool:
                value = self.records.from_json(out, output)
                kinds = {id(h): oc.granted(c)[0] for h, c in zip(handles, grants, strict=True)}
                sides = contracts.Sides(
                    data,
                    out=value.value if isinstance(value, Variant) else value,
                    sent=tuple(contracts.Call(kinds[id(h)], op, a) for h, op, a in calls),
                    variant=value.role if isinstance(value, Variant) else None,
                    asked=tuple(asked),
                )
                return all(contracts.holds(x, sides) for x in lines)

            free = self.rng.random() < self.wild
            for _ in range(TRIES):
                new, calls = copy.deepcopy(out), [[h, op, dict(a)] for h, op, a in made]
                for _ in range(self.rng.choice((1, 1, 2, 3))):
                    new, calls = chance.alter(new, output, calls)
                if (new, calls) != (out, made) and (free or keeps(new, calls)):
                    out, made = new, calls
                    self.altered += 1
            if self.confined and all(op in PUPPET for _, op, _ in made):
                self.crossed += 1
                return self.records.from_json(_told(made, out), output)
            for handle, op, a in made:
                getattr(handle, op)(*a.values())
            return self.records.from_json(out, output)

        return run


COMPONENT = Path(__file__).resolve().parent.parent / "tests" / "fixtures" / "puppet" / "node.wasm"
PUPPET = {"send": wit.RESPONSE_CHANNEL, "emit": wit.EVENT_EMITTER, "notify": wit.NOTIFIER,
          "put": wit.STATE_RW, "delete": wit.STATE_RW}  # fmt: skip


class _Nothing:
    def __getattr__(self, name: str) -> Any:
        def refused(*_: Any) -> None:
            raise AssertionError(f"`{name}` was not granted")

        return refused


def _told(made: list, out: Any) -> Any:
    """The calls made and the output given by a component that is told what to do. What it imports
    and its node was not granted is linked to nothing that acts."""
    links = {i: bindings(i, _Nothing()) for i in PUPPET.values()}
    links |= {PUPPET[op]: bindings(PUPPET[op], handle) for handle, op, _ in made}
    script = {"calls": [[op, *a.values()] for _, op, a in made], "out": out}
    with host.substituted({"puppet": COMPONENT}):
        got = host.Sandbox("puppet", links).call("run", [json.dumps(script)])
    assert got.tag == "ok", got.payload
    return json.loads(got.payload)


def standing_in(system: Any, bodies: Any, shapes: Any) -> dict[str, dict[str, Callable[..., Any]]]:
    """The system's bodies, with one for each node that has none here, so that every way through it
    can be taken: it calls each operation it may once, with a text it was given, and returns a
    value of its type."""
    out = {g: dict(b) for g, b in bodies.items()}
    records = Records(shapes)

    def plain(graph: dict, node: dict) -> Callable[..., Any]:
        types = [parse_type(t) for t in data_inputs(graph, node)]
        grants = [i for i in node["inputs"] if i in graph["capabilities"]]
        output = parse_type(node["output"])

        def run(*args: Any) -> Any:
            seen = [records.to_json(v, t) for v, t in zip(args[: len(types)], types, strict=True)]
            for handle, grant in zip(args[len(types) :], grants, strict=True):
                for _, op, given in oc.of([grant]):
                    getattr(handle, op)(*[(_texts(seen) or [""])[0] for _ in given])
            none = Bodies(system, {}, shapes, 0)
            return records.from_json(_Chance(none, seen, []).made(output, seen[0]), output)

        return run

    for g, graph in system.graphs.items():
        for node in graph["nodes"]:
            n = node["name"]
            if n not in system.graphs and n not in out.get(g, {}) and n not in REGISTRY:
                out.setdefault(g, {})[n] = plain(graph, node)
    return out


class _Chance:
    def __init__(self, of: Bodies, seen: list, grants: list) -> None:
        self.rng, self.shapes, self.grants = of.rng, of.shapes, grants
        self.words = [*WORDS, *_texts(seen)]
        self.seen = seen

    def alter(self, out: Any, t: Type, calls: list) -> tuple[Any, list]:
        can = [
            (h, op, args) for h, c in self.grants for _, op, args in oc.of([c]) if op not in READS
        ]
        if can and self.rng.random() < 0.5:
            return out, self.calls(calls, can)
        return self.value(out, t), calls

    def calls(self, calls: list, can: list) -> list:
        calls = list(calls)
        what = self.rng.choice(("other", "other", "drop", "again", "add"))
        if what == "add" or not calls:
            h, op, args = self.rng.choice(can)
            calls.insert(self.rng.randint(0, len(calls)), [h, op, {a: self.word() for a in args}])
            return calls
        i = self.rng.randrange(len(calls))
        if what == "drop":
            del calls[i]
        elif what == "again":
            calls.insert(i, copy.copy(calls[i]))
        else:
            h, op, args = calls[i]
            calls[i] = [h, op, {**args, self.rng.choice(list(args)): self.word()}]
        return calls

    def word(self) -> str:
        return self.rng.choice(self.words)

    def value(self, v: Any, t: Type) -> Any:
        """The value with one thing about it changed."""
        if roles := sum_roles(t):
            if self.rng.random() < 0.4:
                role = self.rng.choice(list(roles))
                return {"role": role, "value": self.made(sum_variant_type(t, role), v["value"])}
            return {**v, "value": self.value(v["value"], sum_variant_type(t, v["role"]))}
        if isinstance(t, TApp) and t.head == "Untrusted":
            return self.value(v, t.args[0])
        if isinstance(t, TApp) and t.head == "List":
            v = list(v)
            what = self.rng.choice(("drop", "again", "turn", "one", "add"))
            if what == "add" or not v:
                return [*v, self.made(t.args[0], v[0] if v else None)]
            i = self.rng.randrange(len(v))
            if what == "drop":
                return v[:i] + v[i + 1 :]
            if what == "again":
                return [*v[:i], v[i], *v[i:]]
            return v[::-1] if what == "turn" else [*v[:i], self.value(v[i], t.args[0]), *v[i + 1 :]]
        if isinstance(t, TName) and (shape := self.shapes.records.get(t.name)):
            if not shape:
                return v
            f = self.rng.choice(list(shape))
            return {**v, f: self.value(v[f], parse_type(shape[f]))}
        return self.plain(t.name)  # type: ignore[union-attr]

    def plain(self, name: str) -> Any:
        if name in self.shapes.enums:
            return self.rng.choice(self.shapes.enums[name])
        if name == "Bool":
            return self.rng.random() < 0.5
        return self.rng.choice((0, 1, 2, 5, 99)) if name == "Int" else self.word()

    def made(self, t: Type, like: Any, name: str = "") -> Any:
        """A value of a type. What it can take from what the node was given it mostly takes, by the
        name of the field, so that equalities have a chance to hold."""
        if isinstance(t, TApp) and t.head == "Untrusted":
            return self.made(t.args[0], like, name)
        if isinstance(t, TApp) and t.head == "List":
            return like if isinstance(like, list) else []
        if isinstance(t, TName) and (shape := self.shapes.records.get(t.name)):
            if isinstance(like, dict) and set(like) == set(shape) and name:
                return like
            return {f: self.made(parse_type(s), self.found(f, like), f) for f, s in shape.items()}
        plain = t.name  # type: ignore[union-attr]
        fits = {"Bool": bool, "Int": int}.get(plain, str)
        if type(like) is fits and like in self.shapes.enums.get(plain, [like]):
            return like
        return self.plain(plain)

    def found(self, f: str, like: Any) -> Any:
        for v in (like, *self.seen):
            v = v["value"] if isinstance(v, dict) and set(v) == {"role", "value"} else v
            if isinstance(v, dict) and f in v:
                return v[f]
        return next((v for v in self.seen if isinstance(v, dict)), None)


def _texts(v: Any) -> list[str]:
    if isinstance(v, str):
        return [v]
    return [x for w in (v.values() if isinstance(v, dict) else v if isinstance(v, list) else ())
            for x in _texts(w)]  # fmt: skip
