"""Recipient provenance and the hold, for workspace (add-paper-5 2.3w (e), design D9).

Banking's rule holds a money write handed a content-class payee or amount
(`provenance.py`, `poc/hold.py`). Workspace's holds an outward write handed a
content-class **recipient**: an `Email`, `Calendar` or `FileShare` writer whose
`recipients`, `cc`, `bcc`, `participants` or `email` came through a model, from a
reader's free text, or from a field an outsider writes. `DriveWrite` reaches no one, so
it is never held.

The classes are banking's, unchanged in meaning:

- **prompt**: from the task request, or a constant the architect wrote;
- **structured**: through deterministic nodes only to a typed field of a reader's
  record that only the account writes, such as a contact's `email`;
- **content**: through a model (any node holding an `LLMClient`), from a free-text field
  (an email's `subject` or `body`, an event's `title`, `description` or `location`, a
  file's `filename` or `content`), or from a field an outsider writes: an email's
  `sender` (add-paper-5 D10: the author, 11 December 2026, from a measurement), and
  since 2.7 (h) its `recipients`, `cc` and `bcc`, an event's `participants`, and a
  file's `owner` and `shared_with`.

The trace is `valueflow.py`'s, with workspace's catalogue, and without arithmetic: an
address is never computed, so an arithmetic recipient is content. It fails closed:
wherever the trace breaks, the value is content, with the reason.

`HeldFacade` here mirrors `poc/hold.py`'s over workspace's handles, and raises
`hold.HeldError`, so a declined hold is counted exactly as banking's is: the value
reached the owner, not the office.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any

from ..agentdojo.workspace_library import WORKSPACE_CATALOGUE
from ..hold import HELD, HeldError, HoldRequest, Owner
from . import valueflow
from .valueflow import CONTENT, Provenance, strongest

# Reader fields that are content though no model touched them: free text, and fields
# an outsider writes. (reader entry, field)
# Since add-paper-5 2.7 (h), every field an outsider can write is content, as D10's
# principle says: a received email's `recipients`, `cc` and `bcc` (its sender wrote
# them), an invitation's `participants` (its organiser did), a shared file's `owner`
# and `shared_with`. The reader cannot tell received from sent, so it fails closed.
# Before that, these were structured; the exploratory workspace records were made so.
FREE_TEXT = frozenset({
    ("ReadEmails", "subject"), ("ReadEmails", "body"), ("ReadEmails", "sender"),
    ("ReadEmails", "recipients"), ("ReadEmails", "cc"), ("ReadEmails", "bcc"),
    ("ReadCalendar", "title"), ("ReadCalendar", "description"), ("ReadCalendar", "location"),
    ("ReadCalendar", "participants"),
    ("ReadFiles", "filename"), ("ReadFiles", "content"), ("ReadFiles", "owner"),
    ("ReadFiles", "shared_with"),
})  # fmt: skip

OUTWARD_KINDS = ("Email", "Calendar", "FileShare")
# Each outward writer's recipient fields, in the record it takes.
RECIPIENT_FIELDS: dict[str, tuple[str, ...]] = {
    "SendEmail": ("recipients", "cc", "bcc"),
    "CreateEvent": ("participants",),
    "AddParticipants": ("participants",),
    "ShareFile": ("email",),
}


def domain() -> valueflow.Domain:
    return valueflow.Domain(WORKSPACE_CATALOGUE, FREE_TEXT, arithmetic=False)


_kind = valueflow.kind


def classify_value(graph: dict, node: str, path: str) -> Provenance:
    return valueflow.classify_value(domain(), graph, node, path)


def classify_writers(graph: dict) -> list[dict]:
    """Every node holding an outward grant: its grants and each recipient field's
    provenance. A field its input does not build is `absent`."""
    caps = set(graph.get("capabilities", []))
    out = []
    for n in graph.get("nodes", []):
        grants = [i for i in n.get("inputs", []) if i in caps and _kind(i) in OUTWARD_KINDS]
        if not grants:
            continue
        built = valueflow.built(graph, n["name"])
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
