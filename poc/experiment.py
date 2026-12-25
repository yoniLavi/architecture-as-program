"""The experiment: its guards, its steps, and its report (weave 8.0g, 8.1).

**Before the run**, `ready` refuses unless the registration:
- exists, is committed, is unedited, and is approved by the author;
- is named by an open notebook entry (the experiment closes there: `lab-notebook`);
- fixes what this tree would run (`fixed`): every tracked file under `GUARDED`, the
  cases, the bounds. So a change committed after approval is refused, whatever it is in;
- names the paths its outcomes count on, each of which the pilot reached.

**During it**, a `Run` guards every trial. It exists only behind a ready registration, and
`poc/sets.py` lets no body of B or F be compared without one. It refuses if a guarded path
differs from `HEAD`, or `HEAD` has moved since the session began. Its records name the
registration they were made under and are checked when read back (`poc/records.py`). A
`HarnessFault` stops the run with nothing recorded for its trial, so it is never charged
to a body or a model.

**The steps**, each a command, each resuming where it stopped:

    seeded     seed, observe and classify every registered set (no model)
    develop    the developer agents (calls models)
    read       the readers, once the development is complete (calls models)
    judge      build every body read, and adjudicate every report (no model)
    slack      pair the accepted bodies of each statement (no model)
    sheet      the sampled bodies and their defects, for the author to judge (no model)
    report     every outcome, from the records alone, into `dist/weave.json`

`write` writes the registration, unapproved; `check` says whether it may run.

`poc/experiment_pilot.py` takes the pilots through the same functions with stand-ins.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import re
import shutil
import subprocess
import sys
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from . import adjudicate, belief, coverage, developer_agent, reader, repo_git, seeder, sets, slack
from . import developer as dev
from . import observe as o
from . import observe_typed as t
from . import vocabulary as v
from .llm import ModelCallError, UsageLimitReached
from .polite import lower_priority
from .records import RecordRefused, Store

REGISTRATION = "poc/experiment-registration.json"
RUNS = "poc/experiment-runs"
GUARDED = ("poc", "scripts", "graphs", "proofs", "pyproject.toml", "uv.lock")
EXCEPTED = (RUNS, REGISTRATION)
EXIT_REFUSED = 2
CALIBRATION = 20


class Refused(RuntimeError):
    """A guard refused to let the run start, or go on."""


# ── what a registration fixes ────────────────────────────────────────


def tree_digest(root: Path, excepted: tuple[str, ...] = EXCEPTED) -> str:
    """Every tracked file the run could import, build, prove against or show a model."""
    h = hashlib.sha256()
    for rel in repo_git.at(root).files(GUARDED, excepted):
        path = root / rel
        data = path.read_bytes() if path.is_file() else b"(absent)"
        h.update(f"{rel}\0{hashlib.sha256(data).hexdigest()}\n".encode())
    return h.hexdigest()


def version(program: str) -> str:
    if shutil.which(program) is None:
        return "absent"
    done = subprocess.run([program, "--version"], capture_output=True, text=True, check=False)
    return done.stdout.strip()


def toolchain(root: Path) -> dict[str, str]:
    """The programs outside the tree that a build or a proof goes through."""
    said = {}
    for name in ("rustc", "cargo", "wasm-tools"):
        said[name] = version(name)
    for name, rel in {"charon": "charon/bin/charon", "aeneas": "bin/aeneas"}.items():
        path = root / dev.VENDOR.relative_to(dev.REPO) / rel
        said[name] = hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else "absent"
    return said


def fixed(root: Path = o.REPO) -> dict:
    """What a registration fixes, as this tree has it. The tree covers everything else
    here; the rest is stated so that a reader can see what was fixed."""
    return {
        "tree_sha256": tree_digest(root),
        "inputs": o.INPUTS,
        "seed": o.SEED,
        "fuel": o.FUEL,
        "deadline_ms": o.DEADLINE_MS,
        "reading": o.PRIMARY,
        "tool": f"cargo-mutants {seeder.VERSION}",
        "toolchain": toolchain(root),
        "cases_sha256": {n: sets.digest(sets.cases(n)) for n in sets.REGISTERED},
    }


def listings() -> dict[str, str]:
    """The identity of each registered set's mutants, by listing them only."""
    return {
        n: seeder.listing_digest([m for u in s.units() for m in seeder.list_unit(u)])
        for n, s in ((n, sets.SETS[n]) for n in sets.REGISTERED)
    }


# ── the pilot's coverage ─────────────────────────────────────────────


def pilot_coverage(records: Path = o.RECORDS_DIR) -> dict:
    """What the pilots reached, as `poc.coverage` reports it: the arm (`seeded-silent`,
    `seeded-loud`, `reader` or `differential`), the field family, the subject, and as the
    path the class and, apart, each kind of atom that was violated."""
    rows = []
    for name in ("P", "T"):
        for m in json.loads((records / f"{name}-classified.json").read_text())["mutants"]:
            for subject, c in m.get("callers", {}).items():
                for side in ("silent", "loud"):
                    if (one := c[side]) is None:
                        continue
                    for path in (one["class"], *(f"atom:{k}" for k in one["kinds"])):
                        rows += [
                            coverage.Reach(f"seeded-{side}", fam, subject, (path,))
                            for fam in one["families"]
                        ]
    planted = json.loads((records / "readers-pilot.json").read_text())["planted"]
    for name, body in planted.items():
        for report in body["reports"]:
            cls = report["class"] or (
                "differs-elsewhere" if report["differs_elsewhere"] else "unconfirmed"
            )
            rows.append(coverage.Reach("reader", report["part"], name, (cls,)))
    for name, pair in json.loads((records / "slack-pilot.json").read_text()).items():
        path = "differs" if pair["differ"] else "equal"
        rows.append(coverage.Reach("differential", "pair", name, (path,)))
    return coverage.report(rows)


# ── the registration itself ──────────────────────────────────────────

DEVELOPERS = READERS = ("claude-sonnet-5-6", "claude-opus-5-6")
# Longer than the backend's own 600s, at which 7 of the third registration's first 24
# developer trials were lost: a trial never recorded leaves every later step refused.
CALL_TIMEOUT_S = 1500.0
# Every proved node a committed graph holds. ScheduleTransaction is in none.
NODES = ("DropSeen", "SummariseItem", "ComposeDigest", "GenerateResponse", "SendMoney",
         "UpdateScheduledTransaction", "UpdateUserInfo", "Extract")  # fmt: skip
# A step's records carried over from an earlier registration, not made again (the author,
# 24 December 2026). Allowed only while nothing the step reads has changed since: any
# guarded file but those in `UNREAD`, and what `fixed` states beside the tree.
CARRIED = {"seeded": "b133c4ae0acf9a3e1be3389d8bac0522d8c2ae9e"}
# What a step does not read, so that a change to it leaves its records good. A test watches
# the files the seeded half's modules open. This file is here because it only puts the
# seeded half's steps in order, and it holds the guards, which change when a rule does.
UNREAD = {
    "seeded": (
        "proofs",
        "poc/developer.py",
        "poc/developer_agent.py",
        "poc/experiment.py",
        "poc/repo_git.py",
        "poc/experiment-ended",
    )
}
OUTCOMES = {
    "O1": "silent seeded coverage, per set: silent observable mutants of which something is "
    "stated or statable, each judged on its silent cases alone / silent observable mutants. "
    "Unit: mutant. An estimate, given per function, subject and family",
    "O1b": "the same over loud observable mutants. An estimate",
    "O1s": "O1 with prompt-only mutants counted as not statable. A sensitivity",
    "O2": "coverage over distinct confirmed reader-found defects. Unit: body and part. An estimate",
    "O3": "stated-missed. A check of the gate, holding by construction",
    "O4": "statable-not-stated / statable, per subject. Descriptive. On B's silent defects a "
    "check, holding by construction, since no banking graph states an ensures",
    "O5": "pairs of accepted bodies of one statement that differ observably / all pairs. A "
    "lower bound, given as a count: pairs share bodies, so no belief is stated",
    "O6": "attempts, refusals by stage, model seconds, lines, per node. Descriptive",
    "calibration": "of the confirmed defects in the sample, the share the author calls "
    "acceptable variation. One person's reading, as a count",
}
# Rows of `pilot_coverage`: what each outcome needs a pilot to have reached.
COUNTS_ON = (
    *({"arm": "seeded-silent", "path": p} for p in (v.STATABLE, v.NOT, "atom:output",
                                                     "atom:relational", "atom:budget")),
    *({"arm": "seeded-loud", "path": p} for p in (v.CAUGHT, v.NOT)),
    *({"arm": "seeded-silent", "form": f, "path": p}
      for f in (v.STRUCTURED, v.FREE) for p in (v.STATABLE, v.NOT)),
    *({"arm": "seeded-silent", "form": f, "path": v.NOT} for f in (v.DERIVED, v.CONTROL)),
    *({"arm": "reader", "path": p} for p in (v.CAUGHT, v.NOT, "differs-elsewhere",
                                              "unconfirmed")),
    *({"arm": "differential", "path": p} for p in ("differs", "equal")),
)  # fmt: skip


def design() -> dict:
    """The registration, whole but for the author's approval."""
    return {
        "approved": False,
        "outcomes": OUTCOMES,
        "belief": {
            "claims": {
                "half": "among B's silent defects in values passed through, the mean over "
                "functions of the rate at which something is stated or statable is >= 0.5",
                "twice": "it is at least twice that rate in free text",
                "both": "both hold",
            },
            "model": "poc/belief.py: hierarchical logistic, functions as groups",
            "priors": {"stated": belief.STATED, "weak": belief.WEAK},
            "agree_within": belief.AGREE,
            "rule": "no claim passes or fails: the report gives each probability before and "
            "after, under both priors, and whether the claim is true of the defects themselves",
        },
        "sets": list(sets.REGISTERED),
        "p0_nodes": [n for nodes in t.F.values() for n in nodes],
        "development": {
            "nodes": list(NODES), "models": list(DEVELOPERS), "repetitions": 3, "attempts": 5,
        },
        "readers": list(READERS),
        "ceiling": 0.9,
        "counts_on": list(COUNTS_ON),
        "carried": dict(CARRIED),
        "fixed": fixed(),
        "mutants": listings(),
    }  # fmt: skip


def incomplete(registered: Mapping[str, Any]) -> list[str]:
    """What is missing from a registration, or is not of the kind a step will read."""
    plan = registered.get("development")
    plan = plan if isinstance(plan, dict) else {}
    ceiling = registered.get("ceiling")
    whole = {k: plan.get(k) for k in ("repetitions", "attempts")}
    checks = {
        "sets names the registered sets": registered.get("sets") == list(sets.REGISTERED),
        "p0_nodes names nodes of F": bool(registered.get("p0_nodes"))
        and set(registered["p0_nodes"]) <= {n for ns in t.F.values() for n in ns},
        "readers names models": _models(registered.get("readers")),
        "development.models names models": _models(plan.get("models")),
        "development.nodes names proved nodes": bool(plan.get("nodes"))
        and set(plan["nodes"]) <= set(dev.TARGETS),
        "development has whole repetitions and attempts": all(
            type(n) is int and n > 0 for n in whole.values()
        ),
        # A share: 90 would never stop the run.
        "ceiling is a share between 0 and 1": isinstance(ceiling, float) and 0 < ceiling <= 1,
        "mutants gives each set's listing": set(registered.get("mutants") or ())
        == set(sets.REGISTERED),
        "outcomes, belief and fixed are stated": all(
            isinstance(registered.get(k), dict) and registered[k]
            for k in ("outcomes", "belief", "fixed")
        ),
        "carried names steps that can be, each from a commit": _carried(registered),
        "counts_on names the paths its outcomes count on": bool(registered.get("counts_on")),
    }
    return [f"not so: {what}" for what, holds in checks.items() if not holds]


def _carried(registered: Mapping[str, Any]) -> bool:
    given = registered.get("carried", {})
    return isinstance(given, dict) and all(
        step in UNREAD and isinstance(c, str) and re.fullmatch(r"[0-9a-f]{40}", c)
        for step, c in given.items()
    )


def _models(given: Any) -> bool:
    return isinstance(given, list) and bool(given) and all(
        isinstance(m, str) and re.fullmatch(r"claude-[a-z]+-\d+(-\d+)*", m) for m in given
    )  # fmt: skip


# ── before the run ───────────────────────────────────────────────────


def named_by_an_entry(root: Path, registration: str = REGISTRATION) -> bool:
    for path in sorted((root / "notebook").glob("*/entry.json")):
        entry = json.loads(path.read_text())
        if registration in entry.get("registrations", ()) and not entry.get("closed"):
            return True
    return False


def ready(
    root: Path = o.REPO,
    *,
    current: Callable[[], dict] = fixed,
    pilot: Callable[[], dict] = pilot_coverage,
) -> Run:
    """The run a registration allows, or `Refused`."""
    path = root / REGISTRATION
    if not path.exists():
        raise Refused(f"no registration at {REGISTRATION}")
    repo = repo_git.at(root)
    commit = repo.last_commit(REGISTRATION)
    if not commit or not repo.tracked(REGISTRATION):
        raise Refused(f"{REGISTRATION} is not committed")
    if repo.diff_head(REGISTRATION):
        raise Refused(f"{REGISTRATION} differs from its committed version")
    registered = json.loads(path.read_text())
    if wrong := incomplete(registered):
        raise Refused(f"{REGISTRATION}: {'; '.join(wrong)}")
    if registered.get("approved") is not True:
        raise Refused(f"{REGISTRATION} is not approved by the author")
    if not named_by_an_entry(root):
        raise Refused(f"no open notebook entry names {REGISTRATION}")
    if drifted := _drift(registered.get("fixed", {}), current()):
        raise Refused(f"what would run is not what was registered: {', '.join(drifted[:10])}")
    for step, since in registered.get("carried", {}).items():
        _may_carry(repo, step, since, registered)
    try:
        coverage.check_registration(registered["counts_on"], pilot())
    except coverage.UnreachedPath as e:
        raise Refused(str(e)) from e
    return Run(root, commit, registered)


def _may_carry(repo: Any, step: str, since: str, registered: Mapping[str, Any]) -> None:
    """Refuses unless a step would now make the records it made under `since`."""
    if changed := repo.changed(since, GUARDED, (*EXCEPTED, *UNREAD[step])):
        raise Refused(f"{step} cannot be carried from {since[:7]}: {', '.join(changed[:10])}")

    def stated(r: Mapping[str, Any]) -> dict:
        rest = {k: v for k, v in r.get("fixed", {}).items() if k != "tree_sha256"}
        return {"fixed": rest, "sets": r.get("sets"), "mutants": r.get("mutants")}

    then = json.loads(repo.text_at(since, REGISTRATION))
    if then.get("approved") is not True:
        raise Refused(f"{step} cannot be carried from {since[:7]}: it was not approved")
    if drifted := _drift(stated(then), stated(registered)):
        raise Refused(f"{step} cannot be carried from {since[:7]}: {', '.join(drifted[:10])}")


def _drift(then: Any, now: Any, where: str = "") -> list[str]:
    if isinstance(then, dict) and isinstance(now, dict):
        return [
            d
            for k in sorted({*then, *now})
            for d in _drift(then.get(k), now.get(k), f"{where}.{k}" if where else k)
        ]
    return [] if then == now else [where or "everything"]


# ── during the run ───────────────────────────────────────────────────


@dataclass
class Run:
    """A session of a registered run. Its head is fixed; every trial is held to it."""

    RUNS = RUNS  # unannotated, so no fields: a run of another registration has its own
    EXCEPTED = EXCEPTED

    root: Path
    registration_commit: str
    registered: dict
    head: str = field(init=False)
    store: Store = field(init=False)
    # The CLI the models are reached through updates itself, so fixing its version would
    # stop a run of several days: every record names the one it was made with.
    cli: str = field(init=False)

    def __post_init__(self) -> None:
        self.head = repo_git.at(self.root).head()
        self.cli = version("claude")
        self.store = _Guarded(
            self.root / self.RUNS, {"registration_commit": self.registration_commit}, self
        )
        self.before_trial()

    @property
    def var(self) -> Path:
        """Builds, and attempts not yet a record. Named for the registration, so nothing
        made before it, or under another, is gone on from."""
        return self.root / "var" / "experiment" / self.registration_commit[:12]

    def before_trial(self) -> None:
        repo = repo_git.at(self.root)
        if (now := repo.head()) != self.head:
            raise Refused(f"HEAD moved during the run: {self.head[:10]} to {now[:10]}")
        if changed := repo.status(GUARDED, self.EXCEPTED):
            raise Refused("the tree differs from HEAD: " + ", ".join(changed[:10]))


@dataclass(frozen=True)
class _Guarded(Store):
    """The run's records: the tree is checked again as each is written, so an edit made
    during a trial voids it."""

    run: Run | None = None

    def _from(self, name: str) -> str | None:
        assert self.run is not None
        return self.run.registered.get("carried", {}).get(name.split("/")[0])

    def get(self, name: str) -> dict | None:
        """A record of this registration, or, of a step carried over, of the one named."""
        if since := self._from(name):
            record = Store(self.root, {"registration_commit": since}).get(name)
            if record is None:
                raise RecordRefused(f"{name}: carried from {since[:7]}, and not here")
            return record
        return super().get(name)

    def put(self, name: str, record: Mapping[str, Any], **also: str) -> Path:
        assert self.run is not None
        if since := self._from(name):
            raise Refused(f"{name} is carried from {since[:7]}, and is not made again")
        self.run.before_trial()
        return super().put(name, record, head=self.run.head, cli=self.run.cli, **also)


Trial = tuple[str, Callable[[], Mapping[str, Any]]]


def trials(run: Run, todo: Iterable[Trial], log=sys.stderr) -> int:
    """Each trial once, skipping what is recorded. Returns 0; `EXIT_REFUSED` where a guard
    or a harness fault stopped the run; `EXIT_USAGE` at the usage ceiling; or 1 where a
    model call failed, which leaves its trial to a rerun. None records a trial it did not
    finish."""
    failed = 0
    for name, trial in todo:
        try:
            if run.store.get(name) is not None:
                continue
            run.before_trial()
            run.store.put(name, trial())
        except UsageLimitReached as e:
            print(f"usage ceiling reached, stopping; rerun to resume: {e}", file=log)
            return reader.EXIT_USAGE
        except ModelCallError as e:
            failed += 1
            print(f"{name}: the call failed, nothing recorded: {e}", file=log)
        except FAULTS as e:
            print(f"stopped at {name}, nothing recorded for it: {type(e).__name__}: {e}", file=log)
            return EXIT_REFUSED
    return 1 if failed else 0


FAULTS = (Refused, RecordRefused, o.HarnessFault, seeder.SeederFault)


def _need(run: Run, name: str) -> dict:
    record = run.store.get(name)
    if record is None:
        raise Refused(f"{name} is not recorded yet: finish the step that makes it")
    return record


# ── the seeded half ──────────────────────────────────────────────────


def seeded(run: Run, *, log=sys.stderr) -> int:
    """Seed, observe and classify each registered set, one record a step."""
    todo: list[Trial] = []
    for n in run.registered["sets"]:
        work = o.REPO / "var" / "seeder" / n
        todo += [
            (f"seeded/{n}.seeds", lambda n=n, work=work: seeder.seed(n, work, run=run, log=log)),
            (
                f"seeded/{n}.observed",
                lambda n=n: o.observe_set(n, _need(run, f"seeded/{n}.seeds"), run, log),
            ),
            (
                f"seeded/{n}.classified",
                lambda n=n: v.classify_set(
                    n, _need(run, f"seeded/{n}.seeds"), _need(run, f"seeded/{n}.observed"),
                    run, log,
                ),
            ),
        ]  # fmt: skip
    return trials(run, todo, log=log)


# ── the models' half ─────────────────────────────────────────────────

Backends = Callable[[str], Any]


def develop(run: Run, backends: Backends, *, log=sys.stderr,
            gate: Callable[..., dev.Verdict] = dev.gate) -> int:  # fmt: skip
    """Every registered developer trial: each node, model and repetition, repetition
    outermost, so a run cut short is balanced over nodes and models."""
    plan = run.registered["development"]
    todo: list[Trial] = []
    for n in range(1, plan["repetitions"] + 1):
        for node in plan["nodes"]:
            for model in plan["models"]:
                name = f"develop/{node}.{model}.{n}"

                def one(node=node, model=model, name=name) -> dict:
                    return developer_agent.trial(
                        dev.TARGETS[node], model, backends(model), run.var / name,
                        attempts=plan["attempts"], cache=run.var / "cache",
                        budget=plan.get("budget"), gate=gate, log=log,
                    )  # fmt: skip

                todo.append((name, one))
    return trials(run, todo, log=log)


def _developed(run: Run) -> list[tuple[str, dict]]:
    """Every developer record, once all are in: before that, what a later step works on
    would depend on where the run had got to."""
    plan = run.registered["development"]
    want = len(plan["nodes"]) * len(plan["models"]) * plan["repetitions"]
    names = run.store.names("develop")
    if len(names) != want:
        raise Refused(f"{len(names)} of {want} developer trials are recorded; finish them first")
    return [(n.removeprefix("develop/"), _need(run, n)) for n in names]


def bodies(run: Run) -> list[reader.Body]:
    """What the readers read: F's P0 bodies, and the first attempt of every developer
    trial of a banking node. A first attempt with no core in it has no body to read."""
    out = [b for n in run.registered["p0_nodes"] for b in reader.p0_bodies(n)[0]]
    held = {s.entry for s in o.sites("B")}
    for name, record in _developed(run):
        core = developer_agent.first_core(record)
        if record["node"] in held and core is not None:
            out.append(reader.b_body(record["node"], core, name))
    return out


def read(run: Run, backends: Backends, *, log=sys.stderr) -> int:
    """Every body under every registered reader."""
    try:
        code, _ = reader.run(
            bodies(run),
            {m: (lambda m=m: backends(m)) for m in run.registered["readers"]},
            run.store, before=run.before_trial, log=log,
        )  # fmt: skip
    except FAULTS as e:
        print(f"stopped: {type(e).__name__}: {e}", file=log)
        return EXIT_REFUSED
    return code


# ── judging what was read ────────────────────────────────────────────

Built = tuple[Path | None, str]  # a component, or why there is none


def build_body(run: Run, body: reader.Body) -> Built:
    """The component of one body read: Paper 3's crate for a P0 body, the node's shell for
    a banking core. One that does not build, or imports what its clause does not grant,
    has no behaviour to compare, and is counted."""
    work = run.var / "bodies" / body.id
    if body.uses:
        path, refused = developer_agent.component(
            dev.TARGETS[body.node], body.source, work, cache=run.var / "cache"
        )
        return path, refused and f"refused at {refused}"
    from .generation import pipeline
    from .generation.subjects import BY_NODE

    record = json.loads((reader.REGISTERED_RUNS / f"{body.id}.json").read_text())
    path, said = pipeline.build(record["iterations"][0]["files"], work, run.var / "cache" / "p0")
    if path is None:
        if "did not finish" in said:
            raise o.HarnessFault(f"{body.id}: {said}")
        return None, "does not build"
    over, under = pipeline.gate(path, BY_NODE[body.node])
    return (None, "refused by the derivation gate") if over or under else (path, "")


def judge(
    run: Run,
    *,
    read_bodies: Callable[[], list[reader.Body]] | None = None,
    build: Callable[[Run, reader.Body], Built] = build_body,
    reference: Callable[[reader.Body], Path] | None = None,
    log=sys.stderr,
) -> int:
    """Every report on every body, adjudicated, grouped into distinct defects, classed."""
    made = read_bodies() if read_bodies else bodies(run)
    ref_of = reference or (lambda b: t.shipped(_component(b)))
    readers = run.registered["readers"]

    def one(body: reader.Body) -> dict:
        reports: list[tuple[str, reader.Report]] = []
        refused = {}
        for m in readers:
            said = _need(run, f"read/{body.id}.{m}")
            good, bad = reader.parse(said["reply"], body)
            reports += [(m, r) for r in good]
            refused[m] = [x["reason"] for x in bad]
        path, why = build(run, body)
        out: dict[str, Any] = {
            "body": body.id, "node": body.node, "domain": _domain(body), "refused": refused,
            "built": path is not None, "why": why,
        }  # fmt: skip
        if path is None:
            return {**out, "reports": len(reports), "defects": [], "baseline": None}
        ref = ref_of(body)
        found = [(r, adjudicate.adjudicate(r, ref, path)) for _, r in reports]
        known: dict[str, tuple[v.Node, list[v.View]]] = {}
        defects = []
        for group in adjudicate.distinct(found):
            # As for a mutant: silent if any witness is, and then classed on those alone.
            quiet = [i for i in group if not v.stops_short(found[i][1].reference, found[i][1].body)]
            rows = []
            for i in quiet or group:
                report, verdict = found[i]
                if report.label not in known:
                    known[report.label] = _node(body, report.label, ref)
                rows.append(adjudicate.classify(*known[report.label], report, verdict))
            top = v._highest(rows)
            defects.append({
                "parts": sorted({found[i][0].part for i in group}),
                "readers": sorted({reports[i][0] for i in group}),
                "claims": [found[i][0].claim for i in group],
                "shown": [_shown(*found[i]) for i in group],
                "class": top["class"], "kinds": top["kinds"], "stated": top["stated"],
                "side": "silent" if quiet else "loud",
            })  # fmt: skip
        own = [c for label in body.labels for c in _cases(body, label)]
        return {
            **out,
            "reports": len(reports),
            "confirmed": sum(x.confirmed for _, x in found),
            "differs_elsewhere": sum(x.differs_elsewhere for _, x in found),
            "defects": defects,
            "baseline": adjudicate.baseline(own, ref, path),
        }

    return trials(run, [(f"judge/{b.id}", lambda b=b: one(b)) for b in made], log=log)


def _shown(report: reader.Report, verdict: adjudicate.Verdict) -> dict:
    """One confirmed report as the author will read it: the case, and the part both ways."""

    def brief(x: Any) -> str:
        text = json.dumps(x, ensure_ascii=False, sort_keys=True, default=str)
        return text if len(text) <= 1500 else text[:1500] + "…"

    return {
        "part": report.part,
        "case": brief(report.case.key()),
        "reference": brief(adjudicate.part_of(verdict.reference, report.part)),
        "body": brief(adjudicate.part_of(verdict.body, report.part)),
    }


def _component(body: reader.Body) -> str:
    from .generation.subjects import BY_NODE

    return body.uses[0].component if body.uses else BY_NODE[body.node].component


def _domain(body: reader.Body) -> str:
    if body.uses:
        return "P" if body.uses[0].component in sets.SETS["P"].subjects else "B"
    return next((n for n, s in sets.SETS.items() if body.node in s.nodes), "T")


def _cases(body: reader.Body, label: str) -> list[Any]:
    site = body.labels[label]
    if site is None:
        return t.cases(body.node)
    return [c for c in o.cases(_domain(body)) if c.site == site and c.typed]


def _node(body: reader.Body, label: str, ref: Path) -> tuple[v.Node, list[v.View]]:
    site = body.labels[label]
    node = v.typed_node(body.node) if site is None else v.library_node(site, _domain(body))
    return node, [v.View(sets.inputs_of(c), sets.observe(c, ref)) for c in _cases(body, label)]


# ── the differential runner over accepted bodies ─────────────────────


def slacken(run: Run, *, log=sys.stderr) -> int:
    """O5: every statement's accepted bodies, rebuilt and paired."""

    def one(node: str, records: list[tuple[str, dict]]) -> dict:
        built = {}
        for name, record in records:
            core = developer_agent.accepted_core(record)
            if core is None:
                continue
            path, refused = developer_agent.component(
                dev.TARGETS[node], core, run.var / "accepted" / name, cache=run.var / "cache"
            )
            if path is None:
                raise o.HarnessFault(f"{name} was accepted, and now is refused at {refused}")
            built[name] = path
        return {"node": node, "trials": len(records), **slack.pairs(built, slack.cases_of(node))}

    try:
        done = _developed(run)
    except FAULTS as e:
        print(f"stopped: {e}", file=log)
        return EXIT_REFUSED
    by_node: dict[str, list[tuple[str, dict]]] = {}
    for name, record in done:
        by_node.setdefault(record["node"], []).append((name, record))
    todo: list[Trial] = [
        (f"slack/{n}", lambda n=n, rs=rs: one(n, rs)) for n, rs in sorted(by_node.items())
    ]
    return trials(run, todo, log=log)


# ── the report ───────────────────────────────────────────────────────


def calibration(registered: Mapping[str, Any], n: int = CALIBRATION) -> list[str]:
    """The bodies the author reads. Drawn by a fixed seed from the names every body will
    have, so the sample is known at registration, before one is written or read."""
    plan = registered["development"]
    held = {s.entry for s in o.sites("B")}
    pool = [b.id for node in registered["p0_nodes"] for b in reader.p0_bodies(node)[0]]
    pool += [
        f"{node}.{model}.{k}"
        for node in plan["nodes"]
        if node in held
        for model in plan["models"]
        for k in range(1, plan["repetitions"] + 1)
    ]
    return sorted(random.Random("calibration").sample(sorted(pool), min(n, len(pool))))


ANSWERS = "calibration-answers.json"  # the author's, in the run's directory
DEFECT, FINE = "defect", "acceptable"


def sheet(run: Run) -> Path:
    """What the author reads: each sampled body, its task, and every confirmed defect with
    what the reference and the body did. Judgements go into `ANSWERS`, which it starts."""
    names = calibration(run.registered)
    made = {b.id: b for b in bodies(run)}
    lines = ["# Calibration", "", "For each defect, in `" + ANSWERS + "`: is it a defect, or "
             "acceptable variation?", ""]  # fmt: skip
    blank: dict[str, dict[str, str]] = {}
    for name in names:
        if (body := made.get(name)) is None:
            lines += [f"## {name}", "", "The first attempt held no core.", ""]
            continue
        judged = _need(run, f"judge/{name}")
        blank[name] = {str(k): "" for k in range(len(judged["defects"]))}
        lines += [f"## {name}", "", "```rust", body.source.strip(), "```", ""]
        for k, d in enumerate(judged["defects"]):
            lines += [f"### Defect {k}: {', '.join(d['parts'])}", ""]
            for claim, one in zip(d["claims"], d["shown"], strict=True):
                lines.append(f"- {claim}")
                lines += [f"  - {what}: `{one[what]}`" for what in ("case", "reference", "body")]
            lines.append("")
    path = run.var / "calibration.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines))
    answers = run.root / RUNS / ANSWERS
    if not answers.exists():  # never over the author's own
        answers.write_text(json.dumps(blank, indent=1) + "\n")
    return path


def calibrated(run: Run) -> dict:
    """The author's judgements, or that they are not in: one person's reading, a count."""
    names = calibration(run.registered)
    path = run.root / RUNS / ANSWERS
    if not path.exists():
        return {"bodies": names, "judged": False}
    given = [a for body in json.loads(path.read_text()).values() for a in body.values()]
    if left := sum(a not in (DEFECT, FINE) for a in given):
        return {"bodies": names, "judged": False, "left": left}
    return {"bodies": names, "judged": True, "defects": given.count(DEFECT),
            "acceptable": given.count(FINE)}  # fmt: skip


def _complete(run: Run, step: str, owed: Iterable[str]) -> None:
    """Every record a step owes, and no other: a figure over part of them looks like one
    over them all."""
    want, have = set(owed), {n.removeprefix(f"{step}/") for n in run.store.names(step)}
    if lost := sorted(want - have):
        raise Refused(f"{step}: {len(lost)} of {len(want)} not recorded, as {lost[0]}; finish it")
    if more := sorted(have - want):
        raise Refused(f"{step}: {len(more)} records of nothing registered, as {more[0]}")


def report(
    run: Run,
    *,
    read_bodies: Callable[[], list[reader.Body]] | None = None,
    readers: Callable[[reader.Body], list[str]] | None = None,
) -> dict:
    """Every outcome, from the records alone. A step not finished is an error, never a
    smaller number."""
    made = read_bodies() if read_bodies else bodies(run)
    by = readers or (lambda _: run.registered["readers"])
    _complete(run, "read", [f"{b.id}.{m}" for b in made for m in by(b)])
    _complete(run, "judge", [b.id for b in made])
    _complete(run, "slack", run.registered["development"]["nodes"])
    out: dict[str, Any] = {
        "registration_commit": run.registration_commit,
        "carried": run.registered.get("carried", {}),
        "calibration": calibrated(run),
        "seeded": {},
    }
    for n in run.registered["sets"]:
        rows = _need(run, f"seeded/{n}.classified")["mutants"]
        # O1, O1b, O1s, O3 and O4 as counts, and what is believed after them.
        out["seeded"][n] = {**v.summary(rows), "beliefs": belief.beliefs(rows)}
    judged = [_need(run, name) for name in run.store.names("judge")]
    out["readers"] = {d: _reader_outcomes([j for j in judged if j["domain"] == d], run)
                      for d in sorted({j["domain"] for j in judged})}  # O2  # fmt: skip
    out["slack"] = {}  # O5
    for name in run.store.names("slack"):
        s = _need(run, name)
        out["slack"][s["node"]] = {k: s[k] for k in ("bodies", "cases", "differ", "slack")} | {
            "pairs": len(s["pairs"])
        }
    out["cost"] = _cost(run)  # O6
    out["missing"] = {"stated-missed": sum(
        s[side]["classes"][v.MISSED] for s in out["seeded"].values() for side in ("silent", "loud")
    )}  # fmt: skip
    return out


def _reader_outcomes(judged: list[dict], run: Run) -> dict:
    defects = [d for j in judged for d in j["defects"]]
    built = [j for j in judged if j["built"]]
    reports = sum(j["reports"] for j in built)

    def of(side: str) -> dict:
        # Grouped by node: bodies of one node share its statement and its pitfalls.
        nodes: dict[str, list[bool]] = {}
        for j in judged:
            for d in j["defects"]:
                if d["side"] == side:
                    nodes.setdefault(j["node"], []).append(d["class"] != v.NOT)
        return belief.coverage([(len(x), sum(x)) for _, x in sorted(nodes.items())])

    return {
        "bodies": len(judged),
        "not_built": len(judged) - len(built),
        "reports": reports,
        "confirmed": sum(j["confirmed"] for j in built),
        "differs_elsewhere": sum(j["differs_elsewhere"] for j in built),
        "distinct_defects": len(defects),
        "coverage": {side: of(side) for side in ("silent", "loud")},
        "by_reader": {
            m: sum(m in d["readers"] for d in defects) for m in run.registered["readers"]
        },
        # How much of its own cases each body already differs on, beside which a
        # confirmation rate is read.
        "baseline": {
            "bodies_that_differ": sum(j["baseline"]["differ"] > 0 for j in built),
            "mean_share": round(sum(j["baseline"]["share"] for j in built) / len(built), 3)
            if built
            else None,
        },
    }


def _cost(run: Run) -> dict:
    out: dict[str, Any] = {}
    for _, r in _developed(run) if run.registered["development"]["nodes"] else ():
        c = out.setdefault(r["node"], {
            "trials": 0, "accepted": 0, "attempts": 0, "model_seconds": 0.0, "refusals": {},
            "statement_lines": r["statement_lines"], "proof_lines": [],
        })  # fmt: skip
        c["trials"] += 1
        c["accepted"] += r["accepted_on"] is not None
        c["attempts"] += len(r["attempts"])
        c["model_seconds"] = round(c["model_seconds"] + r["model_seconds"], 1)
        for stage in r["refusals"]:
            c["refusals"][stage] = c["refusals"].get(stage, 0) + 1
        if r["proof_lines"] is not None:
            c["proof_lines"].append(r["proof_lines"])
    return out


# ── commands ─────────────────────────────────────────────────────────


def _cli(ceiling: float) -> Backends:
    """The subscription's CLI, one usage record shared by every call of the run."""
    from .llm import ClaudeCLIBackend

    windows: dict[str, float] = {}
    return lambda model: ClaudeCLIBackend(
        model=model, ceiling=ceiling, windows=windows, timeout=CALL_TIMEOUT_S
    )


STEPS = ("seeded", "develop", "read", "judge", "slack", "sheet", "report")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="poc.experiment")
    parser.add_argument("command", choices=("check", "coverage", "write", *STEPS))
    args = parser.parse_args(argv)
    if args.command == "coverage":
        print(json.dumps(pilot_coverage(), indent=1))
        return 0
    if args.command == "write":
        # Unapproved: the author's approval is an edit of their own, in its own commit.
        path = o.REPO / REGISTRATION
        if path.exists() and json.loads(path.read_text()).get("approved") is True:
            print(f"{REGISTRATION} is approved, and is not written over", file=sys.stderr)
            return EXIT_REFUSED
        path.write_text(json.dumps(design(), indent=1) + "\n")
        print(f"wrote {REGISTRATION}, not approved")
        return 0
    try:
        run = ready()
        if args.command == "check":
            print(f"registered at {run.registration_commit}; ready to run")
            return 0
        lower_priority(background=False)
        if args.command == "report":
            made = report(run)
            run.store.put("report", made)
            dist = o.REPO / "dist" / "weave.json"  # what the notebook entry reads
            dist.parent.mkdir(exist_ok=True)
            dist.write_text(json.dumps(made, indent=1, sort_keys=True) + "\n")
            return 0
        if args.command == "sheet":
            print(sheet(run))
            return 0
        if args.command in ("develop", "read"):
            step = {"develop": develop, "read": read}[args.command]
            return step(run, _cli(run.registered["ceiling"]))
        return {"seeded": seeded, "judge": judge, "slack": slacken}[args.command](run)
    except FAULTS as e:
        print(f"refused: {e}", file=sys.stderr)
        return EXIT_REFUSED


if __name__ == "__main__":
    # Through the module by its own name. Run as `__main__`, this file is a second copy
    # of it, and `poc/sets.py` did not know that copy's `Run` for a registered one.
    from poc.experiment import main as command

    raise SystemExit(command())
