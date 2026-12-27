"""Acceptance checks: what was asked for, as something that can be run (measure-change-review
2.5; design D7).

A mistake in the code counts only if a run of the changed system breaks one of these. They are
written before there is any such mistake, by an agent shown the request, the decisions, the
record shapes and the cases, and no graph, contract or body. A second agent reads those that the
clean change breaks, and mends or drops each, or says that the check is right and the change is
not; every one of those answers is counted.

A check is a small Python function, held to the list of `poc/authoring_free.py` and run in its
child process. That is discipline and no sandbox, as is said there."""

from __future__ import annotations

import ast
import json
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import outward_calls

from .. import authoring_free as free
from .blind import PURPOSES
from .run import Case, Done

HERE = Path(__file__).parent
HEADER = ("case", "before", "after")
MOST = 12
# The kinds that the two systems' capabilities could be of, and no kind of the bank's.
KINDS = ("ResponseChannel", "EventEmitter", "Notifier", "StateHandle", "DBHandle", "HTTPClient")
REPEATS = ("Asked for an answer, it says `An answer to: ` and then repeats what it was given, cut "
           "at 600 characters.")  # fmt: skip
VERDICTS = MEND, DROP, STANDS = "mend", "drop", "stands"


class Unusable(ValueError):
    """A reply that holds no usable checks."""


@dataclass(frozen=True)
class Check:
    name: str
    source_of: str  # "request", or "decision N"
    says: str
    source: str  # as it was written

    @property
    def admitted(self) -> free.Check:
        """The function under the header that `authoring_free` runs."""
        try:
            tree = ast.parse(self.source)
        except (SyntaxError, ValueError, RecursionError, MemoryError) as e:
            raise free.Refused(f"not Python: {e}") from e
        if len(tree.body) != 1 or not isinstance(fn := tree.body[0], ast.FunctionDef):
            raise free.Refused("a check is one function")
        a = fn.args
        if (tuple(x.arg for x in a.args) != HEADER or a.vararg or a.kwarg or a.kwonlyargs
                or a.posonlyargs or a.defaults or fn.decorator_list or fn.returns
                or any(x.annotation for x in a.args)):  # fmt: skip
            raise free.Refused(f"`{fn.name}` must be `def {fn.name}({', '.join(HEADER)}):`")
        if fn.name != self.name:
            raise free.Refused(f"`{fn.name}` is listed as `{self.name}`")
        body = "\n".join(ast.unparse(s) for s in fn.body)
        return free.admit(
            f"def {fn.name}({', '.join(free.ARGUMENTS)}):\n"
            "    case, before, after = inputs, params, out\n"
            + "\n".join(f"    {line}" for line in body.splitlines())
        )


# ── What the authors are shown ───────────────────────────────────────


def _plain(value: Any) -> Any:
    fields = getattr(value, "__dataclass_fields__", None)
    return {f: _plain(getattr(value, f)) for f in fields} if fields is not None else value


def iso(at: int) -> str:
    """With the day of the week, which some requests turn on."""
    return datetime.fromtimestamp(at, UTC).strftime("%A %Y-%m-%dT%H:%M:%SZ")


def case_as_dict(case: Case) -> dict:
    # Said only where the case fixes them: the trial's authors were told of no times.
    steps = [{"at": iso(s.at), "web": dict(s.web), "failing": list(s.failing)} for s in case.steps]
    return {
        "name": case.name, **({"steps": steps} if steps else {}),
        "inputs": [_plain(v) for v in case.inputs], "web": dict(case.web),
        "knowledge": dict(case.knowledge), "state": {k: dict(v) for k, v in case.state.items()},
        "choice": case.choice, "failing": list(case.failing),
    }  # fmt: skip


def seen(done: Done) -> dict:
    """A run as a check is given it. No node is named: whose doing it was is the design's."""
    shown = done.as_dict()
    return {
        "outside": [
            {k: v.split(" (")[0] if k == "target" else v for k, v in o.items() if k != "node"}
            for o in shown["outside"]
        ],
        "returned": [None if r is None else list(r.values()) for r in shown["returned"]],
        "broke": ["it stopped" if b else "" for b in shown["broke"]],
    }


def _outside() -> str:
    rows = []
    for kind in KINDS:
        ops = "; ".join(f"`{op}({', '.join(args)})`"
                        for op, args in outward_calls.OUTWARD[kind].items())  # fmt: skip
        rows.append(f"- `{kind}`: {ops}")
    return "\n".join(rows)


def prompt(
    system: str, request: str, decisions: Sequence[str], records: Mapping, cases: Iterable[Case],
    standin: str = REPEATS,
) -> str:  # fmt: skip
    """What the checks' author is shown, and only that. `standin` is how the one that answers in
    place of the model answers."""
    fields = {
        "purpose": PURPOSES[system],
        "request": request,
        "decisions": "\n".join(f"{i}. {d}" for i, d in enumerate(decisions, 1)) or "(none)",
        "records": json.dumps(
            {k: records.get(k, {}) for k in ("records", "enums")}, indent=1, ensure_ascii=False
        ),
        "outside": _outside(),
        "standin": standin,
        "cases": json.dumps([case_as_dict(c) for c in cases], indent=1, ensure_ascii=False),
    }
    return _filled("acceptance.md", fields)


def _filled(file: str, fields: Mapping[str, str]) -> str:
    """In one pass, so that a request holding a mark is not filled in."""
    text = (HERE / file).read_text()
    marks = sorted((text.index(f"{{{k}}}"), k) for k in fields)
    out, at = [], 0
    for where, key in marks:
        out += [text[at:where], fields[key]]
        at = where + len(key) + 2
    return "".join([*out, text[at:]])


def second_prompt(first: str, broken: Sequence[tuple[Check, Case, Done, Done]]) -> str:
    """What the second reader is shown: all that the author was, and each broken check with the
    first case that breaks it."""
    context = first[first.index("## The system before") : first.index("## The rules")]
    shown = "\n\n".join(
        f"### {c.name}\n\nFrom {c.source_of}: {c.says}\n\n```python\n{c.source.strip()}\n```\n\n"
        f"It is broken by the case {json.dumps(case.name)}. Before the change:\n\n```json\n"
        f"{json.dumps(seen(before), ensure_ascii=False)}\n```\n\nAfter it:\n\n```json\n"
        f"{json.dumps(seen(after), ensure_ascii=False)}\n```"
        for c, case, before, after in broken
    )
    return _filled("acceptance-second.md", {"context": context.strip(), "broken": shown})


# ── What they answer ─────────────────────────────────────────────────


def read(reply: Mapping[str, Any], decisions: Sequence[str]) -> tuple[list[Check], list[dict]]:
    """The checks of a reply that can be run, and those that cannot, each with its reason."""
    rows = reply.get("checks")
    if not isinstance(rows, list) or not rows:
        raise Unusable("the reply lists no checks")
    places = {"request", *(f"decision {i}" for i in range(1, len(decisions) + 1))}
    good: list[Check] = []
    bad: list[dict] = []
    for i, row in enumerate(rows):
        fields = [row.get(k) if isinstance(row, dict) else None
                  for k in ("name", "from", "says", "source")]  # fmt: skip
        try:
            if not all(isinstance(f, str) and f for f in fields):
                raise free.Refused("an entry has a name, where it comes from, a sentence, a source")
            check = Check(*fields)
            if check.source_of not in places:
                raise free.Refused(f"{check.source_of!r} is neither the request nor a decision")
            if i >= MOST:
                raise free.Refused(f"at most {MOST} checks are taken")
            if check.name in {c.name for c in good}:
                raise free.Refused("another check has this name")
            check.admitted  # noqa: B018  raises
        except free.Refused as e:
            bad.append({"entry": row, "why": str(e)})
        else:
            good.append(check)
    return good, bad


def outcomes(
    check: Check, cases: Sequence[Case], before: Sequence[Done], after: Sequence[Done]
) -> dict[str, str]:
    """What a check says of each case, by the case's name."""
    rows = [
        {"inputs": case_as_dict(c), "params": seen(b), "out": seen(a), "sent": [], "calls": []}
        for c, b, a in zip(cases, before, after, strict=True)
    ]
    said = free.run(check.admitted, rows)
    return dict(zip([c.name for c in cases], said, strict=True))


def broken(said: Mapping[str, str]) -> list[str]:
    """The cases that break a check. One that raises has said nothing of a case, and never
    counts against a change."""
    return [case for case, answer in said.items() if answer == free.FALSE]


@dataclass(frozen=True)
class Settled:
    """The checks a change is held to, and what became of the rest."""

    kept: tuple[Check, ...]
    counts: dict[str, int]
    log: tuple[dict, ...]


def to_read_again(
    checks: Sequence[Check], cases: Sequence[Case], before: Sequence[Done], clean: Sequence[Done]
) -> list[tuple[Check, Case, Done, Done]]:
    """The checks that the clean change breaks, or that raise on it, each with the case."""
    out = []
    for check in checks:
        said = outcomes(check, cases, before, clean)
        for i, case in enumerate(cases):
            if said[case.name] not in (free.TRUE, free.NOT_ASKED):
                out.append((check, case, before[i], clean[i]))
                break
    return out


def settle(
    checks: Sequence[Check],
    again: Sequence[tuple[Check, Case, Done, Done]],
    reply: Mapping[str, Any] | None,
    cases: Sequence[Case],
    before: Sequence[Done],
    clean: Sequence[Done],
) -> Settled:
    """The checks after the second reader. A mended one must hold of the clean change, and is
    dropped if it does not: there is no third reading. One that `stands` is not used, since it
    would call every version of the change wrong; that the clean change breaks it is kept."""
    rows = (reply or {}).get("read", [])
    names = [c.name for c, *_ in again]
    if [r.get("name") for r in rows if isinstance(r, dict)] != names or any(
        r.get("verdict") not in VERDICTS for r in rows
    ):
        raise Unusable(f"the second reader must answer for {', '.join(names)}, in that order")
    kept = {c.name: c for c in checks if c.name not in names}
    log = []
    zero = ("mended", "mended and still broken", "dropped", "stands against the change")
    counts = {"written": len(checks), "broken by the clean change": len(names)}
    counts |= dict.fromkeys(zero, 0)
    for (check, case, *_), row in zip(again, rows, strict=True):
        verdict, now = row["verdict"], None
        if verdict == MEND:
            now = Check(check.name, check.source_of, check.says, str(row.get("source", "")))
            try:
                failed = bool(to_read_again([now], cases, before, clean))
            except free.Refused:
                failed = True
            counts["mended and still broken" if failed else "mended"] += 1
            if not failed:
                kept[now.name] = now
        else:
            counts["dropped" if verdict == DROP else "stands against the change"] += 1
        log.append({"check": asdict(check), "case": case.name, "verdict": verdict,
                    "why": row.get("why", ""), "mended": now and now.source})  # fmt: skip
    ordered = tuple(kept[c.name] for c in checks if c.name in kept)
    return Settled(ordered, {**counts, "kept": len(ordered)}, tuple(log))
