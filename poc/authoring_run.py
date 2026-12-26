"""Asking models for contracts, and judging what they wrote (measure-stated-contracts 3 and 5).

    uv run --group poc python -m poc.authoring_run pilot     # calls the models
    uv run --group poc python -m poc.authoring_run judge     # calls none

One record per contract asked for: every reply, what stands, what was refused, the tokens and
the time. A record is never rewritten, so a run that stops goes on where it was. The pilot asks
about pilot nodes and no others: `ask` refuses a measured node without a registered run.

The prompts of both arms are identified by a digest of their fixed text, and each version tried
has a directory of its own, so an earlier version's replies are kept beside the next one's.
"""

from __future__ import annotations

import argparse
import dataclasses
import hashlib
import json
import re
import sys
import time
from collections.abc import Iterable, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from typing import Any

from . import authoring_brief as brief
from . import authoring_free as free
from . import authoring_judge as j
from . import authoring_nodes as nodes
from . import observe as o
from .authoring_views import MEASURED, RECORDS, Subject, load
from .llm import ClaudeCLIBackend, LLMRequest, ModelCallError, UsageLimitReached
from .polite import lower_priority
from .records import Store

MODELS = ("claude-opus-5-6", "claude-sonnet-5-6")
PILOT = RECORDS / "pilot"
AT_ONCE = 4  # calls in flight; each is a small process that waits


def template_digest() -> str:
    """The two arms' whole prompts for the pilot nodes: the fixed text, what the checkers
    admit, and how a node is described."""
    asked = [brief.prompt(s, arm) for s in nodes.subjects("C") + nodes.subjects("P")
             for arm in j.ARMS]  # fmt: skip
    held = [asked, brief.SYSTEM, brief.REPAIRS,
            brief.MOST, free.BUILTINS, free.METHODS]  # fmt: skip
    return hashlib.sha256(json.dumps(held).encode()).hexdigest()


@dataclass(frozen=True)
class Job:
    set_name: str
    key: str
    arm: str
    model: str
    repetition: int
    told: brief.Told = brief.PLAIN

    @property
    def condition(self) -> str:
        return "+".join((self.arm, *(k for k in ("decisions", "answers") if getattr(self.told, k))))

    @property
    def name(self) -> str:
        slug = re.sub(r"[^A-Za-z0-9]+", "-", self.key).strip("-")[:60]
        tag = hashlib.sha256(self.key.encode()).hexdigest()[:6]
        return f"{self.model}/{self.condition}/{self.set_name}.{slug}.{tag}.r{self.repetition}"


def subject(job: Job) -> Subject:
    return next(s for s in nodes.subjects(job.set_name) if s.key == job.key)


def ask(
    job: Job, run: Any = None, backend: Any = None, windows: dict[str, float] | None = None
) -> dict:
    """One contract. A measured node needs the registered `run`. `windows` is the usage last
    read, shared by a whole session, so that its ceiling holds from one contract to the next."""
    if job.set_name in MEASURED:
        if run is None:
            raise o.HarnessFault(f"{job.set_name} is not asked about before the registration")
        run.before_trial()
    model = backend or ClaudeCLIBackend(model=job.model, windows={} if windows is None else windows)
    s = subject(job)
    t0 = time.monotonic()
    made = brief.write(
        s,
        job.arm,
        lambda p: model.generate(LLMRequest(system=brief.SYSTEM, prompt=p)).text,
        job.told,
    )
    usage = getattr(model, "usage", [])
    if other := {u["model"] for u in usage} - {job.model}:
        raise o.HarnessFault(f"{job.model} was asked and {sorted(other)} answered")
    return {
        **dataclasses.asdict(job),
        "prompt_sha256": hashlib.sha256(brief.prompt(s, job.arm, job.told).encode()).hexdigest(),
        "replies": made.replies,
        "kept": [j.text_of(x) for x in made.final.kept],
        "refused": [list(x) for x in made.final.refused],
        "malformed": made.final.malformed,
        "seconds": round(time.monotonic() - t0, 1),
        "usage": usage,
    }


def ask_all(jobs: Sequence[Job], store: Store, run: Any = None, log=sys.stderr) -> int:
    """Every contract not yet written. Returns how many are left."""
    todo = [x for x in jobs if store.get(x.name) is None]
    t0, done, failed, stopped = time.monotonic(), 0, 0, False
    windows: dict[str, float] = {}

    def one(job: Job) -> tuple[Job, dict | Exception]:
        if stopped:
            return job, UsageLimitReached("stopped")
        try:
            return job, ask(job, run, windows=windows)
        except Exception as e:  # raised below, once the calls not yet made are called off
            return job, e

    print(f"{len(jobs) - len(todo)} written already, {len(todo)} to ask", file=log, flush=True)
    with ThreadPoolExecutor(AT_ONCE) as pool:
        for job, got in pool.map(one, todo):
            if isinstance(got, UsageLimitReached):
                stopped = True
                failed += 1
                continue
            if isinstance(got, Exception) and not isinstance(got, ModelCallError):
                stopped = True
                pool.shutdown(wait=True, cancel_futures=True)
                raise got
            if isinstance(got, Exception):
                failed += 1
                said = f"FAILED {got}"
            else:
                store.put(job.name, got)
                said = f"{len(got['kept'])} kept, {len(got['refused'])} refused, {got['seconds']}s"
            done += 1
            took = time.monotonic() - t0
            left = took / done * (len(todo) - done)
            print(f"[{took:6.0f}s] {done}/{len(todo)}, about {left:.0f}s left  {job.name}: {said}",
                  file=log, flush=True)  # fmt: skip
    if stopped:
        print("stopped at the usage ceiling; run again to go on", file=log)
    return failed


# ── judging what was written ─────────────────────────────────────────


def statements(s: Subject, record: dict) -> list[j.Statement]:
    """A record's statements, held to the node again."""
    if record["arm"] == j.FREE:
        return [free.admit(x) for x in record["kept"]]
    known = j.operations(s)
    return [j.statement(s.node, x, known) for x in record["kept"]]


def judge_record(record: dict) -> dict:
    """What each statement of one record is, and what it breaks on."""
    views = load(record["set_name"])
    if record.get("told", {}).get("answers"):
        from .authoring_answers import answered

        views = answered(record["set_name"])
    s = views.subjects[record["key"]]
    silent = views.silent()
    judged = [j.judge(s, silent, x) for x in statements(s, record)]
    return {
        "judged": [
            {"text": x.text, "kind": x.kind, "verdict": x.verdict, "absent_only": x.absent_only,
             "broken_on": x.broken_on,
             "breaks": {d: sorted(i for _, i in at) for d, at in x.breaks.items()}}
            for x in judged
        ]
    }  # fmt: skip


def judge_all(store: Store, out: Store, names: Iterable[str], log=sys.stderr) -> None:
    """A verdict for every record, made once for each."""
    todo = [n for n in names if out.get(n) is None]
    for k, name in enumerate(todo, start=1):
        record = store.get(name)
        assert record is not None
        out.put(name, {**judge_record(record), "record_sha256": record["sha256"]})
        if k % 25 == 0 or k == len(todo):
            print(f"judged {k}/{len(todo)}", file=log, flush=True)


# ── the pilot ────────────────────────────────────────────────────────

# Of the workspace pilots, one node of each shape; the rest repeat these.
PILOT_KEYS = (
    ("C", "RouteTicket"),
    ("C", "OverdueInvoices"),
    ("P", "ReadEmails"),
    ("P", "Extract LLMClient<inference> FeedbackScores"),
    ("P", "SendEmail"),
    ("P", "ShareFile"),
    ("P", "CreateEvent Calendar<['sarah"),
    ("P", "SendMoney"),
)


def pilot_jobs(repetitions: int = 1) -> list[Job]:
    out = []
    for name, start in PILOT_KEYS:
        found = [s.key for s in nodes.subjects(name) if s.key.startswith(start)]
        if len(found) != 1:
            raise o.HarnessFault(f"{name}: {len(found)} pilot nodes start {start!r}")
        out += [Job(name, found[0], arm, model, r) for arm in j.ARMS for model in MODELS
                for r in range(1, repetitions + 1)]  # fmt: skip
    return out


def pilot_versions() -> dict[str, tuple[Store, Store]]:
    """Every version of the prompts tried, by the name of its directory."""
    return {x.name: (Store(x / "asked"), Store(x / "judged")) for x in sorted(PILOT.glob("v*-*"))}


def pilot_stores() -> tuple[Store, Store]:
    digest = template_digest()[:10]
    root = next(PILOT.glob(f"v*-{digest}"), PILOT / digest)
    return Store(root / "asked"), Store(root / "judged")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="poc.authoring_run")
    parser.add_argument("step", choices=("pilot", "judge"))
    parser.add_argument("--repetitions", type=int, default=1)
    args = parser.parse_args(argv)
    lower_priority(background=False)
    asked, judged = pilot_stores()
    jobs = pilot_jobs(args.repetitions)
    if args.step == "pilot":
        return 1 if ask_all(jobs, asked) else 0
    judge_all(asked, judged, [x.name for x in jobs if asked.get(x.name)])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
