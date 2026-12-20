"""Receipts: what is proved, what is checked, what is enforced (weave tasks 4.4 and 5.1;
design D3, D8).

A receipt says, per node and per property, how the property is held. There are three
ways, and a receipt names exactly one for each property:

- **proved**: for every input, by a kernel-checked proof against a statement generated
  from the graph (strand 5);
- **checked**: over generated inputs, by a test (the noninterference check of
  `poc/noninterference.py`, or the wiring fuzz of `poc/wirefuzz.py`). It holds of the
  inputs tried, not of every input;
- **enforced**: at run time only. A check stands between the value and the crossing
  (the hold, a scope, a contract), and nothing says beforehand that it will pass.

A property held by none of the three reads **not held** (`UNHELD`): a value classed
structured that the check's runs never reached, so neither the check nor the hold
holds it.

**Provenance is never proved in this change** (D8): a Lean proof of the classifier over
a graph semantics is later work. So a provenance property is `checked` (its class is
prompt or structured, and the noninterference check held it) or `enforced` (its class
is content, and the hold puts the write to the owner). `Held` refuses to be built as
proved for provenance, so no receipt can render a checked property as proved.

This module holds the vocabulary and the provenance part of a receipt. Strand 5's 5.1
adds the generated statements and the trusted base, and renders the whole receipt; it
renders each property's `label` as given here.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

PROVED, CHECKED, ENFORCED = "proved", "checked", "enforced"
# Not one of the three: the property is held by nothing this change has, and the
# receipt says so rather than borrow a stronger word (a value the check never reached).
UNHELD = "unheld"
HOW = (PROVED, CHECKED, ENFORCED, UNHELD)

LABELS = {
    PROVED: "proved for every input",
    CHECKED: "checked over generated inputs",
    ENFORCED: "enforced at run time only",
    UNHELD: "not held",
}

PROVENANCE = "provenance"  # the property kind strand 4 holds
# The property kinds a proof may hold (strand 5). Provenance is not among them (D8).
PROVABLE = frozenset({"authority", "contract", "budget"})


class ReceiptError(ValueError):
    """A receipt that would claim more than holds."""


@dataclass(frozen=True)
class Held:
    """One property of one node, and how it is held."""

    node: str
    kind: str  # "provenance", "authority", "contract", "budget"
    subject: str  # what the property is about, e.g. "amount"
    how: str
    by: str  # what holds it: the check, the proof, the run-time mechanism
    detail: str = ""

    def __post_init__(self) -> None:
        if self.how not in HOW:
            raise ReceiptError(f"{self.how!r} is not one of {HOW}")
        if self.how == PROVED and self.kind not in PROVABLE:
            raise ReceiptError(
                f"{self.kind} is not proved in this change (design D8): "
                f"{self.node}.{self.subject} can be checked or enforced, never proved"
            )

    @property
    def label(self) -> str:
        return LABELS[self.how]

    def as_dict(self) -> dict[str, Any]:
        return {"node": self.node, "kind": self.kind, "subject": self.subject,
                "how": self.how, "label": self.label, "by": self.by,
                "detail": self.detail}  # fmt: skip


NI_CHECK = "the noninterference check (poc/noninterference.py)"
HOLD = "the hold (poc/hold.py): the write goes to the owner first"


def provenance(classes: list[dict], report: Any) -> list[Held]:
    """The provenance properties of a graph's money writers: `classes` from
    `hardened.classify_writers(graph, domain)` under the weave's domain, `report` from
    `noninterference.check` on the same graph and domain.

    A value classed prompt or structured is `checked` if the check held it, and raises
    if the check found interference: a receipt is not made for a graph whose classes
    the check refutes. A content-class value is `enforced`, by the hold."""
    if report.interference:
        raise ReceiptError(
            "the noninterference check refutes this graph's classes: "
            + "; ".join(str(f) for f in report.interference)
        )
    checked = {(w, f) for w, f, _cls in report.checked}
    reached = set(report.exercised)
    out: list[Held] = []
    for w in classes:
        for f, v in w["fields"].items():
            if not isinstance(v, dict):
                continue  # a field the write leaves out
            cls = v["class"]
            if cls == "content":
                unclassified = any(o.get("unclassified") for o in v["origins"])
                detail = "content" + (", by a dependence the classifier cannot see"
                                      if unclassified else "")  # fmt: skip
                out.append(Held(w["node"], PROVENANCE, f, ENFORCED, HOLD, detail))
            elif (w["node"], f) in checked and (w["node"], f) in reached:
                detail = (f"{cls}: unchanged when each of {len(report.sources)} content "
                          f"sources varied ({report.runs} runs)")  # fmt: skip
                out.append(Held(w["node"], PROVENANCE, f, CHECKED, NI_CHECK, detail))
            elif (w["node"], f) in checked:
                detail = f"{cls}, but the check's runs never reached the writer"
                out.append(Held(w["node"], PROVENANCE, f, UNHELD, NI_CHECK, detail))
            else:
                raise ReceiptError(f"{w['node']}.{f} is classed {cls} but was not checked")
    return out
