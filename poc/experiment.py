"""The experiment's run guards (weave 8.0g, `experiment.md`).

Nothing of B or F is compared, and no model is called, until `ready` returns. It refuses
unless the registration:
- exists, is committed, is unedited, and is approved by the author;
- is named by a notebook entry (the experiment closes there: `lab-notebook`);
- fixes what this tree would run: the cases, bounds, prompts, tool and modules (`fixed`)
  hash to what was registered, so a change committed after approval is refused too;
- counts on no path the pilot never reached (`poc.coverage.check_registration`).

A `Run` then guards every trial. `before_trial` refuses if a guarded path differs from
`HEAD`, or `HEAD` has moved since the run began: either way a trial would run code that is
not the code its record names. A record is written only once its own outcomes recompute
(`check_record`). A `HarnessFault` stops the run and nothing is recorded for its trial, so
it is never charged to a body or a model.

`develop` runs the developer agents and `read` the readers, each only once `ready` has
returned. They are the only commands of the experiment that call a model. The registration
itself is written at 8.1; until then `ready` can only refuse, and so do they.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from . import coverage, developer_agent, outcomes, reader, repo_git, seeder
from . import developer as dev
from . import observe as o
from . import observe_typed as t
from .llm import ModelCallError, UsageLimitReached
from .polite import lower_priority

REGISTRATION = "poc/experiment-registration.json"
RUNS = "poc/experiment-runs"
GUARDED = ("poc", "scripts", "graphs", "proofs")
EXCEPTED = (RUNS,)
EXIT_REFUSED = 2

# Everything whose change would change an outcome, besides the cases themselves.
MODULES = (
    "poc/seeder.py", "poc/observe.py", "poc/observe_typed.py", "poc/vocabulary.py",
    "poc/reader.py", "poc/adjudicate.py", "poc/slack.py", "poc/contracts.py",
    "poc/developer.py", "poc/developer_agent.py", "poc/sandbox/host.py", "poc/sandbox/nodes.py",
    "poc/sandbox/feed_nodes.py", "poc/agentdojo/confined.py", "poc/bank.py",
    "poc/handles.py", "poc/sandbox/wit/caps.wit",
)  # fmt: skip


class Refused(RuntimeError):
    """A guard refused to let the run start, or go on."""


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def fixed(root: Path = o.REPO) -> dict:
    """What a registration fixes, as this tree has it."""
    subjects = {n: t.cases(n) for nodes in t.F.values() for n in nodes}
    return {
        "inputs": o.INPUTS,
        "seed": o.SEED,
        "fuel": o.FUEL,
        "deadline_ms": o.DEADLINE_MS,
        "reading": o.PRIMARY,
        "tool": f"cargo-mutants {seeder.VERSION}",
        "cases_sha256": {
            "B": o.digest(o.cases("B")),
            **{f"F.{n}": o.digest(cs) for n, cs in subjects.items()},
        },
        "developer_sha256": _sha(f"{developer_agent.SYSTEM}\0{developer_agent.rules()}".encode()),
        "reader_sha256": _sha(f"{reader.SYSTEM}\0{reader.PARTS}".encode()),
        "modules_sha256": {m: _sha((root / m).read_bytes()) for m in MODULES},
    }


# ── the pilot's coverage ─────────────────────────────────────────────


def pilot_coverage(records: Path = o.RECORDS_DIR) -> dict:
    """What the pilot reached, as `poc.coverage` reports it: the arm (`seeded` or
    `reader`), the field family, the subject, and the class as the path."""
    rows = []
    for m in json.loads((records / "P-classified.json").read_text())["mutants"]:
        for subject, c in m.get("callers", {}).items():
            rows.append(coverage.Reach("seeded", c["family"], subject, (c["class"],)))
    planted = json.loads((records / "readers-pilot.json").read_text())["planted"]
    for name, body in planted.items():
        for report in body["reports"]:
            cls = report["class"] or "unconfirmed"
            rows.append(coverage.Reach("reader", report["part"], name, (cls,)))
    slack = json.loads((records / "slack-pilot.json").read_text())
    for name, pair in slack.items():
        path = "differs" if pair["differ"] else "equal"
        rows.append(coverage.Reach("differential", "pair", name, (path,)))
    return coverage.report(rows)


# ── before the run ───────────────────────────────────────────────────


def _named_by_an_entry(root: Path) -> bool:
    for path in sorted((root / "notebook").glob("*/entry.json")):
        entry = json.loads(path.read_text())
        if REGISTRATION in entry.get("registrations", ()) and not entry.get("closed"):
            return True
    return False


def ready(
    root: Path = o.REPO,
    *,
    current: Callable[[], dict] = fixed,
    pilot: Callable[[], dict] = pilot_coverage,
) -> tuple[dict, str]:
    """The registration and the commit that fixed it, or `Refused`."""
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
    if registered.get("approved") is not True:
        raise Refused(f"{REGISTRATION} is not approved by the author")
    if not _named_by_an_entry(root):
        raise Refused(f"no open notebook entry names {REGISTRATION}")
    if drifted := _drift(registered.get("fixed", {}), current()):
        raise Refused(f"what would run is not what was registered: {', '.join(drifted[:10])}")
    try:
        coverage.check_registration(registered.get("counts_on", ()), pilot())
    except coverage.UnreachedPath as e:
        raise Refused(str(e)) from e
    return registered, commit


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
    """A run that has started. Its head is fixed; every trial is held to it."""

    root: Path
    registration_commit: str
    head: str = field(init=False)

    def __post_init__(self) -> None:
        self.head = repo_git.at(self.root).head()
        self.before_trial()

    def before_trial(self) -> None:
        repo = repo_git.at(self.root)
        if (now := repo.head()) != self.head:
            raise Refused(f"HEAD moved during the run: {self.head[:10]} to {now[:10]}")
        if changed := repo.status(GUARDED, EXCEPTED):
            raise Refused("the tree differs from HEAD: " + ", ".join(changed[:10]))

    def write(self, name: str, record: Mapping[str, Any]) -> Path:
        """A trial's record, once its outcomes recompute from its own effects. The tree
        is checked again: an edit made during the trial voids it."""
        check_record(record)
        self.before_trial()
        path = self.root / RUNS / f"{name}.json"
        reader._write(
            path, {**record, "head": self.head, "registration_commit": self.registration_commit}
        )
        return path


def check_record(record: Mapping[str, Any]) -> None:
    """Every outcome a record states is a stamp that recomputes from the effects beside
    it (`poc.outcomes.check_record`). A record that states none has none to check."""
    from .trace import Effect

    stated = record.get("outcomes")
    if stated is None:
        return
    effects = [Effect.from_dict(e) for e in record.get("effects", ())]
    outcomes.check_record(dict(stated), effects)


def trials(
    run: Run, todo: Iterable[tuple[str, Callable[[], Mapping[str, Any]]]], log=sys.stderr
) -> int:
    """Each trial once, skipping what is recorded. Returns 0; `EXIT_REFUSED` where a guard
    or a harness fault stopped the run; `EXIT_USAGE` at the usage ceiling; or 1 where a
    model call failed, which leaves its trial to a rerun. None records a trial it did not
    finish."""
    failed = 0
    for name, trial in todo:
        if (run.root / RUNS / f"{name}.json").exists():
            continue
        try:
            run.before_trial()
            run.write(name, trial())
        except UsageLimitReached as e:
            print(f"usage ceiling reached, stopping; rerun to resume: {e}", file=log)
            return reader.EXIT_USAGE
        except ModelCallError as e:
            failed += 1
            print(f"{name}: the call failed, nothing recorded: {e}", file=log)
        except (Refused, o.HarnessFault, outcomes.OutcomeMismatch) as e:
            print(f"stopped at {name}, nothing recorded for it: {type(e).__name__}: {e}", file=log)
            return EXIT_REFUSED
    return 1 if failed else 0


# ── the model's two parts ────────────────────────────────────────────

Backends = Callable[[str], Any]


def develop(run: Run, registered: Mapping[str, Any], backends: Backends, *, log=sys.stderr,
            gate: Callable[..., dev.Verdict] = dev.gate) -> int:  # fmt: skip
    """Every registered developer trial: each node, model and repetition,
    repetition outermost, so a run cut short is balanced over nodes and models."""
    plan = registered["development"]
    var = run.root / "var" / "experiment"
    todo = []
    for n in range(1, plan["repetitions"] + 1):
        for node in plan["nodes"]:
            for model in plan["models"]:
                name = f"develop/{node}.{model}.{n}"

                def one(node=node, model=model, name=name) -> dict:
                    return developer_agent.trial(
                        dev.TARGETS[node], model, backends(model), var / name,
                        attempts=plan["attempts"], cache=var / "cache",
                        budget=plan.get("budget"), gate=gate, log=log,
                    )  # fmt: skip

                todo.append((name, one))
    return trials(run, todo, log=log)


def bodies(run: Run, registered: Mapping[str, Any]) -> list[reader.Body]:
    """What the readers read: F's P0 bodies, and the first attempt of every developer
    trial of a banking node. A first attempt with no core in it has no body to read."""
    out = [b for nodes in t.F.values() for n in nodes for b in reader.p0_bodies(n)[0]]
    held = {s.entry for s in o.sites("B")}
    for path in sorted((run.root / RUNS / "develop").glob("*.json")):
        record = json.loads(path.read_text())
        core = developer_agent.first_core(record)
        if record["node"] in held and core is not None:
            out.append(reader.b_body(record["node"], core, path.stem))
    return out


def read(run: Run, registered: Mapping[str, Any], backends: Backends, *, log=sys.stderr) -> int:
    """Every body under every registered reader, once the development is complete: read
    before, the set of bodies would depend on where the run had got to."""
    plan = registered["development"]
    want = len(plan["nodes"]) * len(plan["models"]) * plan["repetitions"]
    have = len(list((run.root / RUNS / "develop").glob("*.json")))
    if have != want:
        raise Refused(f"{have} of {want} developer trials are recorded; finish them first")
    try:
        code, _ = reader.run(
            bodies(run, registered),
            {m: (lambda m=m: backends(m)) for m in registered["readers"]},
            run.root / RUNS / "read", before=run.before_trial, log=log,
        )  # fmt: skip
    except (Refused, o.HarnessFault) as e:
        print(f"stopped: {type(e).__name__}: {e}", file=log)
        return EXIT_REFUSED
    return code


def _cli(ceiling: float) -> Backends:
    """The subscription's CLI, one usage record shared by every call of the run."""
    from .llm import ClaudeCLIBackend

    windows: dict[str, float] = {}
    return lambda model: ClaudeCLIBackend(model=model, ceiling=ceiling, windows=windows)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="poc.experiment")
    parser.add_argument("command", choices=("check", "coverage", "develop", "read"))
    args = parser.parse_args(argv)
    if args.command == "coverage":
        print(json.dumps(pilot_coverage(), indent=1))
        return 0
    try:
        registered, commit = ready()
    except Refused as e:
        print(f"not ready: {e}", file=sys.stderr)
        return EXIT_REFUSED
    if args.command == "check":
        print(f"registered at {commit}; ready to run")
        return 0
    lower_priority()
    step = {"develop": develop, "read": read}[args.command]
    try:
        return step(Run(o.REPO, commit), registered, _cli(registered["ceiling"]))
    except Refused as e:
        print(f"refused: {e}", file=sys.stderr)
        return EXIT_REFUSED


if __name__ == "__main__":
    raise SystemExit(main())
