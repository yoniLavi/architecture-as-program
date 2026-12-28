"""Stage 1 of write-checks-as-rules: new checks, asked of the records there are (tasks 2.1, 2.2;
design R4). Exploratory: the pattern it looks at was found on these very mistakes.

    uv run --group poc python -m poc.change.stage_one write            # at most 96 calls
    uv run --group poc python -m poc.change.stage_one ask [change …]   # no model
    uv run --group poc python -m poc.change.stage_one alarms           # a call for each change
    uv run --group poc python -m poc.change.stage_one report           # no model, nothing is run

Each step keeps what it does and goes on where it stopped. `ask` may be run for several changes side
by side."""

from __future__ import annotations

import argparse
import json
import random
import sys
import time
from collections.abc import Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor
from functools import partial
from typing import Any

from ..architect.architect import Caller, sha256
from ..llm import ClaudeCLIBackend, UsageLimitReached
from ..polite import lower_priority
from . import accept, registered, replay, rules, trial, unseen, unseen_registration, unseen_render
from .mistakes import HARMFUL
from .rules import ARMS, AS_NOW
from .steady import steady

REPS = (1, 2, 3)
MOST = 120  # calls, approved by the author on 28 December 2026
AT_ONCE = 4
SETS = ("first", "unseen")
ASKED = rules.HERE / "asked"
ALARMS = rules.HERE / "alarms"
REPORT = rules.HERE / "stage-one.json"


def calls_made() -> int:
    """Every reply that is kept, and those lost to a fault, which are noted by hand if any."""
    lost = rules.HERE / "lost-calls.json"
    n = len(json.loads(lost.read_text())["calls"]) if lost.exists() else 0
    written_ = (rules.HERE / "written").rglob("*.json")
    return n + len(list(written_)) + len(list(ALARMS.glob("*.json")))


class Counted:
    """A backend that makes no call past the limit that the author approved."""

    def __init__(self, backend: Any, left: int) -> None:
        self.backend, self.left = backend, left

    @property
    def usage(self) -> list[dict]:
        return self.backend.usage

    def generate(self, request: Any) -> Any:
        if self.left <= 0:
            raise RuntimeError(f"the {MOST} calls that were approved are used up")
        self.left -= 1
        return self.backend.generate(request)


def systems() -> dict[str, str]:
    return {n: s for n, (s, _) in registered.taken(registered.checked(None)).items()}


def write(changes: Sequence[Any], log: trial.Log) -> None:
    of, t0 = systems(), time.monotonic()
    jobs = [(c, arm, rep) for rep in REPS for c in changes for arm in ARMS]
    left, done = MOST - calls_made(), []

    def one(job: tuple[Any, str, int]) -> None:
        c, arm, rep = job
        # A backend for each job: the caller reads the model's name off the last call made.
        backend = Counted(ClaudeCLIBackend(model=rules.WRITER, timeout=1800), 2)
        rules.write(arm, rep, c.name, of[c.name], c.request, c.held,
                    Caller(backend, rules.WRITER, role="change-rules"), log)  # fmt: skip
        done.append(job)
        log(f"{len(done)} of {len(jobs)} written, {time.monotonic() - t0:.0f}s")

    if left < 2 * sum(not (rules.HERE / "written" / c.name / f"{a.replace(' ', '-')}-{r}").exists()
                      for c, a, r in jobs):  # fmt: skip
        raise RuntimeError(f"only {left} of {MOST} calls are left")
    with ThreadPoolExecutor(AT_ONCE) as pool:
        for f in [pool.submit(one, j) for j in jobs]:
            f.result()


def written(c: Any, system: str) -> dict[str, dict[str, Any]]:
    """Every writing of a change's checks, read from its files."""

    class Nobody:
        expected_model = rules.WRITER

        def __call__(self, *_: Any) -> Any:
            raise RuntimeError("these checks are not all written yet")

    return {f"{arm} {rep}": rules.write(arm, rep, c.name, system, c.request, c.held, Nobody(),
                                        lambda _: None)
            for arm in ARMS for rep in REPS}  # fmt: skip


def asked_of(name: str, log: trial.Log = lambda _: None) -> dict[str, Any]:
    """What every check of every writing says of the recorded runs of one change."""
    system = systems()[name]
    [first], [new] = (unseen_registration.changes([name], new=x) for x in (False, True))
    sets = {k: (c.held, replay.records(name, k == "unseen"))
            for k, c in zip(SETS, (first, new), strict=True)}  # fmt: skip
    out, writings, t0 = {}, written(first, system), time.monotonic()
    rest = rules.besides(rules.prompt(AS_NOW, system, first.request, first.held))
    for i, (w, got) in enumerate(writings.items(), 1):
        rows = []
        for check in (accept.Check(**k) for k in got["kept"]):
            by = rules.ties(check, first.held.cases, rest)
            row: dict[str, Any] = {"name": check.name, "from": check.source_of, "tied by": by}
            for k, (held, records) in sets.items():
                asked = replay.Asked(check, held, records)
                row[k] = {"speaks in": len(asked.speaks_in), "against": asked.against,
                          "raises in": sum(a not in (*replay.SPOKE, accept.free.NOT_ASKED)
                                           for a in asked.clean.values()),
                          "stops": sorted(asked.stops)}  # fmt: skip
            rows.append(row)
        out[w] = {**{k: v for k, v in got.items() if k not in ("kept", "refusals")}, "checks": rows}
        log(f"{name}: {i} of {len(writings)} asked, {time.monotonic() - t0:.0f}s")
    return out


def ask(name: str, log: trial.Log) -> None:
    out = asked_of(name, log)
    trial._write(ASKED / f"{name}.json", json.dumps(out, indent=1, ensure_ascii=False) + "\n")


# ── False alarms ─────────────────────────────────────────────────────


def alarms_of(name: str) -> tuple[Any, list[rules.Alarm], dict[str, tuple[str, str, str]]]:
    """Each check that speaks against the unaltered change, once for each set of cases, with the
    first case it does so in; within a case in a drawn order, under a name that says nothing."""
    [first], [new] = (unseen_registration.changes([name], new=x) for x in (False, True))
    held = dict(zip(SETS, (first.held, new.held), strict=True))
    asked = json.loads((ASKED / f"{name}.json").read_text())
    found = []
    for w, got in written(first, systems()[name]).items():
        for k, row in zip(got["kept"], asked[w]["checks"], strict=True):
            if k["name"] != row["name"]:
                raise ValueError(f"{name}, {w}: the checks are not those that were asked")
            found += [(w, k, s, row[s]["against"][0]) for s in SETS if row[s]["against"]]
    random.Random(f"alarms:{name}").shuffle(found)
    found.sort(key=lambda x: (x[2], x[3]))  # by its case, and within one as they were drawn
    out, of = [], {}
    for i, (w, k, s, case) in enumerate(found, 1):
        at = [c.name for c in held[s].cases].index(case)
        out.append(rules.Alarm(f"check {i}", accept.Check(**k), held[s].cases[at],
                               held[s].before[at], held[s].clean[at]))  # fmt: skip
        of[f"check {i}"] = (w, k["name"], s)
    return first, out, of


def questions(held: Any, cases: Sequence[Any]) -> accept.Asked:
    """What the changed system gave the stand-in with the questions that the change has added."""
    made = getattr(held.voice, "keywords", {}).get("answers")
    if made is None:
        return {}
    out = {}
    for c in cases:
        said = trial._heard(held.edit.after, held.bodies, [c], held.voice)
        out[c.name] = [(q.prompt, text) for q, text in said
                       if q.system not in made.old and not q.offered_tools]  # fmt: skip
    return out


def read_alarms(name: str, backend: Any, log: trial.Log) -> None:
    c, alarms, of = alarms_of(name)
    if not alarms:
        log(f"{name}: no check speaks against the change")
        return
    first = rules.prompt(AS_NOW, systems()[name], c.request, c.held)
    shown = rules.alarm_prompt(first, alarms, questions(c.held, [a.case for a in alarms]))
    log(f"{name}: {len(alarms)} alarms, {len(shown)} characters")

    def make() -> dict[str, Any]:
        call = Caller(backend, rules.WRITER, role="change-rules")
        reply, found = trial._json_call(call, "alarms", shown)
        return {"prompt_sha256": sha256(shown), "of": of, "reply": reply,
                "read": rules.alarm_answers(found, alarms)}  # fmt: skip

    kept = trial.once(ALARMS / f"{name}.json", make)
    if kept["prompt_sha256"] != sha256(shown):
        raise ValueError(f"{name}: these alarms were read from another prompt")
    log(f"{name}: read")


# ── What it comes to ─────────────────────────────────────────────────


def mean(xs: Sequence[float]) -> float:
    return sum(xs) / len(xs)


def past(found: unseen_render.Request, checks: Sequence[Mapping[str, Any]], which: str) -> int:
    """Of the mistakes harmful to both judges on the unseen cases, each effect once: those that
    neither one of these checks nor a contract nor a stop of the run tells of on a set of cases."""
    k = SETS.index(which)
    stops = {i for c in checks for i in c[which]["stops"]}
    left = 0
    for of in found.effects({HARMFUL}).values():
        row = found.pairs[of[0]][k]
        left += not (of[0] in stops or row.get("contracts") or row.get("stops"))
    return left


def report() -> dict[str, Any]:
    out: dict[str, Any] = {"by request": {}}
    for name, found in unseen_render.requests().items():
        asked = json.loads((ASKED / f"{name}.json").read_text())
        at = ALARMS / f"{name}.json"
        alarms = json.loads(at.read_text()) if at.exists() else {"of": {}, "read": {}}
        n = len(found.effects({HARMFUL}))
        rows = {}
        for w, got in asked.items():
            cs = got["checks"]
            said = [(of[2], alarms["read"][i]["wrong"]) for i, of in alarms["of"].items()
                    if of[0] == w]  # fmt: skip
            if len(said) != sum(bool(c[s]["against"]) for c in cs for s in SETS):
                raise ValueError(f"{name}, {w}: not every alarm was read")
            rows[w] = {
                **{f"past on {s}": past(found, cs, s) for s in SETS}, "checks": len(cs),
                "tied among them": sum(bool(c["tied by"]) for c in cs),
                **{f"speak on {s}": sum(c[s]["speaks in"] > 0 for c in cs) for s in SETS},
                "silent on both": [c["name"] for c in cs if not any(c[s]["speaks in"]
                                                                    for s in SETS)],
                **{f"false alarms on {s}": said.count((s, rules.CHECK)) for s in SETS},
                **{f"system wrong on {s}": said.count((s, rules.SYSTEM)) for s in SETS},
                **{k: got[k] for k in ("written", "refused", "tied", "mended", "left out")},
            }  # fmt: skip
        out["by request"][name] = {"harmful": n, "writings": rows, "share": {
            arm: {s: mean([rows[f"{arm} {r}"][f"past on {s}"] / n for r in REPS]) for s in SETS}
            for arm in ARMS}}  # fmt: skip
    by = out["by request"].values()
    out["mean over requests"] = {
        arm: {s: mean([f["share"][arm][s] for f in by]) for s in SETS} for arm in ARMS
    }
    out["as now less as rules"] = {
        s: {"mean": mean(d := [f["share"][ARMS[0]][s] - f["share"][ARMS[1]][s] for f in by]),
            "by request": dict(zip(out["by request"], d, strict=True))}
        for s in SETS
    }  # fmt: skip
    out["each writing"] = {f"{arm} {r}": {s: mean([
        f["writings"][f"{arm} {r}"][f"past on {s}"] / f["harmful"] for f in by]) for s in SETS}
        for arm in ARMS for r in REPS}  # fmt: skip
    keys = (
        "checks", "tied among them", "speak on first", "speak on unseen", "false alarms on first",
        "false alarms on unseen", "system wrong on first", "system wrong on unseen", "written",
        "refused", "tied", "mended", "left out",
    )  # fmt: skip
    out["in all"] = {arm: {k: sum(f["writings"][f"{arm} {r}"][k] for f in by for r in REPS)
                           for k in keys} for arm in ARMS}  # fmt: skip
    out["calls"] = calls_made()
    return out


def main(argv: Sequence[str] | None = None) -> int:
    steady("poc.change.stage_one")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=["write", "ask", "alarms", "report"])
    parser.add_argument("changes", nargs="*")
    args = parser.parse_args(argv)
    lower_priority(background=False)
    t0, names = time.monotonic(), args.changes or unseen.names()

    def log(text: str) -> None:
        print(f"[{time.monotonic() - t0:6.0f}s] {text}", file=sys.stderr, flush=True)

    try:
        if args.step == "write":
            write(unseen_registration.changes(names, new=False), log)
        elif args.step == "ask":
            for n in names:
                ask(n, log)
        elif args.step == "alarms":
            left = MOST - calls_made()
            log(f"{left} calls are left of {MOST}")
            read = partial(read_alarms, log=log)
            for n in names:
                read(n, Counted(ClaudeCLIBackend(model=rules.WRITER, timeout=1800), left))
                left = MOST - calls_made()
        else:
            trial._write(REPORT, json.dumps(report(), indent=1, ensure_ascii=False) + "\n")
    except UsageLimitReached as e:
        log(f"stopped at the usage ceiling ({e}); run again to go on")
        return 3
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
