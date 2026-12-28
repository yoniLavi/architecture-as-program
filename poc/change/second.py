"""The alterations of entry 05 on cases that no author of a check has seen
(check-on-unseen-cases 3.1, 3.2; design U1 to U3).

    again(change, first, out, built)     # each kept alteration on the new cases, a line each
    shares(pairs, said)                  # T1 to T3 of one request

`first` is what entry 05 kept of a change's alterations on the **first cases**. Those say whether a
mistake was stopped before release. The **new cases** play the part of use: they say whether it does
harm, and whether a contract stops it there. No component is built again: each is the one that
entry 05 ran, held to the hash it wrote down."""

from __future__ import annotations

import hashlib
import json
import re
import time
from collections import Counter
from collections.abc import Callable, Iterable, Mapping, Sequence
from pathlib import Path
from typing import Any

from ..architect.architect import sha256
from . import defects, steady
from .measured import Change, _lines
from .mistakes import BEFORE, HARMFUL, SILENT, UNREADABLE, Stamp, _share, counted, one, together
from .run import Done, _less, run

RUN_AGAIN = (*SILENT, defects.LATENT)
Row = Mapping[str, Any]
MADE_UP = re.compile(r'"AUD-\d{5}"')


def of_the_first(rows: Iterable[Row]) -> list[dict]:
    """The alterations that are run again: those that were silent, and those that nothing showed.
    One that only stops the run was told of before release, whatever it does elsewhere."""
    return [dict(r) for r in rows if r["why"] in RUN_AGAIN]


def kept_build(expected: str) -> defects.Build:
    """The component that was run on the first cases, and no other."""

    def build(system: Any, record: Any, d: defects.Defect, at: Path) -> tuple[Path | None, str]:
        component = at / "node.wasm"
        if hashlib.sha256(component.read_bytes()).hexdigest() != expected:
            raise ValueError(f"{component} is not the component that ran on the first cases")
        return component, ""

    return build


def wrong_first(checked: Done, clean: Done) -> bool:
    """Whether a run that a contract stopped had by then done something outside that the clean one
    does not do. What it had left undone is not counted: a stop is what kept it so. The case goes
    on after a stop, and what comes of that is the stop's doing, so only what was sent up to and
    at the first input that was stopped is looked at."""
    broke = list(zip(checked.broke, clean.broke, strict=True))
    at = next((i for i, (x, y) in enumerate(broke) if x and not y),
              next((i for i, (x, _) in enumerate(broke) if x), len(broke)))  # fmt: skip
    a, b = ([o for o in d.outside if o.arrived and o.step <= at] for d in (checked, clean))
    return bool(_less(a, b))


def altered(held: defects.Held, d: defects.Defect, at: Path) -> dict:
    """The change's bodies with the altered one among them."""
    body = defects.callable_of(held.edit.after, d.graph, d.node, at / "node.wasm")
    return {**held.bodies, d.graph: {**held.bodies[d.graph], d.node: body}}


def tried(held: defects.Held, d: defects.Defect, first: Row, at: Path) -> dict[str, Any]:
    row = one(held, d, at, kept_build(first["component_sha256"]))
    if row.get("contracts"):
        bodies = altered(held, d, at)
        cases = {c.name: c for c in held.cases}
        clean = {c.case: c for c in held.clean}
        row["wrong call first"] = [
            n for n in row["contracts"]
            if wrong_first(run(held.edit.after, bodies, cases[n], voice=held.voice), clean[n])
        ]  # fmt: skip
    return row


def again(
    c: Change, first: Sequence[Row], out: Path, built: Path,
    log: Callable[[str], None] = print, stamp: Stamp = dict,
) -> list[dict]:  # fmt: skip
    """Every kept alteration of a change on its new cases, in the order of entry 05. A run goes on
    where it stopped, and a kept line that is not of the alteration in its place is an error."""
    steady.held()
    todo, known = of_the_first(first), defects.ordered(c.held.made, c.name)
    rows, t0 = _lines(out), time.monotonic()
    for r, f in zip(rows, todo, strict=False):
        if (r["index"], r["node"], r["id"]) != (f["index"], f["node"], f["id"]):
            raise ValueError(f"{out}: alteration {f['index']} is not in its place")
    had = len(rows)
    if had > len(todo):
        raise ValueError(f"{out}: it holds more than the {len(todo)} alterations")
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("a") as kept:
        for f in todo[had:]:
            d = known[f["index"]]
            if (d.node, d.id, sha256(defects.unmarked(d))) != (
                f["node"],
                f["id"],
                f["text_sha256"],
            ):
                raise ValueError(f"{c.name}: alteration {f['index']} is not the one that was run")
            row = stamp({"index": f["index"], **tried(c.held, d, f, built / f"{d.node}-{d.id}")})
            kept.write(json.dumps(row, ensure_ascii=False) + "\n")
            kept.flush()
            rows.append(row)
            if len(rows) % 10 == 0 or len(rows) == len(todo):
                log(f"{len(rows)} of {len(todo)}, {time.monotonic() - t0:.0f}s for "
                    f"{len(rows) - had}")  # fmt: skip
    return rows


# ── What it comes to ─────────────────────────────────────────────────


def told(first: Row) -> list[str]:
    """What stopped an alteration before release, on the first cases."""
    return [name for name in ("checks", "contracts", "stops") if first.get(name)]


def paired(first: Sequence[Row], new: Sequence[Row]) -> list[tuple[Row, Row]]:
    todo = of_the_first(first)
    if [f["index"] for f in todo] != [n["index"] for n in new]:
        raise ValueError("the new lines are not of the alterations that were to be run again")
    return list(zip(todo, new, strict=True))


def numberless(acts: Any) -> Any:
    """What was done, without the number that customer support's audit step made up for its record
    and that differed with each start of the program in entry 05. The record itself stays."""
    return json.loads(MADE_UP.sub('"AUD-"', json.dumps(acts)))


def effect(f: Row, n: Row) -> str:
    """Two alterations are one mistake if they do the same in every case of both sets, and are
    stopped alike there: a contract may see inside the system what nobody outside does."""
    return json.dumps([numberless(f.get("acts") or {}), told(f), n["acts"], bool(n["contracts"]),
                       sorted(n.get("wrong call first", ()))], sort_keys=True)  # fmt: skip


def _count(mistakes: Sequence[tuple[Row, Row]]) -> dict[str, Any]:
    """T1 to T3 of the harmful ones, each entry counted once."""
    past = [(f, n) for f, n in mistakes if not told(f)]
    stop = [n for _, n in past if n["contracts"]]
    late = [n for n in stop if set(n["contracts"]) <= set(n["wrong call first"])]
    never = [f for f, _ in past if f["why"] == defects.LATENT]
    return {
        "harmful": len(mistakes),
        "counts": {"T1": (len(mistakes), len(past)), "T2": (len(past), len(stop)),
                   "T3": (len(past), len(never))},
        "T1": _share(len(past), len(mistakes)),
        "T2": _share(len(stop), len(past)),
        "T3": _share(len(never), len(past)),
        "of T2, the wrong call was made first": len(late),
        "of T2, stopped in every case where it shows": sum(
            set(n["acts"]) <= set(n["contracts"]) for n in stop),
        "of T1, a first check speaks on a new case": sum(bool(n["checks"]) for _, n in past),
        "stopped before release by": dict(Counter(w for f, _ in mistakes for w in told(f))),
    }  # fmt: skip


def shares(
    first: Sequence[Row], new: Sequence[Row], said: Mapping[int, Sequence[str]]
) -> dict[str, Any]:
    """One request. `said` is the judges' answers for each alteration that was silent on the new
    cases, by its index."""
    both = paired(first, new)
    silent = [(f, n) for f, n in both if counted(n)]
    if missing := [n["index"] for _, n in silent if n["index"] not in said]:
        raise ValueError(f"no judge has answered for alterations {missing}")
    fate = {n["index"]: together(said[n["index"]]) for _, n in silent}
    out: dict[str, Any] = {
        "run again": len(both),
        "on the new cases": dict(Counter(n["why"] for _, n in both)),
        "stops the run in some new case": sum(n["why"] in SILENT and not counted(n)
                                              for _, n in both),
        "judged": dict(Counter(fate.values())),
        # A judge objects to the clean change too, or cannot be read. Were it mostly the ones that
        # nothing stopped, T1 would come out too low.
        "left out": dict(Counter(
            "told of before release" if told(f) else "not told of" for f, n in silent
            if fate[n["index"]] in (BEFORE, UNREADABLE))),
    }  # fmt: skip
    for harm, counts in (("both", {HARMFUL}), ("either", {HARMFUL, "disputed"})):
        bad = [(f, n) for f, n in silent if fate[n["index"]] in counts]
        once = list({effect(f, n): (f, n) for f, n in bad}.values())
        out[harm] = {"each effect once": _count(once), "every alteration": _count(bad)}
    return out
