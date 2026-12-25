"""The second coverage run: its registration, its guards and its steps
(second-coverage-run, groups 4 to 6).

    python -m poc.coverage_run check      # whether the registration may run
    python -m poc.coverage_run observe    # seed and observe travel and Slack
    python -m poc.coverage_run count      # functions and defects per family; then commit
    python -m poc.coverage_run classify   # under V0 and V1, with hold-out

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
import json
import sys
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any

from . import coverage, repo_git, seeder, sets, widened_run
from . import experiment as e
from . import observe as o
from . import vocabulary as v
from .polite import lower_priority
from .records import Store

REGISTRATION = "poc/coverage-registration.json"
RUNS = "poc/coverage-runs"
EXCEPTED = (RUNS, REGISTRATION)
OUTCOMES = ("R1", "R2", "R3", "R4", "R5", "R6")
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
        "belief, size_check and fixed are stated": all(
            isinstance(registered.get(k), dict) and registered[k]
            for k in ("belief", "size_check", "fixed")
        ),
        "counts_on names the paths its outcomes count on": bool(registered.get("counts_on")),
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
    """Every set, once every count is this registration's, whole and committed."""
    for n in (*sets.SECOND, *SEEN):
        e._need(run, f"{n}.count")
        widened_run.committed_count(n, run.store.path(f"{n}.count"), _records(run, n)[1], run.root)

    def one(n: str) -> dict:
        built = widened_run.Built(n, *_records(run, n), run)
        made = widened_run.classify_set(built, run.store.path(f"{n}.count"), run.root, log)
        return {**made, "seen_before": n in SEEN}

    return e.trials(run, [(f"{n}.classified", lambda n=n: one(n)) for n in (*sets.SECOND, *SEEN)],
                    log=log)  # fmt: skip


STEPS = {"observe": observe, "count": count, "classify": classify}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="poc.coverage_run")
    parser.add_argument("step", choices=("check", *STEPS))
    args = parser.parse_args(argv)
    lower_priority()
    try:
        run = ready()
        if args.step == "check":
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
