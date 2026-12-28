"""What a node's contract leaves for its code to supply. Stdlib-only.

A contract that says `out.query == in0.query` leaves the code nothing to say of `query`. This
works out, for each node, which fields of the output, which choice of variant and which calls
outside are **fixed** by the contract, and what is left (say-which-code-to-read, D10). The rules
are the change's `rules.md`; each row has a test in `tests/test_remaining_type.py`.

**When no rule says that something is fixed, it is left to the code.** So a rule that is missing
costs a longer list, and a rule that is wrong would hide a node that must be read.

What is fixed is fixed *by the graph*: a stated value may still be the wrong one to state."""

from __future__ import annotations

import re
from dataclasses import dataclass

import contract_language as cl
import outward_calls as oc
from contract_composition import data_inputs, roles
from graph_obligations import Shapes, field_type
from type_parser import TApp, TName, Type, parse_type

Fields = tuple[str, ...]


@dataclass(frozen=True)
class Literal:
    value: str | int | bool


@dataclass(frozen=True)
class Empty:
    """A text or a list of length nought."""


Source = cl.Path | cl.Text | Literal | Empty


@dataclass(frozen=True)
class Route:
    """The variant follows from one field of the input: the values that admit each."""

    by: cl.Path
    admits: dict[str, frozenset]


@dataclass(frozen=True)
class Call:
    """One call that the contract states in full, made once. Its arguments may name `out`."""

    grant: str
    operation: str
    args: dict[str, Source]


@dataclass(frozen=True)
class Remaining:
    # By variant (None for a plain output): each field that is fixed and what from, and each
    # that is not, with its type. A field is a path to a plain value, a list or an unknown record.
    fixed: dict[str | None, dict[Fields, Source]]
    left: dict[str | None, dict[Fields, Type]]
    route: Route | None
    # By variant, the calls to be made for it; or None where the code keeps its handles.
    calls: dict[str | None, tuple[Call, ...]] | None
    # The capabilities the code still needs.
    grants: tuple[str, ...]

    @property
    def chooses(self) -> bool:
        """Whether the code picks the variant."""
        return len(self.left) > 1 and self.route is None

    @property
    def nothing(self) -> bool:
        """Whether nothing is left, so that the node needs no code."""
        return not self.chooses and self.calls is not None and not any(self.left.values())


# ── Fields ───────────────────────────────────────────────────────────


def leaves(t: Type, shapes: Shapes, at: Fields = (), inside: tuple[str, ...] = ()) -> dict:
    """The plain fields below a type, each with its type. A list is one field: who chooses its
    elements chooses how many there are."""
    if isinstance(t, TApp) and t.head == "Untrusted" and len(t.args) == 1:
        return leaves(t.args[0], shapes, (*at, "value"), inside)
    if isinstance(t, TName) and shapes.records.get(t.name) and t.name not in inside:
        found: dict = {}
        for name, src in shapes.records[t.name].items():
            found |= leaves(parse_type(src), shapes, (*at, name), (*inside, t.name))
        return found
    return {at: t}


def _says(line: cl.Line) -> tuple[cl.Path, Source] | None:
    """`path == source`, if that is what a line says, with the output or the call on the left."""
    a = line.atom
    if isinstance(a, cl.Compare) and a.op == "==":
        return a.path, Literal(a.value)
    if isinstance(a, cl.Member) and len(a.values) == 1:
        return a.path, Literal(a.values[0])
    if isinstance(a, cl.Length) and isinstance(a.of, cl.Path) and (a.op, a.n) == ("==", 0):
        return a.of, Empty()
    if isinstance(a, cl.Equal):
        return a.left, a.right
    return None


def _both_ways(said: tuple[cl.Path, Source] | None) -> list[tuple[cl.Path, Source]]:
    if said is None:
        return []
    left, right = said
    return [(left, right), (right, left)] if isinstance(right, cl.Path) else [(left, right)]


def _names(source: Source) -> list[cl.Path]:
    if isinstance(source, cl.Path):
        return [source]
    if isinstance(source, cl.Text):
        holes = [p.path if isinstance(p, cl.Lookup) else p for p in source.parts]
        return [h for h in holes if isinstance(h, cl.Path)]
    return []


def _below(path: cl.Path, rest: Fields) -> cl.Path:
    return cl.Path(path.root, (*path.rest, *rest))


def _fix(
    fields: dict[Fields, Type], said: list[tuple[cl.Path, Source]], inputs: list[Type],
    shapes: Shapes,
) -> dict[Fields, Source]:  # fmt: skip
    """The fields that equalities fix, each from inputs and literals alone. A field equal to
    another of the output is as fixed as that one is."""

    def settled(p: cl.Path) -> bool:
        if p.root != "out":
            return True
        under = [f for f in fields if f[: len(p.rest)] == p.rest]
        return bool(under) and all(f in fixed for f in under)

    fixed: dict[Fields, Source] = {}
    grew = True
    while grew:
        grew = False
        for left, source in said:
            if left.root != "out":
                continue
            for f in fields:
                if f in fixed or f[: len(left.rest)] != left.rest:
                    continue
                rest = f[len(left.rest) :]
                if rest and not isinstance(source, cl.Path):
                    continue  # a literal says nothing of a field below it
                whole = _below(source, rest) if isinstance(source, cl.Path) else source
                if isinstance(whole, cl.Path) and not _is_there(whole, inputs, shapes):
                    continue
                if all(settled(p) for p in _names(whole)):
                    fixed[f] = fixed[whole.rest] if _is_out(whole) else whole
                    grew = True
    return fixed


def _is_there(path: cl.Path, inputs: list[Type], shapes: Shapes) -> bool:
    """Whether the input has the field. A record handed on whole may lack one of the output's."""
    if path.input is None:
        return True
    return path.input < len(inputs) and not isinstance(
        field_type(inputs[path.input], path.rest, shapes), str
    )


def _is_out(source: Source) -> bool:
    return isinstance(source, cl.Path) and source.root == "out"


# ── The choice of variant ────────────────────────────────────────────


def _route(lines: list[cl.Line], variants: list[str], said: dict) -> Route | None:
    """The input field that decides the variant: in every variant the output carries that same
    field, and the variants hold it to values that do not overlap. Held apart on a field that
    is not tied to the input, the code would choose, and only have to say so consistently."""
    admits: dict[cl.Path, dict[str, frozenset]] = {}
    for v in variants:
        for line in lines:
            a = line.atom
            if line.guard != v or line.each is not None:
                continue
            if isinstance(a, cl.Member):
                values = frozenset(a.values)
            elif isinstance(a, cl.Compare) and a.op == "==":
                values = frozenset({a.value})
            else:
                continue
            sources = [a.path] if a.path.input is not None else []
            for left, source in said[v]:
                n = len(left.rest)
                carries = left.root == a.path.root == "out" and a.path.rest[:n] == left.rest
                if carries and isinstance(source, cl.Path) and source.input is not None:
                    sources.append(_below(source, a.path.rest[n:]))
            for s in sources:
                held = admits.setdefault(s, {})
                held[v] = held[v] & values if v in held else values
    for by, held in admits.items():
        if set(held) == set(variants) and all(
            not held[a] & held[b] for a in variants for b in variants if a < b
        ):
            return Route(by, held)
    return None


# ── Calls ────────────────────────────────────────────────────────────


# The operations that give nothing back. Of any other, a field that is left may be what the call
# answered (`delivered`), and code that returns before the call is made could only invent it.
SILENT = frozenset(
    {
        ("DBHandle", "append"),
        ("EventEmitter", "emit"),
        ("Notifier", "notify"),
        ("StateHandle", "delete"),
        ("StateHandle", "put"),
    }
)


def _answered(calls: dict) -> bool:
    return any(
        (oc.granted(c.grant)[0], c.operation) not in SILENT for v in calls.values() for c in v
    )


def _speaks(calls: cl.Calls, kind: str, op: str) -> bool:
    return calls.kind in (None, kind) and calls.operation in (None, op)


def _times(lines: list[cl.Line], can: list, kind: str, op: str) -> int | None:
    """How often an operation is called, if the lines say exactly. `len(sent) == 1` says it of
    one operation only where the others are each held to none."""
    exact = [
        x.atom
        for x in lines
        if isinstance(x.atom, cl.Length)
        and isinstance(x.atom.of, cl.Calls)
        and x.each is None
        and x.atom.of.argument is None
        and _speaks(x.atom.of, kind, op)
        and (x.atom.op == "==" or (x.atom.op, x.atom.n) in (("<=", 0), ("<", 1)))
    ]
    for a in exact:
        if a.n == 0 or a.op == "<":
            return 0
    for a in exact:
        others = [(k, o) for k, o, _ in can if (k, o) != (kind, op) and _speaks(a.of, k, o)]
        if all(_none(lines, k, o) for k, o in others):
            return a.n
    return None


def _none(lines: list[cl.Line], kind: str, op: str) -> bool:
    return any(
        isinstance(x.atom, cl.Length)
        and isinstance(x.atom.of, cl.Calls)
        and x.each is None
        and _speaks(x.atom.of, kind, op)
        and (x.atom.op, x.atom.n) in (("==", 0), ("<=", 0), ("<", 1))
        for x in lines
    )


def arguments(lines: list[cl.Line], kind: str, op: str) -> dict[str, Source]:
    """What these lines say each argument of an operation is, wherever it is called."""
    args: dict[str, Source] = {}
    for x in lines:
        if not isinstance(x.each, cl.Calls) or x.each.argument is not None:
            continue
        for left, source in _both_ways(_says(x)) if _speaks(x.each, kind, op) else []:
            named = left.root == "it" and len(left.rest) == 1
            if named and not any(p.root == "it" for p in _names(source)):
                args.setdefault(left.rest[0], source)
    return args


def _calls(lines: list[cl.Line], grants: list[str]) -> tuple[Call, ...] | None:
    """The calls to be made where these lines hold, or None if any is left partly open. At most
    one: the contract language does not say in which order two are made."""
    can = [(g, *entry) for g in grants for entry in oc.of([g])]
    ops = [(k, o, args) for _, k, o, args in can]
    if len({(k, o) for k, o, _ in ops}) != len(ops):
        return None  # two grants with the same operation: which one is not said
    made = []
    for grant, kind, op, declared in can:
        n = _times(lines, ops, kind, op)
        if n == 0:
            continue
        if n != 1:
            return None
        args = arguments(lines, kind, op)
        if set(args) != set(declared):
            return None
        made.append(Call(grant, op, args))
    return tuple(made) if len(made) <= 1 else None


_WRITES = re.compile(r"^((?:State|DB)Handle<.*), read-write>$")


def without_writing(grant: str) -> str | None:
    """A grant with its outward calls taken away: what the code may still read, if anything."""
    if not oc.of([grant]):
        return grant
    m = _WRITES.match(grant)
    return f"{m[1]}, read>" if m else None


# ── A node ───────────────────────────────────────────────────────────


def of(graph: dict, node: dict, shapes: Shapes) -> Remaining:
    """What is left to the code of a leaf node. A sub-graph node has no code of its own."""
    lines = [cl.parse(s) for s in node.get("ensures") or []]
    inputs = [parse_type(i) for i in data_inputs(graph, node)]
    grants = [i for i in node["inputs"] if i in graph["capabilities"]]
    said, fixed, left, calls = {}, {}, {}, {}
    variants = roles(node["output"])
    for v, src in variants.items():
        holds = [x for x in lines if x.guard in (None, v)]
        said[v] = [pair for x in holds if x.each is None for pair in _both_ways(_says(x))]
        fields = leaves(parse_type(src), shapes)
        fixed[v] = _fix(fields, said[v], inputs, shapes)
        left[v] = {f: t for f, t in fields.items() if f not in fixed[v]}
        calls[v] = _calls(holds, grants)
    filled = all(c is not None for c in calls.values())
    route = _route(lines, list(variants), said) if len(variants) > 1 else None
    decides = any(left.values()) or (len(variants) > 1 and route is None)
    if filled and decides and _answered(calls):
        filled = False
    found = Remaining(fixed, left, route, calls if filled else None, tuple(grants))  # type: ignore[arg-type]
    if found.nothing:
        keep: tuple[str, ...] = ()
    elif filled:
        keep = tuple(k for g in grants if (k := without_writing(g)))
    else:
        keep = tuple(grants)
    return Remaining(fixed, left, route, found.calls, keep)


# ── A default, for when time runs out (D7) ───────────────────────────


def default_of(graph: dict, node: dict, shapes: Shapes) -> tuple[Remaining | None, list[str]]:
    """What goes on in a node's place when its fuel or its time is spent: an output that
    `node["default"]` fixes, with the node's own contract, from literals and inputs alone. Or
    why it does not. Nothing here depends on the node's code."""
    stated = node["default"]
    variants, variant = roles(node["output"]), stated.get("variant")
    if variant not in variants:
        named = ", ".join(v for v in variants if v)
        return None, [f"names the variant {variant!r}, and there {named or 'are none'}"]
    try:
        lines = cl.parse_all(stated["output"], what="default")
    except cl.ContractError as e:
        return None, [str(e)]
    odd = [x for x in lines if x.guard or x.each or not any(_sets(p) for p in _both_ways(_says(x)))]
    if odd:
        return None, [f"has a line that does not say what a field is: {x.source!r}" for x in odd]
    inputs = [parse_type(i) for i in data_inputs(graph, node)]
    own = [cl.parse(s) for s in node.get("ensures") or []]
    holds = [*lines, *(x for x in own if x.guard in (None, variant) and x.each is None)]
    said = [pair for x in holds for pair in _both_ways(_says(x))]
    fields = leaves(parse_type(variants[variant]), shapes)
    fixed = _fix(fields, said, inputs, shapes)
    errors = [
        f"does not say what {'.'.join(('out', *f))} is, from literals and inputs"
        for f in fields
        if f not in fixed
    ]
    errors += [
        f"hands on {p} as {'.'.join(('out', *f))}, which would drop the mark of distrust"
        for f, source in fixed.items()
        for p in _names(source)
        if p.input is not None and _marked(inputs[p.input], p.rest, shapes)
        and not _marked(parse_type(variants[variant]), f, shapes)
    ]  # fmt: skip
    if errors:
        return None, errors
    calls = of(graph, node, shapes).calls if graph.get("remaining_types") else None
    mine = None if calls is None else {variant: calls[variant]}
    return Remaining({variant: fixed}, {variant: {}}, None, mine, ()), []


def _sets(pair: tuple[cl.Path, Source]) -> bool:
    return pair[0].root == "out"


def _marked(t: Type, path: Fields, shapes: Shapes) -> bool:
    """Whether a path goes through, or ends at, something marked untrusted."""
    for i in range(len(path) + 1):
        at = field_type(t, path[:i], shapes)
        if isinstance(at, TApp) and at.head == "Untrusted":
            return True
    return False
