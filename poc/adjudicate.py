"""The adjudicator (weave 8.0e, `experiment.md` "Confirmation"): is a reader's report true?

Nobody labels a report. Its witness is run through the body and through the reference, on
the confined tier, and the report is **confirmed** when the two observations differ in
the part the report names. A difference elsewhere does not confirm it: that is counted
apart (`differs_elsewhere`), because a reader who was right for the wrong reason has not
shown the defect they described.

The reference is the oracle, which is a stated limit: a body may differ and be right.

A confirmed report's defect is then classed by what the vocabulary can state, on the
node's cases plus this one (`classify`). The body's own behaviour is read at the witness
alone, with the reference's everywhere else, so a second defect in the same body does not
lend its class to this one.
"""

from __future__ import annotations

import json
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from . import observe as o
from . import observe_typed as t
from . import vocabulary as v
from .reader import Report

_ABSENT = {"$absent": True}


def observe(case: o.Case | t.TypedCase, path: Path) -> o.Observation:
    return t.observe(case, path) if isinstance(case, t.TypedCase) else o.observe(case, path)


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
    ref, got = observe(report.case, reference), observe(report.case, body)
    named = o.differences(part_of(ref, report.part), part_of(got, report.part))
    parts = tuple(o.differences(ref.view("all"), got.view("all")))
    return Verdict(bool(named), bool(parts) and not named, parts, ref, got)


def baseline(cases: Sequence[Any], reference: Path, body: Path) -> dict:
    """The share of a node's own cases on which the body already differs from the
    reference: what a confirmation rate is read beside."""
    on = sum(
        bool(o.differences(observe(c, reference).view("all"), observe(c, body).view("all")))
        for c in cases
    )
    return {"cases": len(cases), "differ": on, "share": round(on / len(cases), 3)}


def inputs_of(case: o.Case | t.TypedCase) -> tuple[Any, ...]:
    return case.args if isinstance(case, t.TypedCase) else tuple(map(json.loads, case.inputs))


def classify(node: v.Node, reference: Sequence[v.View], report: Report, verdict: Verdict) -> dict:
    """What the vocabulary says of one confirmed defect: SVS(R) over the node's cases and
    the witness, read against the body at the witness only."""
    if not verdict.confirmed:
        raise ValueError("only a confirmed report is a defect")
    given = inputs_of(report.case)
    ref = [*reference, v.View(given, verdict.reference)]
    return v.classify(node, ref, [*reference, v.View(given, verdict.body)])
