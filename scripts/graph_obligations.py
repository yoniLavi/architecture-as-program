"""What a graph that states `obligations` is held to. Stdlib-only; run by the validator.

A graph opts in by carrying the block (graphs/schema.json). It is then refused if

- a contract names a field that its records do not have (`graphs/records/records.json`), or
  holds one to a literal or a text that can never fit it;
- a node needs what the contracts before it do not imply;
- a node takes a value from outside and emits an output that is not marked `Untrusted<_>`;
- a property it states does not hold of its wiring.

**What each says, and does not.** `after` says that a node runs only once a port has delivered
a value: not that the value is right, nor that a model behind the port judged well.
A need that is implied rests on the contracts before it: each of them is kept by a proof or by
a check in the run, and `poc/obligations.py` reports which. The rule on
what comes from outside knows one kind of capability that fetches, and the inputs the graph
declares. A store or a database whose contents an outsider wrote is not known to it.

These are checks of the graph, tested against runs. The checks themselves are not proved.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

import contract_composition as cc
import contract_language as cl
import outward_calls as oc
from type_parser import (
    ParseError,
    TApp,
    TName,
    TSum,
    Type,
    is_untrusted,
    parse_type,
    sum_roles,
    sum_variant_type,
    unparse,
)

RECORDS_PATH = Path(__file__).resolve().parents[1] / "graphs" / "records" / "records.json"

# Capability kinds that bring a value in from the network.
FETCHES = frozenset({"HTTPClient"})

# What each refusal says of itself, so that a test can pin the check that made it.
FIELD, OUTSIDE, AFTER, GUARANTEED = (
    "does not fit the fields it names",
    "takes a value from outside",
    "can run without",
    "is not guaranteed",
)


@dataclass(frozen=True)
class Shapes:
    records: dict[str, dict[str, str]] = field(default_factory=dict)
    enums: dict[str, list[str]] = field(default_factory=dict)
    # A table of texts: the enum it is of, and the words for each of its values (D2).
    text_of: dict[str, str] = field(default_factory=dict)
    texts: dict[str, dict[str, str]] = field(default_factory=dict)


def load_shapes(path: Path = RECORDS_PATH) -> Shapes:
    return shapes_of(json.loads(path.read_text())) if path.exists() else Shapes()


def shapes_of(data: dict) -> Shapes:
    tables = {name: dict(rows) for name, rows in data.get("texts", {}).items()}
    of = {name: rows.pop("of", "") for name, rows in tables.items()}
    return Shapes(data["records"], data["enums"], of, tables)


def table_errors(shapes: Shapes) -> list[str]:
    """Each table of texts that does not word every value of its enum, and no other."""
    errors = []
    for name, rows in shapes.texts.items():
        of = shapes.text_of[name]
        if of not in shapes.enums:
            errors.append(f"the table of texts {name!r} is of {of!r}, which is no enum")
            continue
        values = shapes.enums[of]
        if gone := [v for v in values if v not in rows]:
            errors.append(f"the table of texts {name!r} has no words for {', '.join(gone)}")
        if more := [v for v in rows if v not in values]:
            errors.append(f"the table of texts {name!r} words {', '.join(more)}, no value of {of}")
        if any(not isinstance(v, str) for v in rows.values()):
            errors.append(f"the table of texts {name!r} holds something other than text")
    return errors


# ── The fields a contract names ──────────────────────────────────────

_PLAIN = frozenset({"String", "Int", "Bool"})


def _list_of(t: Type) -> Type | None:
    return t.args[0] if isinstance(t, TApp) and t.head == "List" and len(t.args) == 1 else None


def field_type(t: Type, path: tuple[str, ...], shapes: Shapes) -> Type | str:
    """The type at `path` below `t`, or why there is none."""
    for i, name in enumerate(path):
        at = ".".join(path[:i]) or "the value"
        if isinstance(t, TApp) and t.head == "Untrusted" and len(t.args) == 1:
            if name != "value":
                return f"{at} is {unparse(t)}, whose one field is `value`"
            t = t.args[0]
        elif isinstance(t, TName) and t.name in shapes.records:
            fields = shapes.records[t.name]
            if name not in fields:
                return f"{t.name} has no `{name}` (it has {', '.join(fields) or 'no fields'})"
            t = parse_type(fields[name])
        elif isinstance(t, TName) and t.name not in _PLAIN and t.name not in shapes.enums:
            return f"the record {t.name} has no shape in graphs/records/records.json"
        else:
            return f"{at} is {unparse(t)}, which has no fields"
    return t


class _Checker:
    """One contract line against the types its paths have. An unguarded `out` is every variant,
    so a path must resolve on each."""

    def __init__(self, line: cl.Line, node: dict, caps: list[str], shapes: Shapes) -> None:
        self.shapes = shapes
        self.errors: list[str] = []
        self.inputs = [parse_type(i) for i in node["inputs"] if i not in caps]
        self.grants = [i for i in node["inputs"] if i in caps]
        out = parse_type(node["output"])
        variants: dict[str | None, Type] = {None: out}
        if isinstance(out, TSum):
            named = {r: sum_variant_type(out, r) for r in sum_roles(out)}
            variants = {r: t for r, t in named.items() if t is not None}
        self.outputs = [t for r, t in variants.items() if line.guard in (None, r)]
        # What `it` may be: values of a type, or a call with named arguments.
        self.element: list[Type] = []
        self.call: dict[str, oc.Argument] | None = None
        if isinstance(line.each, cl.Path):
            self.element = self.lists(line.each)
        elif line.each is not None:
            made = oc.named(line.each, [i for i in node["inputs"] if i in caps])
            args = {} if isinstance(made, str) else made[0][2]  # a wrong name is refused before
            if line.each.argument is None:
                self.call = args
            elif line.each.argument in args:
                t = parse_type(args[line.each.argument].type)
                if (inner := _list_of(t)) is None:
                    self.errors.append(f"`{line.each}` is {unparse(t)}, not a list")
                else:
                    self.element = [inner]
        self.atom(line.atom)

    def types(self, path: cl.Path, *, text: bool = False) -> list[Type]:
        """The types a path may have. A `text` may not be one that can be absent."""
        if path.root == "it" and self.call is not None:
            if len(path.rest) != 1 or path.rest[0] not in self.call:
                has = ", ".join(self.call)
                self.errors.append(f"`{path}` is no argument of the call (it has {has})")
                return []
            arg = self.call[path.rest[0]]
            if text and arg.optional:
                self.errors.append(f"`{path}` may be left out, so it is no text to join")
            return [parse_type(arg.type)]
        if path.root == "got":
            call = oc.answering(path, self.grants)
            if isinstance(call, str):
                return []  # refused before
            shapes = Shapes(
                self.shapes.enums, {**oc.ANSWER_RECORDS, **self.shapes.records},
                self.shapes.texts, self.shapes.text_of,
            )  # fmt: skip
            found = field_type(parse_type(call.type), path.answered[2], shapes)  # type: ignore[index]
            if isinstance(found, str):
                self.errors.append(found)
            return [] if isinstance(found, str) else [found]
        if path.input is None:
            bases = self.element if path.root == "it" else self.outputs
        elif path.input < len(self.inputs):
            bases = [self.inputs[path.input]]
        else:
            return []  # an input the node lacks is refused before
        found = [field_type(t, path.rest, self.shapes) for t in bases]
        self.errors += [f for f in found if isinstance(f, str)]
        return [f for f in found if not isinstance(f, str)]

    def lists(self, path: cl.Path) -> list[Type]:
        inner = []
        for t in self.types(path):
            if (of := _list_of(t)) is None:
                self.errors.append(f"`{path}` is {unparse(t)}, not a list")
            else:
                inner.append(of)
        return inner

    def atom(self, a: cl.Atom) -> None:
        if isinstance(a, cl.Length):
            for t in self.types(a.of) if isinstance(a.of, cl.Path) else []:
                if _list_of(t) is None and t != TName("String"):
                    self.errors.append(f"`{a.of}` is {unparse(t)}, which has no length")
        elif isinstance(a, cl.Among):
            self.types(a.path), self.lists(a.pool)
        elif isinstance(a, cl.Equal):
            left = self.types(a.left)
            if isinstance(a.right, cl.Path):
                self.types(a.right)
                return
            for t in left:
                if t != TName("String"):
                    self.errors.append(f"`{a.left}` is {unparse(t)}, and is held to a text")
            for part in a.right.parts:
                self.hole(part)
        else:
            values = a.values if isinstance(a, cl.Member) else (a.value,)
            order = isinstance(a, cl.Compare) and a.op not in ("==", "!=")
            for t in self.types(a.path):
                for v in values:
                    if (why := _misfit(t, v, order, self.shapes)) is not None:
                        self.errors.append(f"`{a.path}` is {unparse(t)}, {why}")

    def hole(self, part: str | cl.Path | cl.Lookup) -> None:
        if isinstance(part, str):
            return
        if isinstance(part, cl.Path):
            for t in self.types(part, text=True):
                if t != TName("String"):
                    self.errors.append(
                        f"the hole `{{{part}}}` is {unparse(t)}, and only a String may stand in a "
                        f"text; the words for an enum are a table's, `{{Table({part})}}`"
                    )
            return
        of = self.shapes.text_of.get(part.table)
        if of is None:
            have = ", ".join(sorted(self.shapes.text_of)) or "none"
            self.errors.append(f"there is no table of texts `{part.table}` (there are: {have})")
            return
        for t in self.types(part.path, text=True):
            if t != TName(of):
                self.errors.append(
                    f"the table `{part.table}` is of {of}, and `{part.path}` is {unparse(t)}"
                )


def _misfit(t: Type, value: object, order: bool, shapes: Shapes) -> str | None:
    """Why a literal is no value of a type, or cannot be ordered against one."""
    name = t.name if isinstance(t, TName) else ""
    if name in shapes.enums:
        if value not in shapes.enums[name]:
            return f"which has no value {value!r} (it has {', '.join(shapes.enums[name])})"
        return "whose values have no order" if order else None
    if name == "Bool":
        if not isinstance(value, bool):
            return f"which is never {value!r}"
        return "whose values have no order" if order else None
    if name in ("Int", "Number"):
        fits = isinstance(value, int) and not isinstance(value, bool)
        return None if fits else f"which is never {value!r}"
    if name == "String":
        return None if isinstance(value, str) else f"which is never {value!r}"
    return "which is no plain value to compare with a literal"


def missing_fields(graph: dict, node: dict, shapes: Shapes) -> list[str]:
    """Every path that names nothing, and every literal or text that cannot fit its field."""
    return [
        f"node {node['name']!r}: `{kind}` line {text!r} {FIELD}: {why}"
        for kind in ("requires", "ensures")
        for text in node.get(kind) or []
        for why in dict.fromkeys(
            _Checker(cl.parse(text), node, graph["capabilities"], shapes).errors
        )
    ]


# ── What a node does not say of what it sends ────────────────────────


def _settles(a: cl.Atom) -> bool:
    """Whether an atom says what a value is, or one of what: not only how long or how large."""
    return isinstance(a, cl.Equal | cl.Among | cl.Member) or (
        isinstance(a, cl.Compare) and a.op == "=="
    )


def _settles_path(line: cl.Line, path: cl.Path) -> bool:
    """Whether a line on every outcome ties `out.x`, or a value it is in, to something else."""
    if line.guard is not None or line.each is not None or not _settles(line.atom):
        return False
    mine = [p for p in line.paths if p.root == "out"]
    return len(mine) == 1 and path.rest[: len(mine[0].rest)] == mine[0].rest


def unsaid(graph: dict, node: dict) -> list[str]:
    """What no contract line of a node settles of the calls it makes outside: whether their
    number is bounded, and what each argument is. A bound on an argument's length, or an order,
    leaves it to the body, and so does a text made from an output nothing else settles. A gap
    is allowed, and is reported (D1)."""
    grants = [i for i in node["inputs"] if i in graph["capabilities"]]
    can = oc.of(grants)
    lines = [cl.parse(s) for s in node.get("ensures") or []]
    gaps = []

    def among(calls: cl.Calls | None, kind: str, op: str) -> bool:
        return (
            calls is not None
            and calls.side == "sent"
            and calls.kind in (None, kind)
            and calls.operation in (None, op)
        )

    def when(speaking: list[cl.Line], what: str) -> None:
        """A line under a guard speaks of one outcome only."""
        roles = sum_roles(parse_type(node["output"]))
        if any(x.guard is None for x in speaking):
            return
        silent = [r for r in roles if r not in {x.guard for x in speaking}]
        if not speaking:
            gaps.append(what)
        elif silent:
            gaps.append(f"{what}, when out is {' or '.join(silent)}")

    for kind, op, args in can:
        call = op if sum(o == op for _, o, _ in can) == 1 else f"{kind}.{op}"
        bounds = [
            x
            for x in lines
            if isinstance(x.atom, cl.Length)
            and isinstance(x.atom.of, cl.Calls)
            and x.atom.op in ("==", "<", "<=")
            and among(x.atom.of, kind, op)
        ]
        when(bounds, f"how many times it may `{call}`")
        for arg in args:
            said = [
                x
                for x in lines
                if isinstance(x.each, cl.Calls)
                and among(x.each, kind, op)
                and _settles(x.atom)
                and (
                    x.each.argument == arg
                    or (x.each.argument is None and cl.Path("it", (arg,)) in x.paths)
                )
            ]
            when(said, f"the `{arg}` of each `{call}`")
            free = {
                str(p)
                for x in said
                for p in x.paths
                if p.root == "out" and not any(_settles_path(y, p) for y in lines)
            }
            gaps.extend(
                f"`{p}`, which the body chooses and puts in the `{arg}` of each `{call}`"
                for p in sorted(free)
            )
    kinds = [oc.granted(g)[0] for g in grants if oc.granted(g)[1]]
    for kind in sorted({k for k in kinds if kinds.count(k) > 1}):
        which = " or ".join(g for g in grants if oc.granted(g)[0] == kind)
        gaps.append(f"which grant a call goes by: {which}")
    return gaps


# ── What comes from outside ──────────────────────────────────────────


def _head(src: str) -> str | None:
    try:
        t = parse_type(src)
    except ParseError:
        return None
    return t.head if isinstance(t, TApp) else t.name if isinstance(t, TName) else None


def outside(graph: dict) -> list[str]:
    declared = graph["obligations"]["outside"]
    data = [p for p in graph["parameters"] if p not in graph["capabilities"]]
    errors = []
    if set(declared) != set(data):
        errors.append(
            f"`obligations.outside` must say of each data input whether it is from outside: "
            f"the graph takes {sorted(data)}, the block names {sorted(declared)}"
        )
    fed = {(e["to"], e.get("to_input", 0)) for e in graph["data_edges"]}
    for node in graph["nodes"]:
        why = [i for i in node["inputs"] if i in graph["capabilities"] and _head(i) in FETCHES]
        # An input that is already marked is the lattice's to follow.
        why += [
            i
            for at, i in enumerate(cc.data_inputs(graph, node))
            if (node["name"], at) not in fed
            and declared.get(i, False)
            and not is_untrusted(parse_type(i))
        ]
        clean = [
            role or "the output"
            for role, t in cc.roles(node["output"]).items()
            if not is_untrusted(parse_type(t))
        ]
        if why and clean:
            errors.append(
                f"node {node['name']!r} {OUTSIDE} ({', '.join(why)}) and declares "
                f"{', '.join(clean)} clean; every variant must be `Untrusted<_>`"
            )
    return errors


# ── Properties of the wiring ─────────────────────────────────────────


def runs_after(graph: dict, port: str) -> set[str]:
    """The nodes that run only once `port` (`Node` or `Node.role`) has delivered.

    A node waits for each of its data positions, so one position is enough. Exclusive edges
    may share a position and any one of them can deliver, so there every edge must come
    from the port or from a node already known to be after it. A position that no edge feeds
    is a graph input, and shows nothing."""
    source, _, role = port.partition(".")

    def through(e: dict, after: set[str]) -> bool:
        node, _, variant = e["from"].partition(".")
        return node in after or (node == source and role in ("", variant))

    after: set[str] = set()
    while True:
        more = set()
        for node in graph["nodes"]:
            positions: dict[int, list[dict]] = {}
            for e in graph["data_edges"]:
                if e["to"] == node["name"]:
                    positions.setdefault(e.get("to_input", 0), []).append(e)
            if any(all(through(e, after) for e in edges) for edges in positions.values()):
                more.add(node["name"])
        if more <= after:
            return after
        after |= more


def _way_round(graph: dict, port: str, node: str) -> str:
    """One path to `node` that never passes the port, for the message."""
    after = runs_after(graph, port)
    source, _, role = port.partition(".")
    path = [node]
    while True:
        feeding = [
            e["from"]
            for e in graph["data_edges"]
            if e["to"] == path[0].split(".")[0]
            and e["from"].split(".")[0] not in after
            and not (
                e["from"].split(".")[0] == source and role in ("", e["from"].partition(".")[2])
            )
            and e["from"].split(".")[0] not in {p.split(".")[0] for p in path}
        ]
        if not feeding:
            return " → ".join(path)
        path.insert(0, feeding[0])


def properties(graph: dict) -> list[str]:
    by_name = {n["name"]: n for n in graph["nodes"]}
    errors = []
    for p in graph["obligations"].get("properties", []):
        node = p["node"]
        if node not in by_name:
            errors.append(f"a property names {node!r}, which is no node of the graph")
            continue
        source, _, role = p["after"].partition(".")
        ports = cc.roles(by_name[source]["output"]) if source in by_name else {}
        if source not in by_name or (role and role not in ports):
            errors.append(f"a property names {p['after']!r}, which is no port of the graph")
        elif node not in runs_after(graph, p["after"]):
            errors.append(
                f"node {node!r} {AFTER} {p['after']!r}: {_way_round(graph, p['after'], node)}"
            )
    return errors


def unmet(findings: list[cc.Finding]) -> list[str]:
    """Each need that an edge brings a value to, and that the contracts before it do not imply
    (D4). A need with no edge, or between two inputs, is listed as open and held in the run."""
    return [
        f"{f.contract!r} {GUARANTEED} at {f.node!r} on the edge from {f.source!r}: {f.verdict}"
        f"{f' ({f.why})' if f.why else ''}"
        for f in findings
        if f.source is not None and f.verdict in (cc.OPEN, cc.UNDECIDED)
    ]


def check(graph: dict, findings: list[cc.Finding], shapes: Shapes) -> list[str]:
    """Every obligation the graph states and breaks. `findings` is the comparison of its
    contracts. Empty for a graph that states none."""
    if "obligations" not in graph:
        return []
    fields = [e for n in graph["nodes"] for e in missing_fields(graph, n, shapes)]
    return [*fields, *outside(graph), *properties(graph), *unmet(findings)]
