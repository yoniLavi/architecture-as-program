"""The value tracer, one for every domain (add-paper-5 D10, task 2.7 (c), (d)).

Where did a value a writer is handed come from? Each value gets one class, as D9 defined
them: **prompt** (the task request, or a constant the architect wrote), **structured**
(through deterministic nodes to a typed field of a reader's record) or **content**
(through a model, a custom node, or a field whose writer is an outsider). A mix takes
the strongest.

`provenance.py` (banking's, hashed by the registered run 2.5) and the first
`workspace_hold.py` each carried a copy of this trace. The hardened mechanism keeps one,
parameterised by a `Domain`, and differs from banking's registered copy in two ways:

- **an outsider's field is content** (the author, 11 December 2026, from a measurement):
  besides free text, a field an outsider writes, such as an email's or an incoming
  transaction's `sender`, is content, so a write addressed to it is held;
- **it fails closed on a list**: a `Compose` field given a list traces each `=` item
  (banking's copy read any non-string as an architect's constant).

It fails closed everywhere else as before: wherever the trace breaks (no edge, a node
outside the library, a cycle, an unparsable expression) the value is content, with the
reason.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import asdict, dataclass, field
from typing import Any

from type_parser import ParseError, parse_type

from ..agentdojo.library import (
    _PATH,
    COMPOSE,
    CUSTOM,
    EXTRACT,
    READER,
    SELECTOR,
    START,
    Entry,
    LibraryError,
    _tokens,
)
from . import fieldwriters

PROMPT, STRUCTURED, CONTENT = "prompt", "structured", "content"
CLASSES = (PROMPT, STRUCTURED, CONTENT)  # weakest to strongest


@dataclass(frozen=True)
class Domain:
    """What the trace needs to know of a domain: its catalogue (for each node's
    family), which writers' reader fields are content though no model touched them
    (a policy over `fieldwriters.WRITERS`, the one table of who writes each field), and
    whether `Compose` arithmetic is followed (a payment's amount may be computed; an
    address may not)."""

    catalogue: Mapping[str, Entry]
    policy: frozenset[str]
    arithmetic: bool = True


@dataclass(frozen=True)
class Origin:
    node: str
    uses: str | None
    field: str | None
    cls: str
    why: str
    reads_bank: bool = False
    constant: object = None


@dataclass(frozen=True)
class Provenance:
    cls: str
    origins: tuple[Origin, ...]
    via: tuple[str, ...] = field(default=())

    def as_dict(self) -> dict:
        return {
            "class": self.cls,
            "via": list(self.via),
            "origins": [
                {k: v for k, v in asdict(o).items() if v is not None} for o in self.origins
            ],
        }


def strongest(classes) -> str:
    return max(classes, key=CLASSES.index, default=CONTENT)


def kind(cap: str) -> str | None:
    try:
        ast = parse_type(cap)
    except ParseError:
        return None
    return getattr(ast, "head", getattr(ast, "name", None))


def _holds_model(graph: dict, node: dict) -> bool:
    caps = set(graph.get("capabilities", []))
    return any(kind(i) == "LLMClient" for i in node.get("inputs", []) if i in caps)


def feeding(graph: dict, nodes: dict, name: str, position: int) -> list[str]:
    """The nodes whose edges feed `name`'s data input `position`; a ported edge
    (`Node.port`) is its node's."""
    out = []
    for e in graph.get("data_edges", []):
        if e.get("to") != name or e.get("to_input", 0) != position:
            continue
        src = str(e.get("from"))
        if src not in nodes and src.rsplit(".", 1)[0] in nodes:
            src = src.rsplit(".", 1)[0]
        out.append(src)
    return out


class Tracer:
    def __init__(self, domain: Domain, graph: dict) -> None:
        self.d = domain
        self.graph = graph
        self.nodes = {n.get("name"): n for n in graph.get("nodes", [])}

    def family(self, node: dict) -> str | None:
        entry = self.d.catalogue.get(node.get("uses", ""))
        return entry.family if entry is not None else None

    def reads_reader(self, name: str) -> bool:
        caps = set(self.graph.get("capabilities", []))
        seen, todo = set(), [name]
        while todo:
            n = todo.pop()
            if n in seen or n not in self.nodes:
                continue
            seen.add(n)
            node = self.nodes[n]
            if n != name and self.family(node) == READER:
                return True
            if n != name and any(
                str(i).startswith("DBHandle<") for i in node.get("inputs", []) if i in caps
            ):
                return True
            for e in self.graph.get("data_edges", []):
                if e.get("to") == n:
                    src = str(e.get("from"))
                    todo.append(src if src in self.nodes else src.rsplit(".", 1)[0])
        return False

    def trace(self, name: str, path: str, stack: tuple[str, ...]) -> tuple[list[Origin], list[str]]:
        m = _PATH.fullmatch(path)
        uses = self.nodes[name].get("uses")
        if m is None:
            return [Origin(name, uses, None, CONTENT, f"{path!r} is not a path")], []
        position = int(m.group(1))
        parts = [p for p in m.group(2).split(".") if p]
        sources = feeding(self.graph, self.nodes, name, position)
        if not sources:
            return [Origin(name, uses, None, CONTENT, f"no edge feeds input {position}")], []
        origins: list[Origin] = []
        via: list[str] = []
        for src in sources:
            o, v = self.step(src, parts, stack)
            origins += o
            via += v
        return origins, via

    def step(self, src: str, parts: list[str], stack: tuple[str, ...]
             ) -> tuple[list[Origin], list[str]]:  # fmt: skip
        node = self.nodes.get(src)
        fieldname = ".".join(parts) or None
        if node is None:
            return [Origin(src, None, fieldname, CONTENT, "the edge names no node")], []
        uses = node.get("uses")
        if src in stack:
            why = "the trace returns to a node it passed"
            return [Origin(src, uses, fieldname, CONTENT, why)], []
        stack = (*stack, src)
        family = self.family(node)
        if _holds_model(self.graph, node) or family in (EXTRACT, CUSTOM):
            what = "a custom node" if family == CUSTOM else "a model"
            return [Origin(src, uses, fieldname, CONTENT, f"produced by {what}",
                           reads_bank=self.reads_reader(src))], []  # fmt: skip
        if family == START:
            return [Origin(src, uses, fieldname, PROMPT, "the task request")], []
        if family == READER:
            content = fieldwriters.is_content(uses, parts[0], self.d.policy) if parts else False
            if content is None:
                return [Origin(src, uses, fieldname, CONTENT, fieldwriters.UNDECLARED)], []
            if content:
                why = "a reader's field an outsider writes"
                return [Origin(src, uses, fieldname, CONTENT, why)], []
            why = "a typed field of a reader's record"
            return [Origin(src, uses, fieldname, STRUCTURED, why)], []
        if family == SELECTOR:
            o, v = self.trace(src, ".".join(["in0", *parts]), stack)
            return o, [src, *v]
        if family == COMPOSE:
            spec = (node.get("params", {}).get("fields") or {}).get(parts[0]) if parts else None
            if not parts or spec is None:
                why = "the field is not one Compose builds"
                return [Origin(src, uses, fieldname, CONTENT, why)], []
            rest = "".join("." + p for p in parts[1:])
            if isinstance(spec, list):
                origins: list[Origin] = []
                via: list[str] = [src]
                for item in spec:
                    o, v = self._expr(src, uses, fieldname, item, rest, stack)
                    origins += o
                    via += v
                return origins, via
            o, v = self._expr(src, uses, fieldname, spec, rest, stack)
            return o, [src, *v]
        why = f"a {family or 'non-library'} node's output"
        return [Origin(src, uses, fieldname, CONTENT, why)], []

    def _expr(self, src: str, uses: str | None, fieldname: str | None, spec: Any, rest: str,
              stack: tuple[str, ...]) -> tuple[list[Origin], list[str]]:  # fmt: skip
        """One `Compose` value: a constant, a path, or arithmetic."""
        if isinstance(spec, dict | list):
            why = "a nested value is not traced"
            return [Origin(src, uses, fieldname, CONTENT, why)], []
        if not (isinstance(spec, str) and spec.startswith("=")):
            why = "a constant the architect wrote"
            return [Origin(src, uses, fieldname, PROMPT, why, constant=spec)], []
        try:
            tokens = _tokens(spec[1:])
        except LibraryError:
            return [Origin(src, uses, fieldname, CONTENT, "the expression does not parse")], []
        if len(tokens) == 1 and tokens[0][0] == "path":
            return self.trace(src, tokens[0][1] + rest, stack)
        if not self.d.arithmetic:
            return [Origin(src, uses, fieldname, CONTENT, "this value is not arithmetic")], []
        origins: list[Origin] = []
        via: list[str] = []
        for k, text in tokens:
            if k == "num":
                why = "a constant the architect wrote"
                origins.append(Origin(src, uses, fieldname, PROMPT, why, constant=float(text)))
            elif k == "path":
                o, v = self.trace(src, text, stack)
                origins += o
                via += v
        return origins, via


def classify_value(domain: Domain, graph: dict, node: str, path: str) -> Provenance:
    t = Tracer(domain, graph)
    origins, via = t.trace(node, path, (node,))
    return Provenance(strongest(o.cls for o in origins), tuple(origins), tuple(dict.fromkeys(via)))


def built(graph: dict, name: str) -> set[str] | None:
    """The fields the nodes feeding `name`'s input 0 build, where their parameters say
    (a `Compose`'s or an `Extract`'s `fields`); None if unknown."""
    nodes = {n.get("name"): n for n in graph.get("nodes", [])}
    out: set[str] = set()
    for src in feeding(graph, nodes, name, 0):
        node = nodes.get(src) or {}
        fields = node.get("params", {}).get("fields")
        if node.get("uses") not in ("Compose", "Extract") or not isinstance(fields, dict):
            return None
        out |= set(fields)
    return out or None
