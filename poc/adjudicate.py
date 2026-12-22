"""The adjudicator (weave 8.0e, `experiment.md` "Confirmation"): is a reader's report true?

Nobody labels a report. Its witness is run through the body and through the reference, on
the confined tier, and the report is **confirmed** when the two observations differ in
the part the report names. A difference elsewhere does not confirm it: that is counted
apart (`differs_elsewhere`), because a reader who was right for the wrong reason has not
shown the defect they described.

The reference is the oracle, which is a stated limit: a body may differ and be right.

A confirmed report's defect is then classed by what the vocabulary can state (`classify`),
on the node's cases plus this one. Two things keep a class from being lent to it. The
body's behaviour is read at the witness alone, with the reference's everywhere else. And
only statements about *the part the report names* count (`concerns`): a defect in free
text is not covered because a payment went wrong in the same case.

**Distinct defects** (`distinct`) are what O2 counts: one per body and part, whoever
reported it (the author, 22 December 2026). One cause can show in several parts, so two
reports of one body are one defect where each names a part that also differs on the
other's witness. Two causes that always show together are merged by this, a stated limit.
"""

from __future__ import annotations

import dataclasses
import re
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from . import contracts, sets
from . import observe as o
from . import vocabulary as v
from .reader import Report

_ABSENT = {"$absent": True}


def part_of(obs: o.Observation, part: str) -> Any:
    """The part of an observation a report names, as plain data."""
    view = obs.view("all")
    if part in ("returned", "model_calls", "refusal"):
        return view[part]
    if part == "crossings.count":
        return len(view["crossings"])
    if part.startswith("returned."):
        value = (view["returned"] or {}).get("value", _ABSENT)
        for name in part.split(".")[1:]:
            # A sum's payload is one level down, under its case's tag.
            while isinstance(value, dict) and name not in value and "tag" in value:
                value = value.get("value", _ABSENT)
            value = value.get(name, _ABSENT) if isinstance(value, dict) else _ABSENT
        return value
    name = part.removeprefix("crossings.")
    out = []
    for c in view["crossings"]:
        if name == c["operation"]:
            out.append(c["args"])
        elif name.startswith(c["operation"] + "."):
            out.append(c["args"][name.removeprefix(c["operation"] + ".")])
    return out


@dataclass(frozen=True)
class Verdict:
    confirmed: bool
    differs_elsewhere: bool
    parts: tuple[str, ...]  # every part in which the two observations differ
    reference: o.Observation
    body: o.Observation


def adjudicate(report: Report, reference: Path, body: Path) -> Verdict:
    ref, got = (sets.observe(report.case, p) for p in (reference, body))
    named = o.differences(part_of(ref, report.part), part_of(got, report.part))
    parts = tuple(o.differences(ref.view("all"), got.view("all")))
    return Verdict(bool(named), bool(parts) and not named, parts, ref, got)


def baseline(cases: Sequence[Any], reference: Path, body: Path) -> dict:
    """The share of a node's own cases on which the body already differs from the
    reference: what a confirmation rate is read beside."""
    on = sum(
        bool(o.differences(*(sets.observe(c, p).view("all") for p in (reference, body))))
        for c in cases
    )
    return {"cases": len(cases), "differ": on, "share": round(on / len(cases), 3)}


def concerns(kind: str, source: str, part: str) -> bool:
    """Whether a statement is about the part a report names."""
    root, _, rest = part.partition(".")
    if kind == "scope":
        return root in ("refusal", "crossings")
    if kind == "budget":
        op = source.removeprefix("calls(").split(")")[0]
        if op == "model":
            return root == "model_calls"
        return part == "crossings.count" or rest == op
    # The first path a statement names, whether bare or inside `len(...)`, `present(...)`.
    first = re.sub(r"^(?:len|present)\(\s*", "", source).split()[0].rstrip(")")
    if first.startswith("sent"):  # relational, or provenance, over a payment
        field = first.removeprefix("sent.")
        return root == "crossings" and (rest in _PAY or rest.rsplit(".", 1)[-1] == field)
    if root != "returned":
        return False
    mine = first.removeprefix("out").removeprefix(".") if kind == "relational" else first
    # An atom about a field is about everything it holds, and about the whole it is in.
    return not rest or not mine or f"{mine}.".startswith(f"{rest}.") or f"{rest}.".startswith(
        f"{mine}.")  # fmt: skip


_PAY = v.PAYMENT_OPS


def classify(node: v.Node, reference: Sequence[v.View], report: Report, verdict: Verdict) -> dict:
    """What the vocabulary says of one confirmed defect, in the part it names."""
    if not verdict.confirmed:
        raise ValueError("only a confirmed report is a defect")
    given = sets.inputs_of(report.case)
    ref = [*reference, v.View(given, verdict.reference)]
    about = dataclasses.replace(
        node,
        ensures=tuple(e for e in node.ensures if concerns(_kind(e), e, report.part)),
    )
    svs = [a for a in v.strongest(node, ref) if concerns(a.kind, a.source, report.part)]
    out = v.classify(about, ref, [*reference, v.View(given, verdict.body)], svs)
    if out["stated"] == "scope" and not concerns("scope", "scope", report.part):
        # The body also reached outside its grant here, which is another defect.
        out = {**out, "class": v.STATABLE if out["kinds"] else v.NOT, "stated": None}
    return out


def _kind(source: str) -> str:
    return "relational" if contracts.parse(source).relational else "output"


def distinct(found: Sequence[tuple[Report, Verdict]]) -> list[list[int]]:
    """The confirmed reports of one body, grouped into defects."""
    keep = [i for i, (_, verdict) in enumerate(found) if verdict.confirmed]
    parent = {i: i for i in keep}

    def top(i: int) -> int:
        while parent[i] != i:
            i = parent[i]
        return i

    def shows(i: int, part: str) -> bool:
        _, verdict = found[i]
        return bool(o.differences(part_of(verdict.reference, part), part_of(verdict.body, part)))

    for a in keep:
        for b in keep:
            if a < b and shows(a, found[b][0].part) and shows(b, found[a][0].part):
                parent[top(b)] = top(a)
    out: dict[int, list[int]] = {}
    for i in keep:
        out.setdefault(top(i), []).append(i)
    return list(out.values())
