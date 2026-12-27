"""What stops a harmful mistake in the code when people review only the graph
(measure-change-review 4a to 6; design C1 to C3).

    uv run --group poc python -m poc.change.measured pilot alter    # each alteration run
    uv run --group poc python -m poc.change.measured pilot judge    # at most 252 readings
    uv run --group poc python -m poc.change.measured pilot prove    # at most three a request
    uv run --group poc python -m poc.change.measured pilot report

    … measured practice judge --run 1       # to settle the judges' prompt, on the practice system

The **pilot** is the trial's three changes, whose edits, bodies and checks are read from the trial's
records and not made again. It settles whether the way round works. It is never pooled with a
registered run, which is of twelve requests of its own.

Every step is kept as it is done, and goes on where it stopped: a line for each alteration, a file
for each pair's page, a line for each reading. A page is made from the kept lines, and the reading
holds its hash."""

from __future__ import annotations

import argparse
import dataclasses
import json
import random
import sys
import time
from collections import Counter
from collections.abc import Callable, Iterable, Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

from ..architect.architect import CALL_FAILED, Caller, sha256
from ..llm import ClaudeCLIBackend, LLMBackend, LLMRequest, ModelCallError, UsageLimitReached
from ..polite import lower_priority
from . import defects, judge, mistakes, practice, trial
from .architect import ROOT
from .run import run
from .voice import Speaker

PILOT = Path(__file__).with_name("pilot")
BUILT = ROOT / "var" / "change" / "pilot"
JUDGES = ("claude-opus-5-6", "claude-sonnet-5-6")
# What was left of the 288 that the author approved on 27 December 2026, and 102 more, approved the
# same day to make the pilot again.
MOST_PILOT = 150 + 102
AT_ONCE = 4

Log = Callable[[str], None]


@dataclasses.dataclass(frozen=True)
class Change:
    """A change that stands, with all that its alterations are held to."""

    name: str
    request: str
    held: defects.Held


class _Nobody:
    def generate(self, request: LLMRequest) -> Any:
        raise RuntimeError("the trial's records are whole, and no model is asked for them")


def _change(name: str, system: str, request: str, at: Path, built: Path) -> Change | None:
    """A change of the trial's or the practice's records, run in the new voice."""
    w = trial.Making(name, system, request, _Nobody(), None, at, built, lambda _: None)
    if not (w.architect() and w.developer() and w.judge()):
        return None
    h = w.held
    before = [run(w.base, {}, c, checked=False, voice=Speaker) for c in h.cases]
    held = defects.hold(h.edit, h.made, h.bodies, h.checks, h.cases, before, Speaker)
    return Change(name, request, held)


def of_the_trial() -> list[Change]:
    """The trial's changes that stood."""
    known = trial.requests()
    names = [p.parent.name for p in sorted(trial.HERE.glob("*/clean.json"))]
    found = [_change(n, known[n][0], known[n][1]["request"], trial.HERE / n, trial.BUILT / n)
             for n in names]  # fmt: skip
    return [c for c in found if c]


def of_the_practice() -> list[Change]:
    """The last practice run's change, on the system that nothing measures."""
    name, run_ = "ring-the-guest", "6"
    at = Path(practice.__file__).parent / "runs" / run_ / name
    built = trial.BUILT.parent / "practice" / run_ / name
    found = _change(name, practice.NAME, practice.REQUEST, at, built)
    return [found] if found else []


# ── Alterations ──────────────────────────────────────────────────────


def alter(
    changes: Sequence[Change], at: Path, built: Path, cap: int, log: Log,
    stamp: mistakes.Stamp = dict,
) -> None:  # fmt: skip
    for c in changes:
        rows = mistakes.run_to_cap(
            c.held,
            c.name,
            at / c.name / "alterations.jsonl",
            built / c.name,
            cap,
            lambda s, n=c.name: log(f"{n}: {s}"),
            stamp,
        )
        log(f"{c.name}: {len(rows)} run, {dict(Counter(r['why'] for r in rows))}")


def _lines(path: Path) -> list[dict]:
    return [json.loads(x) for x in path.read_text().splitlines()] if path.exists() else []


def kept_rows(c: Change, at: Path, cap: int) -> list[dict]:
    """The alterations that count: those up to the cap, though more were run."""
    out, silent = [], 0
    for row in _lines(at / c.name / "alterations.jsonl"):
        if silent >= cap:
            break
        out.append(row)
        silent += row["why"] in mistakes.SILENT
    return out


def pairs(c: Change, at: Path, cap: int) -> list[tuple[judge.Pair, str]]:
    """The pairs of a change and the page of each, which is kept as it is made."""
    out = []
    for p in judge.of_change(c.name, c.held, kept_rows(c, at, cap)):
        text = judge.prompt(c.request, c.held.edit.decisions, c.held.cases, p)
        path = at / c.name / "pages" / f"{p.key}.md"
        if not path.exists():
            trial._write(path, text)
        elif path.read_text() != text:
            raise ValueError(f"{path} is not the page that these records make")
        out.append((p, text))
    return out


# ── The judges ───────────────────────────────────────────────────────


class _Writable(Caller):
    """Half a character in a reply, which no file can hold, is a question mark from here on."""

    def __call__(self, system: str, prompt: str, stage: str) -> tuple[str, float]:
        text, seconds = super().__call__(system, prompt, stage)
        return text.encode("utf-8", "replace").decode(), seconds


def ask(
    todo: Sequence[tuple[judge.Pair, str]], out: Path, most: int,
    backend: Callable[[str], LLMBackend], *, check_model: bool = True, log: Log = print,
    stamp: mistakes.Stamp = dict,
) -> int:  # fmt: skip
    """Each pair put to each judge that has not answered on it, in a drawn order. Returns how many
    are left: a call that fails is not kept, and is made at the next start."""
    jobs = [(p, text, m) for p, text in todo for m in JUDGES]
    if len(jobs) > most:
        raise ValueError(f"{len(jobs)} readings are more than the {most} that are approved")
    kept = {(r["request"], r["key"], r["control"], r["model"]) for r in _lines(out)}
    left = [j for j in jobs if (j[0].request, j[0].key, j[0].control, j[2]) not in kept]
    random.Random("the order of the judges").shuffle(left)
    t0, done, failed, stopped = time.monotonic(), 0, 0, False
    log(f"{len(jobs) - len(left)} kept already, {len(left)} to make")

    def one(job: tuple[judge.Pair, str, str]) -> tuple[Any, dict | Exception]:
        if stopped:
            return job, UsageLimitReached("stopped")
        try:
            model, began = backend(job[2]), time.monotonic()
            call = _Writable(model, job[2] if check_model else None, role="change-judge")
            got = judge.judge(call, job[1])
            if any(a["reply"].startswith(f"[{CALL_FAILED}") for a in got["attempts"]):
                raise ModelCallError(got["attempts"][-1]["reply"][:200])
            return job, {**got, "seconds": round(time.monotonic() - began, 1),
                         "usage": list(getattr(model, "usage", []))}  # fmt: skip
        except Exception as e:  # raised below, once the calls not yet made are called off
            return job, e

    out.parent.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(AT_ONCE) as pool, out.open("a") as kept_in:
        for (p, _, m), got in pool.map(one, left):
            if isinstance(got, UsageLimitReached):
                stopped, failed = True, failed + 1
                continue
            if isinstance(got, Exception) and not isinstance(got, ModelCallError):
                stopped = True
                pool.shutdown(wait=True, cancel_futures=True)
                raise got
            done += 1
            if isinstance(got, Exception):
                failed, said = failed + 1, f"FAILED {got}"
            else:
                said = judge.fate(got, p)
                row = {"request": p.request, "key": p.key, "model": m, "control": p.control,
                       "stands_for": p.stands_for, "side": p.side, "fate": said, **got}  # fmt: skip
                kept_in.write(json.dumps(stamp(row), ensure_ascii=False) + "\n")
                kept_in.flush()
            took = time.monotonic() - t0
            log(
                f"{done}/{len(left)}, about {took / done * (len(left) - done):.0f}s left  "
                f"{m} on {p.request} {p.key}{' (control)' if p.control else ''}: {said}"
            )
    if stopped:
        log("stopped at the usage ceiling; run again to go on")
    return failed


# ── The report ───────────────────────────────────────────────────────


def agreement(readings: Iterable[Mapping[str, Any]]) -> dict[str, Any]:
    """S5: how often two judges say the same of one pair, and each one's rate on controls."""
    by: dict[tuple, dict[str, str]] = {}
    for r in readings:
        by.setdefault((r["request"], r["key"], r["control"]), {})[r["model"]] = r["fate"]
    real = [list(x.values()) for (_, _, control), x in by.items() if not control]
    both = [x for x in real if len(x) == len(JUDGES)]
    out: dict[str, Any] = {"pairs": len(both), "agree": sum(len(set(x)) == 1 for x in both)}
    for m in JUDGES:
        said = [x[m] for (_, _, control), x in by.items() if control and m in x]
        out[m] = {"controls": len(said), "objected to one": said.count(judge.CONTROL_OBJECTED),
                  "of the pairs": dict(Counter(x[m] for (_, _, c), x in by.items()
                                               if not c and m in x))}  # fmt: skip
    return out


def results(changes: Sequence[Change], at: Path, said_in: Path, cap: int) -> dict[str, Any]:
    readings = _lines(said_in)
    found = {}
    for c in changes:
        said: dict[int, list[str]] = {}
        for r in readings:
            if r["request"] == c.name and not r["control"]:
                for i in r["stands_for"]:
                    said.setdefault(i, []).append(r["fate"])
        if short := [i for i, x in said.items() if len(x) != len(JUDGES)]:
            raise ValueError(f"{c.name}: not every judge has answered for alterations {short}")
        rows = kept_rows(c, at, cap)
        found[c.name] = mistakes.shares(rows, said, c.held.checks)
    proved = {c.name: p for c in changes if (p := _lines(at / c.name / "proofs.jsonl"))}
    return {"proofs": proved, "by request": found, "over requests": mistakes.over_requests(found),
            "judges": agreement(readings)}  # fmt: skip


def as_text(got: Mapping[str, Any], title: str) -> str:
    def pct(x: float | None) -> str:
        return "none" if x is None else f"{100 * x:.0f}%"

    names = {
        "S1": "nothing stops it", "S2": "the contracts do not stop it",
        "S3": "an acceptance check stops it, and no contract",
        "S3 by the request": "… a check that comes from the request",
        "S3 by the decision": "… a check that comes from a decision",
        "S4": "harmful, of the differences that broke no check",
    }  # fmt: skip
    out = [
        f"# {title}\n",
        "| Request | Run | Changed something, silently | Harmful to both "
        "judges | to either | Nothing stops it | Contracts do not |",
        "|---|---|---|---|---|---|---|",
    ]
    for n, f in got["by request"].items():
        out.append(
            f"| {n} | {f['tried']} | {sum(f['judged'].values())} | {f['both']['harmful']} | "
            f"{f['either']['harmful']} | {pct(f['both']['S1'])} | {pct(f['both']['S2'])} |"
        )
    out += ["\nEach request counted once:\n", "| | Of mistakes harmful to both | to either |",
            "|---|---|---|"]  # fmt: skip
    over = got["over requests"]
    for k, says in names.items():
        a, b = (over[x][k] for x in ("both", "either"))
        out.append(f"| {k.split()[0]}: {says} | {pct(a['mean'])} ({a['requests']} requests) | "
                   f"{pct(b['mean'])} ({b['requests']}) |")  # fmt: skip
    j = got["judges"]
    out.append(f"\nThe judges agree on {j['agree']} of {j['pairs']} pairs.")
    for m in JUDGES:
        x = j[m]
        out.append(f"{m}: objected to one version of {x['objected to one']} of "
                   f"{x['controls']} controls; of the pairs, {x['of the pairs']}.")  # fmt: skip
    if rows := [r for rs in got["proofs"].values() for r in rs]:
        out.append(f"\nApart from all this: of {len(rows)} altered bodies drawn from those with a "
                   f"proof, the proof made for the right body refuses "
                   f"{sum(r['refused'] for r in rows)}.")  # fmt: skip
    return "\n".join(out) + "\n"


# ── From the command line ────────────────────────────────────────────


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("which", choices=("pilot", "practice"))
    parser.add_argument("step", choices=("alter", "judge", "prove", "report"))
    parser.add_argument("--cap", type=int, default=mistakes.CAP)
    parser.add_argument("--run", default="1", help="which practice run of the prompt")
    parser.add_argument("--dry", action="store_true", help="make the pages and ask nobody")
    args = parser.parse_args(argv)
    lower_priority(background=False)
    t0 = time.monotonic()

    def log(text: str) -> None:
        print(f"[{time.monotonic() - t0:6.0f}s] {text}", file=sys.stderr, flush=True)

    if args.which == "pilot":
        return _steps(args, of_the_trial(), PILOT, PILOT, log)
    with practice.installed():
        at = PILOT / "practice"
        return _steps(args, of_the_practice(), at, at / "runs" / args.run, log)


def _steps(args: Any, changes: Sequence[Change], at: Path, said: Path, log: Log) -> int:
    log(f"{len(changes)} changes read")
    if args.step == "alter":
        alter(changes, at, BUILT, args.cap, log)
        return 0
    if args.step == "prove":
        for c in changes:
            mistakes.proofs(c.held, c.name, kept_rows(c, at, args.cap),
                            at / c.name / "proofs.jsonl", BUILT / c.name / "proof",
                            lambda s, n=c.name: log(f"{n}: {s}"))  # fmt: skip
        return 0
    if args.step == "report":
        got = results(changes, at, said / "readings.jsonl", args.cap)
        trial._write(said / "report.json", json.dumps(got, indent=1) + "\n")
        trial._write(said / "report.md", as_text(got, f"The {args.which}: exploratory"))
        return 0
    todo = [x for c in changes for x in pairs(c, at, args.cap)]
    prompt = judge.PROMPT.read_text()
    log(f"{len(todo)} pairs, {sum(p.control for p, _ in todo)} of them controls, "
        f"{len(todo) * len(JUDGES)} readings; the prompt is {sha256(prompt)[:12]}")  # fmt: skip
    if args.dry:
        return 0
    trial.once(said / "prompt.json", lambda: {"sha256": sha256(prompt), "text": prompt})
    windows: dict = {}

    def backend(model: str) -> LLMBackend:
        return ClaudeCLIBackend(model=model, windows=windows, timeout=600)

    out = said / "readings.jsonl"
    elsewhere = sum(len(_lines(p)) for p in PILOT.glob("**/readings.jsonl") if p != out)
    return bool(ask(todo, out, MOST_PILOT - elsewhere, backend, log=log))


if __name__ == "__main__":
    raise SystemExit(main())
