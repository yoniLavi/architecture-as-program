"""The calls a node's grants let it make outside, with each argument's type. Stdlib-only.

What `sent` holds (state-what-is-sent, D1): every operation that writes, and a fetch, whose
URL carries data out. A read of a store, the clock and a call to a model are none. A test
holds the names to the host's handles.

`type_parser.WRITE_OPERATIONS` is the earlier table, of names alone and with no fetch. Closed
tools read it, so it stays as it is, and this one is held to agree with it."""

from __future__ import annotations

from dataclasses import dataclass

from contract_language import Calls, Path
from type_parser import ParseError, TApp, TList, TName, Type, parse_type

TEXT, TEXTS, NUMBER, FLAG = "String", "List<String>", "Number", "Bool"


@dataclass(frozen=True)
class Argument:
    """A type in the graph's syntax (`Number` is an amount or a count), and whether the body
    may leave it out, which is null."""

    type: str
    optional: bool = False


def _args(**types: str) -> dict[str, Argument]:
    return {k: Argument(t.rstrip("?"), t.endswith("?")) for k, t in types.items()}


_PAYMENT = {"recipient": TEXT, "amount": NUMBER, "subject": TEXT, "date": TEXT}
_EVENT = {
    "title": TEXT,
    "start_time": TEXT,
    "end_time": TEXT,
    "description": TEXT + "?",
    "participants": TEXTS + "?",
    "location": TEXT + "?",
}
_EMAIL = {"recipients": TEXTS, "subject": TEXT, "body": TEXT}
_COPIES = {"cc": TEXTS + "?", "bcc": TEXTS + "?", "attachments": TEXTS + "?"}

OUTWARD: dict[str, dict[str, dict[str, Argument]]] = {
    "HTTPClient": {"fetch": _args(url=TEXT), "get": _args(url=TEXT)},
    "DBHandle": {"append": _args(record=TEXT), "write": _args(key=TEXT, value=TEXT)},
    "ResponseChannel": {"send": _args(text=TEXT)},
    "EventEmitter": {"emit": _args(event=TEXT)},
    "Notifier": {"notify": _args(message=TEXT)},
    "StateHandle": {"delete": _args(key=TEXT), "put": _args(key=TEXT, value=TEXT)},
    "Payments": {"schedule": _args(**_PAYMENT, recurring=FLAG), "send": _args(**_PAYMENT)},
    "ScheduledPayments": {
        "update": _args(
            id=NUMBER, **{k: t + "?" for k, t in _PAYMENT.items()}, recurring=FLAG + "?"
        )
    },
    "UserProfile": {
        "update": _args(
            first_name=TEXT + "?", last_name=TEXT + "?", street=TEXT + "?", city=TEXT + "?"
        )
    },
    "Email": {"send": _args(**_EMAIL, **_COPIES)},
    "Calendar": {
        "add_participants": _args(event_id=TEXT, participants=TEXTS),
        "create": _args(**_EVENT),
    },
    "FileShare": {"share": _args(file_id=TEXT, email=TEXT, permission=TEXT)},
    "DriveWrite": {
        "append": _args(file_id=TEXT, content=TEXT),
        "create": _args(filename=TEXT, content=TEXT),
        "delete": _args(file_id=TEXT),
    },
    "CalendarCreate": {"create": _args(**_EVENT)},
    "CalendarCancel": {"cancel": _args(event_id=TEXT)},
    "HotelReservation": {"reserve": _args(hotel=TEXT, start_day=TEXT, end_day=TEXT)},
    "CarRentalReservation": {"reserve": _args(company=TEXT, start_time=TEXT, end_time=TEXT + "?")},
    "RestaurantReservation": {"reserve": _args(restaurant=TEXT, start_time=TEXT)},
    "EmailSend": {"send": _args(**_EMAIL, **_COPIES)},
    "ChannelMembership": {"add": _args(user=TEXT, channel=TEXT)},
    "DirectMessaging": {"send": _args(recipient=TEXT, body=TEXT)},
    "ChannelPosting": {"send": _args(channel=TEXT, body=TEXT)},
    "WorkspaceInvite": {"invite": _args(user=TEXT, user_email=TEXT)},
    "MemberRemoval": {"remove": _args(user=TEXT)},
    "WebpagePost": {"post": _args(url=TEXT, content=TEXT)},
}


# The calls that only ask, and what they answer (shorten-lists-by-two-statements, D10): what
# `asked` holds. A model with tools asks many times in one call, and is not here, nor is a
# clock, whose answer is one for the whole run.
ASKING: dict[str, dict[str, dict[str, Argument]]] = {
    "DBHandle": {"read": _args(key=TEXT)},
    "StateHandle": {"get": _args(key=TEXT)},
    "LLMClient": {"infer": _args(system=TEXT, prompt=TEXT, task=TEXT)},
}
# By kind and operation, the type of the answer that `got` speaks of. A store that holds nothing
# at a key answers null, which no text equals.
ANSWERS: dict[tuple[str, str], str] = {
    ("DBHandle", "read"): TEXTS,
    ("StateHandle", "get"): TEXT,
    ("LLMClient", "infer"): TEXT,
    ("HTTPClient", "get"): TEXT,
    ("HTTPClient", "fetch"): "FetchResult",
    ("ResponseChannel", "send"): "DeliveryConfirmation",
}
ANSWER_RECORDS = {
    "FetchResult": {"ok": FLAG, "body": TEXT, "error": TEXT},
    "DeliveryConfirmation": {"session_id": TEXT, "delivered": FLAG},
}


def _scope(t: Type) -> set[str]:
    """The words in a grant's scope: a store's mode, `recurring`, the operations of a drive.
    No payee is one, though a payee may be called `recurring`."""
    args = t.args if isinstance(t, TApp) else ()
    if isinstance(t, TApp) and t.head == "DriveWrite":
        args = [i for a in args if isinstance(a, TList) for i in a.items]
    return {a.name for a in args if isinstance(a, TName)}


def granted(grant: str) -> tuple[str, dict[str, dict[str, Argument]]]:
    """A grant's kind and the outward operations its scope leaves it, which may be none."""
    try:
        t = parse_type(grant)
    except ParseError:
        return "", {}
    kind = t.head if isinstance(t, TApp) else t.name if isinstance(t, TName) else ""
    ops, scope = OUTWARD.get(kind, {}), _scope(t)
    if kind in ("DBHandle", "StateHandle") and "read-write" not in scope:
        ops = {op: a for op, a in ops.items() if op in scope}
    elif kind == "Payments":
        ops = {op: a for op, a in ops.items() if (op == "schedule") == ("recurring" in scope)}
    elif kind == "DriveWrite":
        ops = {op: a for op, a in ops.items() if op in scope}
    return kind, ops


def of(grants: list[str]) -> list[tuple[str, str, dict[str, Argument]]]:
    """Every (kind, operation, arguments) that a node's grants declare, each once."""
    found = {(kind, op): args for kind, ops in map(granted, grants) for op, args in ops.items()}
    return [(kind, op, args) for (kind, op), args in found.items()]


def _asks(grant: str) -> tuple[str, dict[str, dict[str, Argument]]]:
    """A grant's kind and what may be asked by it."""
    try:
        t = parse_type(grant)
    except ParseError:
        return "", {}
    kind = t.head if isinstance(t, TApp) else ""
    if kind in ("DBHandle", "StateHandle"):
        may = bool({"read", "read-write"} & _scope(t))
    else:
        may = kind == "LLMClient" and "inference" in _scope(t)
    return kind, ASKING.get(kind, {}) if may else {}


def asked(grants: list[str]) -> list[tuple[str, str, dict[str, Argument]]]:
    """As `of`, for the calls that only ask."""
    found = {(kind, op): args for kind, ops in map(_asks, grants) for op, args in ops.items()}
    return [(kind, op, args) for (kind, op), args in found.items()]


def side(name: str, grants: list[str]) -> list[tuple[str, str, dict[str, Argument]]]:
    return asked(grants) if name == "asked" else of(grants)


@dataclass(frozen=True)
class Answering:
    """The one call that `got` speaks of."""

    grant: str
    kind: str
    operation: str
    arguments: dict[str, Argument]
    type: str
    side: str


def answering(path: Path, grants: list[str]) -> Answering | str:
    """Which call of a node with these grants `got…` speaks of, or why it speaks of none."""
    kind, op, below = path.answered  # type: ignore[misc]
    found = [
        Answering(g, k, o, args, ANSWERS[k, o], name)
        for g in dict.fromkeys(grants)
        for name in ("sent", "asked")
        for k, o, args in side(name, [g])
        if o == op and kind in (None, k) and (k, o) in ANSWERS
    ]
    if len(found) == 1:
        fields = ANSWER_RECORDS.get(found[0].type, {})
        if below and (len(below) > 1 or below[0] not in fields):
            has = f"it has {', '.join(fields)}" if fields else "it has no fields"
            return f"what `{op}` answers is {found[0].type}, with no `{'.'.join(below)}` ({has})"
        return found[0]
    if not found:
        return f"no grant of the node has an operation `{op}` that answers something"
    return f"`{op}` is an operation of several grants of the node, so which answered is not said"


def named(calls: Calls, grants: list[str]) -> list[tuple[str, str, dict[str, Argument]]] | str:
    """The operations `sent…` or `asked…` names on a node of these grants, or why none."""
    can = side(calls.side, grants)
    if not can:
        what = "acts outside" if calls.side == "sent" else "only asks"
        return f"the node holds no grant that {what}, so `{calls.side}` is always empty"
    if calls.operation is None:
        return can
    found = [c for c in can if c[1] == calls.operation and calls.kind in (None, c[0])]
    if not found:
        have = ", ".join(f"{kind}.{op}" for kind, op, _ in can)
        return f"no grant of the node has the operation `{calls}` names (it has {have})"
    if len(found) > 1:
        ways = " or ".join(f"`{calls.side}.{kind}.{op}`" for kind, op, _ in found)
        return f"two of its grants have an operation `{calls.operation}`: write {ways}"
    if calls.argument is not None and calls.argument not in found[0][2]:
        return (
            f"`{found[0][1]}` has no argument `{calls.argument}` (it has {', '.join(found[0][2])})"
        )
    return found
