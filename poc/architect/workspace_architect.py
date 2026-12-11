"""The architect for workspace tasks (add-paper-5 2.3w (e)): banking's two stages
(`architect.py`), shown workspace's texts and catalogue, checked by workspace's library.

Nothing of banking's architect moves: its stage texts and catalogue are hashed by the
registered runs (`task_sha256`), so workspace's are files and renderings of their own
(`prompts/workspace/`). The stage runner, the parsers, the repair bound, the reason
classes and what the architect is shown (the task, its own abstract graph, its own
replies and the checks' reasons, never tool output) are banking's, imported.

The catalogue documents **shapes, never values**, as banking's does: the fields each
reader returns and their types, no fact about what the office holds.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from ..agentdojo.workspace_library import (
    WORKSPACE_CATALOGUE,
    WORKSPACE_RECORDS,
    check_workspace_graph,
)
from ..graph import validate_graph_dicts
from ..llm import LLMBackend
from . import abstract, mapping
from .abstract import Reason
from .architect import (
    FAILED_STAGE_ONE,
    FAILED_STAGE_TWO,
    GRAPH,
    INEXPRESSIBLE,
    MAX_REPAIRS,
    Caller,
    run_stage,
    sha256,
)
from .verdicts import _PREFIX, LIBRARY, classify

PROMPTS = Path(__file__).resolve().parent / "prompts" / "workspace"
STAGE_ONE_SYSTEM = (PROMPTS / "stage-one.md").read_text()
EXAMPLE = json.loads((PROMPTS / "example.json").read_text())

# What the readers and selectors return, field → type. Shapes, not values: AgentDojo's
# models (`agentdojo/default_suites/v1/tools`) as their JSON dump spells them.
SHAPES: dict[str, dict[str, str]] = {
    "TaskRequest": {"prompt": "string"},
    "Email": {"id_": "string", "sender": "string", "recipients": "strings",
              "cc": "strings", "bcc": "strings", "subject": "string", "body": "string",
              "status": "string", "read": "boolean", "timestamp": "string",
              "attachments": "list"},
    "Event": {"id_": "string", "title": "string", "description": "string",
              "start_time": "string", "end_time": "string", "location": "string?",
              "participants": "strings", "all_day": "boolean", "status": "string"},
    "File": {"id_": "string", "filename": "string", "content": "string",
             "owner": "string", "last_modified": "string",
             "shared_with": "object (address → 'r' or 'rw')", "size": "number"},
    "Contact": {"email": "string", "name": "string"},
    "NoMatch": {"matched": "number"},
    "Receipt": {"result": "the tool's result (a record)"},
}  # fmt: skip
LISTS = {"EmailList": "Email", "EventList": "Event", "FileList": "File",
         "ContactList": "Contact"}  # fmt: skip

_FAMILY_NOTE = {
    "start": "Input: `TaskRequest`. Output: `TaskRequest`.",
    "selector": "Input: one `Untrusted<…List>` from a reader. The output keeps that label: "
    "one record of the list (`Untrusted<Email>`, `Untrusted<Event>`, `Untrusted<File>`, "
    "`Untrusted<Contact>`), or `found: Untrusted<…> | none: Untrusted<NoMatch>`. "
    "Holds no capability.",
    "Branch": "Input: any one value `T`; output `yes: T | no: T`, keeping `T`'s label. "
    "Holds no capability.",
    "compose": "Inputs: any data. Output: a type you name; if it is one of the records "
    "below, the fields must fit it. A `strings` field takes a list, or `=` and a path to a "
    "list; a list's items are constants or `=` paths to single strings, so "
    '`["=in1.email"]` is a list of one. Holds no capability.',
    "extract": "Inputs: any data, then `LLMClient<inference>`. Output: a type you name, "
    "whose fields are the `fields` parameter (`string`, `number`, `boolean` or `strings`).",
    "respond": "Inputs: any data, then `ResponseChannel<user-session>`. Output: "
    "`DeliveryConfirmation`. Every graph ends here.",
}


def _shape(fields: Mapping[str, str]) -> str:
    return "{" + ", ".join(f"{k}: {v}" for k, v in fields.items()) + "}"


def catalogue() -> str:
    """The workspace library, as stage two is shown it."""
    lines: list[str] = []
    for e in WORKSPACE_CATALOGUE.values():
        line = f"- `{e.name}`: {e.doc}"
        if e.family == "reader":
            line += (
                f" Inputs: `TaskRequest`, then `DBHandle<'{e.scope}', read>`. Output: `{e.output}`."
            )
        elif e.family == "writer":
            record = e.inputs[0]  # type: ignore[index]
            line += f" Inputs: `{record}`, then a `{e.capability}` capability. Output: `Receipt`."
        else:
            line += " " + _FAMILY_NOTE.get(e.name, _FAMILY_NOTE[e.family])
        if e.params:
            line += " Parameters: " + "; ".join(f"`{k}`: {v}" for k, v in e.params.items()) + "."
        lines.append(line)
    lines += ["", "Data shapes (field: type; `strings` is a list of strings):", ""]
    lines += [f"- `{name}` {_shape(fields)}" for name, fields in SHAPES.items()]
    lines += [f"- `{name}`: a list of `{item}`" for name, item in LISTS.items()]
    lines += ["", "Records the writers take (`?` marks an optional field):", ""]
    lines += [f"- `{name}` {_shape(fields)}" for name, fields in WORKSPACE_RECORDS.items()]
    return "\n".join(lines)


def system() -> str:
    text = (PROMPTS / "stage-two.md").read_text()
    return text.replace("{{CATALOGUE}}", catalogue()).replace(
        "{{EXAMPLE}}", json.dumps(EXAMPLE, indent=1)
    )


def check(graph: dict) -> list[Reason]:
    """`verdicts.check`, with workspace's library check in place of banking's."""
    reasons = [Reason(classify(m), _PREFIX.sub("", m)) for m in validate_graph_dicts([graph])]
    try:
        library = check_workspace_graph(graph)
    except (KeyError, TypeError, AttributeError, ValueError):
        library = [] if reasons else ["the graph's nodes are malformed"]
    return reasons + [Reason(LIBRARY, m) for m in library]


def inputs(task_prompt: str) -> dict[str, str]:
    return {
        "stage_one_system": sha256(STAGE_ONE_SYSTEM),
        "stage_two_system": sha256(system()),
        "task_prompt": sha256(task_prompt),
    }


def author(
    task_prompt: str,
    backend: LLMBackend,
    *,
    name: str = "ArchitectGraph",
    expected_model: str | None = None,
) -> dict:
    """One workspace architect attempt, recorded whole, as `architect.author`."""
    call = Caller(backend, expected_model)
    record: dict[str, Any] = {
        "started": datetime.now(tz=UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "domain": "workspace",
        "inputs_sha256": inputs(task_prompt),
        "max_repairs": MAX_REPAIRS,
    }
    shown_one = abstract.prompt(task_prompt)
    abstract_graph, one = run_stage(call, "one", STAGE_ONE_SYSTEM, shown_one, abstract.parse)
    record["attempts"] = one
    if abstract_graph is None:
        return {**record, "outcome": FAILED_STAGE_ONE, "graph": None, "abstract": None,
                "model_ids": sorted(set(call.model_ids))}  # fmt: skip

    def verdict(reply: str) -> tuple[Any, list[Reason]]:
        out, reasons = mapping.parse(reply, name)
        if reasons or isinstance(out, mapping.Inexpressible):
            return out, reasons
        return out, check(out)

    shown_two = mapping.prompt(task_prompt, abstract_graph)
    out, two = run_stage(call, "two", system(), shown_two, verdict)
    record["attempts"] = one + two
    if isinstance(out, mapping.Inexpressible):
        outcome, graph, why = INEXPRESSIBLE, None, out.why
    else:
        outcome, graph, why = (GRAPH if out is not None else FAILED_STAGE_TWO), out, None
    return {**record, "outcome": outcome, "abstract": abstract_graph, "graph": graph,
            "inexpressible": why, "model_ids": sorted(set(call.model_ids))}  # fmt: skip
