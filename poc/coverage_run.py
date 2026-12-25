"""The second coverage run: its registration, its guards and its steps
(second-coverage-run, groups 4 to 6).

    python -m poc.coverage_run pilot      # what the pilots and the fixtures reached
    python -m poc.coverage_run design     # the registration, not approved, to stdout
    python -m poc.coverage_run check      # whether the registration may run
    python -m poc.coverage_run observe    # seed and observe travel and Slack
    python -m poc.coverage_run count      # functions and defects per family; then commit
    python -m poc.coverage_run classify   # under V0 and V1, with hold-out
    python -m poc.coverage_run report     # every registered figure (`coverage_report`)

Entry 02's guards (`poc/experiment.py`), over a registration of its own. No step calls a
model. **TS**, the travel and Slack library, is the registered set. **B, F1 and F2** are
entry 02's, whose results have been seen: they are classified again under V1 from the
observations entry 02 recorded, and labelled so.

No TS component is run on one of the run's cases before the registration is committed and
approved, not even a reference alone: R1 mostly asks how often these bodies copy a value
verbatim, and the references would show it (`sets.held`). It is a guard against accident:
a `Run` made by hand would pass it. And the library's own tests do run the components, on
one full and one sparse order each, to hold them to the host tier's bodies.
"""

from __future__ import annotations

import argparse
import dataclasses
import json
import sys
from collections.abc import Callable, Mapping
from pathlib import Path
from types import SimpleNamespace
from typing import Any

from . import belief, coverage, coverage_report, repo_git, seeder, sets, widened_run
from . import experiment as e
from . import observe as o
from . import vocabulary as v
from .polite import lower_priority
from .records import Store

REGISTRATION = "poc/coverage-registration.json"
RUNS = "poc/coverage-runs"
EXCEPTED = (RUNS, REGISTRATION)
_BOTH = "Given for both operators together and for the tool's mutants alone"
OUTCOMES = {
    "R1": {
        "label": "belief in `half`, `twice` and `both` over TS's silent defects under V1: values "
        "a body sent, against free text. Beside it: the same under V0, where values TS sends "
        "are uncovered by construction; without the readers; and, post hoc, with banking's "
        "functions added",
        "unit": "probability of each claim, before and after, under the stated and the weak "
        f"prior; a function is a group and a defect an observation. {_BOTH}",
        "kind": "secondary: a prior, updated. It mostly asks how often these bodies copy a "
        "value verbatim",
    },
    "R2": {
        "label": "silent coverage of TS under V1, overall, per family, and per form (sent, "
        "element): the defects an atom of the form breaks on, and those of them V0 does not "
        "cover. Beside it V0's, and V1 less V0. By construction V0 covers no value a TS writer "
        "sent, and the guarded form covers nothing on TS, where no node returns a sum",
        "unit": f"silent defects covered / silent defects, and the mean over functions. {_BOTH}",
        "kind": "the primary outcome: an estimate, with no prediction",
    },
    "R3": {
        "label": "loud coverage of TS, the same under both versions by construction. A write to "
        "an empty target is refused by the handle's scope, and counts as caught by it",
        "unit": f"loud defects covered / loud defects, and the mean over functions. {_BOTH}",
        "kind": "an estimate, never pooled with R1 or R2",
    },
    "R4": {
        "label": "hold-out: atoms fitted on half of a node's cases that fail once the other half "
        "is added; those the other half asks nothing of, apart; and the defects covered only "
        "by the first, or otherwise only by the second",
        "unit": f"atoms failing / atoms the other half reads; and silent defects, a count. {_BOTH}",
        "kind": "an estimate of overfitting, which nothing here corrects for",
    },
    "R5": {
        "label": "`stated-missed` is 0: no body breaks a statement a graph makes and is let by. "
        "Empty on TS and B, whose graphs state no contract; it has content on F1 and F2 only",
        "unit": "mutants, as a count, beside the nodes that state a contract",
        "kind": "a check of the gate, holding by construction, and never a finding",
    },
    "R6": {
        "label": "entry 02's B, F1 and F2 classified again under V0 and V1, as R2, R3 and R5",
        "unit": "defects covered / defects, silent and loud apart, per set, never pooled with TS",
        "kind": "descriptive, on data already seen",
    },
}
PRIMARY = "R2"  # the author, 25 December 2026; the design led with R1
SIZE_CHECK = {
    "record": "functions and defects per family, holding no class, committed before a set is "
    "classified",
    "wanted": coverage_report.WANTED,
    "rule": "asked of both operators' count and of the tool's alone. With fewer functions than "
    "wanted in either family of the contrast, classify anyway, and give the count beside "
    "poc/seeds/belief-worth.json",
}
FAMILIES = {
    v.STRUCTURED: "an argument a body sent across a crossing that is no model call, a reader's "
    "question included, unless its name is one of free text's",
    v.FREE: "an argument, or a field a node of no service returns, named "
    + ", ".join(sorted(v._FREE_NAMES)),
    v.DERIVED: "what a model-reading node returns that is not named so",
    v.ANSWERED: "anything a node returns of what a service answered, prose included",
    v.RETURNED: "any other field a node returns",
    v.CONTROL: "a call made or dropped, or an outcome changed",
}
# The guarded form is counted on by R6 alone, for F1 and F2.
# What the outcomes need a pilot or a fixture to have reached (`pilot_coverage`'s rows).
COUNTS_ON = (
    *({"arm": f"{w}-silent", "form": f, "path": p}
      for w in v.VERSIONS for f in (v.STRUCTURED, v.FREE) for p in (v.STATABLE, v.NOT)),
    *({"arm": "V1-silent", "form": f, "path": v.NOT}
      for f in (v.DERIVED, v.CONTROL, v.ANSWERED, v.RETURNED)),
    *({"arm": f"{w}-loud", "path": p} for w in v.VERSIONS for p in (v.CAUGHT, v.NOT)),
    *({"arm": "V1-silent", "path": f"atom:{k}"} for k in ("output", "budget", *v.WIDER)),
    *({"arm": "V1-reference", "path": f"held:{k}"} for k in v.WIDER),
    {"arm": "V1-writer", "form": "lib_send_email", "path": "atom:sent"},
    *({"arm": "V1-holdout", "path": p} for p in ("fails", "not read")),
    *({"arm": "V1-operator", "form": g, "path": "silent"} for g in ("tool", "argument")),
)  # fmt: skip
SEEN = ("B", "F1", "F2")  # entry 02's sets, classified again
Refused = e.Refused


class Run(e.Run):
    """A session of this run: what `sets.held` asks for before TS is observed."""

    RUNS = RUNS
    EXCEPTED = EXCEPTED


def fixed(root: Path = o.REPO) -> dict:
    """What the registration fixes, as this tree has it."""
    return {
        "tree_sha256": e.tree_digest(root, EXCEPTED),
        "inputs": o.INPUTS,
        "seed": o.SEED,
        "holdout_seed": widened_run.HOLDOUT_SEED,
        "fuel": o.FUEL,
        "deadline_ms": o.DEADLINE_MS,
        "reading": o.PRIMARY,
        "tool": f"cargo-mutants {seeder.VERSION}",
        "toolchain": {n: e.version(n) for n in ("rustc", "cargo", "wasm-tools")},
        "cases_sha256": {n: sets.digest(sets.cases(n)) for n in (*sets.SECOND, *SEEN)},
    }


def listings() -> dict[str, str]:
    """The identity of the registered set's mutants, by listing them only."""
    return {
        n: seeder.listing_digest([m for u in sets.SETS[n].units() for m in seeder.list_set(n, u)])
        for n in sets.SECOND
    }


def operators() -> dict:
    return {n: list(sets.SETS[n].operators) for n in sets.SECOND}


def believed() -> dict:
    return json.loads(json.dumps({
        "claims": {
            "half": "among TS's silent defects in values a body sent, the mean over functions "
            "of the rate at which something is stated or statable is >= 0.5",
            "twice": "it is at least twice that rate in free text",
            "both": "both hold",
        },
        "model": "poc/belief.py, unchanged since entry 02: hierarchical logistic, functions as "
        "groups",
        "priors": {"stated": belief.STATED, "weak": belief.WEAK},
        "agree_within": belief.AGREE,
        "rule": "no claim passes or fails: each probability is given before and after, under "
        "both priors; claim by claim, where they end further apart than `agree_within`, or a "
        "family has no defect, the answer is said to be the prior's",
    }))  # fmt: skip


def design() -> dict:
    """The registration, whole but for the author's approval and the notebook entry."""
    return {
        "approved": False,
        "sets": list(sets.SECOND),
        "seen": list(SEEN),
        "operators": operators(),
        "primary": PRIMARY,
        "outcomes": OUTCOMES,
        "belief": believed(),
        "families": FAMILIES,
        "size_check": SIZE_CHECK,
        "counts_on": list(COUNTS_ON),
        "mutants": listings(),
        "fixed": fixed(),
    }


def incomplete(registered: Mapping[str, Any]) -> list[str]:
    outcomes = registered.get("outcomes")
    checks = {
        "sets names the registered set": registered.get("sets") == list(sets.SECOND),
        "seen names entry 02's sets": registered.get("seen") == list(SEEN),
        "mutants gives the set's listing": set(registered.get("mutants") or ()) == set(sets.SECOND),
        "every outcome has a label, a unit and a kind": isinstance(outcomes, dict)
        and set(outcomes) == set(OUTCOMES)
        and all(
            isinstance(x, dict) and all(x.get(k) for k in ("label", "unit", "kind"))
            for x in outcomes.values()
        ),
        "the outcomes are those this file defines": outcomes == OUTCOMES,
        "the prior is the one the beliefs are computed from": registered.get("belief")
        == believed(),
        "the primary outcome is the one approved": registered.get("primary") == PRIMARY,
        "operators are the sets'": registered.get("operators") == operators(),
        "families are those the count uses": registered.get("families") == FAMILIES,
        "size_check is the one the report makes": registered.get("size_check") == SIZE_CHECK,
        "fixed is stated": isinstance(registered.get("fixed"), dict) and bool(registered["fixed"]),
        "counts_on names every path the outcomes count on": registered.get("counts_on")
        == list(COUNTS_ON),
    }
    return [f"not so: {what}" for what, holds in checks.items() if not holds]


def ready(
    root: Path = o.REPO,
    *,
    current: Callable[[], dict] = fixed,
    pilot: Callable[[], dict] | None = None,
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
    if not e.named_by_an_entry(root, REGISTRATION):
        raise Refused(f"no open notebook entry names {REGISTRATION}")
    if drifted := e._drift(registered["fixed"], current()):
        raise Refused(f"what would run is not what was registered: {', '.join(drifted[:10])}")
    try:
        coverage.check_registration(registered["counts_on"], (pilot or pilot_coverage)())
    except coverage.UnreachedPath as err:
        raise Refused(str(err)) from err
    return Run(root, commit, registered)


def pilot_coverage() -> dict:
    """What P and the fixtures reached (task 5.6)."""
    path = o.RECORDS_DIR / "coverage-pilot.json"
    if not path.exists():
        raise Refused(f"no pilot coverage at {path.relative_to(o.REPO)}")
    return json.loads(path.read_text())


def _kind(source: str) -> str:
    for mark, kind in (("when ", "guarded"), ("each ", "element"), ("sent.", "sent")):
        if source.startswith(mark) or (mark == "sent." and mark in source):
            return kind
    return "other"


def reached(made: Mapping[str, Any], genres: bool = True) -> list[coverage.Reach]:
    """What one classified record reached, as rows of `poc.coverage`."""
    rows = []
    for w in v.VERSIONS:
        for m in made["versions"][w]["mutants"]:
            for subject, c in m.get("callers", {}).items():
                for side in ("silent", "loud"):
                    if (one := c[side]) is None:
                        continue
                    for fam, cls in one["families"].items():
                        rows.append(coverage.Reach(f"{w}-{side}", fam, subject, (cls,)))
                    for k in one["kinds"]:
                        rows.append(coverage.Reach(f"{w}-{side}", "any", subject, (f"atom:{k}",)))
                        rows.append(coverage.Reach(f"{w}-writer", subject, subject, (f"atom:{k}",)))
                    if genres:
                        by = "tool" if widened_run._by_tool(m) else "argument"
                        rows.append(coverage.Reach(f"{w}-operator", by, subject, (side,)))
        for key, node in made["versions"][w]["nodes"].items():
            for k in {_kind(s) for s in node["svs"]}:
                rows.append(coverage.Reach(f"{w}-reference", "any", key, (f"held:{k}",)))
        atoms = made["holdout"][w]["atoms"]
        for path, n in (
            ("fails", atoms["failed"]),
            ("not read", atoms["not_read_on_the_other_half"]),
        ):
            if n:
                rows.append(coverage.Reach(f"{w}-holdout", "any", "atoms", (path,)))
    return rows


def reach_of_the_pilots(records: Path = o.RECORDS_DIR) -> dict:
    """What P, PA, T and the fixtures reach (task 5.6). A fixture's rows are marked so."""
    from . import coverage_fixtures

    rows = []
    for n in ("P", "PA", "T"):
        rows += reached(json.loads((records / f"{n}-widened.json").read_text()))
    pilots = {r.key() for r in rows}
    for name, make in coverage_fixtures.FIXTURES.items():
        _, made = make().through(lambda rows: {})
        rows += [dataclasses.replace(r, writer=f"fixture {name}") for r in reached(made, False)]
    rep = coverage.report(rows)
    seen = {tuple(k.split(" | ")[i] for i in (0, 1, 3)) for k in pilots}
    only = []
    for want in COUNTS_ON:
        if not any(a == want["arm"] and p == want["path"] and want.get("form", f) == f
                   for a, f, p in seen):  # fmt: skip
            only.append(want)
    return {**rep, "counted_on_and_reached_by_a_fixture_alone": only}


# ── the steps ────────────────────────────────────────────────────────


def _records(run: Run, name: str) -> tuple[dict, dict]:
    """A set's seeds and observations: this run's, or entry 02's for a set it saw."""
    if name in sets.SECOND:
        return e._need(run, f"{name}.seeds"), e._need(run, f"{name}.observed")
    first = Store(run.root / e.RUNS)
    seeds = first.get(f"seeded/{name}.seeds")
    # B's observations are the corrected ones, made after entry 02's harness fault.
    mended = Store(run.root / "poc" / "experiment-corrected").get(f"{name}.observed")
    observed = mended or first.get(f"seeded/{name}.observed")
    if seeds is None or observed is None:
        raise Refused(f"entry 02's records of {name} are not here")
    return seeds, observed


def observe(run: Run, log=sys.stderr) -> int:
    todo: list[e.Trial] = []
    for n in sets.SECOND:
        work = o.REPO / "var" / "seeder" / n
        todo += [
            (f"{n}.seeds", lambda n=n, work=work: seeder.seed(n, work, run=run, log=log)),
            (f"{n}.observed",
             lambda n=n: o.observe_set(n, e._need(run, f"{n}.seeds"), run, log)),
        ]  # fmt: skip
    return e.trials(run, todo, log=log)


def count(run: Run, log=sys.stderr) -> int:
    def one(n: str) -> dict:
        return widened_run.count_set(widened_run.Built(n, *_records(run, n), run), log)

    return e.trials(run, [(f"{n}.count", lambda n=n: one(n)) for n in (*sets.SECOND, *SEEN)],
                    log=log)  # fmt: skip


def classify(run: Run, log=sys.stderr) -> int:
    """Every set, each once its own count is committed, and TS first: entry 02's builds are
    under var/ and nothing here makes them again, so what they lack must not stop TS."""

    def one(n: str) -> dict:
        built = widened_run.Built(n, *_records(run, n), run)
        made = widened_run.classify_set(built, run.store.path(f"{n}.count"), run.root, log)
        return {**made, "seen_before": n in SEEN}

    return e.trials(run, [(f"{n}.classified", lambda n=n: one(n)) for n in (*sets.SECOND, *SEEN)],
                    log=log)  # fmt: skip


def report(run: Run, log=sys.stderr) -> int:
    """Every registered figure, as `coverage_report` defines it."""

    def one() -> dict:
        (name,) = sets.SECOND
        seen = {n: e._need(run, f"{n}.classified") for n in SEEN}
        print("fitting the beliefs, some minutes", file=log, flush=True)
        return coverage_report.build(
            name, e._need(run, f"{name}.count"), e._need(run, f"{name}.classified"), seen
        )

    return e.trials(run, [("report", one)], log=log)


def builds_missing() -> list[str]:
    """What R6 reads under var/ and does not find as entry 02 recorded it."""
    out = []
    for n in SEEN:
        seeds, observed = _records(SimpleNamespace(root=o.REPO), n)  # type: ignore[arg-type]
        work = o.REPO / "var" / "seeder" / n
        want = {work / "reference" / f"{s}.wasm": r["sha256"]
                for s, r in seeds["reference"].items()}  # fmt: skip
        about = {m["id"]: m for m in seeds["mutants"]}
        for m in observed["mutants"]:
            for s in m["callers"]:
                path = work / "mutants" / m["id"] / f"{s}.wasm"
                want[path] = about[m["id"]]["builds"][s]["sha256"]
        out += [str(p.relative_to(o.REPO)) for p, sha in want.items()
                if not p.exists() or o._sha(p) != sha]  # fmt: skip
    return out


STEPS = {"observe": observe, "count": count, "classify": classify, "report": report}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="poc.coverage_run")
    parser.add_argument("step", choices=("pilot", "design", "check", *STEPS))
    args = parser.parse_args(argv)
    lower_priority()
    if args.step == "pilot":
        made = reach_of_the_pilots()
        coverage.check_registration(COUNTS_ON, made)
        path = o.RECORDS_DIR / "coverage-pilot.json"
        path.write_text(json.dumps(made, indent=1, sort_keys=True) + "\n")
        print(json.dumps(made["counted_on_and_reached_by_a_fixture_alone"], indent=1))
        return 0
    if args.step == "design":
        print(json.dumps(design(), indent=1))
        return 0
    try:
        run = ready()
        if args.step == "check":
            if gone := builds_missing():
                raise Refused(f"{len(gone)} builds of entry 02's are not here: {gone[:3]}")
            print(f"registered at {run.registration_commit[:10]}, and may run")
            return 0
        return STEPS[args.step](run)
    except (*e.FAULTS, v.NotInVocabulary) as err:
        print(f"refused: {err}", file=sys.stderr)
        return e.EXIT_REFUSED


if __name__ == "__main__":
    # The module's own `main`: run as a script, this file is a second copy of itself,
    # whose `Run` the guard on TS would refuse.
    from poc import coverage_run

    raise SystemExit(coverage_run.main())
