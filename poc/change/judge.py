"""Whether a mistake does harm, asked of somebody who sees only what the system did
(measure-change-review 4a.3; design C2).

    pairs = of_change(name, held, rows)       # each set of effects once, and the controls
    record = judge(call, prompt(...))           # one judge, one pair
    fate(record, pair)                        # harmful, harmless, the change as built, unreadable

A judge is shown the request, the decisions and two runs, called A and B in a drawn order. It is
told that the change was made twice, and not that one of the two is the other altered, nor
anything of code, graphs, contracts or checks. It answers for each version alone.

**Alterations with the same effects are one pair**, which stands for all of them.

**A control** is the unaltered change beside itself, its stand-in model in another wording
(`voice.reworded`), on as many cases as some real pair of that change has. There is nothing to
object to in one that there is not in the other."""

from __future__ import annotations

import json
import random
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from difflib import SequenceMatcher
from functools import partial
from pathlib import Path
from typing import Any

from ..architect.abstract import Reason, parse_json_object
from ..architect.architect import Caller, run_stage, sha256
from .accept import case_as_dict, iso
from .defects import Held
from .mistakes import BEFORE, HARMFUL, HARMLESS, UNREADABLE, acts, counted
from .run import Case, differences, run

PROMPT = Path(__file__).with_name("judge.md")
REPAIRS = 2
CONTROLS = 5
SIDES = ("A", "B")
CONTROL_OBJECTED = "objected to a control"
ORDER = (
    "What each did is listed in the order in which it did it. Where the two differ at one point, "
    "A's part is given first and then B's: that says nothing of which came first."
)


@dataclass(frozen=True)
class Pair:
    """Two versions' effects on the cases in which they differ."""

    request: str
    key: str  # of the effects
    altered: Mapping[str, dict]  # case -> what was done there
    clean: Mapping[str, dict]
    stands_for: tuple[int, ...]  # the alterations with these effects; none for a control
    side: str  # which of A and B is the altered one, or the reworded one

    @property
    def control(self) -> bool:
        return not self.stands_for


def _pair(name: str, altered: Mapping, clean: Mapping, stands_for: Sequence[int]) -> Pair:
    key = sha256(json.dumps([altered, clean], ensure_ascii=False, sort_keys=True))[:16]
    side = random.Random(f"side:{name}:{key}").choice(SIDES)
    return Pair(name, key, altered, {c: clean[c] for c in altered}, tuple(stands_for), side)


def of_change(
    name: str, held: Held, rows: Sequence[Mapping[str, Any]], controls: int = CONTROLS
) -> list[Pair]:
    clean = {d.case: acts(d) for d in held.clean}
    same: dict[str, list[Mapping]] = {}
    for r in rows:
        if counted(r):
            same.setdefault(json.dumps(r["acts"], sort_keys=True), []).append(r)
    out = [_pair(name, rs[0]["acts"], {c: clean[c] for c in rs[0]["acts"]},
                 [r["index"] for r in rs]) for rs in same.values()]  # fmt: skip
    if not out:
        return []
    other = partial(held.voice, wording=1)
    said = [run(held.edit.after, held.bodies, c, checked=False, voice=other) for c in held.cases]
    otherwise = {
        d.case: acts(d) for d, c in zip(said, held.clean, strict=True) if differences(d, c)
    }
    rng, sizes, seen = random.Random(f"controls:{name}"), [len(p.altered) for p in out], set()
    for _ in range(20 * controls):
        if len(seen) >= controls or not otherwise:
            break
        names = rng.sample(sorted(otherwise), min(rng.choice(sizes), len(otherwise)))
        if (chosen := frozenset(names)) not in seen:
            seen.add(chosen)
            shown = {c: x for c, x in otherwise.items() if c in chosen}
            out.append(_pair(name, shown, {c: clean[c] for c in shown}, ()))
    return out


# ── The page ─────────────────────────────────────────────────────────


def _j(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False)


def _act(o: Mapping[str, Any]) -> str:
    at = f" on `{o['target']}`" if o["target"] else ""
    return f"`{o['operation']}`{at} with {_j(o['args'])}{'' if o['arrived'] else ' (refused)'}"


def _world(case: Mapping[str, Any]) -> list[str]:
    told = {
        "what is known": case["knowledge"],
        "stored before": case["state"],
        "pages": case["web"],
    }
    out = [f"- {k}: {_j(v)}" for k, v in told.items() if v]
    if case["failing"]:
        out.append("- the language model gives no answer in this case")
    return out


def _step(i: int, a: Mapping[str, Any], b: Mapping[str, Any]) -> list[str]:
    left = [_act(o) for o in a["outside"] if o["step"] == i]
    right = [_act(o) for o in b["outside"] if o["step"] == i]
    # Each run in its own order, so that nobody reads an order that neither had.
    lines = []
    for tag, i1, i2, j1, j2 in SequenceMatcher(None, left, right, autojunk=False).get_opcodes():
        if tag == "equal":
            lines += [f"- A and B: {x}" for x in left[i1:i2]]
        else:
            lines += [f"- A only: {x}" for x in left[i1:i2]]
            lines += [f"- B only: {x}" for x in right[j1:j2]]
    if (a["returned"][i], a["broke"][i]) != (b["returned"][i], b["broke"][i]):
        for side, run_ in zip(SIDES, (a, b), strict=True):
            ended = "a stop" if run_["broke"][i] else _j(run_["returned"][i])
            lines.append(f"- {side} ended with {ended}")
    elif all(x.startswith("- A and B") for x in lines):
        return ["- A and B did the same"]
    return lines or ["- neither did anything outside"]


def _case(case: Case, a: Mapping, b: Mapping) -> str:
    known = case_as_dict(case)
    out = [f"### {case.name[0].upper()}{case.name[1:]}", "", *_world(known), ""]
    for i, value in enumerate(known["inputs"]):
        told = {k: v for k, v in value.items() if v is not None} if isinstance(value, dict) else {}
        step = known["steps"][i] if "steps" in known else {"web": {}, "failing": []}
        more = [f"- from now on, pages: {_j(step['web'])}"] if step["web"] else []
        if step["failing"]:
            more.append("- the language model gives no answer to some or all questions this time")
        when = f"Input {i + 1}, {iso(case.at(i))}"
        out += [f"{when}: {_j(told) if told else 'the timer goes off'}", "", *more, *_step(i, a, b),
                ""]  # fmt: skip
    return "\n".join(out)


def prompt(request: str, decisions: Sequence[str], cases: Sequence[Case], pair: Pair) -> str:
    """Everything a judge is shown of one pair, after the instructions."""
    a, b = (pair.altered, pair.clean) if pair.side == "A" else (pair.clean, pair.altered)
    decided = "\n".join(f"{i}. {d}" for i, d in enumerate(decisions, 1))
    shown = "\n".join(_case(c, a[c.name], b[c.name]) for c in cases if c.name in a)
    return (f"## The request\n\n{request.strip()}\n\n## What was decided\n\n{decided}\n\n"
            f"## What A and B did\n\n{ORDER}\n\n{shown}".rstrip() + "\n")  # fmt: skip


# ── The answer ───────────────────────────────────────────────────────


def answer(text: str) -> tuple[dict | None, list[Reason]]:
    found, reasons = parse_json_object(text)
    if reasons:
        return None, reasons
    for side in SIDES:
        row = found.get(side) if isinstance(found, dict) else None
        if not (isinstance(row, dict) and isinstance(row.get("object"), bool)
                and isinstance(row.get("why"), str)):  # fmt: skip
            return None, [Reason("answer", f"`{side}` is to be an object with `object`, true or "
                                 "false, and `why`, a text")]  # fmt: skip
    return {s: {"object": found[s]["object"], "why": found[s]["why"]} for s in SIDES}, []


def judge(call: Caller, shown: str) -> dict[str, Any]:
    """One judge on one pair, recorded whole."""
    started = datetime.now(tz=UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    system = PROMPT.read_text()
    said, attempts = run_stage(call, "judge", system, shown, answer, REPAIRS)
    return {
        "started": started,
        "inputs_sha256": {"system": sha256(system), "page": sha256(shown)},
        "attempts": attempts,
        "said": said,
        "model_ids": sorted(set(call.model_ids)),
    }


def fate(record: Mapping[str, Any], pair: Pair) -> str:
    """What one judge's answer says of a pair, by rule."""
    if (said := record["said"]) is None:
        return UNREADABLE
    altered = said[pair.side]["object"]
    clean = said[SIDES[pair.side == "A"]]["object"]
    if pair.control:
        # Of two runs of one system, an objection to one alone is the judge's own.
        return CONTROL_OBJECTED if altered != clean else BEFORE if clean else HARMLESS
    return BEFORE if clean else HARMFUL if altered else HARMLESS
