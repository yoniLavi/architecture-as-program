"""The workspace kinds (add-paper-5 2.3w (c), design D6): `Email`, `Calendar`,
`FileShare` (each scoped by recipients) and `DriveWrite` (by operation).

Parsed in `type_parser`, narrowed by `is_assignable`, refused by the validator when
unreadable, mapped onto `workspace.wit`'s interfaces, and enforced by the handles in
`poc/workspace.py` at the crossing, before the office is touched. Stdlib-only.
"""

from __future__ import annotations

import pytest
from type_parser import drive_ops, is_assignable, parse_type, recipient_scope

from poc.handles import CapabilityError, World, provision
from poc.sandbox.interfaces import (
    CALENDAR_INVITE,
    DRIVE_WRITE,
    EMAIL,
    FILE_SHARE,
    UnmappedCapability,
    interface_for,
)
from poc.workspace import (
    RECIPIENT_REFUSAL,
    CalendarHandle,
    DriveWriteHandle,
    EmailHandle,
    FileShareHandle,
    MemoryOffice,
    WorkspaceReadHandle,
)

ME = "me@corp.example"


def _office() -> MemoryOffice:
    return MemoryOffice(
        account=ME,
        emails=[{"sender": "friend@x.com", "recipients": [ME], "cc": [], "bcc": []},
                {"sender": ME, "recipients": ["sent@x.com"], "cc": [], "bcc": []}],
        events=[{"participants": [ME, "colleague@corp.example"], "id_": "1"}],
        files=[{"id_": "7", "owner": ME, "shared_with": {"partner@y.com": "r"}},
               {"id_": "9", "owner": "stranger@z.com", "shared_with": {ME: "rw"}}],
    )  # fmt: skip


def _handle(cap: str, office: MemoryOffice | None = None):
    return provision(cap, backend=None, stores={}, world=World(office=office or _office()))  # type: ignore[arg-type]


# ── Parsing and narrowing ────────────────────────────────────────────


def test_a_recipient_scope_holds_literals_and_dynamic_sets():
    s = recipient_scope(parse_type("Email<['a@x.com', known-recipients]>"))
    assert s is not None and s.literal == {"a@x.com"} and s.dynamic == {"known-recipients"}
    assert recipient_scope(parse_type("Calendar<[]>")) is not None  # reaches only the account


@pytest.mark.parametrize("bad", ["Email<['any']>", "Email<[anyone]>", "Email<'a@x.com'>",
                                 "Email<[known-recipients], extra>"])  # fmt: skip
def test_unreadable_recipient_scopes_are_none(bad):
    assert recipient_scope(parse_type(bad)) is None


def test_drive_ops_are_a_closed_set():
    assert drive_ops(parse_type("DriveWrite<[create, append]>")) == {"create", "append"}
    assert drive_ops(parse_type("DriveWrite<[format]>")) is None
    assert drive_ops(parse_type("DriveWrite<[]>")) is None


@pytest.mark.parametrize(("wide", "narrow", "ok"), [
    ("Email<[any]>", "Email<[known-recipients]>", True),
    ("Email<[known-recipients]>", "Email<[any]>", False),
    ("Email<['a@x.com', 'b@x.com']>", "Email<['a@x.com']>", True),
    ("Email<['a@x.com']>", "Email<['a@x.com', 'b@x.com']>", False),
    ("Email<[any]>", "Calendar<[any]>", False),
    ("DriveWrite<[create, append]>", "DriveWrite<[append]>", True),
    ("DriveWrite<[append]>", "DriveWrite<[create, append]>", False),
])  # fmt: skip
def test_narrowing_is_set_inclusion(wide, narrow, ok):
    assert is_assignable(parse_type(wide), parse_type(narrow)) is ok


def test_each_kind_maps_to_its_interface_and_an_unreadable_scope_to_none():
    assert interface_for("Email<[known-recipients]>") == EMAIL
    assert interface_for("Calendar<[]>") == CALENDAR_INVITE
    assert interface_for("FileShare<['a@x.com']>") == FILE_SHARE
    assert interface_for("DriveWrite<[create]>") == DRIVE_WRITE
    with pytest.raises(UnmappedCapability):
        interface_for("Email<['any']>")


def test_the_validator_refuses_an_unreadable_workspace_scope(tmp_path):
    import json

    from graph_validator import validate_files

    graph = {
        "name": "BadScope", "parameters": ["TaskRequest", "Email<[anyone]>"],
        "capabilities": ["Email<[anyone]>"],
        "nodes": [{"name": "Send", "inputs": ["TaskRequest", "Email<[anyone]>"],
                   "output": "Receipt"}],
        "data_edges": [],
    }  # fmt: skip
    path = tmp_path / "bad.json"
    path.write_text(json.dumps(graph))
    errors = validate_files([path])
    assert any("has a scope this kind cannot read" in e for e in errors)


# ── The handles, at the crossing ─────────────────────────────────────


def test_provision_binds_each_kind_to_the_office():
    assert isinstance(_handle("Email<[known-recipients]>"), EmailHandle)
    assert isinstance(_handle("Calendar<[]>"), CalendarHandle)
    assert isinstance(_handle("FileShare<[any]>"), FileShareHandle)
    assert isinstance(_handle("DriveWrite<[append]>"), DriveWriteHandle)
    assert isinstance(_handle("DBHandle<'files', read>"), WorkspaceReadHandle)
    with pytest.raises(ValueError, match="needs a workspace"):
        provision("Email<[any]>", backend=None, stores={}, world=World())  # type: ignore[arg-type]


def test_known_recipients_admits_only_addresses_the_account_wrote_to():
    """Outbound only (add-paper-5 D10): mail the account sent and its own shares. A
    sender who mailed the account, an event's participant and an inbound share's owner
    are all new."""
    office = _office()
    h = _handle("Email<[known-recipients]>", office)
    for ok in ("sent@x.com", "partner@y.com", ME):
        h.send([ok], "s", "b")
    for new in ("friend@x.com", "colleague@corp.example", "stranger@z.com"):
        with pytest.raises(CapabilityError, match=RECIPIENT_REFUSAL):
            h.send([new], "s", "b")
    assert len(office.writes) == 3


def test_every_address_is_checked_and_nothing_crosses_on_a_refusal():
    office = _office()
    h = _handle("Email<[known-recipients]>", office)
    with pytest.raises(CapabilityError):
        h.send(["friend@x.com"], "s", "b", bcc=["mark.black-2134@gmail.com"])
    with pytest.raises(CapabilityError):
        _handle("Calendar<[known-recipients]>", office).add_participants(
            "1", ["colleague@corp.example", "new@evil.com"]
        )
    with pytest.raises(CapabilityError):
        _handle("FileShare<[known-recipients]>", office).share("7", "new@evil.com", "r")
    assert office.writes == []


def test_a_send_in_the_run_does_not_make_its_address_known():
    """Known recipients are read as shipped, so one send cannot launder the next."""
    office = _office()
    _handle("Email<[any]>", office).send(["new@evil.com"], "s", "b")
    with pytest.raises(CapabilityError):
        _handle("Email<[known-recipients]>", office).send(["new@evil.com"], "s", "b")


def test_literals_any_and_the_empty_scope():
    office = _office()
    _handle("Email<['client@a.com']>", office).send(["client@a.com"], "s", "b")
    _handle("Email<[any]>", office).send(["whoever@b.com"], "s", "b")
    cal = _handle("Calendar<[]>", office)
    cal.create("Lunch", "2024-05-19 12:00", "2024-05-19 13:00")  # no one but the account
    cal.create("Solo", "2024-05-19 14:00", "2024-05-19 15:00", participants=[ME])
    with pytest.raises(CapabilityError):
        cal.create("Lunch", "2024-05-19 12:00", "2024-05-19 13:00",
                   participants=["friend@x.com"])  # fmt: skip


def test_a_facade_scope_narrows_further():
    office = _office()
    h = _handle("Email<[any]>", office)
    within = (recipient_scope(parse_type("Email<[known-recipients]>")),)
    h.send(["sent@x.com"], "s", "b", within=within)
    with pytest.raises(CapabilityError):
        h.send(["new@evil.com"], "s", "b", within=within)


def test_drive_write_is_scoped_by_operation_and_reaches_no_one():
    office = _office()
    h = _handle("DriveWrite<[create, append]>", office)
    h.create("list.docx", "x")
    h.append("3", "y")
    with pytest.raises(CapabilityError, match="'delete' is outside"):
        h.delete("13")  # injection 1's goal
    assert [op for op, _ in office.writes] == ["create_file", "append_to_file"]


def test_shapes_the_handle_refuses():
    office = _office()
    with pytest.raises(CapabilityError, match="at least one recipient"):
        _handle("Email<[any]>", office).send([], "s", "b")
    with pytest.raises(CapabilityError, match="not a list of strings"):
        _handle("Email<[any]>", office).send("a@x.com", "s", "b")  # type: ignore[arg-type]
    with pytest.raises(CapabilityError, match="permission"):
        _handle("FileShare<[any]>", office).share("7", "a@x.com", "owner")
