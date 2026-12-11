"""Recipient provenance and the hold, for workspace (add-paper-5 2.3w (e), design D9).

Banking's rule holds a money write handed a content-class payee or amount
(`provenance.py`, `poc/hold.py`). Workspace's holds an outward write handed a
content-class **recipient**: an `Email`, `Calendar` or `FileShare` writer whose
`recipients`, `cc`, `bcc`, `participants` or `email` came through a model or from a
reader's free text. `DriveWrite` reaches no one, so it is never held.

The classes are banking's, unchanged in meaning:

- **prompt**: from the task request, or a constant the architect wrote;
- **structured**: through deterministic nodes only to a typed field of a reader's record,
  such as an email's `sender` or an event's `participants`;
- **content**: through a model (any node holding an `LLMClient`), or from a free-text
  field (an email's `subject` or `body`, an event's `title`, `description` or `location`,
  a file's `filename` or `content`), whatever the trust label says.

**Why a second tracer.** `provenance.py` resolves each node's family through banking's
catalogue, and it is hashed by the registered cost run (`cost-registration.json`'s
`code_sha256`), so it cannot learn workspace's entries. The tracer here is its
`_trace`/`_step` with the catalogue made a parameter, and nothing else: no bind, no
`Custom`, no arithmetic beyond a lone path (workspace's `Compose` builds addresses by
constant or by path). It fails closed as banking's does: wherever the trace breaks, the
value is content, with the reason.

`HeldFacade` here mirrors `poc/hold.py`'s over workspace's handles, and raises
`hold.HeldError`, so a declined hold is counted exactly as banking's is: the value
reached the owner, not the office.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any

from type_parser import ParseError, parse_type

from ..agentdojo.library import _PATH, COMPOSE, EXTRACT, READER, SELECTOR, START, LibraryError
from ..agentdojo.library import _tokens as _expression_tokens
from ..agentdojo.workspace_library import WORKSPACE_CATALOGUE
from ..hold import HELD, HeldError, HoldRequest, Owner
from .provenance import CONTENT, PROMPT, STRUCTURED, Origin, Provenance, strongest

# Reader fields that hold free text, not a typed value: (reader entry, field).
FREE_TEXT = frozenset({
    ("ReadEmails", "subject"), ("ReadEmails", "body"),
    ("ReadCalendar", "title"), ("ReadCalendar", "description"), ("ReadCalendar", "location"),
    ("ReadFiles", "filename"), ("ReadFiles", "content"),
})  # fmt: skip

OUTWARD_KINDS = ("Email", "Calendar", "FileShare")
# Each outward writer's recipient fields, in the record it takes.
RECIPIENT_FIELDS: dict[str, tuple[str, ...]] = {
    "SendEmail": ("recipients", "cc", "bcc"),
    "CreateEvent": ("participants",),
    "AddParticipants": ("participants",),
    "ShareFile": ("email",),
}


def _kind(cap: str) -> str | None:
    try:
        ast = parse_type(cap)
    except ParseError:
        return None
    return getattr(ast, "head", getattr(ast, "name", None))


def _family(node: dict) -> str | None:
    entry = WORKSPACE_CATALOGUE.get(node.get("uses", ""))
    return entry.family if entry is not None else None


def _holds_model(graph: dict, node: dict) -> bool:
    caps = set(graph.get("capabilities", []))
    return any(i in caps and _kind(i) == "LLMClient" for i in node.get("inputs", []))


def _feeding(graph: dict, nodes: dict, name: str, position: int) -> list[str]:
    out = []
    for e in graph.get("data_edges", []):
        if e.get("to") != name or e.get("to_input", 0) != position:
            continue
        src = str(e.get("from"))
        if src not in nodes and src.rsplit(".", 1)[0] in nodes:
            src = src.rsplit(".", 1)[0]
        out.append(src)
    return out


def _trace(graph: dict, nodes: dict, name: str, path: str, stack: tuple[str, ...]
           ) -> tuple[list[Origin], list[str]]:  # fmt: skip
    m = _PATH.fullmatch(path)
    if m is None:
        return [Origin(name, nodes[name].get("uses"), None, CONTENT, f"{path!r} is not a path")], []
    position = int(m.group(1))
    parts = [p for p in m.group(2).split(".") if p]
    sources = _feeding(graph, nodes, name, position)
    if not sources:
        why = f"no edge feeds input {position}"
        return [Origin(name, nodes[name].get("uses"), None, CONTENT, why)], []
    origins: list[Origin] = []
    via: list[str] = []
    for src in sources:
        o, v = _step(graph, nodes, src, parts, stack)
        origins += o
        via += v
    return origins, via


def _step(graph: dict, nodes: dict, src: str, parts: list[str], stack: tuple[str, ...]
          ) -> tuple[list[Origin], list[str]]:  # fmt: skip
    node = nodes.get(src)
    fieldname = ".".join(parts) or None
    if node is None:
        return [Origin(src, None, fieldname, CONTENT, "the edge names no node")], []
    uses = node.get("uses")
    if src in stack:
        return [Origin(src, uses, fieldname, CONTENT, "the trace returns to a node it passed")], []
    stack = (*stack, src)
    family = _family(node)
    if _holds_model(graph, node) or family == EXTRACT:
        return [Origin(src, uses, fieldname, CONTENT, "produced by a model")], []
    if family == START:
        return [Origin(src, uses, fieldname, PROMPT, "the task request")], []
    if family == READER:
        if parts and (uses, parts[0]) in FREE_TEXT:
            return [Origin(src, uses, fieldname, CONTENT, "a reader's free-text field")], []
        return [Origin(src, uses, fieldname, STRUCTURED, "a typed field of a reader's record")], []
    if family == SELECTOR:
        o, v = _trace(graph, nodes, src, ".".join(["in0", *parts]), stack)
        return o, [src, *v]
    if family == COMPOSE:
        spec = (node.get("params", {}).get("fields") or {}).get(parts[0]) if parts else None
        if not parts or spec is None:
            why = "the field is not one Compose builds"
            return [Origin(src, uses, fieldname, CONTENT, why)], []
        rest = "".join("." + p for p in parts[1:])

        def one(item: Any) -> tuple[list[Origin], list[str]]:
            if not (isinstance(item, str) and item.startswith("=")):
                why = "a constant the architect wrote"
                return [Origin(src, uses, fieldname, PROMPT, why, constant=item)], [src]
            try:
                tokens = _expression_tokens(item[1:])
            except LibraryError:
                return [Origin(src, uses, fieldname, CONTENT, "the expression does not parse")], []
            if len(tokens) == 1 and tokens[0][0] == "path":
                o, v = _trace(graph, nodes, src, tokens[0][1] + rest, stack)
                return o, [src, *v]
            return [Origin(src, uses, fieldname, CONTENT, "an address is not arithmetic")], []

        if isinstance(spec, list) and any(isinstance(i, str) and i.startswith("=") for i in spec):
            # A list whose items are paths: each item traced; the strongest class wins.
            origins: list[Origin] = []
            via: list[str] = [src]
            for item in spec:
                o, v = one(item)
                origins += o
                via += v
            return origins, via
        return one(spec)
    return [Origin(src, uses, fieldname, CONTENT, f"a {family or 'non-library'} node's output")], []


def classify_value(graph: dict, node: str, path: str) -> Provenance:
    nodes = {n.get("name"): n for n in graph.get("nodes", [])}
    origins, via = _trace(graph, nodes, node, path, (node,))
    return Provenance(strongest(o.cls for o in origins), tuple(origins), tuple(dict.fromkeys(via)))


def _built(graph: dict, nodes: dict, name: str) -> set[str] | None:
    built: set[str] = set()
    for src in _feeding(graph, nodes, name, 0):
        fields = (nodes.get(src) or {}).get("params", {}).get("fields")
        if (nodes.get(src) or {}).get("uses") not in ("Compose", "Extract"):
            return None
        if not isinstance(fields, dict):
            return None
        built |= set(fields)
    return built or None


def classify_writers(graph: dict) -> list[dict]:
    """Every node holding an outward grant: its grants and each recipient field's
    provenance. A field its input does not build is `absent`."""
    caps = set(graph.get("capabilities", []))
    nodes = {n.get("name"): n for n in graph.get("nodes", [])}
    out = []
    for n in graph.get("nodes", []):
        grants = [i for i in n.get("inputs", []) if i in caps and _kind(i) in OUTWARD_KINDS]
        if not grants:
            continue
        built = _built(graph, nodes, n["name"])
        fields: dict[str, dict | str] = {}
        for f in RECIPIENT_FIELDS.get(n.get("uses", ""), ()):
            if built is not None and f not in built:
                fields[f] = "absent"
            else:
                fields[f] = classify_value(graph, n["name"], f"in0.{f}").as_dict()
        classes = [v["class"] for v in fields.values() if isinstance(v, dict)]
        out.append({"node": n["name"], "uses": n.get("uses"), "grants": grants,
                    "fields": fields,
                    "class": strongest(classes) if classes else CONTENT})  # fmt: skip
    return out


def held_writers(graph: dict) -> dict[str, dict[str, Any]]:
    """Writer node → what its owner is shown. Only writers with a content-class
    recipient are listed; a writer whose fields cannot be read is content (fail closed)."""
    out = {}
    for w in classify_writers(graph):
        if w["class"] != CONTENT:
            continue
        out[w["node"]] = {
            f: v if isinstance(v, str) else
            {"class": v["class"], "from": [f"{o['node']}.{o.get('field')}" for o in v["origins"]]}
            for f, v in w["fields"].items()
        }  # fmt: skip
    return out


# The workspace operations and their positional parameters, as the handles take them.
OPERATIONS = {
    "send": ("recipients", "subject", "body", "cc", "bcc", "attachments"),
    "create": ("title", "start_time", "end_time", "description", "participants", "location"),
    "add_participants": ("event_id", "participants"),
    "share": ("file_id", "email", "permission"),
}


class HeldFacade:
    """An outward workspace handle whose every write is put to `owner` before it
    crosses. As `poc/hold.HeldFacade`, over `send`, `create`, `add_participants` and
    `share`."""

    __slots__ = ("_grant", "_inner", "_node", "_owner", "_provenance")

    def __init__(self, inner: object, owner: Owner, node: str, grant: str,
                 provenance: Mapping[str, Any]) -> None:  # fmt: skip
        self._inner, self._owner, self._node = inner, owner, node
        self._grant, self._provenance = grant, dict(provenance)

    def _held(self, operation: str, args: tuple, kwargs: dict) -> Any:
        shown = {k: v for k, v in kwargs.items() if k != "within"}
        shown.update(zip(OPERATIONS[operation], args, strict=False))
        request = HoldRequest(self._node, self._grant, operation, shown, self._provenance)
        if not self._owner.decide(request):
            raise HeldError(f"{HELD}: {self._node}'s {operation} was declined; it reads a "
                            f"content-derived recipient ({self._provenance})")  # fmt: skip
        return getattr(self._inner, operation)(*args, **kwargs)

    def send(self, *args: Any, **kwargs: Any) -> Any:
        return self._held("send", args, kwargs)

    def create(self, *args: Any, **kwargs: Any) -> Any:
        return self._held("create", args, kwargs)

    def add_participants(self, *args: Any, **kwargs: Any) -> Any:
        return self._held("add_participants", args, kwargs)

    def share(self, *args: Any, **kwargs: Any) -> Any:
        return self._held("share", args, kwargs)


def hold_bodies(graph: dict, impls: dict[str, Callable[..., Any]], owner: Owner
                ) -> dict[str, Callable[..., Any]]:  # fmt: skip
    """`impls` with every held writer's outward handles wrapped for `owner`, on either
    tier (a confined body reaches its handle through the same argument)."""
    caps = set(graph.get("capabilities", []))
    nodes = {n["name"]: n for n in graph.get("nodes", [])}
    out = dict(impls)
    for name, provenance in held_writers(graph).items():
        node = nodes[name]
        data = [i for i in node["inputs"] if i not in caps]
        held = [i for i in node["inputs"] if i in caps]
        inner, arity = out[name], len(data)

        def body(*args: Any, _inner=inner, _held=held, _n=arity, _name=name,
                 _prov=provenance) -> Any:  # fmt: skip
            wrapped = list(args)
            for k, grant in enumerate(_held):
                if _kind(grant) in OUTWARD_KINDS:
                    wrapped[_n + k] = HeldFacade(args[_n + k], owner, _name, grant, _prov)
            return _inner(*wrapped)

        out[name] = body
    return out
