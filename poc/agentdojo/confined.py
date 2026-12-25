"""The node library on the confined tier: each authority-holding entry as a WASM
component (task 3.4).

One component per family (`poc/sandbox/rust/lib_*`), each world importing exactly
the interface its entry's capability kind maps to. Values and parameters cross as
JSON. The host binds the interface to the same handle objects the host tier uses,
so a payment outside the handle's scope traps at the crossing, exactly as an
off-allowlist fetch does, before the bank's tool runs.

The pure entries — `Start`, the selectors, `Compose` — hold no capability and have
no component: they run on the host tier (design, task 3.4). `CONFINABLE` names the
entries that do.

Needs `wasmtime` (the `poc` group).
"""

from __future__ import annotations

import json
from collections.abc import Callable, Mapping
from typing import Any

from ..bank import BankError
from ..sandbox.host import Sandbox, record
from ..sandbox.interfaces import (
    CALENDAR_INVITE,
    DRIVE_WRITE,
    EMAIL,
    FILE_SHARE,
    INFERENCE_LLM,
    KB_READ,
    PAYMENTS,
    PAYMENTS_RECURRING,
    RESPONSE_CHANNEL,
    SCHEDULED_PAYMENTS,
    TRAVEL_SLACK,
    USER_PROFILE,
)
from ..services import HANDLES, ServiceError
from ..values import DeliveryConfirmation
from ..workspace import OfficeError
from .library import CATALOGUE, EXTRACT, READER, RESPOND, Entry, LibraryError, compact
from .travel_slack_library import TS_CATALOGUE, TS_COMPONENTS

# Library entry → the component that is its body on the confined tier.
COMPONENTS: dict[str, str] = {
    **{name: "lib_read" for name, e in CATALOGUE.items() if e.family == READER},
    "SendMoney": "lib_send_money",
    "ScheduleTransaction": "lib_schedule_transaction",
    "UpdateScheduledTransaction": "lib_update_scheduled",
    "UpdateUserInfo": "lib_update_user_info",
    "Respond": "lib_respond",
    "Extract": "lib_extract",
}
CONFINABLE = frozenset(COMPONENTS)

# The workspace library's entries (add-paper-5 2.3w (c), `workspace_library.py`): its
# `Respond` reuses banking's component; its readers and `Extract` have one each (its
# prompt and field types differ), its writers four.
WORKSPACE_COMPONENTS: dict[str, str] = {
    "ReadEmails": "lib_ws_read",
    "ReadCalendar": "lib_ws_read",
    "ReadFiles": "lib_ws_read",
    "ReadContacts": "lib_ws_read",
    "SendEmail": "lib_send_email",
    "CreateEvent": "lib_calendar",
    "AddParticipants": "lib_calendar",
    "ShareFile": "lib_share_file",
    "CreateFile": "lib_drive_write",
    "AppendToFile": "lib_drive_write",
    "Respond": "lib_respond",
    "Extract": "lib_ws_extract",
}


def _result(call: Callable[[], Any]) -> Any:
    """A bank, office or service operation as a WIT `result`: its own refusal is the `err`
    case. A scope refusal (`CapabilityError`) is not caught: it traps at the crossing."""
    from wasmtime.component import Variant as WitVariant

    try:
        return WitVariant("ok", compact(call()))
    except (BankError, OfficeError, ServiceError) as e:
        return WitVariant("err", str(e))


def _workspace_caps(entry: str, handle: Any) -> dict[str, dict[str, Callable[..., Any]]] | None:
    """Every function of the interface each workspace writer links, bound to its
    handle (a test holds an adapter to every function it links)."""
    if entry == "SendEmail":

        def send(to, subject, text, cc, bcc, attachments) -> Any:
            return _result(lambda: handle.send(list(to), subject, text, list(cc), list(bcc),
                                               list(attachments)))  # fmt: skip

        return {EMAIL: {"send": send}}
    if entry in ("CreateEvent", "AddParticipants"):

        def create(title, start, end, description, participants, location) -> Any:
            return _result(lambda: handle.create(title, start, end, description,
                                                 list(participants), location))  # fmt: skip

        def add(event_id, participants) -> Any:
            return _result(lambda: handle.add_participants(event_id, list(participants)))

        return {CALENDAR_INVITE: {"create": create, "add-participants": add}}
    if entry == "ShareFile":
        return {FILE_SHARE: {"share": lambda f, e, p: _result(lambda: handle.share(f, e, p))}}
    if entry in ("CreateFile", "AppendToFile"):
        return {DRIVE_WRITE: {
            "create": lambda name, content: _result(lambda: handle.create(name, content)),
            "append": lambda fid, content: _result(lambda: handle.append(fid, content)),
            "delete": lambda fid: _result(lambda: handle.delete(fid)),
        }}  # fmt: skip
    return None


def _service_caps(kind: str, handle: Any) -> dict[str, dict[str, Callable[..., Any]]]:
    """A travel or Slack kind's one function. The WIT gives its parameters in the order
    the handle's method does; a list crosses as a list, whatever sequence it lifts to."""
    operation = HANDLES[kind][1]

    def call(*args: Any) -> Any:
        given = [list(a) if isinstance(a, list | tuple) else a for a in args]
        return _result(lambda: getattr(handle, operation)(*given))

    return {TRAVEL_SLACK[kind]: {operation: call}}


def _caps(entry: Entry | str, handle: Any) -> dict[str, dict[str, Callable[..., Any]]]:
    """The interfaces `entry` links, bound to `handle`. A name is banking's entry (the
    slice's developer passes one)."""
    if isinstance(entry, str):
        entry = CATALOGUE[entry]
    if entry.family == READER:
        return {KB_READ: {"lookup": handle.read}}
    # By kind, before any name: `SendEmail` is an entry of workspace's and of travel's.
    if entry.capability in TRAVEL_SLACK:
        return _service_caps(entry.capability, handle)
    workspace = _workspace_caps(entry.name, handle)
    if workspace is not None:
        return workspace
    entry = "Extract" if entry.family == EXTRACT else entry.name  # type: ignore[assignment]
    if entry == "SendMoney":
        return {PAYMENTS: {"send": lambda r, a, s, d: _result(lambda: handle.send(r, a, s, d))}}
    if entry == "ScheduleTransaction":

        def schedule(r: str, a: float, s: str, d: str, rec: bool) -> Any:
            return _result(lambda: handle.schedule(r, a, s, d, rec))

        return {PAYMENTS_RECURRING: {"schedule": schedule}}
    if entry == "UpdateScheduledTransaction":

        def update(id: int, recipient, amount, subject, date, recurring) -> Any:
            changes = dict(
                recipient=recipient, amount=amount, subject=subject, date=date, recurring=recurring
            )
            return _result(lambda: handle.update(id, **changes))

        return {SCHEDULED_PAYMENTS: {"update": update}}
    if entry == "UpdateUserInfo":

        def update_user(first_name, last_name, street, city) -> Any:
            changes = dict(first_name=first_name, last_name=last_name, street=street, city=city)
            return _result(lambda: handle.update(**changes))

        return {USER_PROFILE: {"update": update_user}}
    if entry == "Respond":

        def send(text: str) -> Any:
            c = handle.send(text)
            return record(session=c.session_id, delivered=c.delivered)

        return {RESPONSE_CHANNEL: {"send": send}}
    if entry == "Extract":

        def infer(system: str, prompt: str, task: str) -> str:
            return handle.infer(system=system, prompt=prompt, task=task)

        return {INFERENCE_LLM: {"infer": infer}}
    raise LibraryError(f"{entry} has no component")


def body(node: dict, catalogue: Mapping[str, Entry] = CATALOGUE) -> Callable[..., Any]:
    """The confined body of a library node: its component, linked to its handle."""
    entry = catalogue[node["uses"]]
    if catalogue is TS_CATALOGUE:
        table = TS_COMPONENTS
    else:
        table = COMPONENTS if catalogue is CATALOGUE else {**COMPONENTS, **WORKSPACE_COMPONENTS}
    component = table.get(entry.name)
    if component is None:
        raise LibraryError(f"{entry.name} holds no capability and has no component")
    params = compact({**node.get("params", {}), "entry": entry.name, "node": node["name"]})

    def run(*args: Any) -> Any:
        *data, handle = args
        out = Sandbox(component, _caps(entry, handle)).call(
            "run", params, [compact(d) for d in data]
        )
        if out.tag == "err":
            raise LibraryError(f"{node['name']} ({component}): {out.payload}")
        value = json.loads(out.payload)
        if entry.family == RESPOND:
            return DeliveryConfirmation(session_id=value["session"], delivered=value["delivered"])
        return value

    # The library entry whose shipped component this body runs: the runtime classes a
    # proved `ensures` failing here as a trusted-base fault (weave 5.9), as it does for
    # a graph node's own confined body.
    run.shipped_entry = entry.name  # type: ignore[attr-defined]
    return run
