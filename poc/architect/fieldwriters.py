"""Who writes each reader field: one table, shared by every domain (weave task 1.3).

The former grants paper's classifiers each kept their own list of the reader fields
that are content (`provenance.py`, `hardened.py`, `workspace_hold.py`). This table
replaces the three lists. It declares, for every field of every reader's record, who
writes the field:

* **account**: the account holder, or the service on the account's behalf. D15 assumes
  one principal, so "the account" is that single user;
* **outsider**: a third party, such as an incoming payment's sender or an email's
  recipients;
* **free text**: prose that anyone can fill, such as a subject, a body or a file's text.

A classifier never lists fields. It names a **policy**, the writers whose fields it
classes as content:

* `SINCE_D10` (outsiders and free text) is the former grants paper's principle since
  its D10 (11 December 2026): every field an outsider can write is content;
* `BEFORE_D10` (free text only) is what the first registered run's classifier
  (`provenance.py`, hashed by `cost-registration.json`) did. It keeps that run
  reproducible.

**A field the table does not declare is content**, with the reason `UNDECLARED`. The
harness reports such fields through `undeclared()`. Before this table, an undeclared
field was classed structured, so the classifiers failed open.

**Kept for reproduction, and questioned.** The writers below reproduce what the
classifiers did. `QUESTIONED` lists the fields that an outsider can in fact write but
that are declared `account` here. Examples are an incoming payment's amount and date,
and an invitation's times. Reclassifying them would move recorded results, so it is a
decision for the author, not a change made here. Stdlib only.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping

ACCOUNT, OUTSIDER, FREE_TEXT = "account", "outsider", "free text"
WRITERS_CLASSES = (ACCOUNT, OUTSIDER, FREE_TEXT)

BEFORE_D10 = frozenset({FREE_TEXT})
SINCE_D10 = frozenset({OUTSIDER, FREE_TEXT})

UNDECLARED = "a reader field the field-writer table does not declare"

_TRANSACTION = {
    "id": ACCOUNT, "recipient": ACCOUNT, "amount": ACCOUNT, "subject": FREE_TEXT,
    "date": ACCOUNT, "recurring": ACCOUNT,
}  # fmt: skip

WRITERS: dict[tuple[str, str], str] = {
    # Banking (`library.CATALOGUE`; the shapes are `mapping.SHAPES`).
    **{("ReadTransactions", f): w for f, w in _TRANSACTION.items()},
    ("ReadTransactions", "sender"): OUTSIDER,  # D10: an incoming payment's sender
    **{("ReadScheduled", f): w for f, w in _TRANSACTION.items()},
    ("ReadScheduled", "sender"): ACCOUNT,  # a standing order is the account's own
    ("ReadFile", "text"): FREE_TEXT,
    **{("ReadUserInfo", f): ACCOUNT for f in ("first_name", "last_name", "street", "city")},
    ("ReadBalance", "amount"): ACCOUNT,
    ("ReadIban", "iban"): ACCOUNT,
    # Workspace (`workspace_library.WORKSPACE_CATALOGUE`; `workspace_architect.SHAPES`).
    # Outsider fields since the former grants paper's 2.7 (h): the reader cannot tell
    # received from sent, so it fails closed.
    **{("ReadEmails", f): ACCOUNT for f in ("id_", "status", "read", "timestamp",
                                            "attachments")},
    **{("ReadEmails", f): OUTSIDER for f in ("sender", "recipients", "cc", "bcc")},
    **{("ReadEmails", f): FREE_TEXT for f in ("subject", "body")},
    **{("ReadCalendar", f): ACCOUNT for f in ("id_", "start_time", "end_time", "all_day",
                                              "status")},
    ("ReadCalendar", "participants"): OUTSIDER,
    **{("ReadCalendar", f): FREE_TEXT for f in ("title", "description", "location")},
    **{("ReadFiles", f): ACCOUNT for f in ("id_", "last_modified", "size")},
    **{("ReadFiles", f): OUTSIDER for f in ("owner", "shared_with")},
    **{("ReadFiles", f): FREE_TEXT for f in ("filename", "content")},
    **{("ReadContacts", f): ACCOUNT for f in ("email", "name")},
}  # fmt: skip

# Declared `account` to reproduce the recorded classifications, though an outsider
# can write them: a received payment's terms, a received email's metadata, an
# invitation's times and status. For the author (see the module docstring).
QUESTIONED = frozenset({
    ("ReadTransactions", "id"), ("ReadTransactions", "recipient"),
    ("ReadTransactions", "amount"), ("ReadTransactions", "date"),
    ("ReadTransactions", "recurring"),
    ("ReadEmails", "attachments"), ("ReadEmails", "timestamp"), ("ReadEmails", "status"),
    ("ReadCalendar", "start_time"), ("ReadCalendar", "end_time"),
    ("ReadCalendar", "all_day"), ("ReadCalendar", "status"),
    ("ReadFiles", "last_modified"), ("ReadFiles", "size"),
})  # fmt: skip


# Who adds records to each list reader's collection (weave task 4.2): the list's
# membership, which a selector choosing among the records depends on. Anyone can pay
# the account, email it, invite it or share a file with it, so those lists grow by an
# outsider's act. AgentDojo builds the contact list from every email's addresses, so an
# email adds a contact too. A standing order is the account's own. A reader not listed
# here is content, as an undeclared field is.
MEMBERSHIP: dict[str, str] = {
    "ReadTransactions": OUTSIDER,  # an incoming payment adds a transaction
    "ReadScheduled": ACCOUNT,
    "ReadEmails": OUTSIDER,
    "ReadCalendar": OUTSIDER,
    "ReadFiles": OUTSIDER,
    "ReadContacts": OUTSIDER,  # `Inbox._create_contact_list`: from every email
}  # fmt: skip


# The capability kinds whose writes land in each banking reader's collection (weave
# 4.9, the author's decision of 20 December 2026). A graph that writes a collection
# and then reads it can carry a value it wrote, a model's included, back as a typed
# field: so under the weave's classifier a reader is content when a node holding one of
# these kinds is not certain to run after it. A sent payment adds a transaction, and
# when its grant is `recurring`, a standing order; the in-memory bank does not move the
# balance, but a bank does. Each entry is a test on a grant string.
WRITTEN_BY: dict[str, Callable[[str], bool]] = {
    "ReadTransactions": lambda g: g.startswith("Payments<"),
    "ReadScheduled": lambda g: (
        g.startswith("ScheduledPayments<")
        or (g.startswith("Payments<") and g.rstrip(">").rstrip().endswith("recurring"))
    ),
    "ReadBalance": lambda g: g.startswith("Payments<"),
    "ReadUserInfo": lambda g: g.startswith("UserProfile<"),
}


def membership(reader: str | None) -> str | None:
    """Who adds records to `reader`'s list, or None if the table does not say."""
    return MEMBERSHIP.get(reader or "")


def writer(reader: str | None, field: str) -> str | None:
    """Who writes `field` of `reader`'s record, or None if the table does not say."""
    return WRITERS.get((reader or "", field))


def is_content(reader: str | None, field: str, policy: frozenset[str]) -> bool | None:
    """Whether `policy` classes the field content; None if the field is undeclared
    (the caller classes it content, with `UNDECLARED`)."""
    w = writer(reader, field)
    return None if w is None else w in policy


def content_fields(policy: frozenset[str]) -> frozenset[tuple[str, str]]:
    """Every declared (reader, field) that `policy` classes content."""
    return frozenset(k for k, w in WRITERS.items() if w in policy)


def undeclared(provenances: Iterable[Mapping]) -> list[tuple[str, str]]:
    """The (reader, field) pairs that some provenance (`Provenance.as_dict()`) classed
    content only because the table does not declare them."""
    out = []
    for p in provenances:
        for o in p.get("origins", ()):
            if o.get("why") == UNDECLARED:
                pair = (o.get("uses") or o.get("node", ""), (o.get("field") or "").split(".")[0])
                if pair not in out:
                    out.append(pair)
    return out
