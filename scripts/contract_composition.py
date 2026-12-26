"""Does what comes before a node promise what the node needs? Stdlib-only.

The validator checks that each contract is well formed. This module compares them: for each
precondition on each edge, whether the contracts upstream imply it, contradict it, or leave
it open (close-missing-obligations, D2). No solver: the contract vocabulary is closed, so a
conjunction of atoms splits by path, and each path is a small problem over one value.

**Facts travel.** What is known at a port is what the node promises of it, and what is known
of an input that the node promises to hand on (`out.query == in0`). A node's own preconditions
are known of its input too, since the runtime stops a run that breaks one.

**Alternatives are kept apart.** A merge takes one of its edges and never two, so facts are
held as one set for each way a value can arrive. A need is implied only if every set implies it.

**The semantics are the evaluator's** (`poc/contracts.py`), not a logic's: every atom is false
where its path does not resolve, so any atom on `p.q` implies `present(p)`; a comparison of
incomparable types is false; `True == 1` holds. Numbers are reasoned over the reals, since the
vocabulary does not know an integer field, so `x > 0` does not imply `x >= 1`: sound, and
incomplete. An equality carries facts between numbers that the evaluator calls equal, which for
a float past 2^53 set beside a decimal is not exact.

Verdicts:

- `implied`: every value that satisfies what is known satisfies the need;
- `contradicted`: none does, on any way of arriving, so a run that gets there fails;
- `open`: some do and some do not, or nothing known speaks of the path;
- `undecided`: a form or an edge this does not reason about. Never reported as implied.

A set of facts that no value satisfies is `unsatisfiable`: a promise that cannot be kept.
The runtime evaluates every contract whatever the verdict.
"""

from __future__ import annotations

import math
import re
from collections.abc import Iterable
from dataclasses import dataclass, field, replace
from itertools import product

from type_parser import ParseError, is_untrusted, parse_type, sum_roles, sum_variant_type, unparse

IMPLIED, CONTRADICTED, OPEN, UNDECIDED = "implied", "contradicted", "open", "undecided"
BETWEEN = "a relation between inputs"
UNSATISFIABLE = "unsatisfiable"

Path = tuple[str, ...]

_SEG = r"[A-Za-z][A-Za-z0-9_]*"
_P = rf"{_SEG}(?:\.{_SEG})*"
_OP = r"==|!=|>=|<=|>|<"
_IN = r"in(?:0|[1-9]\d*)"
_ROOTED = rf"(?:out|sent|{_IN})(?:\.{_SEG})*"
_RE_REL = re.compile(rf"^({_ROOTED})\s*==\s*({_ROOTED})$")
_RE_LEN = re.compile(rf"^len\(\s*({_P})\s*\)\s*({_OP})\s*(-?\d+)$")
_RE_MEMBER = re.compile(rf"^({_P})\s+in\s+\[(.*)\]$")
_RE_PRESENT = re.compile(rf"^present\(\s*({_P})\s*\)$")
_RE_CMP = re.compile(rf"^({_P})\s*({_OP})\s*(.+)$", re.DOTALL)
_RE_WHEN = re.compile(rf"^when\s+out\s+is\s+({_SEG})\s*:\s*(.+)$", re.DOTALL)
_RE_EACH = re.compile(r"^each\s+[^=<>!'\"\[]*:")


@dataclass(frozen=True)
class Atom:
    """One predicate over one value. `path` is relative to that value; empty is the value
    itself (`len(out)`)."""

    kind: str  # "len" | "cmp" | "in" | "present"
    path: Path
    op: str = ""
    value: object = None
    source: str = ""


@dataclass(frozen=True)
class Equal:
    """A promised equality of two rooted paths, `out.query == in0`."""

    left: tuple[str, Path]
    right: tuple[str, Path]
    source: str = ""


@dataclass(frozen=True)
class Line:
    """One contract line: the variant it is asked of, and what it says. `says` is None for a
    form this module does not reason about (an `each`)."""

    guard: str | None
    says: Atom | Equal | None
    source: str


def literal(text: str) -> object:
    text = text.strip()
    if len(text) >= 2 and text[0] == text[-1] and text[0] in "'\"":
        return text[1:-1]
    if text in ("true", "false"):
        return text == "true"
    return int(text)


def _rooted(path: str) -> tuple[str, Path]:
    root, *rest = path.split(".")
    return root, tuple(rest)


def parse(source: str) -> Line:
    """Read one line of a contract that the validator has already found well formed."""
    text = source.strip()
    if m := _RE_WHEN.match(text):
        return replace(parse(m.group(2)), guard=m.group(1), source=source)
    if _RE_EACH.match(text):
        return Line(None, None, source)
    if m := _RE_REL.match(text):
        return Line(None, Equal(_rooted(m.group(1)), _rooted(m.group(2)), text), source)
    if m := _RE_LEN.match(text):
        path = tuple(m.group(1).split("."))
        return Line(None, Atom("len", path, m.group(2), int(m.group(3)), text), source)
    if m := _RE_MEMBER.match(text):
        items = tuple(literal(p) for p in m.group(2).split(",") if p.strip())
        return Line(None, Atom("in", tuple(m.group(1).split(".")), "in", items, text), source)
    if m := _RE_PRESENT.match(text):
        return Line(None, Atom("present", tuple(m.group(1).split(".")), source=text), source)
    if m := _RE_CMP.match(text):
        try:
            value = literal(m.group(3))
        except ValueError:
            return Line(None, None, source)
        return Line(
            None, Atom("cmp", tuple(m.group(1).split(".")), m.group(2), value, text), source
        )
    return Line(None, None, source)


# ── One path's values ────────────────────────────────────────────────


def _num(v: object) -> bool:
    return isinstance(v, int | float) and not (isinstance(v, float) and math.isnan(v))


@dataclass
class Interval:
    """A set of reals, `[lo, hi]` with open or closed ends, less some points."""

    lo: float = -math.inf
    lo_open: bool = True
    hi: float = math.inf
    hi_open: bool = True
    excluded: set = field(default_factory=set)

    def meet(self, op: str, n: float) -> Interval:
        out = Interval(self.lo, self.lo_open, self.hi, self.hi_open, set(self.excluded))
        if op in (">", ">=", "==") and (n > out.lo or (n == out.lo and op == ">")):
            out.lo, out.lo_open = n, op == ">"
        if op in ("<", "<=", "==") and (n < out.hi or (n == out.hi and op == "<")):
            out.hi, out.hi_open = n, op == "<"
        if op == "!=":
            out.excluded.add(n)
        return out

    def point(self) -> float | None:
        """The one value left, if the ends meet."""
        closed = not (self.lo_open or self.hi_open)
        return self.lo if closed and self.lo == self.hi else None

    def empty(self, integers: bool) -> bool:
        lo, hi = self.lo, self.hi
        if integers:
            if math.isfinite(lo):
                lo = math.floor(lo) + 1 if self.lo_open else math.ceil(lo)
            if math.isfinite(hi):
                hi = math.ceil(hi) - 1 if self.hi_open else math.floor(hi)
            if lo > hi:
                return True
            # More integers than excluded points leaves one over.
            if hi - lo + 1 > len(self.excluded):
                return False
            return all(x in self.excluded for x in range(int(lo), int(hi) + 1))
        if lo > hi or (lo == hi and (self.lo_open or self.hi_open)):
            return True
        return lo == hi and lo in self.excluded


_NEGATE = {"<": ">=", "<=": ">", ">": "<=", ">=": "<", "==": "!=", "!=": "=="}
_ORDER = ("<", "<=", ">", ">=")


def compare(op: str, a: object, b: object) -> bool:
    try:
        if op == "==":
            return a == b
        if op == "!=":
            return a != b
        if op == "<":
            return a < b  # type: ignore[operator]
        if op == "<=":
            return a <= b  # type: ignore[operator]
        if op == ">":
            return a > b  # type: ignore[operator]
        return a >= b  # type: ignore[operator]
    except TypeError:
        return False


def _on(q: Atom, v: object) -> bool:
    """`q` of a value its path resolves to, as the evaluator has it."""
    if q.kind == "present":
        return True
    if q.kind == "len":
        return hasattr(v, "__len__") and compare(q.op, len(v), q.value)  # type: ignore[arg-type]
    if q.kind == "in":
        return v in q.value  # type: ignore[operator]
    return compare(q.op, v, q.value)


def _pinned(on: list[Atom]) -> list | None:
    """The values a path is pinned to by `==` or `in`, less those another atom rules out."""
    pins = [a for a in on if a.kind == "in" or (a.kind == "cmp" and a.op == "==")]
    if not pins:
        return None
    first = pins[0]
    pool = list(first.value) if first.kind == "in" else [first.value]  # type: ignore[call-overload]
    return [c for c in pool if all(_on(a, c) for a in on)]


def _lengths(on: list[Atom]) -> Interval:
    lengths = Interval(lo=0, lo_open=False)
    for a in on:
        if a.kind == "len":
            lengths = lengths.meet(a.op, a.value)  # type: ignore[arg-type]
    return lengths


def _numbers(on: list[Atom]) -> Interval:
    reals = Interval()
    for a in on:
        if a.kind == "cmp" and _num(a.value):
            reals = reals.meet(a.op, a.value)  # type: ignore[arg-type]
    return reals


def _path_unsatisfiable(on: list[Atom]) -> bool:
    """Whether no value satisfies the atoms on one path. May miss one (an order on strings),
    and never claims one that is not."""
    pinned = _pinned(on)
    if pinned is not None:
        return not pinned
    sized = any(a.kind == "len" for a in on)
    ordered = [a for a in on if a.kind == "cmp" and a.op in _ORDER]
    number = any(_num(a.value) for a in ordered)
    text = any(isinstance(a.value, str) for a in ordered)
    if number and (sized or text):
        return True  # a number has no length, and is ordered against no string
    if sized and _lengths(on).empty(integers=True):
        return True
    return number and _numbers(on).empty(integers=False)


def unsatisfiable(facts: Iterable[Atom]) -> Path | None:
    """A path whose facts no value satisfies, or None."""
    facts = list(facts)
    for path in dict.fromkeys(a.path for a in facts):
        if _path_unsatisfiable([a for a in facts if a.path == path]):
            return path
    return None


def implies(facts: Iterable[Atom], need: Atom) -> str:
    """The verdict on one need, of facts that some value satisfies."""
    facts = list(facts)
    if need.kind == "present":
        n = len(need.path)
        return IMPLIED if any(a.path[:n] == need.path for a in facts) else OPEN
    on = [a for a in facts if a.path == need.path and a.kind != "present"]
    if not on:
        return OPEN
    if any(a == need or ((a.kind, a.op, a.value) == (need.kind, need.op, need.value)
           and type(a.value) is type(need.value)) for a in on):  # fmt: skip
        return IMPLIED
    pinned = _pinned(on)
    if pinned is None and (point := _numbers(on).point()) is not None:
        pinned = [point]  # `x >= 2` and `x <= 2`
    if pinned is not None:
        sat = [_on(need, v) for v in pinned]
        return IMPLIED if all(sat) else OPEN if any(sat) else CONTRADICTED
    sized = any(a.kind == "len" for a in on)
    ordered = [a for a in on if a.kind == "cmp" and a.op in _ORDER]
    number = any(_num(a.value) for a in ordered)
    text = any(isinstance(a.value, str) for a in ordered)

    if need.kind == "len":
        if number:
            return CONTRADICTED
        if not sized:
            return OPEN
        lengths = _lengths(on)
        if lengths.meet(_NEGATE[need.op], need.value).empty(integers=True):  # type: ignore[arg-type]
            return IMPLIED
        met = lengths.meet(need.op, need.value)  # type: ignore[arg-type]
        return CONTRADICTED if met.empty(integers=True) else OPEN

    if need.kind == "in":
        # Unpinned facts leave more than a finite set, so membership is never implied.
        # It is contradicted if no member could be the value.
        return OPEN if any(all(_on(a, v) for a in on) for v in need.value) else CONTRADICTED  # type: ignore[union-attr]

    # A comparison with a literal.
    excluded = [a.value for a in on if a.kind == "cmp" and a.op == "!="]
    if need.op == "==":
        return OPEN if all(_on(a, need.value) for a in on) else CONTRADICTED
    if need.op == "!=":
        if any(v == need.value for v in excluded) or not all(_on(a, need.value) for a in on):
            return IMPLIED
        return OPEN
    if _num(need.value):
        if sized or text:
            return CONTRADICTED
        if not number:
            return OPEN
        reals = _numbers(on)
        if reals.meet(_NEGATE[need.op], need.value).empty(integers=False):  # type: ignore[arg-type]
            return IMPLIED
        met = reals.meet(need.op, need.value)  # type: ignore[arg-type]
        return CONTRADICTED if met.empty(integers=False) else OPEN
    if number:
        return CONTRADICTED  # a number is ordered against no string
    return UNDECIDED  # an order on strings


# ── A graph ──────────────────────────────────────────────────────────

Facts = tuple[Atom, ...]
# Past this many ways for a value to arrive, what is known upstream is dropped and only the
# node's own promises are kept. Dropping facts can leave a need open, never imply it.
MAX_ALTERNATIVES = 64


@dataclass(frozen=True)
class Finding:
    """One need or promise, and what the contracts before it say of it."""

    node: str
    contract: str
    verdict: str
    source: str | None = None  # the edge's `from`, for a need on an edge
    why: str = ""


def roles(output: str) -> dict[str | None, str]:
    """The output's variants and the type of each; one entry, None, for a plain output."""
    try:
        t = parse_type(output)
    except ParseError:
        return {None: output}
    named = {r: sum_variant_type(t, r) for r in sum_roles(t)}
    return {r: unparse(v) for r, v in named.items() if v is not None} or {None: output}


def _untrusted(src: str) -> bool:
    try:
        return is_untrusted(parse_type(src))
    except ParseError:
        return False


def data_inputs(graph: dict, node: dict) -> list[str]:
    return [i for i in node["inputs"] if i not in graph["capabilities"]]


def _on_input(line: Line, position: int, join: bool) -> Atom | None:
    """A precondition as an atom of the value at one input position, or None if it is not
    about that position. A join's paths start at `inN`; a single input's do not, except in
    `len(in0)`."""
    if not isinstance(line.says, Atom) or not line.says.path:
        return None
    root, *rest = line.says.path
    if join or (line.says.kind == "len" and line.says.path == ("in0",)):
        return replace(line.says, path=tuple(rest)) if root == f"in{position}" else None
    return line.says if position == 0 else None


def _on_output(line: Line) -> Atom | None:
    if not isinstance(line.says, Atom):
        return None
    if line.says.kind == "len" and line.says.path == ("out",):
        return replace(line.says, path=())
    return line.says


def _handed_on(eq: Equal, inputs: tuple[Facts, ...]) -> list[Atom]:
    """What a promised equality with an input says of the output, given what is known of the
    input: each fact at or below the input's path, moved to the output's."""
    for mine, theirs in ((eq.left, eq.right), (eq.right, eq.left)):
        if mine[0] == "out" and theirs[0].startswith("in"):
            position = int(theirs[0][2:])
            if position >= len(inputs):
                return []
            path, n = theirs[1], len(theirs[1])
            moved = [
                replace(a, path=mine[1] + a.path[n:])
                for a in inputs[position]
                if a.path[:n] == path
            ]
            # Neither side of an equality that holds is missing.
            return [*moved, *([Atom("present", mine[1])] if mine[1] else [])]
    return []


@dataclass
class _Known:
    """What is known in one graph: at each output port, one set of facts for each way."""

    ports: dict[str, dict[str | None, list[Facts]]] = field(default_factory=dict)


def _order(graph: dict) -> list[dict]:
    """The nodes, each after every node that feeds it. A node on a cycle is left out: the
    validator refuses the graph for it."""
    feeds = {n["name"]: set() for n in graph["nodes"]}
    for e in graph["data_edges"]:
        if e["to"] in feeds:
            feeds[e["to"]].add(e["from"].split(".")[0])
    by_name = {n["name"]: n for n in graph["nodes"]}
    done: list[str] = []
    while ready := [n for n in feeds if n not in done and feeds[n] <= set(done)]:
        done += ready
    return [by_name[n] for n in done]


def check(
    graph: dict,
    children: dict[str, dict] | None = None,
    entry: list[list[Facts]] | None = None,
) -> list[Finding]:
    """Every need and promise of a graph that the validator has otherwise accepted.

    `children` are the graphs its nodes may name; a child is checked again with what this
    graph hands it. `entry` is what is known of each data parameter, for a child."""
    children = children or {}
    findings: list[Finding] = []
    known = _Known()
    fed = {e["to"] for e in graph["data_edges"]}
    for node in _order(graph):
        name = node["name"]
        data = data_inputs(graph, node)
        join = len(data) > 1
        needs = [parse(s) for s in node.get("requires") or []]
        promises = [parse(s) for s in node.get("ensures") or []]
        arriving: list[list[Facts]] = []
        for i, declared in enumerate(data):
            edges = [
                e for e in graph["data_edges"] if e["to"] == name and e.get("to_input", 0) == i
            ]
            ways: list[Facts] = []
            for e in edges:
                source, _, role = e["from"].partition(".")
                by_role = known.ports.get(source, {})
                types = roles(next(n["output"] for n in graph["nodes"] if n["name"] == source))
                for r in [role] if role else list(by_role):
                    # The runtime does not wrap a clean value for an untrusted input, so no
                    # path of the declared type is known to resolve on it.
                    blind = _untrusted(declared) and not _untrusted(types.get(r, ""))
                    before = by_role.get(r, [()])
                    findings += _needs(name, needs, i, join, e["from"], before, blind)
                    ways += [()] if blind else before
            if not edges:
                at = _position(graph, declared)
                ways = entry[at] if entry and at is not None and at < len(entry) else [()]
                if name not in fed:
                    findings += _needs(name, needs, i, join, None, ways, False)
            # Past its preconditions, they are known of the value too.
            own = tuple(a for x in needs if (a := _on_input(x, i, join)) is not None)
            if (path := unsatisfiable(own)) is not None:
                both = " and ".join(a.source for a in own if a.path == path)
                findings.append(Finding(name, both, UNSATISFIABLE, why="no value meets both needs"))
            arriving.append([(*w, *own) for w in ways])
        findings += [
            Finding(name, x.source, UNDECIDED, why=BETWEEN)
            for x in needs
            if not isinstance(x.says, Atom)
        ]
        child = children.get(name)
        if child is not None and not node.get("each"):
            findings += [
                replace(f, node=f"{name}.{f.node}")
                for f in check(child, children, arriving)
                if f.source is None
                and f.node in _entries(child)
                and f.contract in _needs_of(child, f.node)
            ]
        findings += _promise(name, node, promises, arriving, known)
    return findings


def _position(graph: dict, declared: str) -> int | None:
    data = [p for p in graph["parameters"] if p not in graph["capabilities"]]
    return data.index(declared) if declared in data else None


def _entries(graph: dict) -> set[str]:
    return {n["name"] for n in graph["nodes"]} - {e["to"] for e in graph["data_edges"]}


def _needs_of(graph: dict, name: str) -> list[str]:
    return next(n.get("requires") or [] for n in graph["nodes"] if n["name"] == name)


def _needs(
    name: str,
    needs: list[Line],
    position: int,
    join: bool,
    source: str | None,
    ways: list[Facts],
    blind: bool,
) -> list[Finding]:
    """The verdict on each need of one position, for one edge."""
    out = []
    for line in needs:
        need = _on_input(line, position, join)
        if need is None:
            continue
        if blind:
            out.append(
                Finding(name, line.source, UNDECIDED, source, "a clean value on an untrusted input")
            )
            continue
        # A way that nothing satisfies is the producer's fault, and is reported there.
        verdicts = {implies(w, need) for w in ways if unsatisfiable(w) is None}
        why = ""
        if len(verdicts) == 1:
            verdict = verdicts.pop()
        elif UNDECIDED in verdicts or not verdicts:
            verdict = UNDECIDED
        else:
            verdict = OPEN
            why = "never met on one of the ways here" if CONTRADICTED in verdicts else ""
        out.append(Finding(name, line.source, verdict, source, why))
    return out


def _promise(
    name: str, node: dict, promises: list[Line], arriving: list[list[Facts]], known: _Known
) -> list[Finding]:
    """Record what is known at each of a node's ports, and report a promise it cannot keep."""
    findings = []
    known.ports[name] = {}
    ways = 1
    for a in arriving:
        ways *= len(a)
    # A way whose facts nothing satisfies never gets here: the run has stopped before it.
    inputs = [
        c
        for c in (product(*arriving) if ways <= MAX_ALTERNATIVES else [tuple(() for _ in arriving)])
        if all(unsatisfiable(f) is None for f in c)
    ]
    for role in roles(node["output"]):
        said = [x for x in promises if x.guard in (None, role)]
        own = tuple(a for x in said if (a := _on_output(x)) is not None)
        if (path := unsatisfiable(own)) is not None:
            lines = [x.source for x in said if (a := _on_output(x)) and a.path == path]
            where = "" if role is None else f"of the variant {role!r}, "
            findings.append(
                Finding(name, " and ".join(lines), UNSATISFIABLE, why=f"{where}no value keeps both")
            )
            known.ports[name][role] = [()]
            continue
        sets: list[Facts] = []
        broken: list[str] = []
        for way in inputs:
            facts = own + tuple(
                a for x in said if isinstance(x.says, Equal) for a in _handed_on(x.says, way)
            )
            if (path := unsatisfiable(facts)) is None:
                sets.append(tuple(dict.fromkeys(facts)))
            else:
                broken.append(
                    " and ".join(dict.fromkeys(a.source for a in facts if a.path == path))
                )
        # Two ways of two inputs may never arrive together, so only a promise that fails on
        # every way is one that cannot be kept.
        if broken and not sets:
            why = "what it hands on cannot satisfy what it promises"
            findings.append(Finding(name, broken[0], UNSATISFIABLE, why=why))
        known.ports[name][role] = list(dict.fromkeys(sets)) or [own]
    return findings
