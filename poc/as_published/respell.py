"""The published graphs' contracts, in the live language's spelling.

A published graph is stored as it was published, and also runs through the live runtime. Its
contract lines are respelt on the way in, one way, and never written back
(state-what-is-sent, D5). Every form the published graphs and Paper 3's overlay hold is
covered. One they do not hold, `sent`, has no equal in the live language and is refused."""

from __future__ import annotations

import copy
import re

_SEG = r"[A-Za-z][A-Za-z0-9_]*"
_ROOTED = re.compile(r"^(?:out|it|in(?:0|[1-9]\d*))(?:\.|$)")
_LEN = re.compile(r"^len\(\s*([\w.]+)\s*\)(.*)$", re.DOTALL)
_HEAD = re.compile(rf"^({_SEG}(?:\.{_SEG})*)(\s*(?:==|!=|>=|<=|>|<|\s+in\s).*)$", re.DOTALL)
_PREFIX = re.compile(r"^((?:when|each)\s+[^=<>!'\"\[]*?:\s*)(.*)$", re.DOTALL)
_RELATION = re.compile(rf"^[\w.]+\s*==\s*(?:out|it|in(?:0|[1-9]\d*))(?:\.{_SEG})*$")


def line(old: str, side: str | None) -> str | None:
    """One line respelt, or None for `present`, which held of every declared field. `side` is
    what a bare path was relative to; None for a join's precondition, whose paths name it."""
    text = old.strip()
    if re.search(r'"[^"]*[{}\\]', text):
        raise ValueError(f"{old!r} would be read as a text with holes")
    if m := _PREFIX.match(text):
        inner = line(m.group(2), side)
        return None if inner is None else m.group(1) + inner
    if re.match(r"^sent\b|.*==\s*sent\b", text):
        raise ValueError(f"no live spelling of {old!r}")
    if text.startswith("present("):
        return None

    def rooted(path: str) -> str:
        return path if side is None else f"{side}.{path}"

    if m := _LEN.match(text):
        whole = m.group(1) in ("out", "in0")
        path = m.group(1) if whole or _ROOTED.match(m.group(1)) else rooted(m.group(1))
        return f"len({path}){m.group(2)}"
    # Only a relation and an element atom named their sides: in any other line, `in0` or
    # `out` was a field like another.
    if _RELATION.match(text) or re.match(r"^it\b", text):
        return text
    if m := _HEAD.match(text):
        return rooted(m.group(1)) + m.group(2)
    raise ValueError(f"no live spelling of {old!r}")


def graph(published: dict) -> dict:
    """A copy whose contracts the live language reads. All else is as it was."""
    g = copy.deepcopy(published)
    caps = set(g.get("capabilities", []))
    for node in g["nodes"]:
        join = len([i for i in node["inputs"] if i not in caps]) > 1
        for key, side in (("requires", None if join else "in0"), ("ensures", "out")):
            if key in node:
                node[key] = [new for old in node[key] if (new := line(old, side)) is not None]
                if not node[key]:
                    del node[key]
    return g
