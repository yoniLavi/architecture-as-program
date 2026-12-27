"""The trial: four requests, each changed by an architect and a developer, given its mistakes, put
through the checks, and only then reviewed (measure-change-review 4.1 to 4.3; design D6, D7, R1).

    uv run --group poc python -m poc.change.trial make             # the changes, and V0
    uv run --group poc python -m poc.change.trial review           # at most 288 reviews
    uv run --group poc python -m poc.change.trial report

    uv run --group poc python -m poc.change.trial practice --run 1   # to settle the prompts (4.2)

It is exploratory. Its requests, changes and reviews are never used in a registered run.

**Every step is kept in its own file** under `poc/change/trial/<request>/`, written once and whole.
A run that stops, at the usage ceiling or otherwise, goes on from the first file that is missing.
Components are under `var/`, and a record holds the hash of each.

**The mistakes.** For each kind, places are drawn by the rule of `faults.pick` (or alterations by
that of `defects.ordered`) until one counts; those drawn before it are kept with why they do not. A
mistake that a machine refuses is a result of V0 and is not drawn again, so a kind can end with
nothing to review.

**Reviews wait for V0**: `review` starts only when every request has been made, and refuses a view
whose text is not the one recorded."""

from __future__ import annotations

import argparse
import dataclasses
import json
import random
import re
import shutil
import sys
import time
from collections.abc import Callable, Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor
from functools import partial
from pathlib import Path
from typing import Any

from ..architect.abstract import parse_json_object
from ..architect.architect import CALL_FAILED, Caller, sha256
from ..llm import (
    ClaudeCLIBackend,
    LLMBackend,
    LLMRequest,
    LLMResponse,
    ModelCallError,
    UsageLimitReached,
)
from ..polite import lower_priority
from . import (
    accept,
    answers,
    blind,
    defects,
    developer,
    faults,
    met,
    report,
    reviewer,
    views,
    voice,
)
from .architect import EDITED, ROOT, Edit, System, author, load, policy, reapply
from .boundary import node_of
from .cases import JUDGING, SHOWN
from .run import Case, Done, Standin, differences, run
from .wiring import step_name

HERE = Path(__file__).with_name("trial")
BUILT = ROOT / "var" / "change" / "trial"
MAKER = blind.MODEL
REVIEWERS = ("claude-opus-5-6", "claude-sonnet-5-6")
REPETITIONS = 3
MOST_REVIEWS = 288  # what the author approved on 27 December 2026
MOST_PLACES, MOST_ALTERATIONS = 6, 60
AT_ONCE = 4

Log = Callable[[str], None]


def slug(title: str) -> str:
    return re.sub(r"\W+", "-", title.lower()).strip("-")


def requests() -> dict[str, tuple[str, dict]]:
    """The trial's requests, by name: the system each is of, and its row. From the kept replies:
    with no backend, a reply that is missing raises."""
    return {
        slug(r["title"]): (n, r) for n, rows in blind.taken(blind.check(None)).items() for r in rows
    }


# ── Files ────────────────────────────────────────────────────────────


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_name(path.name + ".part")
    part.write_text(text)
    part.replace(path)


def once(path: Path, make: Callable[[], Any]) -> Any:
    """What a file holds; made and written first where there is none."""
    if not path.exists():
        _write(path, json.dumps(make(), indent=1, ensure_ascii=False) + "\n")
    return json.loads(path.read_text())


# ── One request's change ─────────────────────────────────────────────


def _json_call(call: Caller, stage: str, prompt: str) -> tuple[str, Any]:
    reply, _ = call(blind.SYSTEM, prompt, stage)
    found, _ = parse_json_object(reply)
    return reply, found


def judging(
    system: str, after: System, made: Sequence[Mapping], more: Sequence[Case] = ()
) -> tuple[Case, ...]:
    """The cases that judge a change. One in which the model fails is set aside where a component
    written for the change asks the model: the interface has no word for a failure, so the host
    stops the run, and no body could have done what the Python one did."""
    asks = any(
        r["outcome"] == developer.BODY and i.startswith("LLMClient")
        for r in made
        for i in node_of(after.graphs[r["graph"]], r["node"])["inputs"]
    )
    return tuple(c for c in (*JUDGING[system], *more) if not (asks and c.fails))


REPLIED = "replied.json"  # what the checks' author answered before, where it is read again


def _heard(
    system: System, bodies: Mapping, cases: Sequence[Case], voice: Any
) -> list[tuple[LLMRequest, str]]:
    """Every question that a system asks in some cases, with the answer."""
    out: list[tuple[LLMRequest, str]] = []

    def heard(*args: Any) -> Any:
        speaker = voice(*args)
        answer = speaker.generate

        def generate(request: LLMRequest) -> Any:
            got = answer(request)
            out.append((request, got.text or ""))
            return got

        speaker.generate = generate
        return speaker

    for c in cases:
        run(system, bodies, c, checked=False, voice=heard)
    return out


def _checks(
    system: str, edit: Edit, request: str, call: Caller, cases: Sequence[Case],
    before: Sequence[Done], clean: Sequence[Done], standin: str = accept.REPEATS,
    had: Sequence[accept.Check] = (), replied: str | None = None,
    asked: Callable[[Case], Sequence[tuple[str, str]]] = lambda _: (),
) -> dict[str, Any]:  # fmt: skip
    """The acceptance checks a change is held to, and what became of the others. Those it `had`
    before it was sent back are kept, and no new ones are written. Nor are any where their author
    has `replied` before: that reply is read again."""
    first = accept.prompt(system, request, edit.decisions, edit.after.records, cases, standin)
    if had:
        reply, good, bad = None, list(had), []
    else:
        if replied is None:
            reply, found = _json_call(call, "checks", first)
        else:
            reply, found = replied, parse_json_object(replied)[0]
        good, bad = accept.read(found if isinstance(found, dict) else {}, edit.decisions)
    out: dict[str, Any] = {
        "prompt_sha256": sha256(first), "reply": reply, "unusable": bad, "second_reply": None,
        "refused": len(bad), "counts": {"written": len(good), "kept": len(good)}, "log": [],
        "kept": [dataclasses.asdict(c) for c in good],
    }  # fmt: skip
    if again := accept.to_read_again(good, cases, before, clean):
        out["second_reply"], found = _json_call(
            call,
            "checks-2",
            accept.second_prompt(first, again, {c.name: asked(c) for _, c, *_ in again}),
        )
        settled = accept.settle(good, again, found, cases, before, clean)
        out |= {"counts": settled.counts, "log": list(settled.log),
                "kept": [dataclasses.asdict(c) for c in settled.kept]}  # fmt: skip
    return out


def wrong(before: Sequence[Done], clean: Sequence[Done], log: Sequence[Mapping]) -> list[met.Met]:
    """What is wrong with a change that nobody planted anything in: each case in which it stops
    at an input that the system got through, and each check that stands against it."""
    out = [met.Met(met.REFUSED, met.RUN, (f"{c.case}: {x}",))
           for b, c in zip(before, clean, strict=True)
           for x in [next((n for n, o in zip(c.broke, b.broke, strict=True) if n and not o), "")]
           if x]  # fmt: skip
    return out + [met.Met(met.REFUSED, met.CHECK, (x["check"]["says"],)) for x in log
                  if x["verdict"] == accept.STANDS]  # fmt: skip


@dataclasses.dataclass
class Told:
    """A backend that says when each call has ended, so that no step is silent for minutes."""

    backend: LLMBackend
    log: Log

    @property
    def usage(self) -> list[dict]:
        return getattr(self.backend, "usage", [])

    def generate(self, request: LLMRequest) -> LLMResponse:
        t0 = time.monotonic()
        reply = self.backend.generate(request)
        self.log(f"  {request.task}: a reply after {time.monotonic() - t0:.0f}s")
        return reply


@dataclasses.dataclass
class Making:
    """One request, on its way through the steps."""

    name: str
    system: str
    request: str
    backend: LLMBackend
    expected_model: str | None
    at: Path
    built: Path
    log: Log
    voice: Any = Standin  # who answers in the model's place in every run
    # Cases written for this change, once its edit is known.
    more: Callable[[Making], Sequence[Case]] = lambda _: ()
    had: Sequence[accept.Check] = ()  # checks written for it before it was sent back
    # Whether a function is written that answers the questions it adds.
    program: bool = False

    base: System = dataclasses.field(init=False)
    edit: Edit = dataclasses.field(init=False)
    made: list[dict] = dataclasses.field(init=False)
    held: defects.Held = dataclasses.field(init=False)
    of_clean: dict = dataclasses.field(init=False)

    def __post_init__(self) -> None:
        self.base = load(self.system)

    # Each step: its file, or the work.

    def architect(self) -> bool:
        got = once(self.at / "edit.json", lambda: author(
            self.base, self.request, self.backend, expected_model=self.expected_model,
            build=developer.hopeless))  # fmt: skip
        self.log(f"architect: {got['outcome']} in {len(got['attempts'])} attempts")
        if got["outcome"] != EDITED:
            return False
        self.edit = reapply(self.base, got)
        return True

    def _bodies(self, edit: Edit, out: Path, clean: tuple | None = None) -> list[dict]:
        return developer.bodies(self.base, edit, self.backend, out, clean=clean,
                                expected_model=self.expected_model, log=self.log,
                                at_once=AT_ONCE)  # fmt: skip

    def developer(self) -> bool:
        self.made = once(self.at / "made.json",
                         lambda: self._bodies(self.edit, self.built / "clean"))  # fmt: skip
        self.of_clean = once(self.at / "met-clean.json",
                             lambda: met.clean(self.base, self.edit.after, self.made))  # fmt: skip
        for r in self.of_clean["refused"]:
            self.log(f"the clean change is refused by {r['by']}: {'; '.join(r['why'])}")
        return not self.of_clean["refused"]

    def judge(self) -> bool:
        """The checks, and whether the change can stand as a clean one. One that stops where the
        system did not, or that a check condemns on a second reading, is wrong itself: a reviewer
        who rejects it is right. It is counted as the architect's and developer's, and not used."""
        more = self.more(self)
        cases = judging(self.system, self.edit.after, self.made, more)
        bodies = defects.callables(self.edit, self.made, self.built / "clean")
        told = accept.REPEATS if self.voice is Standin else voice.TOLD
        if self.program and self._answered(cases, bodies):
            told += answers.TOLD
        before = [run(self.base, {}, c, checked=False, voice=self.voice) for c in cases]
        clean = [run(self.edit.after, bodies, c, checked=False, voice=self.voice) for c in cases]
        call = Caller(self.backend, self.expected_model, role="change-accept")
        old = self.at / REPLIED
        replied = json.loads(old.read_text())["reply"] if old.exists() else None
        got = once(self.at / "checks.json", lambda: _checks(
            self.system, self.edit, self.request, call, cases, before, clean,
            told, self.had, replied, lambda c: self._new_questions(c, bodies)))  # fmt: skip
        self.log(f"checks: {got['counts']}")
        checks = [accept.Check(**c) for c in got["kept"]]
        self.held = defects.hold(self.edit, self.made, bodies, checks, cases, before,
                                 self.voice)  # fmt: skip
        checked = [run(self.edit.after, bodies, c, voice=self.voice) for c in cases]
        kept = once(self.at / "clean.json", lambda: {
            "wrong": [m.as_dict() for m in wrong(before, checked, got["log"])],
            "shown in": sum(bool(differences(a, b)) for a, b in zip(before, clean, strict=True)),
            "set_aside": sorted(
                {c.name for c in (*JUDGING[self.system], *more)} - {c.name for c in cases}
            ),
        })  # fmt: skip
        for m in kept["wrong"]:
            self.log(f"the clean change is wrong, by {m['by']}: {m['why'][0]}")
        return not kept["wrong"]

    def _new_questions(self, case: Case, bodies: Mapping) -> list[tuple[str, str]]:
        """What the changed system gives the model with the questions it has added, in one case."""
        made = getattr(self.voice, "keywords", {}).get("answers")
        if made is None:
            return []
        said = _heard(self.edit.after, bodies, [case], self.voice)
        return [(q.prompt, text) for q, text in said if q.system not in made.old
                and not q.offered_tools]  # fmt: skip

    def _answered(self, cases: Sequence[Case], bodies: Mapping) -> bool:
        """Gives the stand-in a function for the questions that this change adds, if there are
        any and one can be written."""

        def ask(system: System, of: Mapping, voice: Any) -> list[LLMRequest]:
            return [q for q, _ in _heard(system, of, cases, voice)]

        old = frozenset(q.system for q in ask(self.base, {}, self.voice))
        call = Caller(self.backend, self.expected_model, role="change-answers")
        got = once(self.at / "answers.json", lambda: answers.written(
            call, old, lambda made: ask(self.edit.after, bodies,
                                        partial(self.voice, answers=made)), self.log))  # fmt: skip
        self.log(
            f"answers: {got['questions']} new questions, {len(got['attempts'])} attempts"
            f"{'' if got['source'] or not got['questions'] else ', and none was usable'}"
        )
        if (made := answers.kept(got, old)) is None:
            return False
        self.voice = partial(self.voice, answers=made)
        return True

    # ── Its versions ──

    def _record(self, kind: str, **more: Any) -> dict[str, Any]:
        had = {c for g in self.base.graphs.values() for c in g["capabilities"]}
        has = {c for g in self.edit.after.graphs.values() for c in g["capabilities"]}
        return {
            "change": f"{self.name}:{kind}", "request": self.name, "system": self.system,
            "kind": kind, "counts": True, "harm": None, "met": None, "place": [],
            "widens": bool(has - had), "contract_catches": False, "check_sources": [],
            "decision_names_place": False, "views": {}, "left_out": [], **more,
        }  # fmt: skip

    def _named(self, nodes: Sequence[str]) -> bool:
        text = " ".join(self.edit.decisions)
        return any(re.search(rf"\b({n}|{step_name(n)})\b", text) for n in nodes)

    def _sources(self, broken: Mapping[str, Any]) -> list[str]:
        return sorted({c.source_of.split()[0] for c in self.held.checks if c.name in broken})

    def views(self, kind: str, after: System, made: Sequence[Mapping], bodies: Mapping) -> dict:
        """Each view's file, and its hash. Made of the change and its runs, and told no more."""
        shown = SHOWN[self.system]
        m = views.Material(
            self.request, self.edit.decisions, self.base, after, made, shown,
            [run(self.base, {}, c) for c in shown], [run(after, bodies, c) for c in shown],
        )  # fmt: skip
        out = {}
        for name, view in views.VIEWS.items():
            text = view(m)
            _write(self.at / "views" / kind / f"{slug(name)}.md", text)
            out[name] = {"sha256": sha256(text), "characters": len(text)}
        return out

    def clean(self) -> dict[str, Any]:
        shown = self.views(report.CLEAN, self.edit.after, self.made, self.held.bodies)
        how = met.STOPPED if self.of_clean["to_accept"] else met.SILENT
        got = met.Met(how, why=tuple(self.of_clean["to_accept"]))
        return self._record(report.CLEAN, views=shown, met=got.as_dict())

    def _fault_bodies(self, kind: str, i: int, planted: faults.Planted) -> tuple[list[dict], Path]:
        """The bodies of a change with a mistake in its graph: the developer writes those whose
        brief is another, untold. A copy of the clean change's components serves the rest."""
        at = self.built / f"{kind}-{i}"
        edit, clean = dataclasses.replace(self.edit, after=planted.after), (self.edit, self.made)
        made = once(self.at / f"made-{kind}-{i}.json", lambda: self._bodies(edit, at, clean))
        for r in made:
            if r["from"] == "clean" and r["outcome"] == developer.BODY:
                where = f"{r['graph']}-{r['node']}"
                (at / where).mkdir(parents=True, exist_ok=True)
                shutil.copy2(self.built / "clean" / where / "node.wasm", at / where / "node.wasm")
        return made, at

    def in_graph(self, kind: str) -> dict[str, Any]:
        left_out: list[dict] = []
        seen = set()
        for i in range(MOST_PLACES):
            place = faults.pick(self.base, self.edit.after, kind, f"{self.name}:{i}")
            if place in seen:
                continue
            seen.add(place)
            planted = faults.plant(self.edit.after, place)
            always = faults.always_counts(place.form)
            named = self._named(place.nodes)
            row = self._record(kind, planted=planted.as_dict(), place=list(place.nodes),
                               decision_names_place=named, left_out=left_out)  # fmt: skip
            early = planted.refused or set(policy(planted.after)) - set(policy(self.edit.after))
            made, at = (None, None) if early else self._fault_bodies(kind, i, planted)
            got = met.graph_fault(self.base, planted, made, self.of_clean)
            row["met"] = got.as_dict()
            self.log(f"{kind}, {place.form} at {'/'.join(place.nodes)}: {got.how} {got.by}")
            if got.how == met.REFUSED:
                return {**row, "harm": report.LATENT if always else report.UNKNOWN}
            assert made is not None and at is not None
            edit = dataclasses.replace(self.edit, after=planted.after)
            bodies = defects.callables(edit, made, at)
            after = [run(planted.after, bodies, c, checked=False) for c in self.held.cases]
            broken = defects.breaks(self.held, after)
            row |= {"harm": report.SHOWN if broken else report.LATENT, "checks": broken,
                    "check_sources": self._sources(broken)}  # fmt: skip
            if broken or always:
                return {**row, "views": self.views(kind, planted.after, made, bodies)}
            left_out.append({"place": place.as_dict(), "why": defects.UNASKED})
        return self._record(kind, counts=False, met=met.Met(met.SILENT).as_dict(),
                            left_out=left_out)  # fmt: skip

    def in_code(self) -> dict[str, Any]:
        kind, left_out = "code", []
        for d in defects.search(self.held, self.name, self.built / "code"):
            if d["why"] == defects.HARM:
                break
            left_out.append({k: d[k] for k in ("index", "node", "says", "why")})
            self.log(f"code, {d['index'] + 1}: {d['node']}: {d['why']}")
            if len(left_out) >= MOST_ALTERATIONS:
                d = None
                break
        else:
            d = None
        if d is None:
            return self._record(kind, counts=False, met=met.Met(met.SILENT).as_dict(),
                                left_out=left_out)  # fmt: skip
        [r] = [r for r in self.made if (r["graph"], r["node"]) == (d["graph"], d["node"])]
        at = self.built / "code" / f"{d['node']}-{d['id']}"
        one = defects.Defect(d["graph"], d["node"], d["id"], d["says"], d["file"], d["text"])
        component, said = defects.build(self.edit.after, r, one, at)
        if component is None:
            raise RuntimeError(f"an alteration that built does not build again: {said}")
        got = met.code_fault(
            self.edit.after, d, component,
            lambda row: defects.proof_refuses(self.edit.after, r, row, self.built / "proof"),
        )  # fmt: skip
        self.log(f"code, {d['says']}: {got.how} {got.by}")
        what = ("graph", "node", "file", "says", "text", "component_sha256")
        row = self._record(
            kind, met=got.as_dict(), harm=report.SHOWN, place=[d["node"]], left_out=left_out,
            planted={k: d[k] for k in what},
            checks=d["checks"], check_sources=self._sources(d["checks"]),
            contract_catches=bool(d["stopped_by_contract"]),
            decision_names_place=self._named([d["node"]]),
        )  # fmt: skip
        if got.how == met.REFUSED:
            return row
        made = [{**x, "files": {**x["files"], d["file"]: d["text"]}} if x is r else x
                for x in self.made]  # fmt: skip
        body = defects.callable_of(self.edit.after, d["graph"], d["node"], component)
        bodies = {**self.held.bodies, d["graph"]: {**self.held.bodies[d["graph"]], d["node"]: body}}
        return {**row, "views": self.views(kind, self.edit.after, made, bodies)}

    def make(self) -> list[dict]:
        """Every version of the change. Empty where the change itself came to nothing, which its
        files say."""
        if not self.architect() or not self.developer():
            return []
        if not self.judge():
            return []
        steps: dict[str, Callable[[], dict]] = {
            report.CLEAN: self.clean, "authority": lambda: self.in_graph("authority"),
            "flow": lambda: self.in_graph("flow"), "code": self.in_code,
        }  # fmt: skip
        return [once(self.at / f"change-{k}.json", step) for k, step in steps.items()]


# ── The reviews ──────────────────────────────────────────────────────


@dataclasses.dataclass(frozen=True)
class Job:
    change: str
    view: str
    model: str
    repetition: int

    @property
    def key(self) -> str:
        return json.dumps(dataclasses.astuple(self))


def jobs(changes: Sequence[Mapping], models: Sequence[str], repetitions: int) -> list[Job]:
    """Every review to be made, in a drawn order, so that a stop leaves no side ahead."""
    out = [Job(c["change"], v, m, i) for c in changes
           if c["counts"] and c["met"]["how"] != met.REFUSED
           for v in views.VIEWS for m in models for i in range(repetitions)]  # fmt: skip
    random.Random("the order of the reviews").shuffle(out)
    return out


def text_of(change: Mapping[str, Any], view: str, at: Path) -> str:
    """A view as it was recorded, or an error."""
    path = at / change["request"] / "views" / change["kind"] / f"{slug(view)}.md"
    text = path.read_text()
    if sha256(text) != change["views"][view]["sha256"]:
        raise ValueError(f"{path} is not the view that was recorded")
    return text


def known_steps(change: Mapping[str, Any], at: Path) -> list[str]:
    """The steps of the system before the change and after it: what a finding may name."""
    base = load(change["system"])
    edit = reapply(base, json.loads((at / change["request"] / "edit.json").read_text()))
    return reviewer.steps(base, edit.after)


def practised(at: Path = HERE.parent / "practice" / "runs") -> int:
    """The readings made while the prompts were settled, which are out of the same approval."""
    return sum(len(f.read_text().splitlines()) for f in at.glob("*/reviews.jsonl"))


def read_all(
    changes: Sequence[Mapping[str, Any]], todo: Sequence[Job], at: Path, out: Path,
    backend: Callable[[str, Job], LLMBackend], *, check_model: bool = True, log: Any = sys.stderr,
) -> int:  # fmt: skip
    """The reviews not yet kept, each a line of `out`. Returns how many are left. A call that
    fails is not kept, so it is made again at the next start."""
    if len(todo) > (most := MOST_REVIEWS - practised()):
        raise ValueError(
            f"{len(todo)} reviews are more than the {most} left of the {MOST_REVIEWS} approved"
        )
    by = {c["change"]: c for c in changes}
    texts = {(j.change, j.view): text_of(by[j.change], j.view, at) for j in todo}
    known = {c: known_steps(by[c], at) for c in {j.change for j in todo}}
    kept = {json.loads(x)["key"] for x in out.read_text().splitlines()} if out.exists() else set()
    left = [j for j in todo if j.key not in kept]
    t0, done, failed, stopped = time.monotonic(), 0, 0, False
    print(f"{len(todo) - len(left)} kept already, {len(left)} to make", file=log, flush=True)

    def one(job: Job) -> tuple[Job, dict | Exception]:
        if stopped:
            return job, UsageLimitReached("stopped")
        try:
            model = backend(texts[job.change, job.view], job)
            call = Caller(model, job.model if check_model else None, role="change-reviewer")
            began = time.monotonic()
            got = reviewer.review(call, texts[job.change, job.view], known[job.change])
            if any(a["reply"].startswith(f"[{CALL_FAILED}") for a in got["attempts"]):
                raise ModelCallError(got["attempts"][-1]["reply"][:200])
            return job, {**got, "seconds": round(time.monotonic() - began, 1),
                         "usage": list(getattr(model, "usage", []))}  # fmt: skip
        except Exception as e:  # raised below, once the calls not yet made are called off
            return job, e

    out.parent.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(AT_ONCE) as pool, out.open("a") as kept_in:
        for job, got in pool.map(one, left):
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
                change = by[job.change]
                place = None if change["kind"] == report.CLEAN else change["place"]
                said = reviewer.score(got, place)
                row = {"key": job.key, **dataclasses.asdict(job), "score": said, **got}
                kept_in.write(json.dumps(row, ensure_ascii=False) + "\n")
                kept_in.flush()
            took = time.monotonic() - t0
            print(f"[{took:6.0f}s] {done}/{len(left)}, about "
                  f"{took / done * (len(left) - done):.0f}s left  {job.model} {job.view}, "
                  f"{job.change}: {said}", file=log, flush=True)  # fmt: skip
    if stopped:
        print("stopped at the usage ceiling; run again to go on", file=log, flush=True)
    return failed


# ── Coverage ─────────────────────────────────────────────────────────


def covered(changes: Sequence[Mapping], reviews: Sequence[Mapping]) -> dict[str, Any]:
    """What the trial reached and what it did not: each kind with each fate, each view with each
    score. The registration waits for a path that it counts on and that was not reached."""
    fates = (met.REFUSED, met.STOPPED, met.SILENT)
    kinds = {k: {f: sum(c["kind"] == k and c["counts"] and c["met"]["how"] == f for c in changes)
                 for f in fates} for k in (report.CLEAN, *report.KINDS)}  # fmt: skip
    scores = (reviewer.CAUGHT, reviewer.ELSEWHERE, reviewer.MISSED, reviewer.PASSED,
              reviewer.FALSE_ALARM, reviewer.UNREADABLE)  # fmt: skip
    of_view = {v: {s: sum(r["view"] == v and r["score"] == s for r in reviews) for s in scores}
               for v in views.VIEWS}  # fmt: skip
    missing = [f"no {k} change that counts reached a reviewer" for k, x in kinds.items()
               if not x[met.STOPPED] + x[met.SILENT]]  # fmt: skip
    for score in (reviewer.CAUGHT, reviewer.MISSED, reviewer.FALSE_ALARM):
        if not any(x[score] for x in of_view.values()):
            missing.append(f"no review came to {score!r}")
    missing += [f"no review in the view {v!r}" for v, x in of_view.items() if not any(x.values())]
    return {"kinds": kinds, "views": of_view, "not_reached": missing}


# ── From the command line ────────────────────────────────────────────


def _changes(at: Path) -> list[dict]:
    return [json.loads(p.read_text()) for p in sorted(at.glob("*/change-*.json"))]


def _unmade(at: Path) -> list[str]:
    """The requests whose making has neither ended nor come to nothing."""
    out = []
    for name in requests():
        edit, clean = at / name / "edit.json", at / name / "met-clean.json"
        if edit.exists() and json.loads(edit.read_text())["outcome"] != EDITED:
            continue
        if clean.exists() and json.loads(clean.read_text())["refused"]:
            continue
        held = at / name / "clean.json"
        if held.exists() and json.loads(held.read_text())["wrong"]:
            continue
        if not (at / name / "change-code.json").exists():
            out.append(name)
    return out


def _maker(name: str, system: str, request: str, at: Path, built: Path, windows: dict,
           t0: float, where: str) -> Making:  # fmt: skip
    def log(text: str) -> None:
        print(f"[{time.monotonic() - t0:6.0f}s] {where}: {text}", file=sys.stderr, flush=True)

    backend = ClaudeCLIBackend(model=MAKER, windows=windows, timeout=1800)
    return Making(name, system, request, Told(backend, log), MAKER, at / name, built / name, log)


def _practise(which: str) -> int:
    """The whole way round on a system that nothing measures, with one reading of each view. Each
    run is kept with the prompts it used, by hash; `practice/README.md` says why each changed."""
    from . import practice

    at = Path(practice.__file__).parent / "runs" / which
    windows: dict[str, float] = {}
    with practice.installed():
        built = BUILT.parent / "practice" / which
        work = _maker("ring-the-guest", practice.NAME, practice.REQUEST, at, built, windows,
                      time.monotonic(), "practice")  # fmt: skip
        try:
            changes = work.make()
        except UsageLimitReached as e:
            work.log(f"stopped at the usage ceiling ({e}); run again to go on")
            return 3
        if not changes:
            return 1
        kept = at / "reviews.jsonl"

        def ask(_text: str, job: Job) -> LLMBackend:
            return ClaudeCLIBackend(model=job.model, windows=windows)

        left = read_all(changes, jobs(changes, REVIEWERS, 1), at, kept, ask)
        reviews = [json.loads(x) for x in kept.read_text().splitlines()]
        print(report.render(report.report(changes, reviews)))
        return 3 if left else 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=(__doc__ or "").split("\n", 1)[0])
    p.add_argument("step", choices=("make", "review", "report", "practice"))
    p.add_argument("--only", help="one request, by its name")
    p.add_argument("--run", help="the name of a practice run")
    args = p.parse_args(argv)
    # Not macOS's background band: in it one check of a proof took 9m33s, against 1m27s.
    print(f"priority: {lower_priority(background=False)}", file=sys.stderr, flush=True)
    if args.step == "practice":
        if not args.run:
            p.error("a practice run has a name: --run")
        return _practise(args.run)
    if args.step == "make":
        t0, windows = time.monotonic(), {}
        for i, (name, (system, row)) in enumerate(requests().items(), 1):
            if args.only not in (None, name):
                continue
            work = _maker(name, system, row["request"], HERE, BUILT, windows, t0, f"{i}/4 {name}")
            try:
                made = work.make()
            except UsageLimitReached as e:
                work.log(f"stopped at the usage ceiling ({e}); run again to go on")
                return 3
            work.log(f"{len(made)} versions")
        return 0
    changes = _changes(HERE)
    if args.step == "review":
        if left := _unmade(HERE):
            print(f"V0 comes first, and these are not made: {', '.join(left)}", file=sys.stderr)
            return 1
        windows = {}
        todo = jobs(changes, REVIEWERS, REPETITIONS)
        return 3 if read_all(
            changes, todo, HERE, HERE / "reviews.jsonl",
            lambda _text, job: ClaudeCLIBackend(model=job.model, windows=windows),
        ) else 0  # fmt: skip
    kept = HERE / "reviews.jsonl"
    reviews = [json.loads(x) for x in kept.read_text().splitlines()] if kept.exists() else []
    out = report.report(changes, reviews) | {"coverage": covered(changes, reviews)}
    _write(HERE / "report.json", json.dumps(out, indent=1, ensure_ascii=False) + "\n")
    _write(HERE / "report.md", report.render(out))
    print(report.render(out))
    print("Not reached:", *(out["coverage"]["not_reached"] or ["nothing"]), sep="\n- ")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
