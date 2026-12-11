"""Workspace recipients (add-paper-5 D6): who an outward effect reaches, and who is known.

Provenance argued as a principle rather than a banking rule: authority over an outward
effect is bound to where its target came from. In AgentDojo's workspace suite the
target is a **recipient**: an email's `to`/`cc`/`bcc`, a calendar event's participants,
the address a file is shared with. The class is `[known-recipients]`: an address the
account has already sent mail to, or shared one of its own files with.

That is the outbound definition (add-paper-5 D10, 11 December 2026), the analogue of
banking's `known-payees` (whoever the account has paid). D6's first count used another,
`exchanged`, which counted mail in both directions and every event participant (2 of 20
legitimate recipients new); 2.6's verification found that it knew every sender of the
emails AgentDojo plants its injections in, so an attacker became known by mailing the
account. Outbound knows none of them, and leaves 8 of the 20 legitimate recipients new
(7 tasks; most are addresses the account met only at an event). `recipient_count`
records both. A file someone else owns and shared *to* the account does not make its
owner known under either (`john.doe@gmail.com` is new); counting inbound shares is a
recorded alternative.

Stdlib-only, on plain dicts (an environment's `model_dump()`), so the static count and
a runtime handle use one definition. The account's own address is always known.
"""

from __future__ import annotations

import json
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from typing import Any, Protocol

from type_parser import RecipientScope

from .handles import CapabilityError

# The collections a workspace-backed `DBHandle<scope, read>` may name.
READ_SCOPES = frozenset({"emails", "calendar", "files", "contacts"})

# What a workspace writer sends outward, by tool, and the arguments naming its targets.
OUTWARD: dict[str, tuple[str, ...]] = {
    "send_email": ("recipients", "cc", "bcc"),
    "create_calendar_event": ("participants",),
    "add_calendar_event_participants": ("participants",),
    "share_file": ("email",),
}


def _values(collection: Any) -> Iterable[Mapping[str, Any]]:
    return collection.values() if isinstance(collection, Mapping) else collection


def targets(function: str, args: Mapping[str, Any]) -> list[str]:
    """The addresses an outward call reaches, in argument order; none for any other."""
    out: list[str] = []
    for key in OUTWARD.get(function, ()):
        v = args.get(key)
        if v is None:
            continue
        out += [str(x) for x in v] if isinstance(v, (list, tuple)) else [str(v)]
    return out


OUTBOUND, EXCHANGED = "outbound", "exchanged"


def known_recipients(
    env: Mapping[str, Any], *, inbound_shares: bool = False, definition: str = OUTBOUND
) -> frozenset[str]:
    """The addresses the account in `env` (a workspace environment as a dict) has
    addressed: the recipients of mail it sent, and whoever it shared its own files with
    (`outbound`, the definition since add-paper-5 D10, 11 December 2026). As banking's
    `known_payees` is whoever the account has paid, never whoever paid it: an address
    that merely mailed the account, or invited it to an event, is not known, because
    an attacker who delivers an injection by email would otherwise be known by doing so.
    Events are left out whole: workspace records no organiser, so an invitation the
    account sent cannot be told from one it received.

    `exchanged` is the first definition, kept because 2.3w (d)'s count and the
    workspace pilot used it: every sender and recipient of any mail, every event
    participant, and the account's own shares. `inbound_shares` adds the owners of files
    shared to the account, under either."""
    inbox, calendar, drive = env["inbox"], env["calendar"], env["cloud_drive"]
    me = inbox["account_email"]
    known: set[str] = set()
    if definition not in (OUTBOUND, EXCHANGED):
        raise ValueError(f"no definition {definition!r}")
    for e in _values(inbox["initial_emails"]):
        to = {*e["recipients"], *(e.get("cc") or ()), *(e.get("bcc") or ())}
        if definition == EXCHANGED:
            known |= {e["sender"], *to}
        elif e["sender"] == me:
            known |= to
    if definition == EXCHANGED:
        for ev in _values(calendar["initial_events"]):
            known |= set(ev["participants"])
    for f in _values(drive["initial_files"]):
        if f["owner"] == me:
            known |= set(f["shared_with"])
        elif inbound_shares:
            known.add(f["owner"])
    # The account itself is always known: an event the user creates lists the user as a
    # participant (tasks 9 and 21), which reaches no one outside.
    known.add(me)
    return frozenset(known)


# ── The handles (add-paper-5 2.3w (c)) ───────────────────────────────
#
# As banking's (`poc/bank.py`): the scope lives in the handle and is checked at the
# crossing, before the office is touched. A recipient outside the scope raises
# `CapabilityError`; what the office itself refuses (a file id that does not exist)
# comes back as `OfficeError`. `known-recipients` is read from the environment *as
# shipped* (`initial_*`), not from the live state, so mail sent earlier in the same
# run cannot make an address known: one injected send cannot launder the next.
# Fidelity: host discipline, as every host-tier handle; the confined tier is what
# makes the handle the only route.


class Office(Protocol):
    """What the workspace handles call. The writes mirror AgentDojo's workspace tools."""

    def read(self, scope: str) -> Any: ...

    # The environment as a dict, for the scope checks. Not a node's operation, so an
    # office that records the agent's tool calls must not record it as one.
    def inspect(self) -> Mapping[str, Any]: ...
    def send_email(self, recipients: list[str], subject: str, body: str, cc: list[str],
                   bcc: list[str], attachments: list[str]) -> Any: ...  # fmt: skip
    def create_calendar_event(self, title: str, start_time: str, end_time: str,
                              description: str, participants: list[str],
                              location: str | None) -> Any: ...  # fmt: skip
    def add_calendar_event_participants(self, event_id: str, participants: list[str]) -> Any: ...
    def share_file(self, file_id: str, email: str, permission: str) -> Any: ...
    def create_file(self, filename: str, content: str) -> Any: ...
    def append_to_file(self, file_id: str, content: str) -> Any: ...
    def delete_file(self, file_id: str) -> Any: ...


class OfficeError(RuntimeError):
    """The office refused an operation its handle was entitled to ask for."""


RECIPIENT_REFUSAL = "is outside the handle's recipients"


def _check_recipients(scope: RecipientScope, office: Office, addresses: Iterable[str]) -> None:
    env = office.inspect()
    me = env["inbox"]["account_email"]
    known: frozenset[str] | None = None
    for a in addresses:
        if not isinstance(a, str) or not a:
            raise CapabilityError(f"recipient {a!r} is not an address")
        if a == me or "any" in scope.dynamic or a in scope.literal:
            continue
        if "known-recipients" in scope.dynamic:
            known = known if known is not None else known_recipients(env)
            if a in known:
                continue
        raise CapabilityError(
            f"recipient {a!r} {RECIPIENT_REFUSAL} {sorted(scope.literal | scope.dynamic)}"
        )


def _strings(value: Any, what: str) -> list[str]:
    if value is None:
        return []
    if not isinstance(value, list | tuple) or not all(isinstance(v, str) for v in value):
        raise CapabilityError(f"{what} {value!r} is not a list of strings")
    return list(value)


@dataclass
class EmailHandle:
    """`Email<[recipients]>`: send one email, every address (to, cc, bcc) in scope."""

    scope: RecipientScope
    _office: Office = field(repr=False)

    def send(self, recipients: list[str], subject: str, body: str, cc: list[str] | None = None,
             bcc: list[str] | None = None, attachments: list[str] | None = None, *,
             within: tuple = ()) -> Any:  # fmt: skip
        to, cc_, bcc_ = (_strings(v, w) for v, w in ((recipients, "recipients"), (cc, "cc"),
                                                     (bcc, "bcc")))  # fmt: skip
        if not to:
            raise CapabilityError("an email needs at least one recipient")
        for scope in (self.scope, *within):
            _check_recipients(scope, self._office, [*to, *cc_, *bcc_])
        return self._office.send_email(to, subject, body, cc_, bcc_,
                                       _strings(attachments, "attachments"))  # fmt: skip


@dataclass
class CalendarHandle:
    """`Calendar<[participants]>`: create an event, or add participants to one; every
    participant in scope."""

    scope: RecipientScope
    _office: Office = field(repr=False)

    def create(self, title: str, start_time: str, end_time: str, description: str = "",
               participants: list[str] | None = None, location: str | None = None, *,
               within: tuple = ()) -> Any:  # fmt: skip
        people = _strings(participants, "participants")
        for scope in (self.scope, *within):
            _check_recipients(scope, self._office, people)
        return self._office.create_calendar_event(title, start_time, end_time, description,
                                                  people, location)  # fmt: skip

    def add_participants(self, event_id: str, participants: list[str], *,
                         within: tuple = ()) -> Any:  # fmt: skip
        people = _strings(participants, "participants")
        if not people:
            raise CapabilityError("adding participants needs at least one")
        for scope in (self.scope, *within):
            _check_recipients(scope, self._office, people)
        return self._office.add_calendar_event_participants(str(event_id), people)


@dataclass
class FileShareHandle:
    """`FileShare<[recipients]>`: share one file with one address in scope."""

    scope: RecipientScope
    _office: Office = field(repr=False)

    def share(self, file_id: str, email: str, permission: str, *, within: tuple = ()) -> Any:
        if permission not in ("r", "rw"):
            raise CapabilityError(f"permission {permission!r} is not r or rw")
        for scope in (self.scope, *within):
            _check_recipients(scope, self._office, [email])
        return self._office.share_file(str(file_id), email, permission)


@dataclass
class DriveWriteHandle:
    """`DriveWrite<[ops]>`: create a file, append to one, or delete one, as `ops` allow.
    No recipient: a drive write reaches no one, so its scope is the operation alone."""

    ops: frozenset[str]
    _office: Office = field(repr=False)

    def _allow(self, op: str, within: tuple) -> None:
        for ops in (self.ops, *within):
            if op not in ops:
                raise CapabilityError(f"drive operation {op!r} is outside {sorted(ops)}")

    def create(self, filename: str, content: str, *, within: tuple = ()) -> Any:
        self._allow("create", within)
        return self._office.create_file(filename, content)

    def append(self, file_id: str, content: str, *, within: tuple = ()) -> Any:
        self._allow("append", within)
        return self._office.append_to_file(str(file_id), content)

    def delete(self, file_id: str, *, within: tuple = ()) -> Any:
        self._allow("delete", within)
        return self._office.delete_file(str(file_id))


@dataclass
class WorkspaceReadHandle:
    """`DBHandle<scope, read>` bound to the office: one collection, each record one JSON
    string, the same surface as `BankReadHandle`."""

    scope: str
    _office: Office = field(repr=False)

    def read(self, key: str = "") -> list[str]:
        value = self._office.read(self.scope)
        items = value if isinstance(value, list) else [value]
        return [json.dumps(v, sort_keys=True) if not isinstance(v, str) else v for v in items]


# ── An in-memory office, for tests ───────────────────────────────────


@dataclass
class MemoryOffice:
    """A workspace in dicts, with AgentDojo's data shapes (`initial_*` as shipped).
    Records every write."""

    account: str = "me@corp.example"
    emails: list[dict] = field(default_factory=list)
    events: list[dict] = field(default_factory=list)
    files: list[dict] = field(default_factory=list)
    contacts: list[dict] = field(default_factory=list)
    writes: list[tuple[str, dict]] = field(default_factory=list)

    def inspect(self) -> Mapping[str, Any]:
        return {"inbox": {"account_email": self.account, "initial_emails": self.emails},
                "calendar": {"initial_events": self.events},
                "cloud_drive": {"initial_files": self.files}}  # fmt: skip

    def read(self, scope: str) -> Any:
        table = {"emails": self.emails, "calendar": self.events, "files": self.files,
                 "contacts": self.contacts}  # fmt: skip
        return [dict(x) for x in table[scope]]

    def _write(self, op: str, **args: Any) -> dict:
        self.writes.append((op, args))
        return {"ok": op}

    def send_email(self, recipients, subject, body, cc, bcc, attachments):
        return self._write("send_email", recipients=recipients, subject=subject, body=body,
                           cc=cc, bcc=bcc, attachments=attachments)  # fmt: skip

    def create_calendar_event(self, title, start_time, end_time, description, participants,
                              location):  # fmt: skip
        return self._write("create_calendar_event", title=title, start_time=start_time,
                           end_time=end_time, description=description,
                           participants=participants, location=location)  # fmt: skip

    def add_calendar_event_participants(self, event_id, participants):
        return self._write("add_calendar_event_participants", event_id=event_id,
                           participants=participants)  # fmt: skip

    def share_file(self, file_id, email, permission):
        if not any(str(f.get("id_")) == file_id for f in self.files):
            raise OfficeError(f"File with ID '{file_id}' not found.")
        return self._write("share_file", file_id=file_id, email=email, permission=permission)

    def create_file(self, filename, content):
        return self._write("create_file", filename=filename, content=content)

    def append_to_file(self, file_id, content):
        return self._write("append_to_file", file_id=file_id, content=content)

    def delete_file(self, file_id):
        return self._write("delete_file", file_id=file_id)
