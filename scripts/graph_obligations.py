"""What a graph that states `obligations` is held to. Stdlib-only; run by the validator.

A graph opts in by carrying the block (graphs/schema.json). It is then refused if

- a contract names a field that its records do not have (`graphs/records/records.json`);
- a node takes a value from outside and emits an output that is not marked `Untrusted<_>`;
- a property it states does not hold of its wiring.

**What each says, and does not.** `after` says that a node runs only once a port has delivered
a value: not that the value is right, nor that a model behind the port judged well.
`guaranteed` says that the contracts before a node imply its precondition: each of them is
kept by a proof or by a check in the run, and `poc/obligations.py` reports which. The rule on
what comes from outside knows one kind of capability that fetches, and the inputs the graph
declares. A store or a database whose contents an outsider wrote is not known to it.

These are checks of the graph, tested against runs. The checks themselves are not proved.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

import contract_composition as cc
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
    "names a field that is not there",
    "takes a value from outside",
    "can run without",
    "is not guaranteed",
)


@dataclass(frozen=True)
class Shapes:
    records: dict[str, dict[str, str]] = field(default_factory=dict)
    enums: dict[str, list[str]] = field(default_factory=dict)


def load_shapes(path: Path = RECORDS_PATH) -> Shapes:
    if not path.exists():
        return Shapes()
    data = json.loads(path.read_text())
    return Shapes(data["records"], data["enums"])


# ── The fields a contract names ──────────────────────────────────────

_PLAIN = frozenset({"String", "Int", "Bool"})
_SEG = r"[A-Za-z][A-Za-z0-9_]*"
_RE_EACH = re.compile(rf"^each\s+((?:out|sent)(?:\.{_SEG})*)\s*:\s*(.+)$", re.DOTALL)
_RE_WHEN = re.compile(rf"^when\s+out\s+is\s+({_SEG})\s*:\s*(.+)$", re.DOTALL)
_RE_ROOTED = re.compile(rf"^(?:out|sent|it|in(?:0|[1-9]\d*))(?:\.{_SEG})*$")
_RE_IT_IN = re.compile(rf"^it\s+in\s+(in(?:0|[1-9]\d*)(?:\.{_SEG})*)$")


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


@dataclass(frozen=True)
class _Sides:
    """The types a node's contract may read: each data input, and each output variant."""

    inputs: list[Type]
    outputs: dict[str | None, Type]


def _path_errors(kind: str, text: str, sides: _Sides, shapes: Shapes) -> list[str]:
    """Why each path that one contract line names does not resolve."""
    text = text.strip()
    outputs = sides.outputs
    if m := _RE_WHEN.match(text):
        text = m.group(2).strip()
        outputs = {r: t for r, t in outputs.items() if r == m.group(1)}
    element: list[Type] = []
    errors: list[str] = []

    def rooted(path: str) -> list[Type]:
        """The types a rooted path may have; an unguarded `out` is every variant."""
        root, *rest = path.split(".")
        if root == "sent":
            # The validator holds a write's argument names; what is inside one is not typed.
            if len(rest) > 1:
                errors.append(f"`{path}` looks inside an argument of a write")
            return []
        if root == "out":
            bases = list(outputs.values())
        elif root == "it":
            bases = element
        elif int(root[2:]) < len(sides.inputs):
            bases = [sides.inputs[int(root[2:])]]
        else:
            errors.append(f"the node has {len(sides.inputs)} data input(s), so no `{root}`")
            return []
        found = [field_type(t, tuple(rest), shapes) for t in bases]
        errors.extend(f for f in found if isinstance(f, str))
        return [f for f in found if not isinstance(f, str)]

    def lists(path: str) -> list[Type]:
        inner = []
        for t in rooted(path):
            if (of := _list_of(t)) is None:
                errors.append(f"`{path}` is {unparse(t)}, not a list")
            else:
                inner.append(of)
        return inner

    if m := _RE_EACH.match(text):
        element = lists(m.group(1))
        text = m.group(2).strip()
        if m := _RE_IT_IN.match(text):
            lists(m.group(1))
            return errors
        left, equals, right = (s.strip() for s in text.partition("=="))
        if equals and _RE_ROOTED.match(left) and _RE_ROOTED.match(right):
            rooted(left), rooted(right)
            return errors
        line = cc.parse(text)
        if isinstance(line.says, cc.Atom):  # its path starts at `it`
            _sized(line.says, rooted(".".join(line.says.path)), errors)
        return errors

    line = cc.parse(text)
    if isinstance(line.says, cc.Equal):
        for root, rest in (line.says.left, line.says.right):
            rooted(".".join((root, *rest)))
    elif isinstance(line.says, cc.Atom):
        path = ".".join(line.says.path)
        whole = line.says.kind == "len" and re.fullmatch(r"out|in\d+", path)
        if kind == "ensures":
            path = path if whole else f"out.{path}"
        elif len(sides.inputs) == 1 and not whole:
            path = f"in0.{path}"
        if not re.match(r"(?:out|in\d+)(?:\.|$)", path):
            errors.append(f"`{path}` names no input: with several, a path starts at `in0`, `in1`…")
        else:
            _sized(line.says, rooted(path), errors)
    return errors


def _sized(atom: cc.Atom, types: list[Type], errors: list[str]) -> None:
    """A length is asked of a list or a string only."""
    for t in types if atom.kind == "len" else []:
        if _list_of(t) is None and t != TName("String"):
            errors.append(f"`{'.'.join(atom.path)}` is {unparse(t)}, which has no length")


def missing_fields(graph: dict, node: dict, shapes: Shapes) -> list[str]:
    caps = graph["capabilities"]
    out = parse_type(node["output"])
    variants: dict[str | None, Type] = {None: out}
    if isinstance(out, TSum):
        named = {r: sum_variant_type(out, r) for r in sum_roles(out)}
        variants = {r: t for r, t in named.items() if t is not None}
    sides = _Sides([parse_type(i) for i in node["inputs"] if i not in caps], variants)
    return [
        f"node {node['name']!r}: `{kind}` predicate {text!r} {FIELD}: {why}"
        for kind in ("requires", "ensures")
        for text in node.get(kind) or []
        for why in dict.fromkeys(_path_errors(kind, text, sides, shapes))
    ]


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


def properties(graph: dict, findings: list[cc.Finding]) -> list[str]:
    by_name = {n["name"]: n for n in graph["nodes"]}
    errors = []
    for p in graph["obligations"].get("properties", []):
        node = p["node"]
        if node not in by_name:
            errors.append(f"a property names {node!r}, which is no node of the graph")
            continue
        if "after" in p:
            source, _, role = p["after"].partition(".")
            ports = cc.roles(by_name[source]["output"]) if source in by_name else {}
            if source not in by_name or (role and role not in ports):
                errors.append(f"a property names {p['after']!r}, which is no port of the graph")
            elif node not in runs_after(graph, p["after"]):
                errors.append(
                    f"node {node!r} {AFTER} {p['after']!r}: {_way_round(graph, p['after'], node)}"
                )
            continue
        need = p["guaranteed"].strip()
        if need not in [r.strip() for r in by_name[node].get("requires") or []]:
            errors.append(
                f"{need!r} {GUARANTEED} at {node!r}: the node does not state it in `requires`"
            )
            continue
        here = [f for f in findings if f.node == node and f.contract.strip() == need]
        edges = [f for f in here if f.source is not None]
        if not edges:
            errors.append(f"{need!r} {GUARANTEED} at {node!r}: no edge brings the value it is of")
        errors += [
            f"{need!r} {GUARANTEED} at {node!r} on the edge from {f.source!r}: {f.verdict}"
            f"{f' ({f.why})' if f.why else ''}"
            for f in edges
            if f.verdict != cc.IMPLIED
        ]
    return errors


def check(graph: dict, findings: list[cc.Finding], shapes: Shapes) -> list[str]:
    """Every obligation the graph states and breaks. `findings` is the comparison of its
    contracts. Empty for a graph that states none."""
    if "obligations" not in graph:
        return []
    fields = [e for n in graph["nodes"] for e in missing_fields(graph, n, shapes)]
    return [*fields, *outside(graph), *properties(graph, findings)]
