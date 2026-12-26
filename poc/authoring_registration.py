"""The registered run of contracts written by models: what is fixed, and what guards it
(measure-stated-contracts, group 4).

    python -m poc.authoring_registration design     # the registration, not approved, to stdout
    python -m poc.authoring_registration coverage   # what the pilot reached, to its record
    python -m poc.authoring_registration check      # whether the registration may run
    python -m poc.authoring_registration ask        # calls the models; resumes
    python -m poc.authoring_registration judge      # calls none
    python -m poc.authoring_registration report     # calls none

The guards are entry 02's (`poc/experiment.py`): the registration is committed, unedited and
approved, an open notebook entry names it, the tree is the one registered, and the pilot
reached every path an outcome counts on. The tree is checked again before every contract.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from . import authoring_brief as brief
from . import authoring_judge as j
from . import authoring_nodes as nodes
from . import authoring_purposes as purposes
from . import authoring_report as rep
from . import authoring_run as run
from . import coverage, repo_git
from . import experiment as e
from . import observe as o
from .authoring_views import MEASURED, RECORDS, SECONDARY, Views
from .polite import lower_priority
from .records import Store

REGISTRATION = "poc/authoring-registration.json"
RUNS = "poc/authoring-runs"
EXCEPTED = (RUNS, REGISTRATION)
COVERAGE = RECORDS / "pilot-coverage.json"
REPETITIONS = 3
Refused = e.Refused

PRIORS: dict[str, dict] = {
    "false": {"mu": ("normal", -2.8, 1.1), "tau": ("halfnormal", 1.0)},
    "caught, language": {"mu": ("normal", -2.2, 1.0), "tau": ("halfnormal", 1.0)},
    "caught, free": {"mu": ("normal", -0.4, 1.0), "tau": ("halfnormal", 1.0)},
}
REASONS = {
    "false": "about one in thirteen: under the kept prompt none of the pilot's 66 true-or-false "
    "statements of the language and 1 of 92 free checks were false, but 6 of the 14 primary nodes "
    "read a model's answer and 1 of the 8 pilot ones does, and the primary bodies hold more that "
    "no purpose says",
    "caught, language": "about one in eight: at its best the language can speak of 46 of the "
    "106 primary defects, 37 of them in one function of StartRun, which is 26% as a mean over "
    "functions, and a writer finds perhaps half of that",
    "caught, free": "about two in five: on the two pilot nodes that compute, the free checks "
    "caught nearly every defect, but there the purposes state the whole rule, and those of the "
    "primary nodes leave out much that their defects are in",
}
OUTCOMES = {
    "S1": {
        "label": "false statements of the language arm on the feed-triage and customer-support "
        "nodes. Never quoted without S2 for the same nodes",
        "unit": "statements the reference breaks / statements that are true or false, per node, "
        "averaged over repetitions, then over the nodes that have any; vacuous and unusable "
        "ones, nodes with none, and those false only where an input is absent, counted beside it",
        "kind": "the primary outcome: an estimate and a belief, before and after",
    },
    "S2": {
        "label": "silent defects a true statement breaks on, each arm; beyond its rule; strictly, "
        "in every returned case; and unforgiving, where a node with a false statement catches "
        "nothing",
        "unit": "defects caught / silent defects, averaged over repetitions, as a mean over "
        "functions and as a count. On the secondary nodes also for the tool's defects alone",
        "kind": "an estimate and a belief, before and after",
    },
    "S3": {
        "label": "S1 for the free arm, and the share of contracts with any false statement, both "
        "arms",
        "unit": "as S1; and contracts with a false statement / contracts",
        "kind": "an estimate and a belief, before and after",
    },
    "S4": {
        "label": "S2 of the free arm less S2 of the language arm",
        "unit": "a difference of two means over functions, in share of defects",
        "kind": "an estimate, with no prediction",
    },
    "S5": {
        "label": "what the statements that catch something use, by a fixed table",
        "unit": "statements, a count",
        "kind": "descriptive",
    },
}
PRIMARY_OUTCOME = "S1"  # the author, 26 December 2026
BY_CONSTRUCTION = (
    "a false statement catches nothing, so S1 and S2 are not independent",
    "the language arm catches nothing past entry 03's ceiling but by a statement that ceiling did "
    "not enumerate, such as another literal; any such defect is listed",
    "neither rule catches anything on the primary nodes, so there `beyond its rule` is S2",
)
# What the outcomes need the pilot to have reached, under any version of the prompts. A false
# statement of the language was reached under the first two and not under the one kept (0 of 66),
# so that path rests on them and on the model-free cases. Never reached, and covered by stand-ins
# alone: an unusable check, a reply with no block, a statement still refused at the end, one
# false only where an input is absent, and `depends on`.
COUNTS_ON = (
    *({"arm": a, "path": p} for a in j.ARMS for p in (j.TRUE, j.FALSE, "caught", "beyond")),
    {"arm": j.FREE, "path": j.VACUOUS},
    {"arm": j.LANGUAGE, "path": "repaired"},
    *({"arm": j.LANGUAGE, "form": f, "path": "written"}
      for f in ("output", "budget", "sent", "guarded", "element")),
    *({"arm": j.FREE, "form": f, "path": "caught"}
      for f in ("arithmetic", "calls or their number", "equality")),
)  # fmt: skip


class Run(e.Run):
    """A session of this run: what `authoring_run.ask` wants before a measured node."""

    RUNS = RUNS
    EXCEPTED = EXCEPTED


def _sha(value: Any) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def asked_with() -> dict[str, str]:
    """The hash of every prompt a measured node is asked with."""
    return {f"{n}:{s.key}:{arm}": hashlib.sha256(brief.prompt(s, arm).encode()).hexdigest()
            for n in MEASURED for s in nodes.subjects(n) for arm in j.ARMS}  # fmt: skip


def fixed(root: Path = o.REPO) -> dict:
    """What the registration fixes, as this tree has it."""
    views = {n: json.loads((RECORDS / f"views.{n}.json").read_text())["sha256"] for n in MEASURED}
    return {
        "tree_sha256": e.tree_digest(root, EXCEPTED),
        "prompts_sha256": _sha(asked_with()),
        "system_sha256": _sha(brief.SYSTEM),
        "purposes_sha256": purposes.digest(purposes.WRITTEN.read_text()),
        "tool_text_sha256": purposes.digest(purposes.TOOL_TEXT.read_text()),
        "views_sha256": views,
        "repairs": brief.REPAIRS,
        "most_statements": brief.MOST,
    }


def design() -> dict:
    """The registration, whole but for the author's approval and the notebook entry."""
    return json.loads(json.dumps({
        "approved": False,
        "models": run.MODELS,
        "arms": j.ARMS,
        "repetitions": REPETITIONS,
        "groups": rep.GROUPS,
        "without": rep.PILOT_LIKE,
        "nodes": {n: len(nodes.subjects(n)) for n in MEASURED},
        "contracts": len(jobs()),
        "primary": PRIMARY_OUTCOME,
        "outcomes": OUTCOMES,
        "priors": {k: {**p, "because": REASONS[k]} for k, p in PRIORS.items()},
        "rule": "no outcome passes or fails. Each belief is given before and after, under the "
        "stated prior and the weak one of poc/belief.py; where the two medians end more than 0.1 "
        "apart, the answer is said to be the prior's",
        "by_construction": BY_CONSTRUCTION,
        "forms": rep.FORMS,
        "counts_on": COUNTS_ON,
        "fixed": fixed(),
    }))  # fmt: skip


def incomplete(registered: Mapping[str, Any], wanted: Callable[[], dict] = design) -> list[str]:
    """What differs from the registration this file defines, `approved` and `fixed` aside."""
    want = wanted()
    keys = sorted({*want, *registered} - {"approved", "fixed", "approval"})
    return [f"not so: {k}" for k in keys if registered.get(k) != want.get(k)]


def ready(
    root: Path = o.REPO,
    *,
    current: Callable[[], dict] = fixed,
    pilot: Callable[[], dict] | None = None,
    at: str | None = None,
    wanted: Callable[[], dict] | None = None,
    kind: type[Run] = Run,
) -> Run:
    """The run a registration allows, or `Refused`. The follow-up run (`authoring_followup`)
    is held by the same guards, with a file, a design and a store of its own."""
    where = at or REGISTRATION
    path = root / where
    if not path.exists():
        raise Refused(f"no registration at {where}")
    repo = repo_git.at(root)
    commit = repo.last_commit(where)
    if not commit or not repo.tracked(where):
        raise Refused(f"{where} is not committed")
    if repo.diff_head(where):
        raise Refused(f"{where} differs from its committed version")
    registered = json.loads(path.read_text())
    if registered.get("approved") is not True:
        raise Refused(f"{where} is not approved by the author")
    if drifted := e._drift(registered.get("fixed", {}), current()):
        raise Refused(f"what would run is not what was registered: {', '.join(drifted[:10])}")
    if wrong := incomplete(registered, wanted or design):
        raise Refused(f"{where}: {'; '.join(wrong)}")
    if not e.named_by_an_entry(root, where):
        raise Refused(f"no open notebook entry names {where}")
    try:
        coverage.check_registration(registered["counts_on"], (pilot or pilot_coverage)())
    except coverage.UnreachedPath as err:
        raise Refused(str(err)) from err
    return kind(root, commit, registered)


def jobs() -> list[run.Job]:
    """Every contract of the run, a whole repetition at a time."""
    return [run.Job(n, s.key, arm, model, r)
            for r in range(1, REPETITIONS + 1) for n in MEASURED for s in nodes.subjects(n)
            for arm in j.ARMS for model in run.MODELS]  # fmt: skip


# ── the steps ────────────────────────────────────────────────────────


@dataclass(frozen=True)
class _Part:
    """One part of a store: `asked` or `judged`."""

    store: Store
    part: str

    def get(self, name: str) -> dict | None:
        return self.store.get(f"{self.part}/{name}")

    def put(self, name: str, record: Mapping[str, Any]) -> Any:
        return self.store.put(f"{self.part}/{name}", record)


def ask_step(store: Store, todo: Sequence[run.Job], session: Run | None) -> int:
    """Asks for every contract not yet written. Returns how many are still missing."""
    return run.ask_all(todo, _Part(store, "asked"), session)


def judge_step(store: Store, todo: Sequence[run.Job]) -> None:
    asked = _Part(store, "asked")
    if left := sum(asked.get(x.name) is None for x in todo):
        raise Refused(f"{left} contracts are not yet asked for")
    run.judge_all(asked, _Part(store, "judged"), [x.name for x in todo])


def rows(store: Store, todo: Sequence[run.Job]) -> list[dict]:
    """Every contract with its verdicts, as the report reads them."""
    out = []
    for job in todo:
        record, said = (_Part(store, p).get(job.name) for p in ("asked", "judged"))
        if record is None or said is None:
            raise Refused(f"{job.name} is not yet judged")
        if said["record_sha256"] != record["sha256"]:
            raise Refused(f"{job.name}: judged from another contract")
        out.append({**record, "judged": said["judged"]})
    return out


def report_step(session: Run) -> dict:
    views = {n: run.load(n) for n in MEASURED}
    return {
        "registration_commit": session.registration_commit,
        **rep.report(views, made := rows(session.store, jobs()), PRIORS),
        "secondary, without the pilot's tools": _without_pilot_like(views, made),
    }


def _without_pilot_like(views: Mapping[str, Views], made: Sequence[Mapping[str, Any]]) -> dict:
    left = rep.without(views, rep.PILOT_LIKE)
    here = [r for r in made if r["set_name"] in left and r["key"] in left[r["set_name"]].subjects]
    return rep.report(left, here, PRIORS, {"secondary": SECONDARY})["secondary"]


# ── what the pilot reached ───────────────────────────────────────────


def reached() -> dict:
    """What the pilot's contracts reached, under each version of the prompts. The harness is one
    for all of them, so a path any version reached has been exercised; `rows` says how often in
    all, and `by_version` where."""
    every: dict[str, dict[str, int]] = {}
    ruled: dict[tuple[str, str], set[str]] = {}
    for version, (asked, judged) in run.pilot_versions().items():
        rows: dict[str, int] = {}
        for job in run.pilot_jobs():
            record, said = asked.get(job.name), judged.get(job.name)
            if record is None or said is None:
                raise o.HarnessFault(f"{version} has no {job.name}")
            at = (job.set_name, job.arm)
            if at not in ruled:
                views = run.load(job.set_name)
                rule = j.rule if job.arm == j.LANGUAGE else j.free_rule
                known = [x for xs in j.all_judged(views, rule).values() for x in xs]
                hit = j.caught(views.silent(), known)
                ruled[at] = {d for d, x in hit.items() if x["caught"]}
            for path in _paths(record, said, ruled[at]):
                name = " | ".join((job.arm, *path))
                rows[name] = rows.get(name, 0) + 1
        every[version] = dict(sorted(rows.items()))
    names = sorted({n for rows in every.values() for n in rows})
    return {
        "prompts": run.template_digest(),
        "rows": {n: sum(rows.get(n, 0) for rows in every.values()) for n in names},
        "by_version": every,
    }


def _paths(record: Mapping[str, Any], said: Mapping[str, Any], ruled: set[str]) -> list[tuple]:
    out: list[tuple] = [("repaired",)] if len(record["replies"]) > 1 else []
    for x in said["judged"]:
        form = rep.form(x["text"]) if x["kind"] == "free" else x["kind"]
        out += [(x["verdict"],), (form, "written")]
        if x["breaks"]:
            out += [("caught",), (form, "caught")]
        if set(x["breaks"]) - ruled:
            out.append(("beyond",))
    return out


def pilot_coverage() -> dict:
    held = json.loads(COVERAGE.read_text())
    if held["prompts"] != run.template_digest():
        raise Refused("the pilot was of other prompts")
    return held


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="poc.authoring_registration")
    parser.add_argument("step", choices=("design", "coverage", "check", "ask", "judge", "report"))
    args = parser.parse_args(argv)
    if args.step == "design":
        print(json.dumps(design(), indent=1, ensure_ascii=False))
    elif args.step == "coverage":
        made = reached()
        coverage.check_registration(COUNTS_ON, made)
        COVERAGE.write_text(json.dumps(made, indent=1) + "\n")
    else:
        try:
            session = ready()
            if args.step == "check":
                print(f"registered at {session.registration_commit[:10]}, and may run")
            elif args.step == "ask":
                lower_priority(background=False)
                return 1 if ask_step(session.store, jobs(), session) else 0
            elif args.step == "judge":
                lower_priority(background=False)
                judge_step(session.store, jobs())
            else:
                session.store.put("report", report_step(session))
        except Refused as err:
            print(f"may not run: {err}", file=sys.stderr)
            return e.EXIT_REFUSED
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
