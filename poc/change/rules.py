"""Two ways of asking for acceptance checks (write-checks-as-rules 1.2, 1.3, 1.5; design R1 to R3).

**As now** is `acceptance.md`, word for word. **As rules** is the same with two more lines
(`acceptance-rules.md`): a check is to be a rule for any case, and one that is tied to a case its
author was shown is refused. In both, what is refused is returned to its author once.

A check is **tied** if its code names a case it was written on, or holds a text that stands in such
a case and in nothing else its author was shown. What stands in every case is no tie: the names of a
case's parts, the marks of a feed, the days of the week, and the few words that the stand-in for the
model goes by. This cannot see a check that goes by a number, or by a text put together out of
parts. `rules/reading.json` holds a reading of entry 05's 91 checks, made before the rule was run on
them, and

    uv run --group poc python -m poc.change.rules     # no model

sets the two side by side. The rule was mended once on them, so that is no test of it on others."""

from __future__ import annotations

import ast
import json
import re
from collections.abc import Mapping, Sequence
from dataclasses import asdict, dataclass
from functools import partial
from pathlib import Path
from typing import Any

from .. import llm
from ..architect.architect import sha256
from . import accept, answers, trial, voice
from .run import Case, Done

HERE = Path(__file__).with_name("rules")
AS_NOW, AS_RULES = ARMS = ("as now", "as rules")
WRITER = "claude-opus-5-6"  # who wrote entry 05's checks
SYSTEM, CHECK = "system", "check"

TAG = re.compile(r"<[^<>]*>?")
PARTS = {"name", "steps", "at", "web", "failing", "inputs", "knowledge", "state", "choice"}
DAYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")
STANDIN = {
    "explicit-violence-token", "«escalation»", "escalation",
    *(w.lower() for table in (llm._INTENT_KEYWORDS, llm._CATEGORY_KEYWORDS)
      for words in table.values() for w in words),
    *(w.lower() for w in llm._MUST_READ_KEYWORDS),
}  # fmt: skip


# ── What is asked ────────────────────────────────────────────────────


def told(held: Any) -> str:
    """How the stand-in answers, as the checks' author was told of it in entry 05."""
    more = isinstance(held.voice, partial) and held.voice.keywords.get("answers") is not None
    return voice.TOLD + (answers.TOLD if more else "")


def prompt(arm: str, system: str, request: str, held: Any) -> str:
    text = accept.prompt(system, request, held.edit.decisions, held.edit.after.records,
                         held.cases, told(held))  # fmt: skip
    if arm == AS_NOW:
        return text
    if arm != AS_RULES:
        raise ValueError(f"no such way of asking: {arm}")
    head, mark, tail = text.rpartition("\n\n## Your answer\n")
    if not mark:
        raise ValueError("the prompt has no place for the added rules")
    more = (accept.HERE / "acceptance-rules.md").read_text().rstrip()
    return f"{head}\n{more}{mark}{tail}"


def besides(first: str) -> str:
    """All that an author is shown but the cases."""
    head, _, rest = first.partition("\n## The cases\n")
    return head + rest[rest.index("\n## The rules\n") :]


# ── What is tied ─────────────────────────────────────────────────────


def _texts(value: Any) -> list[str]:
    """Every text that a case holds, the names that its author gave to things among them."""
    if isinstance(value, str):
        return [value]
    if isinstance(value, Mapping):
        return [t for k, v in value.items() for t in (k, *_texts(v))]
    if isinstance(value, (list, tuple)):
        return [t for v in value for t in _texts(v)]
    return []


def _held(case: Case) -> str:
    """What stands in a case, but the words for its parts, which every case has."""
    shown = accept.case_as_dict(case)
    parts = [shown["name"], shown["inputs"], shown["web"], shown["knowledge"], shown["state"]]
    parts += [s["web"] for s in shown.get("steps", [])]
    fields = {k for i in shown["inputs"] if isinstance(i, Mapping) for k in i}
    return "\n".join(t for p in parts for t in _texts(p) if t not in fields).lower()


def _said(source: str) -> set[str]:
    """The texts in a check's code, without the marks of a feed around them."""
    out = {n.value for n in ast.walk(ast.parse(source))
           if isinstance(n, ast.Constant) and isinstance(n.value, str)}  # fmt: skip
    return {TAG.sub("", t).strip(" \n\t()|\"'<>").lower() for t in out}


def ties(check: accept.Check, cases: Sequence[Case], rest: str) -> list[str]:
    """The texts by which a check goes that stand in a case and in nothing else. `rest` is what
    else its author was shown."""
    rest, held = rest.lower(), [_held(c) for c in cases]
    names = {c.name.lower() for c in cases}
    out = []
    for t in sorted(_said(check.source)):
        short = len(t) < 3 or (not re.search(r"[^\W\d_]", t) and len(t) < 10)
        known = t in rest or t in STANDIN or t in DAYS or t in PARTS or t.endswith("/")
        if t in names or (not short and not known and any(t in h for h in held)):
            out.append(t)
    return out


# ── What comes back ──────────────────────────────────────────────────


@dataclass(frozen=True)
class Reply:
    """An author's checks: those to use, and those refused, each with its reason."""

    kept: tuple[accept.Check, ...]
    refused: tuple[dict, ...]


def read(arm: str, reply: Mapping[str, Any] | None, first: str, held: Any) -> Reply:
    good, bad = accept.read(reply or {}, held.edit.decisions)
    kept, refused = [], [{"name": (b["entry"] or {}).get("name", "") if isinstance(b["entry"], dict)
                          else "", "source": (b["entry"] or {}).get("source", "")
                          if isinstance(b["entry"], dict) else "", "why": b["why"], "tied": False}
                         for b in bad]  # fmt: skip
    for c in good:
        if arm == AS_RULES and (by := ties(c, held.cases, besides(first))):
            why = "it is tied to a case you were shown, by " + ", ".join(map(json.dumps, by))
            refused.append({"name": c.name, "source": c.source, "why": why, "tied": True})
        else:
            kept.append(c)
    return Reply(tuple(kept), tuple(refused))


def returned_prompt(first: str, refused: Sequence[Mapping[str, Any]]) -> str:
    shown = "\n\n".join(
        f"### {r['name'] or '(no name)'}\n\n{r['why']}\n\n"
        f"```python\n{str(r['source']).strip()}\n```"
        for r in refused
    )
    return accept._filled("acceptance-returned.md", {"first": first.strip(), "refused": shown})


def settled(arm: str, first: str, held: Any, reply: Any, again: Any) -> dict[str, Any]:
    """The checks of one writing, after what was refused has come back once. One that comes back
    refused, or not at all, is left out and counted, and so is one that was not asked for."""
    one = read(arm, reply, first, held)
    out = {"written": len(one.kept) + len(one.refused), "refused": len(one.refused),
           "tied": sum(r["tied"] for r in one.refused)}  # fmt: skip
    kept, left = list(one.kept), list(one.refused)
    if one.refused:
        two = read(arm, again, first, held) if again else Reply((), ())
        asked = {r["name"] for r in one.refused} - {c.name for c in one.kept}
        mended = [c for c in two.kept if c.name in asked]
        kept += mended
        done = {c.name for c in mended}
        back = {r["name"]: r for r in two.refused}
        left = [back.get(r["name"], r) for r in one.refused if r["name"] not in done]
        out["not asked for"] = len(two.kept) - len(mended)
    return {**out, "mended": len(kept) - len(one.kept), "left out": len(left),
            "left out as tied": sum(r["tied"] for r in left),
            "kept": [asdict(c) for c in kept], "refusals": [*one.refused, *left]}  # fmt: skip


def write(arm: str, rep: int, name: str, system: str, request: str, held: Any, call: Any,
          log: trial.Log = print) -> dict[str, Any]:  # fmt: skip
    """One writing of a change's checks: a call, and one more where something was refused. Each is
    kept whole as it comes, and read again each time."""
    first = prompt(arm, system, request, held)
    at = HERE / "written" / name / f"{arm.replace(' ', '-')}-{rep}"

    def asked(file: str, shown: str, stage: str) -> Any:
        def ask() -> dict[str, Any]:
            reply, found = trial._json_call(call, stage, shown)
            if not isinstance(found, dict) or not found.get("checks"):
                raise accept.Unusable(f"{name}, {arm} {rep}: no checks in {reply[:200]!r}")
            return {"prompt_sha256": sha256(shown), "model": call.expected_model, "reply": reply}

        kept = trial.once(at / file, ask)
        if kept["prompt_sha256"] != sha256(shown):
            raise ValueError(f"{at / file}: written from another prompt")
        return trial.parse_json_object(kept["reply"])[0]

    reply, again = asked("first.json", first, "checks"), None
    if refused := read(arm, reply, first, held).refused:
        # Every check may be past mending, so an empty list is an answer here.
        again = asked_again(at, first, refused, call)
    got = settled(arm, first, held, reply, again)
    log(f"{name}, {arm} {rep}: {len(got['kept'])} kept of {got['written']}, {got['tied']} tied, "
        f"{got['left out']} left out")  # fmt: skip
    return got


def asked_again(at: Path, first: str, refused: Sequence[Mapping], call: Any) -> Any:
    shown = returned_prompt(first, refused)

    def ask() -> dict[str, Any]:
        reply, found = trial._json_call(call, "checks-again", shown)
        if not isinstance(found, dict) or "checks" not in found:
            raise accept.Unusable(f"{at.name}: no list of checks in {reply[:200]!r}")
        return {"prompt_sha256": sha256(shown), "model": call.expected_model, "reply": reply}

    kept = trial.once(at / "again.json", ask)
    if kept["prompt_sha256"] != sha256(shown):
        raise ValueError(f"{at}: the second reply was written from another prompt")
    found = trial.parse_json_object(kept["reply"])[0]
    return found if found.get("checks") else None


# ── Who is wrong, where a check speaks against the unaltered change ──


@dataclass(frozen=True)
class Alarm:
    id: str  # says nothing of how the check was asked for
    check: accept.Check
    case: Case
    before: Done
    after: Done


def alarm_prompt(first: str, alarms: Sequence[Alarm], asked: accept.Asked | None = None) -> str:
    """What the reader of the alarms is shown: each case once, and under it the checks that speak
    against it. `first` is the prompt **as now**, for every check, so nothing in it says that there
    are two ways of asking. The code itself may: that cannot be hidden."""
    context = first[first.index("## The system before") : first.index("## The cases")]

    def as_json(value: Any) -> str:
        return f"```json\n{json.dumps(value, ensure_ascii=False)}\n```"

    shown = []
    for i, a in enumerate(alarms):
        if i == 0 or alarms[i - 1].case is not a.case:
            shown.append(
                f"### In the case {json.dumps(a.case.name, ensure_ascii=False)}\n\n"
                f"{as_json(accept.case_as_dict(a.case))}\n\nBefore the change:\n\n"
                f"{as_json(accept.seen(a.before))}\n\nAfter it:\n\n{as_json(accept.seen(a.after))}"
                + accept._asked((asked or {}).get(a.case.name, ()))
            )
        shown.append(f"#### {a.id}\n\nFrom {a.check.source_of}: {a.check.says}\n\n"
                     f"```python\n{a.check.source.strip()}\n```")  # fmt: skip
    return accept._filled("alarm.md", {"context": context.strip(), "broken": "\n\n".join(shown)})


def alarm_answers(reply: Mapping[str, Any] | None, alarms: Sequence[Alarm]) -> dict[str, dict]:
    rows = (reply or {}).get("read", [])
    if [r.get("id") for r in rows if isinstance(r, dict)] != [a.id for a in alarms] or any(
        r.get("wrong") not in (SYSTEM, CHECK) for r in rows
    ):
        raise accept.Unusable("the reader must answer for each alarm, in order")
    return {r["id"]: {"wrong": r["wrong"], "why": str(r.get("why", ""))} for r in rows}


def main() -> int:
    from . import registered, unseen, unseen_registration
    from .steady import steady

    steady("poc.change.rules")
    of = registered.taken(registered.checked(None))
    readings = json.loads((HERE / "reading.json").read_text())["checks"]
    apart = n = 0
    for c in unseen_registration.changes(unseen.names(), new=False):
        rest = besides(prompt(AS_NOW, of[c.name][0], c.request, c.held))
        for check in c.held.checks:
            by, read_as = ties(check, c.held.cases, rest), readings[c.name][check.name]["reading"]
            n += 1
            if bool(by) != (read_as != "general"):
                apart += 1
                print(f"{c.name}: {check.name} is read as {read_as}, and the rule says {by}")
    print(f"{n - apart} of {n} as they were read")
    return int(apart > 0)


if __name__ == "__main__":
    raise SystemExit(main())
