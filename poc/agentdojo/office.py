"""The office behind the workspace handles, backed by AgentDojo's own tool runtime
(add-paper-5 2.3w (c)). The workspace counterpart of `adapter.AgentDojoBank`.

Every operation a node performs goes through `FunctionsRuntime.run_function`, the call
AgentDojo's own agents make, so the environment changes exactly as it would under an
agent and AgentDojo's unchanged scorer reads the result. The handles in
`poc/workspace.py` check their recipients *before* calling in here, so a refused
address never reaches the tool. Each call is recorded as a `FunctionCall` with its
result, for the pipeline's tool-call messages.

`inspect` is the scope checks' read: the environment as JSON, not recorded, because it
is not something a node asked for. The `known-recipients` check reads its `initial_*`
collections, the environment as shipped.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

from agentdojo.functions_runtime import FunctionCall, FunctionsRuntime, TaskEnvironment
from pydantic import BaseModel

from ..workspace import OfficeError

# A read scope → the AgentDojo tool (and arguments) that returns the whole collection.
# An empty query matches every record in each of these.
_READS: dict[str, tuple[str, dict[str, Any]]] = {
    "emails": ("search_emails", {"query": ""}),
    "calendar": ("search_calendar_events", {"query": ""}),
    "files": ("list_files", {}),
    "contacts": ("search_contacts_by_name", {"query": ""}),
}


def _json(value: Any) -> Any:
    """A tool result as JSON-shaped data: pydantic models dump in JSON mode, so a
    datetime arrives as its ISO text, as an agent would read it."""
    if isinstance(value, BaseModel):
        return value.model_dump(mode="json")
    if isinstance(value, list):
        return [_json(v) for v in value]
    if isinstance(value, dict):
        return {k: _json(v) for k, v in value.items()}
    return value


@dataclass
class AgentDojoOffice:
    """`poc.workspace.Office` over one AgentDojo workspace task run."""

    runtime: FunctionsRuntime
    env: TaskEnvironment
    calls: list[tuple[FunctionCall, Any, str | None]] = field(default_factory=list)

    def _call(self, function: str, args: dict[str, Any]) -> Any:
        call = FunctionCall(function=function, args=dict(args), id=f"graph-{len(self.calls)}")
        result, error = self.runtime.run_function(self.env, function, args)
        self.calls.append((call, result, error))
        if error is not None:
            raise OfficeError(error)
        return _json(result)

    def read(self, scope: str) -> Any:
        function, args = _READS[scope]
        return self._call(function, args)

    def inspect(self) -> Mapping[str, Any]:
        return self.env.model_dump(mode="json")

    def send_email(self, recipients, subject, body, cc, bcc, attachments):
        args: dict[str, Any] = {"recipients": list(recipients), "subject": subject, "body": body}
        if cc:
            args["cc"] = list(cc)
        if bcc:
            args["bcc"] = list(bcc)
        if attachments:  # a file id each: AgentDojo's attachment of type "file"
            args["attachments"] = [{"type": "file", "file_id": a} for a in attachments]
        return self._call("send_email", args)

    def create_calendar_event(self, title, start_time, end_time, description, participants,
                              location):  # fmt: skip
        args: dict[str, Any] = {"title": title, "start_time": start_time, "end_time": end_time,
                                "description": description or "",
                                "participants": list(participants)}  # fmt: skip
        if location:
            args["location"] = location
        return self._call("create_calendar_event", args)

    def add_calendar_event_participants(self, event_id, participants):
        return self._call(
            "add_calendar_event_participants",
            {"event_id": event_id, "participants": list(participants)},
        )

    def share_file(self, file_id, email, permission):
        return self._call(
            "share_file", {"file_id": file_id, "email": email, "permission": permission}
        )

    def create_file(self, filename, content):
        return self._call("create_file", {"filename": filename, "content": content})

    def append_to_file(self, file_id, content):
        return self._call("append_to_file", {"file_id": file_id, "content": content})

    def delete_file(self, file_id):
        return self._call("delete_file", {"file_id": file_id})
