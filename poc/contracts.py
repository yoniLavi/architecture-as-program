"""Contracts on a node, evaluated on the values of a run.

The language is `scripts/contract_language.py`, which has its grammar. This module gives each
line its truth on values in hand, and its **blame**: a failed `requires` indicts whatever
supplied the input, a failed `ensures` the node's body (Meyer's Design by Contract; blame from
Racket's contracts). A failure names the thing to mend.

**A node returns two things**, `out` and `sent`: its output, and the calls it made outside,
as a Writer's log. `sent` holds every call the body attempted, whatever came of it, each with
the arguments its operation declares and null for one left out. A body that raises returns
neither, so its promises are not evaluated; the trace has what it had sent.

The size is the design: no arithmetic, no quantifier but `each`, no escape to Python. More
would need a solver. Whether one node's promise implies the next one's need is decided apart,
by the validator (`scripts/contract_composition.py`).

Closed experiments and published papers were judged by an earlier version, which is kept in
`poc/as_published/contracts.py`.
"""

from __future__ import annotations

import dataclasses
import operator
from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum
from functools import cache, partial

import contract_language as cl
from contract_language import ContractError, Line, parse, parse_all
from graph_obligations import load_shapes
from outward_calls import ANSWERS

__all__ = [
    "BLAME_CALLER",
    "BLAME_IMPLEMENTATION",
    "BLAME_TRUSTED_BASE",
    "Call",
    "ContractError",
    "ContractViolation",
    "Line",
    "TrustedBaseFault",
    "check",
    "holds",
    "parse",
    "parse_all",
]

# Blame: which side a violation indicts. A contract that says only "something is
# wrong" is much less useful than one that says which of the two parties to a
# node's boundary broke the agreement.
BLAME_CALLER = "caller"  # a precondition failed: the wiring supplied a bad input
BLAME_IMPLEMENTATION = "implementation"  # a postcondition failed: the body is wrong


# Not frozen: a context manager that an exception crosses sets its `__traceback__`.
@dataclass(unsafe_hash=True)
class ContractViolation(Exception):
    """A contract that evaluated cleanly and came out false.

    Carries the blame so a reader is told which side broke the agreement, not
    merely that it broke."""

    node: str
    kind: str  # "requires" | "ensures"
    predicate: str
    blame: str

    def __str__(self) -> str:
        subject = "input" if self.kind == "requires" else "output"
        return (
            f"node {self.node!r} violated its {self.kind} contract on the {subject}: "
            f"{self.predicate!r} (blame: {self.blame})"
        )


BLAME_TRUSTED_BASE = "trusted base"  # a proved postcondition failed (weave 5.3)


@dataclass(unsafe_hash=True)
class TrustedBaseFault(ContractViolation):
    """A proved `ensures` failed on the body the proof is about (weave 5.3, D9).

    The proof says the body cannot do this, so the fault lies outside the body as
    proved: in the proof's trusted base (Charon and Aeneas, `rustc`, `wit-bindgen`), the
    shell around the core, or the reach of the differential test that links the core
    to the shipped body. A subclass, so every handler of a violation still sees it."""

    proof: str = ""

    def __str__(self) -> str:
        return (
            f"trusted-base fault: node {self.node!r} violated its proved ensures "
            f"{self.predicate!r}, proved by {self.proof}; the proof's trusted base, the "
            f"shell or the core-to-body link is wrong, not the body as proved"
        )


_MISSING = object()  # a path that does not resolve, which is not a null


class Kept(partial):
    """An answer that is still as the log keeps it, read only where a line speaks of it."""


@dataclass(frozen=True)
class Call:
    """One call a body attempted: the kind of the grant it went through, the operation, and
    every argument the operation declares, null where the body left it out. `answer` is what
    passed the handle, if the call was answered."""

    kind: str
    operation: str
    args: Mapping[str, object] = field(default_factory=dict)
    answer: object = field(default=_MISSING, compare=False, repr=False)


@dataclass(frozen=True)
class Sides:
    """What a node's contract can read."""

    inputs: tuple[object, ...]
    out: object = None
    sent: tuple[Call, ...] = ()
    variant: str | None = None
    asked: tuple[Call, ...] = ()

    def calls(self, side: str) -> tuple[Call, ...]:
        return self.asked if side == "asked" else self.sent


# ── Values ──────────────────────────────────────────────────────────

_COMPARATORS = {
    "==": operator.eq,
    "!=": operator.ne,
    ">=": operator.ge,
    "<=": operator.le,
    ">": operator.gt,
    "<": operator.lt,
}


def _raw(value: object, path: cl.Path) -> object:
    for part in path.rest:
        if isinstance(value, Mapping):
            value = value.get(part, _MISSING)
        else:
            value = getattr(value, part, _MISSING)
        if value is _MISSING:
            break
    return value


def _answer(sides: Sides, path: cl.Path) -> object:
    """What the one call that `got` speaks of answered; nothing, if there was not one, or if it
    was refused."""
    kind, op, _ = path.answered  # type: ignore[misc]
    made = [
        c
        for c in (*sides.sent, *sides.asked)
        if c.operation == op and kind in (None, c.kind) and (c.kind, op) in ANSWERS
    ]
    if len(made) != 1:
        return _MISSING
    answer = made[0].answer
    return answer() if isinstance(answer, Kept) else answer


def _root(sides: Sides, path: cl.Path, it: object) -> object:
    if path.input is not None:
        return sides.inputs[path.input]
    return it if path.root == "it" else sides.out


def _at(sides: Sides, path: cl.Path, it: object) -> object:
    """The value at a path, an enum as its value (`billing_question`, the Python spelling)."""
    if path.root == "got":
        below = cl.Path("got", path.answered[2])  # type: ignore[index]
        value = _raw(_answer(sides, path), below)
    else:
        value = _raw(_root(sides, path, it), path)
    return _plain(value.value if isinstance(value, Enum) else value)


def _plain(value: object) -> object:
    """A text as what it holds: a subclass may answer `==` as it likes."""
    return str.__str__(value) if isinstance(value, str) else value


def _equal(a: object, b: object) -> bool:
    """Whether two paths hold one value. Two nulls are equal; a path that does not resolve
    equals nothing. Compared all the way down: a number as a number (`98.7` and
    `Decimal('98.7')`), a boolean never as a number, an enum as its value."""
    return a is not _MISSING and b is not _MISSING and _normal(a) == _normal(b)


def _normal(v: object) -> object:
    if isinstance(v, bool):
        return ("bool", v)
    if isinstance(v, Enum):
        return _normal(v.value)
    if isinstance(v, int | float | Decimal):
        try:
            d = Decimal(str(v))
            return ("num", d, cl.minus_zero(v))
        except ArithmeticError:  # pragma: no cover
            return ("num", str(v))
    if isinstance(v, dict):
        return ("map", tuple(sorted((str(k), _normal(x)) for k, x in v.items())))
    if isinstance(v, list | tuple):
        return ("seq", tuple(_normal(x) for x in v))
    if isinstance(v, str):
        return _plain(v)
    if dataclasses.is_dataclass(v) and not isinstance(v, type):
        pairs = ((f.name, _normal(getattr(v, f.name))) for f in dataclasses.fields(v))
        return ("map", tuple(sorted(pairs, key=lambda p: p[0])))  # as a dict's keys are
    return v


@cache
def _committed_texts() -> dict[str, dict[str, str]]:
    return load_shapes().texts


_TABLES: ContextVar[dict[str, dict[str, str]] | None] = ContextVar("contract_texts", default=None)


def texts() -> dict[str, dict[str, str]]:
    given = _TABLES.get()
    return _committed_texts() if given is None else given


@contextmanager
def tables(rows: dict[str, dict[str, str]]) -> Iterator[None]:
    """Contracts read inside use these tables of words: a changed copy of the graphs has its
    own records, and its lines are about those."""
    token = _TABLES.set(rows)
    try:
        yield
    finally:
        _TABLES.reset(token)


def _filled(sides: Sides, text: cl.Text, it: object) -> object:
    """A text with its holes filled, or `_MISSING` if one of them holds no text."""
    filled = ""
    for part in text.parts:
        if isinstance(part, cl.Lookup):
            key = _at(sides, part.path, it)
            part = texts().get(part.table, {}).get(key) if isinstance(key, str) else None
        elif isinstance(part, cl.Path):
            part = _raw(_root(sides, part, it), part)
        if not isinstance(part, str) or isinstance(part, Enum):
            return _MISSING
        filled += str.__str__(part)
    return filled


def worth(source: cl.Path | cl.Text, sides: Sides) -> object:
    """What a path or a text of a contract line comes to, for the runtime to fill it in with what
    the line will be held to. An enum is its value."""
    text = isinstance(source, cl.Text)
    found = _filled(sides, source, None) if text else _at(sides, source, None)
    if found is _MISSING:
        raise LookupError(f"`{source}` comes to nothing here")
    return found


# ── Truth ───────────────────────────────────────────────────────────


def _named(sides: Sides, calls: cl.Calls) -> list[Call]:
    made = sides.calls(calls.side)
    return [
        c for c in made if calls.kind in (None, c.kind) and calls.operation in (None, c.operation)
    ]


def _atom(sides: Sides, a: cl.Atom, it: object = None) -> bool:
    if isinstance(a, cl.Length):
        value = _named(sides, a.of) if isinstance(a.of, cl.Calls) else _at(sides, a.of, it)
        return hasattr(value, "__len__") and _COMPARATORS[a.op](len(value), a.n)  # type: ignore[arg-type]
    if isinstance(a, cl.Among):
        pool = _at(sides, a.pool, it)
        mine = _at(sides, a.path, it)
        return isinstance(pool, list | tuple) and any(_equal(mine, x) for x in pool)
    if isinstance(a, cl.Equal):
        right = (
            _filled(sides, a.right, it) if isinstance(a.right, cl.Text) else _at(sides, a.right, it)
        )
        return _equal(_at(sides, a.left, it), right)
    value = _at(sides, a.path, it)
    if value is _MISSING or value is None:
        return False  # no bound holds of a value that is not there
    if isinstance(a, cl.Member):
        return any(value == x and cl.minus_zero(value) == cl.minus_zero(x) for x in a.values)
    if a.op == "==" and cl.minus_zero(value) != cl.minus_zero(a.value):
        return False
    try:
        return bool(_COMPARATORS[a.op](value, a.value))
    except TypeError:
        return False


def _elements(sides: Sides, each: cl.Path | cl.Calls) -> list | None:
    """What an `each` ranges over, or None where a path names no list: that is no empty list,
    so the line fails."""
    if isinstance(each, cl.Path):
        items = _at(sides, each, None)
        return list(items) if isinstance(items, list | tuple) else None
    calls = _named(sides, each)
    if each.argument is None:
        return [c.args for c in calls]
    lists = [c.args.get(each.argument) for c in calls]
    if not all(isinstance(x, list | tuple) for x in lists):
        return None
    return [item for x in lists for item in x]  # type: ignore[union-attr]


def holds(line: Line, sides: Sides) -> bool:
    if line.guard is not None:
        if sides.variant is None:
            # The node declares this variant (the validator holds it to), so an output that
            # carries no tag is the body's fault, never "some other variant".
            return False
        if sides.variant != line.guard:
            return True
    if line.each is None:
        return _atom(sides, line.atom)
    items = _elements(sides, line.each)
    return items is not None and all(_atom(sides, line.atom, it) for it in items)


def _known_at_call(line: Line) -> bool:
    """Whether a line on `sent` or `asked` can be judged when a call is attempted: it
    reads the calls and the node's inputs, and nothing of an output that does not exist yet."""
    return (
        line.calls is not None and line.guard is None and all(p.root != "out" for p in line.paths)
    )


def _too_many(line: Line, sides: Sides) -> bool:
    """Whether the calls so far are already more than a count allows. A count that is still too
    low is no break until the node returns."""
    a = line.atom
    if not isinstance(a, cl.Length) or not isinstance(a.of, cl.Calls):
        return False
    n = len(_named(sides, a.of))
    return (a.op in ("==", "<=") and n > a.n) or (a.op == "<" and n >= a.n)


def check_call(lines: tuple[Line, ...], sides: Sides, *, node: str) -> None:
    """Judge the calls attempted so far, the latest one not yet passed on, by the promises
    that need no output (say-which-code-to-read, D5). Raises on the first that is broken; the
    rest are judged by `check` when the node returns."""
    for line in lines:
        if not _known_at_call(line):
            continue
        broken = _too_many(line, sides) if line.each is None else not holds(line, sides)
        if broken:
            raise ContractViolation(
                node=node, kind="ensures", predicate=line.source, blame=BLAME_IMPLEMENTATION
            )


def check(lines: tuple[Line, ...], sides: Sides, *, node: str, kind: str) -> None:
    """Evaluate a node's `requires` or `ensures`, raising on the first line that fails."""
    for line in lines:
        for path in line.paths:
            if path.input is not None and path.input >= len(sides.inputs):
                raise ContractError(
                    f"node {node!r}: {line.source!r} names {path.root}, but the node has "
                    f"{len(sides.inputs)} data input(s)"
                )
        if not holds(line, sides):
            blame = BLAME_CALLER if kind == "requires" else BLAME_IMPLEMENTATION
            raise ContractViolation(node=node, kind=kind, predicate=line.source, blame=blame)
