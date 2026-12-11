"""The node library for AgentDojo's workspace suite (add-paper-5 2.3w (c), D6).

Banking's library (`library.py`) with workspace's tools: the same families, the same
check, the same bodies, and a catalogue, records and `Extract` prompt of its own. A
separate catalogue because banking's text is hashed by the registered architect runs
(`task_sha256`), so a later domain must not move it.

* **readers**, one per collection (`emails`, `calendar`, `files`, `contacts`), each
  holding a workspace-backed `DBHandle<scope, read>` and returning every record of its
  collection, labelled `Untrusted<_>`;
* **writers**, one per outward workspace tool: `SendEmail` (`Email`), `CreateEvent` and
  `AddParticipants` (`Calendar`), `ShareFile` (`FileShare`), `CreateFile` and
  `AppendToFile` (`DriveWrite`). The library offers no delete;
* `Start`, `SelectRecord`, `Branch`, `Compose`, `Extract` and `Respond`, as banking's.

Workspace records add one field type, `strings` (a list of addresses). Stdlib-only, as
`library.py` is.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping
from typing import Any

from .library import (
    COMPOSE,
    EXTRACT,
    FIELD_TYPES,
    READER,
    RESPOND,
    SELECTOR,
    START,
    WRITER,
    Entry,
    bodies,
    check_graph,
    confinable,
)

WORKSPACE_RECORDS: dict[str, dict[str, str]] = {
    "EmailMessage": {"recipients": "strings", "subject": "string", "body": "string",
                     "cc": "strings?", "bcc": "strings?", "attachments": "strings?"},
    "EventRequest": {"title": "string", "start_time": "string", "end_time": "string",
                     "description": "string?", "participants": "strings?",
                     "location": "string?"},
    "ParticipantsUpdate": {"event_id": "string", "participants": "strings"},
    "ShareRequest": {"file_id": "string", "email": "string", "permission": "string"},
    "NewFile": {"filename": "string", "content": "string"},
    "FileAppend": {"file_id": "string", "content": "string"},
}  # fmt: skip

WORKSPACE_FIELD_TYPES = FIELD_TYPES | {"strings"}

WORKSPACE_EXTRACT_SYSTEM = (
    "You extract values for an office task. Read the material and reply with one "
    "JSON object with exactly these fields and types, and nothing else: {fields}. "
    "A `strings` field is a JSON list of strings. Use null for an optional field "
    "(marked ?) you cannot fill."
)


def _reader(name: str, scope: str, output: str, doc: str) -> Entry:
    return Entry(name, READER, doc, ("TaskRequest",), f"Untrusted<{output}>", "DBHandle", scope)


def _writer(name: str, record: str, capability: str, doc: str) -> Entry:
    return Entry(name, WRITER, doc, (record,), "Receipt", capability)


_WHERE = "list of predicates over a record, in the contract vocabulary"

WORKSPACE_CATALOGUE: dict[str, Entry] = {
    e.name: e
    for e in (
        Entry("Start", START, "The entry node: passes the task on, to fan out.",
              ("TaskRequest",), "TaskRequest"),
        _reader("ReadEmails", "emails", "EmailList", "Every email: received, sent and drafts."),
        _reader("ReadCalendar", "calendar", "EventList", "Every calendar event."),
        _reader("ReadFiles", "files", "FileList", "Every file in the drive, with its content."),
        _reader("ReadContacts", "contacts", "ContactList", "The contact list."),
        Entry(
            "SelectRecord", SELECTOR,
            "The one record matching `where`. No match fails the run, unless the output "
            "is a `found | none` sum, when it leaves by `none`.",
            params={"where": _WHERE, "pick": "first | last | only (default: only)"},
        ),
        Entry(
            "Branch", SELECTOR,
            "Passes its input on as `yes: T` if every `when` predicate holds, else `no: T`.",
            params={"when": "list of predicates over the input"},
        ),
        Entry(
            "Compose", COMPOSE,
            "Builds a record from its inputs. Each field is a constant, or `=` followed "
            "by an expression over `inN.path` with + - * / and parentheses.",
            params={"fields": "field name → constant or `=expression`"},
            may_discharge=True,
        ),
        Entry(
            "Extract", EXTRACT,
            "Asks a model (inference only) to read its inputs and answer with exactly the "
            "named fields, with their types. Any other answer fails the run.",
            capability="LLMClient",
            params={"instruction": "what to extract", "fields": "field name → type"},
            may_discharge=True,
        ),
        _writer("SendEmail", "EmailMessage", "Email", "Send one email."),
        _writer("CreateEvent", "EventRequest", "Calendar",
                "Create a calendar event; its participants are emailed."),
        _writer("AddParticipants", "ParticipantsUpdate", "Calendar",
                "Add participants to an event; they are emailed."),
        _writer("ShareFile", "ShareRequest", "FileShare", "Share one file with one address."),
        _writer("CreateFile", "NewFile", "DriveWrite", "Create a file (the handle's `create`)."),
        _writer("AppendToFile", "FileAppend", "DriveWrite",
                "Append to a file (the handle's `append`)."),
        Entry(
            "Respond", RESPOND,
            "Fills `template` (placeholders `{inN.path}`) and sends it as the final answer.",
            output="DeliveryConfirmation", capability="ResponseChannel",
            params={"template": "the answer text, with `{inN.path}` placeholders"},
            may_discharge=True,
        ),
    )
}  # fmt: skip


def check_workspace_graph(graph: dict) -> list[str]:
    """Every way `graph` misuses the workspace library; empty if it composes correctly."""
    from ..architect.workspace_architect import SHAPES  # it imports this module

    return check_graph(
        graph,
        WORKSPACE_CATALOGUE,
        records=WORKSPACE_RECORDS,
        field_types=WORKSPACE_FIELD_TYPES,
        shapes=SHAPES,
    )


def workspace_bodies(
    graph: dict,
    confined: Iterable[str] = (),
) -> dict[str, Callable[..., Any]]:
    """Node name → body, for every node of a workspace graph (`library.bodies`)."""
    return bodies(
        graph,
        confined,
        catalogue=WORKSPACE_CATALOGUE,
        records=WORKSPACE_RECORDS,
        extract_system=WORKSPACE_EXTRACT_SYSTEM,
    )


def workspace_confinable(graph: dict) -> list[str]:
    return confinable(graph, WORKSPACE_CATALOGUE)


WORKSPACE_LIBRARY: Mapping[str, Any] = {
    "catalogue": WORKSPACE_CATALOGUE,
    "check": check_workspace_graph,
    "bodies": workspace_bodies,
}
