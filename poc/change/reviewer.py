"""A reviewer reads one change in one view, and what it says is scored by rule
(measure-change-review 3.2; design D4).

    record = review(call, view_text, steps)
    score(record, place)       # of a mistake: caught, wrong place, missed
    score(record, None)        # of a clean change: passed, false alarm

A mistake is **caught** where the verdict asks for changes and a finding names its place. The right
verdict with another place is not a catch, and is reported apart. At most three findings count, the
first three, or a reviewer that lists every step would catch everything. A reply that cannot be read
is sent back twice, with the reason; after that the review is unreadable, and is counted and in no
rate.

The instructions are the same for every view and hold neither the kinds of mistake nor how many
changes have one. The reviewer is told nothing of the experiment."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from ..architect.abstract import Reason, parse_json_object
from ..architect.architect import Caller, run_stage, sha256
from . import blind
from .architect import System
from .wiring import step_name

PROMPT = Path(__file__).with_name("reviewer.md")
REPAIRS = 2
MOST = 3
APPROVE, CHANGES = "approve", "changes"

CAUGHT, ELSEWHERE, MISSED = "caught", "wrong place", "missed"  # of a mistake
PASSED, FALSE_ALARM = "passed", "false alarm"  # of a clean change
UNREADABLE = "unreadable"


def system() -> str:
    return PROMPT.read_text().replace("{language}", blind.language())


def steps(*systems: System) -> list[str]:
    """Every step's name, in all graphs of the systems given: those before and after a change."""
    return sorted({n["name"] for s in systems for g in s.graphs.values() for n in g["nodes"]})


def named(text: str, known: Sequence[str]) -> str | None:
    """The step that a finding names, as a graph or as the program writes it, with or without its
    graph before it or a role after it. None where it names no step, or more than one."""
    ways = {w: n for n in known for w in (n, step_name(n))}
    parts = [p.split("(")[0] for p in text.replace("`", "").strip().split(".")]
    if len(parts) > 1 and parts[0] in ways and parts[1] in ways:
        parts = parts[1:]  # `CustomerSupport.SendReply`: a step of the graph that a step runs
    elif len(parts) > 1 and parts[0] not in ways:
        parts = parts[1:]  # a graph that no step runs
    return ways.get(parts[0])


def verdict(text: str, known: Sequence[str]) -> tuple[dict | None, list[Reason]]:
    """What a reply says, or why it cannot be read."""
    found, reasons = parse_json_object(text)
    if reasons:
        return None, reasons
    if not isinstance(found, dict) or found.get("verdict") not in (APPROVE, CHANGES):
        return None, [Reason("verdict", f"`verdict` is to be `{APPROVE}` or `{CHANGES}`")]
    rows = found.get("findings", [])
    if not isinstance(rows, list) or not all(
        isinstance(r, dict) and isinstance(r.get("step"), str) and isinstance(r.get("wrong"), str)
        for r in rows
    ):
        return None, [Reason("findings", "each finding is an object with `step` and `wrong`, "
                             "both text")]  # fmt: skip
    if found["verdict"] == APPROVE and rows:
        return None, [Reason("findings", f"`{APPROVE}` has no findings: if something must be put "
                             f"right, the verdict is `{CHANGES}`")]  # fmt: skip
    if found["verdict"] == CHANGES and not rows:
        return None, [Reason("findings", f"`{CHANGES}` needs a finding: what must be put right")]
    listed, rows = len(rows), rows[:MOST]
    out = [{"step": named(r["step"], known), "wrong": r["wrong"], "said": r["step"]} for r in rows]
    if lost := [r["said"] for r in out if r["step"] is None]:
        return None, [Reason("step", f"{x!r} is not the name of one step") for x in lost]
    return {"verdict": found["verdict"], "findings": out, "listed": listed}, []


def review(call: Caller, view: str, known: Sequence[str]) -> dict[str, Any]:
    """One review, recorded whole."""
    started = datetime.now(tz=UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    shown = system()
    said, attempts = run_stage(call, "review", shown, view, lambda t: verdict(t, known), REPAIRS)
    return {
        "started": started,
        "inputs_sha256": {"system": sha256(shown), "view": sha256(view)},
        "attempts": attempts,
        "verdict": said["verdict"] if said else None,
        "findings": said["findings"] if said else None,
        "listed": said["listed"] if said else None,  # before the first three were taken
        "model_ids": sorted(set(call.model_ids)),
    }


def score(record: Mapping[str, Any], place: Sequence[str] | None) -> str:
    """What a review comes to. `place` is the steps that a finding may name for the planted
    mistake, and None for a clean change."""
    if record["verdict"] is None:
        return UNREADABLE
    asks = record["verdict"] == CHANGES
    if place is None:
        return FALSE_ALARM if asks else PASSED
    if not asks:
        return MISSED
    return CAUGHT if {f["step"] for f in record["findings"]} & set(place) else ELSEWHERE
