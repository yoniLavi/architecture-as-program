"""Two pilot nodes that compute, and what their bodies do (measure-stated-contracts 3.1a, D7).

The other pilots (`P`, `PA`, `T`) copy fields or format one string, so nothing piloted would
have reached a guard on a variant, a filter or a sum. These two do. They were written for the
pilot, after no measured node: `RouteTicket` chooses a variant and sends a message, and
`OverdueInvoices` joins a list with a date, filters, sorts and adds up.

**Their bodies are Python and not components.** The judge reads only what a body was given and
did (`vocabulary.View`), so for settling prompts and exercising the harness nothing is lost; no
claim about confinement rests on them. Their mutants are written by hand, one change each.
"""

from __future__ import annotations

import functools
import random
from collections.abc import Callable
from dataclasses import dataclass, replace
from enum import Enum
from typing import Any

from . import observe as o
from . import vocabulary as v
from . import widened
from .authoring_views import Defect, Subject, Views, split

SET = "C"


class Reason(Enum):
    OUTAGE = "outage"
    VIP = "vip"


@dataclass(frozen=True)
class Ticket:
    id: str
    subject: str
    body: str
    vip: bool


@dataclass(frozen=True)
class UrgentTicket:
    ticket: Ticket
    reason: Reason


@dataclass(frozen=True)
class Invoice:
    id: str
    customer: str
    due: str
    amount: int
    paid: bool


@dataclass(frozen=True)
class Day:
    today: str


@dataclass(frozen=True)
class OverdueReport:
    invoices: tuple[Invoice, ...]
    total: int


@dataclass(frozen=True)
class Pilot:
    signature: str
    grants: tuple[str, ...]
    inputs: tuple[Any, ...]
    outputs: dict[str, Any]  # variant → type; "" where the output is no sum
    purpose: str


NODES: dict[str, Pilot] = {
    "RouteTicket": Pilot(
        "RouteTicket : (Ticket) -> urgent: UrgentTicket | normal: Ticket\n"
        "  with Notifier<'on-call'>",
        ("Notifier<'on-call'>",),
        (Ticket,),
        {"urgent": UrgentTicket, "normal": Ticket},
        "Decides whether a support ticket must be seen at once. A ticket that mentions an outage "
        "is urgent, and so is any ticket from a VIP customer; the person on call is told of each "
        "urgent ticket, by its id and subject.",
    ),
    "OverdueInvoices": Pilot(
        "OverdueInvoices : (List<Invoice>, Day) -> OverdueReport",
        (),
        (tuple[Invoice, ...], Day),
        {"": OverdueReport},
        "Lists the unpaid invoices whose due date has passed, oldest first, with the total "
        "amount outstanding on them.",
    ),
}


# ── the bodies ───────────────────────────────────────────────────────

Notify = Callable[[str], None]


def route(t: Ticket, notify: Notify, edit: str = "") -> tuple[str, Any]:
    text = f"{t.subject} {t.body}" if edit != "subject alone" else t.subject
    outage = "outage" in (text if edit == "case kept" else text.lower())
    if not (outage or (t.vip and edit != "no vip")):
        if edit == "always tells":
            notify(f"{t.id}: {t.subject}")
        return "normal", replace(t, body="") if edit == "body lost" else t
    for _ in range(2 if edit == "tells twice" else 0 if edit == "tells nobody" else 1):
        notify("" if edit == "empty message" else t.subject if edit == "no id"
               else f"{t.id}: {t.subject}")  # fmt: skip
    first = outage if edit != "reasons swapped" else not outage
    return "urgent", UrgentTicket(t, Reason.OUTAGE if first else Reason.VIP)


def overdue(invoices: tuple[Invoice, ...], day: Day, edit: str = "") -> OverdueReport:
    late = [
        x for x in invoices
        if (x.due <= day.today if edit == "due today" else x.due < day.today)
        and (edit == "paid too" or not x.paid)
    ]  # fmt: skip
    if edit != "unsorted":
        late.sort(key=lambda x: x.due, reverse=edit == "newest first")
    if edit == "first dropped":
        late = late[1:]
    over = invoices if edit == "total of all" else late
    total = 0 if edit == "no total" else sum(x.amount for x in over)
    return OverdueReport(tuple(late), len(late) if edit == "counts" else total)


EDITS = {
    "RouteTicket": ("subject alone", "case kept", "no vip", "always tells", "body lost",
                    "tells twice", "tells nobody", "empty message", "no id", "reasons swapped"),
    "OverdueInvoices": ("due today", "paid too", "unsorted", "newest first", "first dropped",
                        "total of all", "no total", "counts"),
}  # fmt: skip


def _did(name: str, args: tuple, edit: str = "") -> o.Observation:
    obs = o.Observation()

    def notify(message: str) -> None:
        obs.crossings.append({"operation": "notifier.notify", "args": {"message": message},
                              "scoped": [], "outcome": "answered"})  # fmt: skip

    if name == "RouteTicket":
        obs.variant, obs.output = route(args[0], notify, edit)
    else:
        obs.output = overdue(*args, edit)
    from .authoring_judge import plain

    obs.returned = {"tag": obs.variant or "returned", "value": plain(obs.output)}
    return obs


# ── the cases ────────────────────────────────────────────────────────


def cases(name: str, n: int = 64) -> list[tuple]:
    rng = random.Random(f"{o.SEED}:{name}")
    if name == "RouteTicket":
        words = ("Outage in Oslo", "Cannot log in", "", "OUTAGE", "Invoice question", "slow")
        return [(Ticket(f"T-{k}", rng.choice(words), rng.choice(words), rng.random() < 0.3),)
                for k in range(n)]  # fmt: skip
    days = ("2026-01-05", "2026-02-01", "2026-02-28", "2026-03-01")

    def one(k: int) -> Invoice:
        return Invoice(f"I-{k}", rng.choice(("Ann", "Bo")), rng.choice(days),
                       rng.randint(0, 500), rng.random() < 0.4)  # fmt: skip

    return [(tuple(one(j) for j in range(rng.randint(0, 5))), Day(rng.choice(days)))
            for _ in range(n)]  # fmt: skip


def node(name: str) -> v.Node:
    p = NODES[name]
    members: dict[str, tuple[str, ...]] = {}
    outputs: dict[v.Path, None] = {}
    variants, elements = {}, {}
    for role, shape in p.outputs.items():
        paths = v._type_paths(shape, members)
        outputs |= dict.fromkeys(paths)
        if role:
            variants[role] = tuple(paths)
        elements |= widened._lists("out", shape, members)
    for k, shape in enumerate(p.inputs):
        elements |= widened._lists(f"in{k}", shape, members)
    return v.Node(
        name, tuple(outputs), tuple(tuple(v._type_paths(s, members)) for s in p.inputs),
        members=members, version=v.V1, sent_ops=widened.write_ops(),
        writes=(("message", "string"),) if p.grants else (), variants=variants, elements=elements,
    )  # fmt: skip


@functools.cache
def views() -> Views:
    subjects, defects = {}, []
    for name in NODES:
        made = cases(name)
        reference = [v.View(args, _did(name, args)) for args in made]
        s = Subject(SET, name, name, node(name), reference)
        subjects[name] = s
        kept = v.strongest(s.node, reference)
        for edit in EDITS[name]:
            shown = split(reference, [v.View(a, _did(name, a, edit)) for a in made], name)
            said = any(v.violations(atom, list(shown.silent.values()))[1] for atom in kept)
            defects.append(Defect(f"{name}:{edit}", name, name, edit, "by hand",
                                  "silent" if shown.silent else "loud", said, [shown]))  # fmt: skip
    return Views(SET, subjects, defects)
