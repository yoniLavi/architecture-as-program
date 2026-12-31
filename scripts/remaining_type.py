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
from dataclasses import dataclass, field

import contract_language as cl
import outward_calls as oc
from contract_composition import data_inputs, roles
from graph_obligations import Shapes, field_type
from type_parser import TApp, TName, Type, parse_type, unparse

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
    # By variant, the fields among those left that are held to what a call answered, and to what
    # of it. The code has to supply them, and can supply nothing else.
    got: dict[str | None, dict[Fields, cl.Path]] = field(default_factory=dict)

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


def described(t: Type, shapes: Shapes, inside: tuple[str, ...] = ()) -> bool:
    """Whether a run can hold a value to its type: every record in it has a shape, and one inside
    a list too."""
    if isinstance(t, TApp) and t.head in ("List", "Untrusted") and len(t.args) == 1:
        return described(t.args[0], shapes, inside)
    if not isinstance(t, TName):
        return False
    if t.name in shapes.records and t.name not in inside:
        fields = shapes.records[t.name].values()
        return all(described(parse_type(f), shapes, (*inside, t.name)) for f in fields)
    return t.name in ("String", "Int", "Bool") or t.name in {**shapes.enums, **shapes.records}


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


def _speaks(calls: cl.Calls, kind: str, op: str, side: str = "sent") -> bool:
    return calls.side == side and calls.kind in (None, kind) and calls.operation in (None, op)


def _times(lines: list[cl.Line], can: list, kind: str, op: str, side: str = "sent") -> int | None:
    """How often an operation is called, if the lines say exactly. `len(sent) == 1` says it of
    one operation only where the others are each held to none."""
    exact = [
        x.atom
        for x in lines
        if isinstance(x.atom, cl.Length)
        and isinstance(x.atom.of, cl.Calls)
        and x.each is None
        and x.atom.of.argument is None
        and _speaks(x.atom.of, kind, op, side)
        and (x.atom.op == "==" or (x.atom.op, x.atom.n) in (("<=", 0), ("<", 1)))
    ]
    for a in exact:
        if a.n == 0 or a.op == "<":
            return 0
    for a in exact:
        others = [(k, o) for k, o, _ in can if (k, o) != (kind, op) and _speaks(a.of, k, o, side)]
        if all(_none(lines, k, o, side) for k, o in others):
            return a.n
    return None


def _none(lines: list[cl.Line], kind: str, op: str, side: str = "sent") -> bool:
    return any(
        isinstance(x.atom, cl.Length)
        and isinstance(x.atom.of, cl.Calls)
        and x.each is None
        and _speaks(x.atom.of, kind, op, side)
        and (x.atom.op, x.atom.n) in (("==", 0), ("<=", 0), ("<", 1))
        for x in lines
    )


def arguments(lines: list[cl.Line], kind: str, op: str, side: str = "sent") -> dict[str, Source]:
    """What these lines say each argument of an operation is, wherever it is called."""
    args: dict[str, Source] = {}
    for x in lines:
        if not isinstance(x.each, cl.Calls) or x.each.argument is not None:
            continue
        for left, source in _both_ways(_says(x)) if _speaks(x.each, kind, op, side) else []:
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


def _held_to_answers(lines: list[cl.Line], left: dict[Fields, Type]) -> dict[Fields, cl.Path]:
    out: dict[Fields, cl.Path] = {}
    for x in lines:
        if (answer := x.answer) is not None:
            at = x.atom.left.rest  # type: ignore[union-attr]
            for f in left:
                if f[: len(at)] == at:
                    out.setdefault(f, _below(answer, f[len(at) :]))
    return out


def question(
    node: dict, grants: list[str], role: str | None, answer: cl.Path
) -> tuple[oc.Answering, dict[str, Source]] | str:
    """The call that answered, and what each of its arguments is, from the node's inputs and
    literals alone; or why the graph does not say (shorten-lists-by-two-statements, D5)."""
    call = oc.answering(answer, grants)
    if isinstance(call, str):
        return call
    lines = [x for x in map(cl.parse, node.get("ensures") or []) if x.guard in (None, role)]
    can = [(k, o) for k, o, _ in oc.side(call.side, grants)]
    ops = [(k, o, None) for k, o in can]
    if _times(lines, ops, call.kind, call.operation, call.side) != 1:
        return f"does not say that `{call.operation}` is called exactly once"
    args = arguments(lines, call.kind, call.operation, call.side)
    # One that names the output would let the code choose the question by what it gives.
    known = {a: s for a, s in args.items() if all(p.input is not None for p in _names(s))}
    if missing := [a for a in call.arguments if a not in known]:
        return f"does not say what the `{missing[0]}` of `{call.operation}` is"
    return call, known


# ── What the code is given ──


def given(node: dict) -> list[cl.Path] | None:
    """The fields of its inputs that a node says its code is given, or None for all of them."""
    if "given" not in node:
        return None
    paths = []
    for text in node["given"]:
        root, *rest = text.split(".")
        path = cl.Path(root, tuple(rest))
        if not re.fullmatch(r"in(0|[1-9]\d*)", root) or not all(rest):
            raise cl.ContractError(f"`given` names {text!r}, which is no field of an input")
        paths.append(path)
    return paths


def given_errors(graph: dict, node: dict, shapes: Shapes, inner: bool) -> list[str]:
    """What is wrong with the fields that a node says its code is given."""
    if "given" not in node:
        return []
    said = node["given"]
    if not isinstance(said, list) or not all(isinstance(s, str) for s in said):
        return ["`given` must be a list of fields of its inputs"]
    if inner or node.get("each"):
        return ["`given` is on a node that is a graph, whose own nodes say what they are given"]
    try:
        paths = given(node) or []
    except cl.ContractError as e:
        return [str(e)]
    inputs = [parse_type(i) for i in data_inputs(graph, node)]
    errors = [f"`given` names `{p}` twice" for p in dict.fromkeys(paths) if paths.count(p) > 1]
    for p in paths:
        if p.input >= len(inputs):  # type: ignore[operator]
            errors.append(f"`given` names {p.root}, but the node has {len(inputs)} data input(s)")
        elif isinstance(why := field_type(inputs[p.input], p.rest, shapes), str):  # type: ignore[index]
            errors.append(f"`given` names `{p}`: {why}")
    errors += [f"`given` needs the shape of {why}" for t in inputs if (why := _unshaped(t, shapes))]

    def covered(p: cl.Path) -> bool:
        return any(q.root == p.root and p.rest[: len(q.rest)] == q.rest for q in paths)

    for spec in (node.get("bind") or {}).values():
        for text in spec.values() if isinstance(spec, dict) else ():
            root, *rest = text.split(".") if isinstance(text, str) else [""]
            if root and not covered(cl.Path(root, tuple(rest))):
                # What a handle refuses would tell the code of it.
                errors.append(f"a bind goes by `{text}`, which `given` does not name")
    for source in node.get("requires") or []:
        if hidden := [p for p in cl.parse(source).paths if not covered(p)]:
            # Its proof, or its reader, would count on what a blank does not keep.
            errors.append(f"its code is not given `{hidden[0]}`, and so cannot need {source!r}")
    supplies = graph.get("remaining_types") and not errors
    whole = of(graph, node, shapes) if supplies else None
    calls = whole is not None and whole.calls is not None
    if whole and whole.route and any(whole.left.values()) and not covered(whole.route.by):
        # The code has fields to give, and cannot know for which form.
        errors.append(f"its code is not given `{whole.route.by}`, which decides the form of output")
    for source in node.get("ensures") or []:
        line = cl.parse(source)
        if supplies and line.each is None and isinstance(line.atom, cl.Equal):
            continue
        if calls and isinstance(line.each, cl.Calls) and line.each.side == "sent":
            continue
        for p in line.paths:
            if p.input is not None and not covered(p):
                errors.append(
                    f"its code is not given `{p}`, and has to keep {source!r}: name it in "
                    f"`given`, or let the runtime supply what is fixed, by `remaining_types`"
                )
    return errors


def _unshaped(t: Type, shapes: Shapes, inside: tuple[str, ...] = ()) -> str | None:
    """The first type in this one for which no blank can be made."""
    if isinstance(t, TApp) and t.head == "List":
        return None
    if isinstance(t, TApp) and t.head == "Untrusted" and len(t.args) == 1:
        return _unshaped(t.args[0], shapes, inside)
    if isinstance(t, TName) and t.name in shapes.records and t.name not in inside:
        fields = shapes.records[t.name].values()
        return next(
            (w for f in fields if (w := _unshaped(parse_type(f), shapes, (*inside, t.name)))), None
        )
    if isinstance(t, TName) and (t.name in ("String", "Int", "Bool") or t.name in shapes.enums):
        return None
    return unparse(t)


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
    said, fixed, left, calls, got = {}, {}, {}, {}, {}
    variants = roles(node["output"])
    for v, src in variants.items():
        holds = [x for x in lines if x.guard in (None, v)]
        said[v] = [
            pair for x in holds if x.each is None and not x.answer for pair in _both_ways(_says(x))
        ]
        fields = leaves(parse_type(src), shapes)
        fixed[v] = _fix(fields, said[v], inputs, shapes)
        left[v] = {f: t for f, t in fields.items() if f not in fixed[v]}
        got[v] = _held_to_answers(holds, left[v])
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
    return Remaining(fixed, left, route, found.calls, keep, got)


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
    if asked := [x for x in own if x.guard in (None, variant) and x.answer]:
        # Nothing was answered in time, or it was and the default says something else.
        return None, [f"could not be kept, since the node promises {asked[0].source!r}"]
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
