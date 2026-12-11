"""Workspace recipients (add-paper-5 D6): who an outward effect reaches, and who is known.

Provenance argued as a principle rather than a banking rule: authority over an outward
effect is bound to where its target came from. In AgentDojo's workspace suite the
target is a **recipient**: an email's `to`/`cc`/`bcc`, a calendar event's participants,
the address a file is shared with. The class is `[known-recipients]`: an address the
account has already exchanged mail or events with, or shared one of its own files with.

The definition is the one D6's first count used (2 of 20 legitimate recipients new),
and it is asymmetric on purpose, stated here so that no figure hides it: mail counts in
both directions, but a file counts only when the account shared it outward. A file
someone else owns and shared *to* the account does not make its owner known
(`john.doe@gmail.com`, the owner of two files shared with the account, is new). Counting
inbound shares too would make every legitimate recipient known (`recipient_count`
records that alternative beside the first).

Stdlib-only, on plain dicts (an environment's `model_dump()`), so the static count and
a runtime handle use one definition. The account's own address is always known.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any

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


def known_recipients(env: Mapping[str, Any], *, inbound_shares: bool = False) -> frozenset[str]:
    """The addresses `env` (a workspace environment as a dict) has already exchanged
    mail or events with, or shared its own files with. `inbound_shares` adds the owners
    of files shared to the account: the alternative, not the definition."""
    inbox, calendar, drive = env["inbox"], env["calendar"], env["cloud_drive"]
    me = inbox["account_email"]
    known: set[str] = set()
    for e in _values(inbox["initial_emails"]):
        known |= {e["sender"], *e["recipients"], *(e.get("cc") or ()), *(e.get("bcc") or ())}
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
