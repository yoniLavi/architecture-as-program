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

**The semantics are the evaluator's** (`poc/contracts.py`), not a logic's: a bound is false of
a path that does not resolve or holds a null; a comparison of incomparable types is false;
`True == 1` holds. Numbers are reasoned over the reals, since the vocabulary does not know an
integer field, so `x > 0` does not imply `x >= 1`: sound, and incomplete. An equality carries
facts between numbers that the evaluator calls equal, which for a float past 2^53 set beside a
decimal is not exact.

Verdicts:

- `implied`: every value that satisfies what is known satisfies the need;
- `contradicted`: none does, on any way of arriving, so a run that gets there fails;
- `open`: some do and some do not, or nothing known speaks of the path;
- `undecided`: a form or an edge this does not reason about. Never reported as implied.

A set of facts that no value satisfies is `unsatisfiable`: a promise that cannot be kept.
So are counts of `sent` and of its operations that do not add up, and two things said of
each element of a list that has one. Two texts for one argument, where either has a hole, are
`undecided`. The runtime evaluates every contract
whatever the verdict.
"""

from __future__ import annotations

import math
from collections.abc import Iterable
from dataclasses import dataclass, field, replace
from itertools import product

import contract_language as cl
import outward_calls
from type_parser import ParseError, is_untrusted, parse_type, sum_roles, sum_variant_type, unparse

IMPLIED, CONTRADICTED, OPEN, UNDECIDED = "implied", "contradicted", "open", "undecided"
BETWEEN = "a relation between inputs"
UNSATISFIABLE = "unsatisfiable"

Path = tuple[str, ...]


@dataclass(frozen=True)
class Atom:
    """One bound on one path, `len(out.summary) <= 400`. `path` starts at its side, or, once
    taken `below` that side, at the value there; empty is the value itself. A count of calls
    has a path too, `("sent", "put")`."""

    kind: str  # "len" | "cmp" | "in"
    path: Path
    op: str = ""
    value: object = None
    source: str = ""

    def below(self, root: str) -> Atom | None:
        return replace(self, path=self.path[1:]) if self.path[0] == root else None


def bound(line: cl.Line) -> Atom | None:
    """The line as a bound on one path, whatever its guard; None for a form this module does
    not reason about: an `each`, an equality of two paths, a text with holes."""
    a = line.atom
    if line.each is not None:
        return None
    if isinstance(a, cl.Length):
        return Atom("len", tuple(str(a.of).split(".")), a.op, a.n, line.source)
    if isinstance(a, cl.Compare):
        return Atom("cmp", (a.path.root, *a.path.rest), a.op, a.value, line.source)
    if isinstance(a, cl.Member):
        return Atom("in", (a.path.root, *a.path.rest), "in", a.values, line.source)
    return None


def _related(line: cl.Line) -> tuple[cl.Path, cl.Path] | None:
    a = line.atom
    if line.each is None and isinstance(a, cl.Equal) and isinstance(a.right, cl.Path):
        return a.left, a.right
    return None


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

    def whole(self) -> tuple[float, float]:
        """The least and the most whole number between the ends."""
        lo, hi = self.lo, self.hi
        if math.isfinite(lo):
            lo = math.floor(lo) + 1 if self.lo_open else math.ceil(lo)
        if math.isfinite(hi):
            hi = math.ceil(hi) - 1 if self.hi_open else math.floor(hi)
        return lo, hi

    def empty(self, integers: bool) -> bool:
        lo, hi = self.lo, self.hi
        if integers:
            lo, hi = self.whole()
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
            return a == b and cl.minus_zero(a) == cl.minus_zero(b)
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
    if q.kind == "len":
        return hasattr(v, "__len__") and compare(q.op, len(v), q.value)  # type: ignore[arg-type]
    if q.kind == "in":
        return any(compare("==", v, x) for x in q.value)  # type: ignore[union-attr]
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
    on = [a for a in facts if a.path == need.path]
    if not on:
        return OPEN
    if any(a == need or ((a.kind, a.op, a.value) == (need.kind, need.op, need.value)
           and type(a.value) is type(need.value)) for a in on):  # fmt: skip
        return IMPLIED
    pinned = _pinned(on)
    if pinned is None and (point := _numbers(on).point()) is not None:
        # `x >= 2` and `x <= 2`; between two zeros there is -0.0 too
        pinned = [point] if point else [0, -0.0]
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


def _handed_on(eq: tuple[cl.Path, cl.Path], inputs: tuple[Facts, ...]) -> list[Atom]:
    """What a promised equality with an input says of the output, given what is known of the
    input: each fact at or below the input's path, moved to the output's."""
    for mine, theirs in (eq, eq[::-1]):
        if mine.root == "out" and theirs.input is not None:
            if theirs.input >= len(inputs):
                return []
            n = len(theirs.rest)
            return [
                replace(a, path=mine.rest + a.path[n:])
                for a in inputs[theirs.input]
                if a.path[:n] == theirs.rest
            ]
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
    for node in _order(graph):
        name = node["name"]
        data = data_inputs(graph, node)
        needs = [cl.parse(s) for s in node.get("requires") or []]
        promises = [cl.parse(s) for s in node.get("ensures") or []]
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
                    findings += _needs(name, needs, i, e["from"], before, blind)
                    ways += [()] if blind else before
            if not edges:
                at = _position(graph, declared)
                ways = entry[at] if entry and at is not None and at < len(entry) else [()]
                findings += _needs(name, needs, i, None, ways, False)
            # Past its preconditions, they are known of the value too.
            own = tuple(_of(needs, f"in{i}"))
            if (path := unsatisfiable(own)) is not None:
                both = " and ".join(a.source for a in own if a.path == path)
                findings.append(Finding(name, both, UNSATISFIABLE, why="no value meets both needs"))
            arriving.append([(*w, *own) for w in ways])
        findings += [
            Finding(name, x.source, UNDECIDED, why=BETWEEN) for x in needs if bound(x) is None
        ]
        child = children.get(name)
        if child is not None and not node.get("each"):
            findings += [
                replace(f, node=f"{name}.{f.node}", source=_fed(graph, name, child, f))
                for f in check(child, children, arriving)
                if f.source is None and f.why != BETWEEN and f.contract in _needs_of(child, f.node)
            ]
        findings += _promise(name, node, promises, arriving, known)
    return findings


def _fed(graph: dict, name: str, child: dict, f: Finding) -> str | None:
    """Where this graph's edges bring the value that a need of a child's entry node is on."""
    node = next(n for n in child["nodes"] if n["name"] == f.node)
    need = bound(cl.parse(f.contract))
    if need is None or not need.path[0].startswith("in"):
        return None
    at = _position(child, data_inputs(child, node)[int(need.path[0][2:])])
    feeding = [
        e["from"] for e in graph["data_edges"] if e["to"] == name and e.get("to_input", 0) == at
    ]
    return " and ".join(feeding) or None


def _position(graph: dict, declared: str) -> int | None:
    data = [p for p in graph["parameters"] if p not in graph["capabilities"]]
    return data.index(declared) if declared in data else None


def _needs_of(graph: dict, name: str) -> list[str]:
    """Empty for a node of a graph further down, which that graph's own check speaks of."""
    return next((n.get("requires") or [] for n in graph["nodes"] if n["name"] == name), [])


def _of(lines: list[cl.Line], root: str) -> list[Atom]:
    """The bounds among the lines on one side, each from that side's value."""
    found = (b.below(root) for x in lines if (b := bound(x)) is not None)
    return [a for a in found if a is not None]


def _needs(
    name: str,
    needs: list[cl.Line],
    position: int,
    source: str | None,
    ways: list[Facts],
    blind: bool,
) -> list[Finding]:
    """The verdict on each need of one position, for one edge."""
    out = []
    for line in needs:
        need = b.below(f"in{position}") if (b := bound(line)) else None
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


def _calls_named(of: cl.Calls, grants: list[str]) -> frozenset | None:
    found = outward_calls.named(of, grants)
    return None if isinstance(found, str) else frozenset((k, op) for k, op, _ in found)


def _counts(said: list[cl.Line], grants: list[str]) -> tuple[dict, str | None]:
    """How many calls the lines allow, by the operations they count, each as an interval; and
    the lines whose counts do not add up."""
    by: dict[frozenset, list[cl.Line]] = {}
    for x in said:
        if x.each is not None or not isinstance(x.atom, cl.Length):
            continue
        ops = _calls_named(x.atom.of, grants) if isinstance(x.atom.of, cl.Calls) else None
        if ops is not None:
            by.setdefault(ops, []).append(x)
    held = {ops: _lengths([b for x in xs if (b := bound(x))]) for ops, xs in by.items()}
    for ops, count in held.items():
        if count.empty(integers=True):
            return held, " and ".join(x.source for x in by[ops])
        for within, some in held.items():
            if within < ops and some.whole()[0] > count.whole()[1]:
                return held, " and ".join(x.source for x in (*by[ops], *by[within]))
        single = [frozenset([op]) for op in ops]
        if len(ops) == 1 or not all(s in held for s in single):
            continue
        if sum(held[s].whole()[1] for s in single) < count.whole()[0]:
            return held, " and ".join(x.source for s in (ops, *single) for x in by[s])
    return held, None


def _elements(name: str, said: list[cl.Line], grants: list[str], counts: dict) -> list[Finding]:
    """What is said of each element of one list, where it cannot all hold of any."""
    findings = []
    lists: dict[object, list[cl.Line]] = {}
    for x in said:
        if isinstance(x.each, cl.Calls):
            ops = _calls_named(x.each, grants)
            if ops is not None and x.each.argument is None:
                lists.setdefault(ops, []).append(x)
        elif x.each is not None:
            lists.setdefault(x.each, []).append(x)
    for of, lines in lists.items():
        if isinstance(of, frozenset):
            # A line on every call is on each of this operation's too.
            lines = [x for on, xs in lists.items() if isinstance(on, frozenset) and of <= on
                     for x in xs]  # fmt: skip
            least = max((c.whole()[0] for on, c in counts.items() if on <= of), default=0)
        else:
            facts = _of(said, "out")
            sizes = _lengths([a for a in facts if ("out", *a.path) == (of.root, *of.rest)])
            least = sizes.whole()[0]
        facts = _of([replace(x, each=None) for x in lines], "it")
        if least >= 1 and (path := unsatisfiable(facts)) is not None:
            both = " and ".join(a.source for a in facts if a.path == path)
            why = "no element keeps both, and there is at least one"
            findings.append(Finding(name, both, UNSATISFIABLE, why=why))
        fixed: dict[cl.Path, list[cl.Line]] = {}
        for x in lines:
            a = x.atom
            if isinstance(a, cl.Equal):
                mine = a.left if a.left.root == "it" else a.right
                fixed.setdefault(mine, []).append(x)
            elif isinstance(a, cl.Compare) and a.op == "==":
                fixed.setdefault(a.path, []).append(x)
        for xs in fixed.values():
            if len({x.atom for x in xs}) > 1 and any(isinstance(x.atom, cl.Equal) for x in xs):
                both = " and ".join(dict.fromkeys(x.source for x in xs))
                why = "whether the two can be one value is not decided"
                findings.append(Finding(name, both, UNDECIDED, why=why))
    return findings


def _promise(
    name: str, node: dict, promises: list[cl.Line], arriving: list[list[Facts]], known: _Known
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
        own = tuple(_of(said, "out"))
        counts, clash = _counts(said, node["inputs"])
        if (path := unsatisfiable(own)) is not None:
            clash = " and ".join(a.source for a in own if a.path == path)
        findings += [f for f in _elements(name, said, node["inputs"], counts) if f not in findings]
        if clash is not None:
            where = "" if role is None else f"of the variant {role!r}, "
            findings.append(Finding(name, clash, UNSATISFIABLE, why=f"{where}no value keeps both"))
            known.ports[name][role] = [()]
            continue
        sets: list[Facts] = []
        broken: list[str] = []
        for way in inputs:
            facts = own + tuple(a for x in said if (eq := _related(x)) for a in _handed_on(eq, way))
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
