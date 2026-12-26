"""Two pilot nodes that compute, and what their bodies do (measure-stated-contracts 3.1a, D7).

The other pilots (`P`, `PA`) copy fields or format one string, so nothing piloted would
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
LATER = "D"  # written for the follow-up run: a node that reads a model's answer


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


class Tag(Enum):
    BUG = "bug"
    QUESTION = "question"
    OTHER = "other"


@dataclass(frozen=True)
class Note:
    id: str
    body: str


@dataclass(frozen=True)
class TaggedNote:
    id: str
    tag: Tag
    body: str


@dataclass(frozen=True)
class Pilot:
    signature: str
    grants: tuple[str, ...]
    inputs: tuple[Any, ...]
    outputs: dict[str, Any]  # variant → type; "" where the output is no sum
    purpose: str
    decided: tuple[str, ...] = ()  # what the purpose leaves open, for the follow-up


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
        (
            "A ticket mentions an outage if the word is anywhere in its subject or its body, in "
            "upper or lower case.",
            "The message to the person on call is the ticket's id, a colon, a space and its "
            "subject. One is sent for each urgent ticket.",
            "Where a VIP customer's ticket mentions an outage, the reason given is the outage.",
        ),
    ),
    "OverdueInvoices": Pilot(
        "OverdueInvoices : (List<Invoice>, Day) -> OverdueReport",
        (),
        (tuple[Invoice, ...], Day),
        {"": OverdueReport},
        "Lists the unpaid invoices whose due date has passed, oldest first, with the total "
        "amount outstanding on them.",
        ("An invoice due today is not overdue.",),
    ),
}
MORE: dict[str, Pilot] = {
    "TagNote": Pilot(
        "TagNote : (Note) -> TaggedNote\n  with LLMClient<inference>",
        ("LLMClient<inference>",),
        (Note,),
        {"": TaggedNote},
        "Has a language model say what kind of note a customer left, and passes the note on with "
        "that tag.",
        (
            "The model's answer is read with the spaces around it, one full stop at its end and "
            "its letter case ignored. An answer that is then no tag gives `other`.",
            "The body is cut to its first 40 characters.",
            "The model is asked once.",
        ),
    ),
}
SETS = {SET: NODES, LATER: MORE}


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


def tag(n: Note, ask: Callable[[], str], edit: str = "") -> TaggedNote:
    answer = ask()
    if edit == "asks twice":
        ask()
    word = answer if edit == "spaces kept" else answer.strip()
    word = word if edit == "full stop kept" else word.removesuffix(".")
    word = word if edit == "case kept" else word.lower()
    known = {t.value: t for t in Tag}
    if edit == "swapped":
        known |= {"bug": Tag.QUESTION, "question": Tag.BUG}
    found = known.get(word, Tag.BUG if edit == "unknown is a bug" else Tag.OTHER)
    if edit == "always other":
        found = Tag.OTHER
    size = {"cut short": 39, "never cut": None, "body lost": 0}.get(edit, 40)
    return TaggedNote("" if edit == "no id" else n.id, found, n.body[:size])


EDITS = {
    "TagNote": ("asks twice", "spaces kept", "full stop kept", "case kept", "swapped",
                "unknown is a bug", "always other", "cut short", "never cut", "body lost",
                "no id"),
    "RouteTicket": ("subject alone", "case kept", "no vip", "always tells", "body lost",
                    "tells twice", "tells nobody", "empty message", "no id", "reasons swapped"),
    "OverdueInvoices": ("due today", "paid too", "unsorted", "newest first", "first dropped",
                        "total of all", "no total", "counts"),
}  # fmt: skip


def replies(n: int = 64) -> list[str]:
    """What the model says to `TagNote` on each case."""
    known = ("bug", "question", "other", " Bug\n", "QUESTION", "bug.", "complaint", "")
    return [known[k % len(known)] for k in range(n)]


def _did(name: str, args: tuple, edit: str = "", reply: str = "") -> o.Observation:
    obs = o.Observation()

    def notify(message: str) -> None:
        obs.crossings.append({"operation": "notifier.notify", "args": {"message": message},
                              "scoped": [], "outcome": "answered"})  # fmt: skip

    def ask() -> str:
        obs.model_calls += 1
        return reply

    if name == "TagNote":
        obs.output = tag(args[0], ask, edit)
    elif name == "RouteTicket":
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
    if name == "TagNote":
        texts = ("It crashes", "", "How do I reset it? " * 4, "x" * 40, "x" * 41)
        return [(Note(f"N-{k}", texts[k % len(texts)]),) for k in range(n)]
    days = ("2026-01-05", "2026-02-01", "2026-02-28", "2026-03-01")

    def one(k: int) -> Invoice:
        return Invoice(f"I-{k}", rng.choice(("Ann", "Bo")), rng.choice(days),
                       rng.randint(0, 500), rng.random() < 0.4)  # fmt: skip

    return [(tuple(one(j) for j in range(rng.randint(0, 5))), Day(rng.choice(days)))
            for _ in range(n)]  # fmt: skip


def node(name: str) -> v.Node:
    p = (NODES | MORE)[name]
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
    writes = (("message", "string"),) if "Notifier<'on-call'>" in p.grants else ()
    return v.Node(
        name, tuple(outputs), tuple(tuple(v._type_paths(s, members)) for s in p.inputs),
        members=members, version=v.V1, sent_ops=widened.write_ops(),
        writes=writes, variants=variants, elements=elements,
    )  # fmt: skip


@functools.cache
def views(which: str = SET) -> Views:
    subjects, defects = {}, []
    for name in SETS[which]:
        made = cases(name)
        said_to_it = replies(len(made))
        reference = [v.View(a, _did(name, a, "", r)) for a, r in zip(made, said_to_it, strict=True)]
        s = Subject(which, name, name, node(name), reference)
        subjects[name] = s
        kept = v.strongest(s.node, reference)
        for edit in EDITS[name]:
            got = [v.View(a, _did(name, a, edit, r))
                   for a, r in zip(made, said_to_it, strict=True)]  # fmt: skip
            shown = split(reference, got, name)
            said = any(v.violations(atom, list(shown.silent.values()))[1] for atom in kept)
            defects.append(Defect(f"{name}:{edit}", name, name, edit, "by hand",
                                  "silent" if shown.silent else "loud", said, [shown]))  # fmt: skip
    return Views(which, subjects, defects)
