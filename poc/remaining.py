"""Code that returns only what its contract leaves open (say-which-code-to-read, D10).

    plan = plan_of(graph, node, shapes)       # None where the contract settles nothing
    plan.world()                              # the WIT a component for it is written against
    plan.gate(component)                      # what it returns or imports beyond that
    impl = plan.body(component)               # linked, or `Excess` before anything runs

A body returns `Left`: the fields that are left, and the variant where the code picks it. The
runtime makes the output of those and the contract, checks it, and then makes the calls that the
contract states. Nothing here decides a value: each comes from a line of the graph, through the
evaluator that will hold the output to that line."""

from __future__ import annotations

import json
import re
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import remaining_type as rt
from graph_obligations import Shapes
from type_parser import TApp, TName, Type, parse_type, sum_variant_type, unparse

from . import contracts
from .crossing import PLAIN, BoundaryError, Records, bindings
from .sandbox import host
from .sandbox import interfaces as wit
from .values import Variant


class Excess(ValueError):
    """Code that returns or imports something other than what its contract leaves to it."""


class Unsayable(ValueError):
    """A remaining type that has no WIT."""


@dataclass(frozen=True)
class Left:
    """What a body returns under a remaining type. Fields are named by their path in the output,
    `query.intent`; `role` is given where the output has variants that the code has a say in."""

    fields: Mapping[str, Any] = field(default_factory=dict)
    role: str | None = None


def plan_of(graph: Mapping[str, Any], node: Mapping[str, Any], shapes: Shapes) -> Plan | None:
    found = rt.of(dict(graph), dict(node), shapes)
    settles = any(found.fixed.values()) or found.route or any((found.calls or {}).values())
    grants = [i for i in node["inputs"] if i in graph["capabilities"]]
    if not settles and list(found.grants) == grants:
        return None
    return Plan(node, found, Records(shapes), tuple(grants))


def default_of(
    graph: Mapping[str, Any], node: Mapping[str, Any], shapes: Shapes
) -> tuple[Plan | None, str]:
    """The output that a node states for when its time is spent, or why it cannot be used: it is
    not whole, or it breaks the node's own contract whatever the input."""
    found, errors = rt.default_of(dict(graph), dict(node), shapes)
    if found is None:
        return None, "; ".join(errors)
    [(role, fixed)] = found.fixed.items()
    known = {f: s.value for f, s in fixed.items() if isinstance(s, rt.Literal)}
    sides = contracts.Sides((), out=_nested(known), variant=role)
    for line in contracts.parse_all(node.get("ensures"), what="ensures"):
        if line.guard not in (None, role) or line.calls or line.each or not line.paths:
            continue
        judged = all(p.root == "out" and p.rest in known for p in line.paths)
        if judged and not contracts.holds(line, sides):
            return None, f"breaks the node's own promise, {line.source!r}"
    grants = tuple(i for i in node["inputs"] if i in graph["capabilities"])
    return Plan(node, found, Records(shapes), grants), ""


@dataclass(frozen=True)
class Plan:
    node: Mapping[str, Any]
    remaining: rt.Remaining
    records: Records
    held: tuple[str, ...]  # what the `with` clause grants

    @property
    def name(self) -> str:
        return self.node["name"]

    @property
    def nothing(self) -> bool:
        return self.remaining.nothing

    @property
    def output(self) -> Type:
        return parse_type(self.node["output"])

    @property
    def kept(self) -> dict[str, str]:
        """Each grant that the code still holds, and as what."""
        if self.remaining.calls is None:
            return {g: g for g in self.held}
        if self.nothing:
            return {}
        return {g: k for g in self.held if (k := rt.without_writing(g))}

    @property
    def roles(self) -> bool:
        """Whether the code names a variant: it picks one, or has fields to give for one."""
        left = self.remaining.left
        return self.remaining.chooses or (len(left) > 1 and any(left.values()))

    # ── The whole output ──

    def whole(self, inputs: tuple, left: Left) -> Any:
        """The output: what the code left, and the rest from the contract."""
        role = self._role(inputs, left)
        wanted = self.remaining.left[role]
        given = dict(left.fields)
        if set(given) != {".".join(f) for f in wanted}:
            raise Excess(
                f"{self.name} is to return {_listed('.'.join(f) for f in wanted)}, "
                f"and returned {_listed(given)}"
            )
        t = self.output if role is None else sum_variant_type(self.output, role)
        assert t is not None
        types = rt.leaves(t, self.records.shapes)
        values = {f: self.records.to_json(given[".".join(f)], types[f]) for f in wanted}
        for f, source in self.remaining.fixed[role].items():  # each after those it names
            sides = contracts.Sides(inputs, out=_nested(values))
            values[f] = self.records.to_json(self._worth(source, sides, types[f]), types[f])
        made = self.records.from_json(self._built(t, (), values), t)
        return made if role is None else Variant(role, made)

    def _role(self, inputs: tuple, left: Left) -> str | None:
        """The variant: the contract's where it follows from the input, else the code's."""
        among = list(self.remaining.left)
        if len(among) == 1:
            if left.role is not None:
                raise Excess(f"{self.name} has one form of output, and returned {left.role!r}")
            return among[0]
        role = left.role
        if self.roles and role not in among:
            raise Excess(f"{self.name} returned {role!r}, which is none of {_listed(among)}")
        if (route := self.remaining.route) is None:
            return role
        value = self._worth(route.by, contracts.Sides(inputs), None)
        stated = [r for r, admits in route.admits.items() if value in admits]
        if len(stated) != 1:
            raise BoundaryError(f"no form of {self.name}'s output is stated for {value!r}")
        if role not in (None, stated[0]):
            raise Excess(f"{self.name} returned {role!r}, where its contract says {stated[0]!r}")
        return stated[0]

    def _worth(self, source: rt.Source, sides: contracts.Sides, t: Type | None) -> Any:
        if isinstance(source, rt.Literal):
            return source.value
        if isinstance(source, rt.Empty):
            return "" if t == TName("String") else ()
        try:
            return contracts.worth(source, sides)
        except LookupError as e:
            raise BoundaryError(f"{self.name}: {e}") from e

    def _built(self, t: Type, at: rt.Fields, values: Mapping[rt.Fields, Any]) -> Any:
        if at in values:
            return values[at]
        if isinstance(t, TApp) and t.head == "Untrusted":
            return self._built(t.args[0], (*at, "value"), values)
        assert isinstance(t, TName)
        shape = self.records.shapes.records[t.name]
        return {f: self._built(parse_type(s), (*at, f), values) for f, s in shape.items()}

    # ── The calls ──

    def calls(self, inputs: tuple, output: Any) -> list[tuple[str, str, dict[str, Any]]]:
        """Each call the contract states for this output: by which grant, which, and with what."""
        role = output.role if isinstance(output, Variant) else None
        out = output.value if isinstance(output, Variant) else output
        sides = contracts.Sides(inputs, out=out, variant=role)
        return [
            (c.grant, c.operation, {a: self._worth(s, sides, None) for a, s in c.args.items()})
            for c in (self.remaining.calls or {}).get(role, ())
        ]

    # ── A component's interface ──

    def _returned(self) -> _Wit:
        w = _Wit(self.records.shapes)
        if not self.roles:
            [only] = [x for x in self.remaining.left.values() if x] or [{}]
            w.result = w.fields("remaining", only)
        else:
            cases = {r: w.fields(f"left-{_kebab(r)}", x) for r, x in self.remaining.left.items()}
            w.result = w.variant("remaining", cases)
        return w

    def interfaces(self) -> list[str]:
        return sorted({wit.interface_for(k) for k in self.kept.values()})

    def world(self) -> str:
        w = self._returned()
        result = f"result<{w.result or '_'}, string>"
        lines = ["package gen:node;", "", "world node {"]
        lines += [f"  import {i};" for i in self.interfaces()]
        lines += [f"  {d}" for d in w.declared.values()]
        lines += [f"  export run: func(inputs: list<string>) -> {result};", "}", ""]
        return "\n".join(lines)

    def gate(self, component: Path) -> list[str]:
        """What a component returns or imports that its remaining type does not hold, read from
        the binary. Empty for one that fits."""
        exports, imports = host.interface_of(component)
        wanted = {"run": ((("list", "string"),), ("result", self._returned().shape, "string"))}
        found = [
            f"it exports `{n}` as {exports.get(n)}, not {wanted.get(n)}"
            for n in sorted({*exports, *wanted})
            if exports.get(n) != wanted.get(n)
        ]
        more = sorted(set(imports) - {wit.TYPES, *self.interfaces()})
        return found + [f"it imports {i}, which it is not to hold" for i in more]

    def body(self, component: Path) -> Callable[..., Left]:
        """The confined body, held to the gate first."""
        if faults := self.gate(component):
            raise Excess(f"{self.name}: {'; '.join(faults)}")
        host._COMPONENT_CACHE.pop(str(component), None)  # a path may be built to again
        host._compiled(component)
        caps = set(self.held)
        data = [parse_type(i) for i in self.node["inputs"] if i not in caps]
        interfaces = [wit.interface_for(k) for k in self.kept.values()]
        artifact = f"remaining_{self.name}"
        lift = self._returned()

        def run(*args: Any) -> Left:
            links = {i: bindings(i, h) for i, h in zip(interfaces, args[len(data) :], strict=True)}
            sent = [
                json.dumps(self.records.to_json(v, t), ensure_ascii=False)
                for v, t in zip(args[: len(data)], data, strict=True)
            ]
            with host.substituted({artifact: component}):
                got = host.Sandbox(artifact, links).call("run", sent)
            if isinstance(got, str):
                raise BoundaryError(f"{self.name} gave up: {got}")
            return self._lifted(got, lift)

        return run

    def _lifted(self, got: Any, w: _Wit) -> Left:
        """What wasmtime made of the typed value. It tags a variant only where the Python types of
        two cases are the same, and here a case is a record or nothing."""
        role, value = None, got
        if self.roles:
            if hasattr(got, "tag"):
                role, value = (
                    next(r for r in self.remaining.left if _kebab(r) == got.tag),
                    got.payload,
                )
            else:
                role = next(r for r, x in self.remaining.left.items() if bool(x) != (got is None))
        fields = self.remaining.left[role] if self.roles else next(
            (x for x in self.remaining.left.values() if x), {}
        )  # fmt: skip
        found = {}
        for f, t in fields.items():
            raw = w.lifted(getattr(value, _kebab(*f)), t)
            found[".".join(f)] = self.records.from_json(raw, t)
        return Left(found, role)


def _listed(names: Iterable[str]) -> str:
    return ", ".join(sorted(names)) or "nothing"


def _nested(values: Mapping[rt.Fields, Any]) -> Any:
    """The fields so far as the evaluator walks them. An output that is one plain value is it."""
    if () in values:
        return values[()]
    root: dict[str, Any] = {}
    for path, value in values.items():
        at = root
        for part in path[:-1]:
            at = at.setdefault(part, {})
        at[path[-1]] = value
    return root


# ── WIT ──────────────────────────────────────────────────────────────


def _kebab(*names: str) -> str:
    words = [w for n in names for w in re.split(r"[_\-]|(?<=[a-z0-9])(?=[A-Z])", n) if w]
    if not words:
        return "it"
    if not all(re.fullmatch(r"[A-Za-z][A-Za-z0-9]*", w) for w in words):
        raise Unsayable(f"{'.'.join(names)} has no name in WIT")
    return "-".join(words).lower()


@dataclass
class _Wit:
    """The declarations of one world, and beside each type its shape as read from a binary."""

    shapes: Shapes
    declared: dict[str, str] = field(default_factory=dict)
    result: str | None = None
    shape: Any = None
    _shape: dict[str, Any] = field(default_factory=dict)

    def _declare(self, name: str, text: str, shape: Any) -> str:
        if self.declared.setdefault(name, text) != text:
            raise Unsayable(f"two types would be called {name}")
        self._shape[f"%{name}"] = shape
        return f"%{name}"

    def _record(self, name: str, fields: Mapping[tuple[str, ...], Type]) -> str:
        named = {_kebab(*f): self.type(t) for f, t in fields.items()}
        if len(named) != len(fields):
            raise Unsayable(f"two fields of {name} would have one name")
        rows = ", ".join(f"%{n}: {t}" for n, t in named.items())
        shape = ("record", tuple((n, self._of(t)) for n, t in named.items()))
        return self._declare(name, f"record %{name} {{ {rows} }}", shape)

    def _of(self, t: str | None) -> Any:
        if t is not None and t.startswith("list<"):
            return ("list", self._of(t[5:-1]))
        return self._shape.get(t, t) if t else None

    def fields(self, name: str, fields: Mapping[tuple[str, ...], Type]) -> str | None:
        made = self._record(name, fields) if fields else None
        self.shape = self._of(made)
        return made

    def variant(self, name: str, cases: Mapping[str, str | None]) -> str:
        rows = ", ".join(f"%{_kebab(r)}" + (f"({t})" if t else "") for r, t in cases.items())
        self.shape = ("variant", tuple((_kebab(r), self._of(t)) for r, t in cases.items()))
        return self._declare(name, f"variant %{name} {{ {rows} }}", self.shape)

    def type(self, t: Type) -> str:
        if isinstance(t, TApp) and t.head == "Untrusted":
            return self.type(t.args[0])
        if isinstance(t, TApp) and t.head == "List":
            return f"list<{self.type(t.args[0])}>"
        if isinstance(t, TName) and t.name in PLAIN:
            return {"String": "string", "Int": "s64", "Bool": "bool"}[t.name]
        if isinstance(t, TName) and t.name in self.shapes.enums:
            named = tuple(_kebab(v) for v in self.shapes.enums[t.name])
            rows = ", ".join(f"%{n}" for n in named)
            name = _kebab(t.name)
            return self._declare(name, f"enum %{name} {{ {rows} }}", ("enum", named))
        if isinstance(t, TName) and self.shapes.records.get(t.name):
            shape = self.shapes.records[t.name]
            return self._record(_kebab(t.name), {(f,): parse_type(s) for f, s in shape.items()})
        raise Unsayable(f"{unparse(t)} has no shape to be returned in")

    def lifted(self, value: Any, t: Type) -> Any:
        """A typed value as the JSON that `Records` reads."""
        if isinstance(t, TApp) and t.head == "Untrusted":
            return self.lifted(value, t.args[0])
        if isinstance(t, TApp):
            return [self.lifted(v, t.args[0]) for v in value]
        assert isinstance(t, TName)
        if t.name in self.shapes.enums:
            return next(v for v in self.shapes.enums[t.name] if _kebab(v) == value)
        if t.name in self.shapes.records:
            return {
                f: self.lifted(getattr(value, _kebab(f)), parse_type(s))
                for f, s in self.shapes.records[t.name].items()
            }
        return value
