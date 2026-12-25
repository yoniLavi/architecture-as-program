"""The second operator of the coverage run: mutants of a writer's arguments
(second-coverage-run 4.5; the author's choice, 25 December 2026).

`cargo-mutants` replaces a one-expression body whole, so of the twelve travel and Slack
writers it makes none that sends a wrong value. Two rules, fixed before any mutant of that
library was built, are applied to every argument of every call that writes:

- **empty**: the argument becomes the empty value of its type: `""`, `None`, `&[]`, `0.0`,
  `false`;
- **swap**: it changes places with the next argument of the same type, if there is one.

Types and names are the WIT's. A call's rewriting is text for text, and nothing chooses
between arguments: a rule that applies makes its mutant. **We wrote these rules knowing the
vocabulary**, where the tool was independent of it, so the tool's mutants alone are always
reported beside both (`GENRE` tells them apart). Whether a mutant is a defect is settled as
for the tool's: by what its component does.
"""

from __future__ import annotations

import hashlib
import re
from pathlib import Path

from . import seeder

GENRE = "argument"
EMPTY = {"string": '""', "list<string>": "&[]", "f64": "0.0", "bool": "false"}


def _split(text: str) -> list[tuple[int, int]]:
    """The spans of a comma-separated list, trimmed, at its own depth and outside strings."""
    out, depth, start, quoted = [], 0, 0, False
    for i, c in enumerate([*text, ","]):
        if quoted:
            quoted = c != '"' or text[i - 1] == "\\"
        elif c == '"':
            quoted = True
        elif c in "([{<":
            depth += 1
        elif c in ")]}>":
            depth -= 1
        elif c == "," and depth == 0:
            part = text[start:i]
            if part.strip():
                a = start + len(part) - len(part.lstrip())
                out.append((a, a + len(part.strip())))
            start = i + 1
    return out


def signatures(wit: Path = seeder.WIT) -> dict[tuple[str, str], list[tuple[str, str]]]:
    """(interface, function) → its parameters' names and types, for every interface here."""
    out: dict[tuple[str, str], list[tuple[str, str]]] = {}
    for path in sorted(wit.glob("*.wit")):
        text = re.sub(r"//[^\n]*", "", path.read_text())
        for iface in re.finditer(r"\binterface ([\w-]+) \{(.*?)\n\}", text, re.S):
            for f in re.finditer(r"([\w-]+): func\((.*?)\)\s*(?:->|;)", iface[2], re.S):
                spans = [f[2][a:b] for a, b in _split(f[2])]
                pairs = [tuple(re.split(r"\s*:\s*", s, maxsplit=1)) for s in spans]
                out[(iface[1], f[1])] = pairs  # type: ignore[assignment]
    return out


def _close(text: str, at: int) -> int:
    depth = 0
    for i in range(at, len(text)):
        depth += (text[i] == "(") - (text[i] == ")")
        if depth == 0:
            return i
    raise seeder.SeederFault("a call that does not close")


def _place(text: str, at: int) -> tuple[int, int]:
    before = text[:at]
    return before.count("\n") + 1, at - (before.rfind("\n") + 1) + 1


def _diff(source: str, a: int, b: int, new: str) -> str:
    """The edit as one hunk of whole lines, which `seeder.apply` checks it against."""
    first, last = _place(source, a)[0], _place(source, b)[0]
    lines = source.splitlines()
    whole = (source[:a] + new + seeder.MARK + source[b:]).splitlines()
    after = whole[first - 1 : len(whole) - (len(lines) - last)]
    body = [*("-" + x for x in lines[first - 1 : last]), *("+" + x for x in after)]
    head = f"@@ -{first},{last - first + 1} +{first},{len(after)} @@"
    return "\n".join([head, *body]) + "\n"


def mutants(unit: str, rust: Path = seeder.RUST) -> list[seeder.Mutant]:
    """Both rules over every argument of every writing call of one crate."""
    from .widened import write_ops

    writes, known = write_ops(), signatures()
    file = f"{unit}/src/lib.rs"
    source = (rust / file).read_text()
    out = []
    for call in re.finditer(r"\b([a-z_]+)::([a-z_]+)\(", source):
        iface, op = (g.replace("_", "-") for g in call.groups())
        if f"{iface}.{op}" not in writes:
            continue
        start = call.end()
        spans = _split(source[start : _close(source, start - 1)])
        params = known[(iface, op)]
        if len(spans) != len(params):
            raise seeder.SeederFault(f"{file}: {iface}.{op} takes {len(params)} arguments")
        at = [(start + a, start + b) for a, b in spans]
        fn = re.findall(r"\bfn (\w+)", source[: call.start()])[-1]
        function = "<impl Guest for Node>::run" if fn == "run" else fn
        for k, (name, t) in enumerate(params):
            empty = "None" if t.startswith("option<") else EMPTY[t]
            edits = [(at[k][0], at[k][1], empty, f"replace argument {name} with {empty}")]
            same = next((j for j in range(k + 1, len(params)) if params[j][1] == t), None)
            if same is not None:
                (a, b), (c, d) = at[k], at[same]
                swapped = source[c:d] + source[b:c] + source[a:b]
                edits.append((a, d, swapped, f"swap arguments {name} and {params[same][0]}"))
            for a, b, new, did in edits:
                line, column = _place(source, a)
                said = f"{file}:{line}:{column}: {did} in {iface}.{op}, {function}"
                out.append(seeder.Mutant(
                    id=hashlib.sha256(said.encode()).hexdigest()[:12],
                    unit=unit, file=file, function=function, genre=GENRE, name=said,
                    start=(line, column), end=_place(source, b), replacement=new,
                    diff=_diff(source, a, b, new),
                ))  # fmt: skip
    return out
