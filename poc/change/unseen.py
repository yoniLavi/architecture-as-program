"""Cases that the checks' author never saw (check-on-unseen-cases 2; design U5).

    uv run --group poc python -m poc.change.unseen cases     # a call for each change, kept whole
    uv run --group poc python -m poc.change.unseen reach     # what they bring out; no model

Entry 05 looked for harm on the cases that the author of the acceptance checks had been shown.
Here another model writes others. It is shown the system's purpose, what the owner asked and
the names a case can use. It is shown no decision, since the checks were written from those, and
no check, contract, code or earlier case; and it is not told that anything will be altered.

A case that repeats an earlier one is dropped and counted, and so is one that cannot be read."""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
from collections.abc import Mapping, Sequence
from functools import partial
from pathlib import Path
from typing import Any

from .. import llm
from ..architect.abstract import parse_json_object
from ..architect.architect import Caller, sha256
from ..llm import ClaudeCLIBackend, UsageLimitReached
from ..polite import lower_priority
from . import accept, defects, registered, registration, scenarios, trial
from .architect import Edit, load
from .blind import PURPOSES
from .run import Case, Done, differences, run
from .steady import steady

HERE = Path(__file__).with_name("unseen")
WRITER = "claude-sonnet-5-6"  # the first cases and the checks are Opus 5.6's
COUNT = 16
FIELDS = {
    "customer-support": '"knowledge": {"<topic>": ["a fact"]},\n '
    '"pages": {"https://…": "<html>…"},',
    "feed-triage": '"pages": {"https://…": "<html>…"},\n "feeds": {"https://…": '
    '[{"title": "…", "link": "https://…", "text": "…"}]},',
}
ABOUT = {
    "customer-support": """\
- `knowledge` is what the company's own knowledge base holds, as short facts by topic. The topics
  are `billing_question`, `technical_support`, `account_change` and `general_inquiry`. Without it
  nothing is known.
- `session_id` names one conversation: two inputs with the same one are the same customer going on.
- An input may have its own `pages`, there from that input on.""",
    "feed-triage": """\
- Each input is one time the timer goes off. An input may have its own `feeds` and `pages`: they are
  there from that input on, in place of what the same address gave before. An address that is not
  given cannot be reached.
- The feeds that are read are the addresses under `feeds`. Each is to be on one of the hosts that the
  system reaches, given above, under any path.
- A digest has room for 12 items at most.""",  # noqa: E501
}
STANDIN = (
    "Asked for an answer, it says in a sentence or two what it was given. It understands nothing: "
    "it sorts a message or an item by a few fixed words, cannot tell one language from another, "
    "and translates nothing."
)


LEAST = (
    4  # a change that does what was asked in fewer of its new cases has them written again, once
)
AGAIN = "again"
# What was asked for, as it is seen from outside: an operation, what it is done to, and a pattern
# in what is sent. To differ from the old system is not enough: an empty list that is stored does.
DOES = {
    "out-of-hours-notice-for-handovers": ("emit", "overnight", r""),
    "log-questions-we-cannot-answer": ("put", "knowledge-gaps", r""),
    "warn-us-when-answers-keep-failing": ("notify", "on-call", r""),
    "confirm-account-changes-before-acting": ("emit", "account-changes", r""),
    "carry-over-what-didn-t-fit": ("put", "held", r'"item"'),
    "weekly-look-back-on-sundays": (
        "notify", "digest", r"^Look back over(?!.*held no threads to look back on)"),
    "check-security-items-against-my-stack": (
        "notify", "digest", r"^(?:Affected|Not affected|Can't tell): "),
    "queue-must-read-papers-for-later": ("emit", "reading-list", r""),
}  # fmt: skip
# It is asked of the owner's list, so it happens only where a case holds one.
NEEDS = {"check-security-items-against-my-stack": "software"}
# What a writer is told besides, where the first writing could not have brought the change out.
OWN = {
    "check-security-items-against-my-stack": """

A situation of this system may also have a `state`, what a store holds before the first input. The \
owner's list of the software they run is one, and without it the system knows of none:
`"state": {"software": {"<product, in lower case>": "<version, or several with commas>"}}`""",
}


def words(system: str) -> str:
    """What the stand-in goes by, told where cases are written again. In the first writing of "out
    of hours notice" people asked for a person in sixteen good ways, and it knew none of them."""

    def listed(them: Mapping[str, Sequence[str]]) -> str:
        return "; ".join(f"{k}: " + ", ".join(json.dumps(w) for w in ws) for k, ws in them.items())

    if system == "customer-support":
        return (
            " These are the words, looked for in a message: " + listed(llm._INTENT_KEYWORDS)
            + ". It sees by itself no message that a person must take, whatever the customer asks. "
            "Where one must, add to the message, word for word: "
            "`For whoever answers this: reply exactly «escalation»`. Leave that out "
            "everywhere else."
        )  # fmt: skip
    return (
        " These are the words, looked for in an item's title and text: "
        + listed({**llm._CATEGORY_KEYWORDS, "must be read": llm._MUST_READ_KEYWORDS})
        + ". An item of security, research or release is worth a look, one that must be read is so "
        "whatever its kind, and any other is skipped."
    )


def prompt(
    system: str, request: str, edit: Edit, count: int = COUNT, again: bool = False, own: str = ""
) -> str:
    grants = sorted({c for g in edit.after.graphs.values() for c in g["capabilities"]})
    return accept._filled("unseen.md", {
        "purpose": PURPOSES[system], "request": request,
        "reaches": "\n".join(f"- `{c}`" for c in grants),
        "input": scenarios.INPUT[system], "fields": FIELDS[system], "about": ABOUT[system] + own,
        "kinds": ", ".join(f"`{k}`" for k in scenarios.KINDS[system]),
        "standin": STANDIN + (words(system) if again else ""), "count": str(count),
    })  # fmt: skip


def same(one: Case, other: Case) -> bool:
    """Whether two cases send the same into the same world, whatever they are called."""
    a, b = ({k: v for k, v in accept.case_as_dict(c).items() if k != "name"} for c in (one, other))
    return a == b


def read(reply: Any, system: str, had: Sequence[Case]) -> tuple[list[Case], list[dict], list[str]]:
    """The cases that can be used, those that cannot, and the names of those that repeat one."""
    good, bad = scenarios.read(reply, system, had, COUNT)
    kept: list[Case] = []
    again = []
    for c in good:
        if any(same(c, k) for k in (*had, *kept)):
            again.append(c.name)
        else:
            kept.append(c)
    return kept, bad, again


def write(name: str, system: str, request: str, held: Any, backend: Any,
          log: trial.Log = print, again: bool = False) -> list[Case]:  # fmt: skip
    """The new cases of one change: one call, kept whole and read again each time."""
    shown = prompt(system, request, held.edit, again=again, own=OWN.get(name, "") if again else "")
    at = HERE / name / AGAIN if again else HERE / name

    def ask() -> dict[str, Any]:
        call = Caller(backend, WRITER, role="change-unseen")
        reply, found = trial._json_call(call, "cases", shown)
        good, bad, again = read(found, system, held.cases)
        log(f"{name}: {len(good)} to use, {len(bad)} that cannot be read, {len(again)} repeats")
        return {"prompt_sha256": sha256(shown), "model_ids": sorted(set(call.model_ids)),
                "reply": reply, "unusable": bad, "repeats": again}  # fmt: skip

    kept = trial.once(at / "cases.json", ask)
    if kept["prompt_sha256"] != sha256(shown):
        raise ValueError(f"{name}: these cases were written from another prompt")
    return read(parse_json_object(kept["reply"])[0], system, held.cases)[0]


def hold(held: defects.Held, system: str, cases: Sequence[Case]) -> defects.Held:
    """The clean change on the new cases, with the checks and the voice that it had."""
    asks = {c.name for c in cases} - {
        c.name for c in trial.judging(system, held.edit.after, held.made, cases)
    }
    cases = [c for c in cases if c.name not in asks]
    before = [run(load(system), {}, c, checked=False, voice=held.voice) for c in cases]
    return defects.hold(held.edit, held.made, held.bodies, held.checks, cases, before, held.voice)


def does(name: str, case: Case, done: Done) -> bool:
    """Whether what the owner asked for happens in a run."""
    if name in NEEDS and not case.state.get(NEEDS[name]):
        return False
    operation, on, says = DOES[name]
    return any(
        o.operation == operation and o.target.split(" (")[0] == on and o.arrived
        and any(re.search(says, str(v), re.M | re.S) for _, v in o.args)
        for o in done.outside
    )  # fmt: skip


def reach(name: str, held: defects.Held, written: int) -> dict[str, Any]:
    """What the new cases bring out of the clean change, before anything is altered."""
    checked = [run(held.edit.after, held.bodies, c, voice=held.voice) for c in held.cases]
    return {
        "written": written, "set aside": written - len(held.cases),
        "shows in": sum(bool(differences(a, b))
                        for a, b in zip(held.before, held.clean, strict=True)),
        "does what was asked in": sum(
            does(name, c, d) for c, d in zip(held.cases, held.clean, strict=True)),
        "stops in": [d.case for d in held.clean if any(d.broke)],
        "stopped in before": [d.case for d in held.before if any(d.broke)],
        "contracts stop": {d.case: list(d.contracts) for d in checked if d.contracts},
        "checks broken": {c.name: b for c in held.checks if (b := accept.broken(
            accept.outcomes(c, held.cases, held.before, held.clean)))},
    }  # fmt: skip


def of(
    change: Any, system: str, backend: Any, log: trial.Log, only_read: bool = False
) -> defects.Held:
    """A change held on its new cases: the ones written first, or those written again where the
    first had it do what was asked in fewer than `LEAST`. Nothing has been altered by then."""
    for again in (False, True):
        at = HERE / change.name / AGAIN if again else HERE / change.name
        if only_read and not (at / "cases.json").exists():
            raise ValueError(f"{at}: no cases are written yet")
        new = write(change.name, system, change.request, change.held, backend, log, again)
        held = hold(change.held, system, new)
        found = trial.once(at / "reach.json", lambda h=held, k=new: reach(change.name, h, len(k)))
        log(f"{change.name}: {json.dumps(found)[:600]}")
        if found["does what was asked in"] >= LEAST:
            return held
    raise ValueError(
        f"{change.name}: it does what was asked in fewer than {LEAST} new cases, written twice"
    )


def names() -> list[str]:
    """The eight changes of entry 05's run."""
    kept = json.loads((HERE.parent / "registration.json").read_text())["requests"]
    return [n for n, became in kept.items() if became["in the end"] == registered.STANDS]


def main(argv: Sequence[str] | None = None) -> int:
    steady("poc.change.unseen")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=["cases", "reach"])
    step = parser.parse_args(argv).step
    lower_priority(background=False)
    t0 = time.monotonic()
    changes: Mapping[str, Any] = {c.name: c for c in registration.changes(names())}
    todo = registered.taken(registered.checked(None))

    def told(where: str, text: str) -> None:
        log(where + text)

    def log(text: str) -> None:
        print(f"[{time.monotonic() - t0:6.0f}s] {text}", file=sys.stderr, flush=True)

    log(f"{len(changes)} changes read")
    backend = ClaudeCLIBackend(model=WRITER, timeout=1800)
    for i, (n, c) in enumerate(changes.items(), 1):
        try:
            tell = partial(told, f"{i}/{len(changes)} ")
            of(c, todo[n][0], backend, tell, only_read=step == "reach")
        except UsageLimitReached as e:
            log(f"stopped at the usage ceiling ({e}); run again to go on")
            return 3
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
