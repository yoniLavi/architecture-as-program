"""The contract language: one parser, one tree. Stdlib-only.

The evaluator (`poc/contracts.py`), the comparison along edges (`contract_composition.py`),
the validator, the obligations and the Lean statements (`poc/statements.py`) all read the tree
made here, so a line has one meaning (state-what-is-sent, D3).

**A node returns two things**: its output, `out`, and the calls it made outside, `sent`. A
contract speaks of them, and of its inputs `in0`, `in1`, … It may also speak of the calls that
only asked something, `asked` (a read of a store, a question to a model), and of what the one
call of an operation answered, `got.OPERATION` (shorten-lists-by-two-statements, D4 and D10).

    line  ::=  [when out is VARIANT:] [each LIST:] atom
    atom  ::=  path OP literal          out.kept == true
            |  path in [literal, …]     out.importance in ['must', 'skip']
            |  len(path) OP integer     len(out.summary) <= 400     len(sent) == 1
            |  path == path             out.date == in0.date    out.found == got.read
            |  path == "text {hole}"    it.text == "Your ticket is {in0.ticket_id}."
            |  it[.f] in path           it.key in in0.considered     (inside `each`)
    LIST  ::=  out[.f]  |  sent.OPERATION[.argument]  |  sent.KIND.OPERATION[.argument]
                        |  the same of `asked`
    hole  ::=  path  |  TABLE(path)

Every path starts with its side: `out`, `inN`, `it`, the element of an `each`, or `got`, which
stands only on the right of an equality with the output. `sent` and `asked` are counted, or
ranged over; they are no value to compare. A text in double quotes has holes, and its
braces are doubled to be taken as written; one in single quotes is taken as written. In either
a backslash escapes the next character.

What is absent is absent on purpose: arithmetic, a nested `each` or guard, a relation other
than equality, a condition or a loop in a text. Everything here is decided on values in hand,
with no solver.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass
from decimal import Decimal


def minus_zero(v: object) -> bool:
    """0 and -0.0 are equal as numbers and are sent on as different texts, so a line that says
    one does not allow the other: the code would choose which (add-paper-5 5.1)."""
    if isinstance(v, float | Decimal):
        return v == 0 and math.copysign(1, v) < 0
    return False


class ContractError(ValueError):
    """A contract that is not in the language, or that asks what cannot be asked there."""


@dataclass(frozen=True)
class Path:
    """`in0.query.question`: a side, and the fields below it."""

    root: str
    rest: tuple[str, ...] = ()

    def __str__(self) -> str:
        return ".".join((self.root, *self.rest))

    @property
    def input(self) -> int | None:
        """Which input it is of, if it is of one."""
        return int(self.root[2:]) if self.root.startswith("in") else None

    @property
    def answered(self) -> tuple[str | None, str, tuple[str, ...]] | None:
        """Of `got.KIND.OPERATION.field`: which call answered, and the field of the answer."""
        if self.root != "got":
            return None
        kind = self.rest[0] if self.rest[0][0].isupper() else None
        op, *below = self.rest[1:] if kind else self.rest
        return kind, op, tuple(below)


@dataclass(frozen=True)
class Calls:
    """The calls that `sent`, `sent.put` or `sent.Payments.send` names, and the argument of
    each, where a list argument is ranged over. Its `side` is `sent` or `asked`."""

    kind: str | None = None
    operation: str | None = None
    argument: str | None = None
    side: str = "sent"

    def __str__(self) -> str:
        return ".".join(
            p for p in (self.side, self.kind, self.operation, self.argument) if p is not None
        )


@dataclass(frozen=True)
class Lookup:
    """`EscalationTopic(in0.intent)`: the text a table gives for an enum's value."""

    table: str
    path: Path


@dataclass(frozen=True)
class Text:
    """Fixed text and holes, in order."""

    parts: tuple[str | Path | Lookup, ...]


@dataclass(frozen=True)
class Compare:
    path: Path
    op: str
    value: str | int | bool


@dataclass(frozen=True)
class Member:
    path: Path
    values: tuple[str | int | bool, ...]


@dataclass(frozen=True)
class Length:
    of: Path | Calls
    op: str
    n: int


@dataclass(frozen=True)
class Equal:
    left: Path
    right: Path | Text


@dataclass(frozen=True)
class Among:
    """The element, or a field of it, is one of a list's."""

    path: Path
    pool: Path


Atom = Compare | Member | Length | Equal | Among


@dataclass(frozen=True)
class Line:
    source: str
    atom: Atom
    guard: str | None = None
    each: Path | Calls | None = None

    @property
    def paths(self) -> tuple[Path, ...]:
        """Every path it reads, those in a text's holes included, and not what it counts or
        ranges over in `sent` or `asked`."""
        a = self.atom
        found: list[object] = [self.each]
        if isinstance(a, Length):
            found.append(a.of)
        elif isinstance(a, Among):
            found += [a.path, a.pool]
        elif isinstance(a, Equal):
            found.append(a.left)
            right = a.right.parts if isinstance(a.right, Text) else (a.right,)
            found += [h.path if isinstance(h, Lookup) else h for h in right]
        else:
            found.append(a.path)
        return tuple(p for p in found if isinstance(p, Path))

    @property
    def calls(self) -> Calls | None:
        """What it says of `sent` or `asked`, if anything."""
        if isinstance(self.each, Calls):
            return self.each
        of = self.atom.of if isinstance(self.atom, Length) else None
        return of if isinstance(of, Calls) else None

    @property
    def answer(self) -> Path | None:
        """The answer that it holds the output to, if it does."""
        right = self.atom.right if isinstance(self.atom, Equal) else None
        return right if isinstance(right, Path) and right.root == "got" else None


# ── Reading ──────────────────────────────────────────────────────────

_NAME = r"[A-Za-z][A-Za-z0-9_]*"
_TOKEN = re.compile(
    rf"""\s*(?:
      (?P<single>'(?:[^'\\]|\\.)*')
    | (?P<double>"(?:[^"\\]|\\.)*")
    | (?P<int>-?\d+)(?![\w.])
    | (?P<path>{_NAME}(?:\.{_NAME})*)
    | (?P<op>==|!=|>=|<=|>|<)
    | (?P<mark>[()\[\],:])
    )""",
    re.VERBOSE | re.DOTALL,
)
_INPUT = re.compile(r"^in(?:0|[1-9]\d*)$")
OPERATORS = ("==", "!=", ">=", "<=", ">", "<")
_FORMS = (
    "`path <op> literal`, `path in [a, b]`, `len(path) <op> integer`, `path == path`, "
    '`path == "text {hole}"`, and any of these under `when out is <variant>:` or '
    "`each <list>:`, where the element is `it`"
)


def _tokens(source: str) -> list[tuple[str, str]]:
    found, at, end = [], 0, len(source.rstrip())
    while at < end:
        m = _TOKEN.match(source, at)
        if m is None:
            raise ContractError(f"{source!r} is outside the contract language, at {source[at:]!r}")
        found.append((str(m.lastgroup), m.group(m.lastgroup)))  # type: ignore[arg-type]
        at = m.end()
    return found


def _unescaped(text: str) -> str:
    return re.sub(r"\\(.)", r"\1", text, flags=re.DOTALL)


class _Reader:
    def __init__(self, source: str) -> None:
        self.source = source
        self.tokens = _tokens(source)
        self.at = 0

    def error(self, why: str) -> ContractError:
        return ContractError(f"{self.source!r} {why}")

    def respelt(self, path: str, to: str) -> str:
        """This line with one path written another way, for a message to give."""
        return re.sub(rf"(?<![\w.]){re.escape(path)}(?![\w.])", lambda _: to, self.source, count=1)

    def outside(self) -> ContractError:
        return self.error(f"is outside the contract language. It has: {_FORMS}")

    def peek(self) -> tuple[str, str]:
        return self.tokens[self.at] if self.at < len(self.tokens) else ("end", "")

    def next(self) -> tuple[str, str]:
        token = self.peek()
        self.at += 1
        return token

    def take(self, text: str) -> bool:
        """The next token, if it is this one and not a quoted text."""
        kind, value = self.peek()
        if value == text and kind in ("path", "mark", "op"):
            self.at += 1
            return True
        return False

    def expect(self, text: str) -> None:
        if not self.take(text):
            raise self.outside()

    # ── Paths ──

    def path(self, *, sent: bool = False) -> Path | Calls:
        kind, text = self.next()
        if kind != "path":
            raise self.outside()
        return self.rooted(text, sent=sent)

    def rooted(self, text: str, *, sent: bool = False) -> Path | Calls:
        root, *rest = text.split(".")
        if root in ("sent", "asked"):
            if sent:
                return self.calls(root, rest)
            field = rest[-1] if rest else "text"
            some = "read" if root == "asked" else "send"
            line = f"each {root}.{some}: {self.respelt(text, f'it.{field}')}"
            raise self.error(
                f"compares `{text}`, and `{root}` is a list of calls: count it, "
                f"`len({root}) == 1`, or range over it, `{line}`, with the "
                f"node's own operation for `{some}`"
            )
        if root == "got":
            if not rest or (rest[0][0].isupper() and len(rest) < 2):
                raise self.error("names `got` and no operation: `out.text == got.infer`")
            return Path(root, tuple(rest))
        if root in ("out", "it") or _INPUT.match(root):
            return Path(root, tuple(rest))
        raise self.error(
            f"has a path, `{text}`, that names no side: write "
            f"`{self.respelt(text, f'out.{text}')}` for the output, or "
            f"`{self.respelt(text, f'in0.{text}')}` for an input"
        )

    def calls(self, side: str, rest: list[str]) -> Calls:
        kind = rest.pop(0) if rest and rest[0][0].isupper() else None
        if kind and not rest:
            raise self.error(f"names the kind {kind} and none of its operations")
        if len(rest) > 2:
            raise self.error("looks inside an argument of a call")
        return Calls(kind, *rest, *[None] * (2 - len(rest)), side)

    # ── Values ──

    def integer(self) -> int:
        kind, text = self.next()
        if kind != "int":
            raise self.outside()
        return int(text)

    def literal(self) -> str | int | bool:
        kind, text = self.next()
        if kind == "int":
            return int(text)
        if kind == "path" and text in ("true", "false"):
            return text == "true"
        if kind == "single":
            return _unescaped(text[1:-1])
        if kind == "double":
            read = self.text(text)
            if isinstance(read, str):
                return read
            raise self.error("has a text with holes where only a fixed value may stand")
        raise self.outside()

    def text(self, quoted: str) -> str | Text:
        """A text in double quotes: a plain string if it has no hole."""
        body, parts, fixed, i = quoted[1:-1], [], "", 0
        while i < len(body):
            c = body[i]
            if c == "\\":
                fixed, i = fixed + body[i + 1], i + 2
            elif c in "{}" and body[i + 1 : i + 2] == c:
                fixed, i = fixed + c, i + 2
            elif c == "{":
                end = body.find("}", i)
                if end < 0:
                    raise self.error("opens a hole and does not close it")
                parts += [fixed, self.hole(body[i + 1 : end])]
                fixed, i = "", end + 1
            elif c == "}":
                raise self.error("closes a hole it did not open; `}}` is a brace as written")
            else:
                fixed, i = fixed + c, i + 1
        if not parts:
            return fixed
        return Text(tuple(p for p in (*parts, fixed) if p != ""))

    def hole(self, text: str) -> Path | Lookup:
        m = re.fullmatch(rf"\s*(?:({_NAME})\(\s*({_NAME}(?:\.{_NAME})*)\s*\)|"
                         rf"({_NAME}(?:\.{_NAME})*))\s*", text)  # fmt: skip
        if m is None:
            raise self.error(
                f"has the hole {{{text}}}: a hole is a path, or a table of one, "
                f"with no condition, loop or format"
            )
        path = self.rooted(m.group(2) or m.group(3))
        assert isinstance(path, Path)
        return Lookup(m.group(1), path) if m.group(1) else path

    # ── Atoms ──

    def atom(self) -> Atom:
        if self.peek() == ("path", "present"):
            raise self.error(
                "asks whether a field is present, which every declared field is; the form is gone, "
                "and the line can be left out"
            )
        if self.take("len"):
            self.expect("(")
            of = self.path(sent=True)
            self.expect(")")
            if isinstance(of, Calls) and of.argument is not None:
                raise self.error("asks the length of an argument: range over the calls first")
            return Length(of, self.operator(), self.integer())
        left = self.path()
        assert isinstance(left, Path)
        if self.take("in"):
            if self.take("["):
                return Member(left, self.members())
            pool = self.path()
            assert isinstance(pool, Path)
            return Among(left, pool)
        op = self.operator()
        kind, text = self.peek()
        if kind == "path" and text not in ("true", "false"):
            right = self.path()
            assert isinstance(right, Path)
            return Equal(left, self.related(op, right))  # type: ignore[arg-type]
        if kind == "double" and isinstance(read := self.text(text), Text):
            self.at += 1
            return Equal(left, self.related(op, read))
        return Compare(left, op, self.literal())

    def related(self, op: str, right: Path | Text) -> Path | Text:
        if op != "==":
            raise self.error("relates two values by something other than equality")
        return right

    def operator(self) -> str:
        kind, text = self.next()
        if kind != "op":
            raise self.outside()
        return text

    def members(self) -> tuple[str | int | bool, ...]:
        found: list[str | int | bool] = []
        while not self.take("]"):
            if found:
                self.expect(",")
            found.append(self.literal())
        return tuple(found)


def parse(source: str) -> Line:
    """One line of a contract, or `ContractError` saying what is wrong with it."""
    r = _Reader(source.strip())
    if not r.tokens:
        raise ContractError("an empty contract line")
    guard = each = None
    if r.take("when"):
        if not (r.take("out") and r.take("is") and r.peek()[0] == "path"):
            raise r.error(
                "guards on something but the output's variant: `when out is <variant>: …`"
            )
        guard = r.next()[1]
        r.expect(":")
        if r.peek() == ("path", "when"):
            raise r.error("holds a guard inside a guard")
    if r.take("each"):
        each = r.path(sent=True)
        if isinstance(each, Path) and each.root != "out":
            raise r.error("ranges over something but a list on the output or in `sent` or `asked`")
        if isinstance(each, Calls) and each.operation is None:
            raise r.error(
                "ranges over calls of every kind: name the operation, "
                f"`each {each.side}.{'read' if each.side == 'asked' else 'send'}: …`"
            )
        r.expect(":")
        if r.peek()[1] in ("when", "each") and r.peek()[0] == "path":
            raise r.error("nests a guard or an `each` inside an `each`")
    atom = r.atom()
    if r.peek()[0] != "end":
        raise r.outside()
    line = Line(source, atom, guard, each)
    _settle(line, r)
    return line


def _settle(line: Line, r: _Reader) -> None:
    """Whether the sides an atom reads are ones it can."""
    a = line.atom
    if any(p.root == "got" for p in line.paths) and not (
        line.answer and line.each is None and isinstance(a, Equal) and a.left.root == "out"
    ):
        raise r.error(
            "speaks of what was answered otherwise than by holding the output to it: "
            "`out.found == got.read`"
        )
    if isinstance(a, Among) and (a.path.root != "it" or a.pool.input is None):
        raise r.error("asks whether something but an `each`'s element is in an input's list")
    if line.each is None:
        if any(p.root == "it" for p in line.paths):
            raise r.error("names `it` outside an `each <list>: …`")
    elif isinstance(a, Equal):
        ends = [a.left] if isinstance(a.right, Text) else [a.left, a.right]
        if sum(p.root == "it" for p in ends) != 1:
            raise r.error("relates two values of which one must be `it`, the element")
    elif isinstance(a, Length) and isinstance(a.of, Calls):
        raise r.error("counts calls inside an `each`")
    else:
        mine = a.of if isinstance(a, Length) else a.path
        if isinstance(mine, Path) and mine.root != "it":
            raise r.error("is under an `each` and does not read `it`, the element")
    if isinstance(a, Equal) and a.left == a.right:
        raise r.error("relates a path to itself; it would always hold")


def parse_all(sources: object, *, what: str) -> tuple[Line, ...]:
    """A node's `requires` or `ensures`."""
    if sources is None:
        return ()
    if not isinstance(sources, list) or not all(isinstance(s, str) and s.strip() for s in sources):
        raise ContractError(f"`{what}` must be a list of non-empty contract lines")
    lines = tuple(parse(s) for s in sources)
    for line in lines:
        sides = {p.root for p in line.paths}
        of_output = sides & {"out", "it"} or line.guard or line.calls
        if what == "requires" and of_output:
            raise ContractError(
                f"{line.source!r}: a precondition sees only the inputs, "
                "not `out`, `sent` or `asked`"
            )
        if what == "ensures" and not of_output:
            raise ContractError(f"{line.source!r}: a promise is of the output, not of an input")
    return lines
