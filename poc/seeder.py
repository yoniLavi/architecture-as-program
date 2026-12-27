"""The experiment's seeder (weave 8.0a, `experiment.md` "The defect corpus").

Seeded defects come from a tool independent of the statement vocabulary (D6 (i)):
`cargo-mutants`, pinned at `VERSION` and installed under the gitignored `var/tools`
(`make seeder-tool`), with its default operators. The tool is used only to *list*
mutants (`--list --json --diff`): it never builds or tests here. This module applies
each mutant itself to a copy of the crates under `var/seeder/`, checks the edit against
the tool's own diff, and builds every subject the mutant's unit feeds into with the
custom step the design names: `cargo build --release --target wasm32-unknown-unknown`,
then `wasm-tools component new`. The repository's tree is never written, so it still
equals `HEAD`.

**Units and attribution.** A subject crate's mutants are its own. A shared crate
(`lib_common` in B, `ws_common` in P) is a unit of its own, and each of its mutants is
built under every subject that depends on it. A subject whose component comes out
byte-identical to the reference does not contain the mutated code (the optimiser dropped
it, or nothing calls it): that subject is not one of the mutant's callers. So which
subjects "call the mutated function" is settled by the binary, not by reading the code.

**What this stage classifies** (the rest is 8.0b's observation and 8.0c's partition):
- `does-not-build`: no subject builds with it (excluded, counted);
- `not-in-any-subject`: it builds, and no subject's component changed;
- `gate-refused`: a caller's component imports differ from the reference's;
- `built`: every caller built with the reference's imports; its behaviour is observed
  at 8.0b.

A mutant has one class. For a shared unit's mutant it is the highest over its callers,
in the order `gate-refused` > `built` > `does-not-build`, and the per-caller classes
are kept beside it as a vector.

Long-running: progress goes to stderr (done/total, elapsed), and the work runs at the
lowest priority with two cargo jobs (the author, 20 December 2026).
"""

from __future__ import annotations

import argparse
import fcntl
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from .polite import lower_priority

REPO = Path(__file__).resolve().parents[1]
VERSION = "27.1.0"
TOOL = REPO / "var" / "tools" / "bin" / "cargo-mutants"
RUST = REPO / "poc" / "sandbox" / "rust"
WIT = REPO / "poc" / "sandbox" / "wit"
TARGET = "wasm32-unknown-unknown"
CARGO_JOBS = 2
BUILD_TIMEOUT_S = 600
MARK = " /* ~ changed by cargo-mutants ~ */"
RECORDS = REPO / "poc" / "seeds"

CLASSES = ("gate-refused", "built", "does-not-build")  # highest first


class SeederFault(RuntimeError):
    """The harness, not a mutant: stops the run."""


# ── listing ──────────────────────────────────────────────────────────


@dataclass(frozen=True)
class Mutant:
    id: str
    unit: str
    file: str  # relative to the Rust workspace
    function: str
    genre: str
    name: str
    start: tuple[int, int]  # (line, column), 1-based
    end: tuple[int, int]  # exclusive
    replacement: str
    diff: str


def tool_version() -> str:
    if not TOOL.exists():
        raise SeederFault(f"{TOOL.relative_to(REPO)} is missing: run `make seeder-tool`")
    out = subprocess.run([str(TOOL), "mutants", "--version"], capture_output=True, text=True)
    return out.stdout.strip().removeprefix("cargo-mutants ").strip()


def list_unit(unit: str, rust: Path = RUST) -> list[Mutant]:
    """The pinned tool's mutants of one package, with its default operators."""
    done = subprocess.run(
        [str(TOOL), "mutants", "--list", "--json", "--diff", "-p", unit],
        cwd=rust,
        capture_output=True,
        text=True,
        timeout=300,
    )
    if done.returncode != 0:
        raise SeederFault(f"cargo-mutants could not list {unit}: {done.stderr[-800:]}")
    out = []
    for m in json.loads(done.stdout):
        span = m["span"]
        out.append(
            Mutant(
                id=hashlib.sha256(m["name"].encode()).hexdigest()[:12],
                unit=m["package"],
                file=m["file"],
                # None for one outside any function, as in the value of a constant.
                function=(m["function"] or {}).get("function_name", ""),
                genre=m["genre"],
                name=m["name"],
                start=(span["start"]["line"], span["start"]["column"]),
                end=(span["end"]["line"], span["end"]["column"]),
                replacement=m["replacement"],
                diff=m["diff"],
            )
        )
    return out


def list_set(set_name: str, unit: str, rust: Path = RUST) -> list[Mutant]:
    """A set's mutants of one of its units, by each operator the set is seeded with."""
    from . import arguments
    from .sets import SETS

    by = SETS[set_name].operators
    return [
        *(list_unit(unit, rust) if "tool" in by else ()),
        *(arguments.mutants(unit, rust) if "arguments" in by else ()),
    ]


def listing_digest(mutants: list[Mutant]) -> str:
    """The identity of a listing: every mutant's id, which hashes its full name."""
    return hashlib.sha256("\n".join(sorted(m.id for m in mutants)).encode()).hexdigest()


def _offset(text: str, line: int, column: int) -> int:
    lines = text.splitlines(keepends=True)
    return sum(len(x) for x in lines[: line - 1]) + column - 1


def apply(source: str, m: Mutant) -> str:
    """The source with the mutant applied as the tool applies it, checked against the
    tool's own diff: its hunks, applied to the source, must give the same lines."""
    a, b = _offset(source, *m.start), _offset(source, *m.end)
    mutated = source[:a] + m.replacement + MARK + source[b:]
    if _patched(source.splitlines(), m.diff) != mutated.splitlines():
        raise SeederFault(f"mutant {m.id} applied unlike the tool's diff: {m.name}")
    return mutated


def _patched(lines: list[str], diff: str) -> list[str] | None:
    """`lines` with a unified diff applied exactly, or None where it does not fit. Not a
    second diff to compare with the first: two right diffs of one edit can differ, and
    `difflib` takes a common line for noise in a file of 200 lines or more, which stopped
    the first registered run at `lib_common`."""
    out, at = [], 0
    for hunk in re.split(r"^(?=@@ )", diff, flags=re.M)[1:]:
        head, *body = hunk.splitlines()
        start = int(re.match(r"@@ -(\d+)", head)[1]) - 1  # type: ignore[index]
        before = [x[1:] for x in body if x[:1] in (" ", "-", "")]
        if start < at or lines[start : start + len(before)] != before:
            return None
        out += lines[at:start] + [x[1:] for x in body if x[:1] in (" ", "+", "")]
        at = start + len(before)
    return out + lines[at:]


# ── building ─────────────────────────────────────────────────────────


@dataclass
class Built:
    ok: bool
    sha256: str = ""
    imports: list[str] = field(default_factory=list)
    error: str = ""


def lock(work: Path) -> Any:
    """Hold a working tree for one run, or refuse it to a second. Released with the
    returned file, or with the process."""
    work.mkdir(parents=True, exist_ok=True)
    held = (work / ".lock").open("w")
    try:
        fcntl.flock(held, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError as e:
        held.close()
        raise SeederFault(f"another run is building in {work}") from e
    return held


def scratch(work: Path) -> Path:
    """A copy of the Rust workspace and its WIT under `work` (the crates' `../../wit`
    path holds). The build directory is kept across runs, beside the copy."""
    tree = work / "tree"
    if tree.exists():
        shutil.rmtree(tree)
    # Fresh modification times (`shutil.copy`, not `copy2`): cargo decides freshness
    # by them, and a copy carrying the repository's old times looked older than the
    # last mutant built into the shared build directory, which was then reused as the
    # reference (found on the first full run).
    copy = shutil.copy
    shutil.copytree(
        RUST, tree / "rust", ignore=shutil.ignore_patterns("target"), copy_function=copy
    )
    shutil.copytree(WIT, tree / "wit", copy_function=copy)
    return tree / "rust"


_clock = [0]


def _write(path: Path, text: str) -> None:
    """Write, and move the file's modification time strictly forward, so cargo never
    takes a build of another version of it as fresh."""
    path.write_text(text)
    _clock[0] = max(_clock[0] + 1_000_000, time.time_ns())
    os.utime(path, ns=(_clock[0], _clock[0]))


def _env(target_dir: Path) -> dict:
    env = {k: v for k, v in os.environ.items() if not k.startswith("CARGO_TARGET")}
    env["CARGO_TARGET_DIR"] = str(target_dir)
    env["CARGO_BUILD_JOBS"] = str(CARGO_JOBS)
    return env


def build(rust: Path, subjects: list[str], target_dir: Path, out: Path) -> dict[str, Built]:
    """Build each subject as a component. One cargo call for all; a failing call is
    retried per subject, so one subject's failure is not charged to another."""
    from .sandbox.host import imports_of

    def cargo(pkgs: list[str]):
        cmd = ["cargo", "build", "--release", "--offline", "--target", TARGET, "--color", "never"]
        for p in pkgs:
            cmd += ["-p", p]
        try:
            return subprocess.run(
                cmd,
                cwd=rust,
                capture_output=True,
                text=True,
                timeout=BUILD_TIMEOUT_S,
                env=_env(target_dir),
            )
        except subprocess.TimeoutExpired:
            return None

    def component(pkg: str) -> Built:
        module = target_dir / TARGET / "release" / f"{pkg}.wasm"
        comp = out / f"{pkg}.wasm"
        done = subprocess.run(
            ["wasm-tools", "component", "new", str(module), "-o", str(comp)],
            capture_output=True,
            text=True,
            timeout=120,
        )
        if done.returncode != 0:
            return Built(False, error="component: " + done.stderr[-500:])
        return Built(
            True,
            hashlib.sha256(comp.read_bytes()).hexdigest(),
            sorted(imports_of(comp)),
        )

    out.mkdir(parents=True, exist_ok=True)
    done = cargo(subjects)
    if done is not None and done.returncode == 0:
        return {p: component(p) for p in subjects}
    if done is not None and ("--offline" in done.stderr and "download" in done.stderr):
        raise SeederFault(f"a crate is not cached offline: {done.stderr[-500:]}")
    result = {}
    for p in subjects:
        one = cargo([p])
        if one is None:
            # A slow machine is not a mutant that does not build.
            raise SeederFault(f"building {p} did not finish in {BUILD_TIMEOUT_S}s")
        elif one.returncode != 0:
            start = one.stderr.find("error")
            result[p] = Built(False, error=one.stderr[max(start, 0) :][:800])
        else:
            result[p] = component(p)
    return result


# ── seeding ──────────────────────────────────────────────────────────


def units_of(set_name: str) -> dict[str, list[str]]:
    """Each unit and the subjects its mutants are built under (`poc/sets.py`)."""
    from .sets import SETS

    return SETS[set_name].units()


def classify(per_caller: dict[str, str]) -> str:
    if not per_caller:
        return "not-in-any-subject"
    return next(c for c in CLASSES if c in per_caller.values())


def seed(
    set_name: str, work: Path, *, units: list[str] | None = None, run: Any = None, log=sys.stderr
) -> dict:
    """Every mutant of a set, built and classified at the gate. A set that is not a pilot
    needs the registered `run`, and its listing must be the one registered."""
    from .sets import allow

    allow(set_name, run)
    lower_priority()
    version = tool_version()
    if version != VERSION:
        raise SeederFault(f"cargo-mutants is {version}, pinned at {VERSION}")
    plan = units_of(set_name)
    if units is not None:
        plan = {u: plan[u] for u in units}
    held = lock(work)  # noqa: F841  (released when the run ends)
    rust = scratch(work)
    # This tree's own: two trees building crates of one name into one directory take each
    # other's artifacts, which the byte-for-byte check caught when a pilot ran beside P.
    target_dir = work / "target"
    t0 = time.monotonic()

    def say(text: str) -> None:
        print(f"[{time.monotonic() - t0:7.0f}s] {text}", file=log, flush=True)

    all_subjects = sorted({s for subs in plan.values() for s in subs})
    say(f"reference build of {len(all_subjects)} subjects…")
    reference = build(rust, all_subjects, target_dir, work / "reference")
    for subj, b in reference.items():
        if not b.ok:
            raise SeederFault(f"the reference {subj} does not build: {b.error}")
        shipped = REPO / "poc" / "sandbox" / "wasm" / f"{subj}.wasm"
        from .sandbox.host import imports_of

        if sorted(imports_of(shipped)) != b.imports:
            raise SeederFault(f"the reference {subj} imports differ from the shipped one")

    mutants = [m for unit in plan for m in list_set(set_name, unit, rust)]
    if len({m.id for m in mutants}) != len(mutants):
        raise SeederFault("two mutants share an id")
    if run is not None and listing_digest(mutants) != run.registered["mutants"][set_name]:
        raise SeederFault(f"{set_name}'s mutants are not the ones registered")
    say(f"{len(mutants)} mutants over {len(plan)} units")
    records = []
    for k, m in enumerate(mutants, start=1):
        if run is not None:
            run.before_trial()
        path = rust / m.file
        source = path.read_text()
        _write(path, apply(source, m))
        try:
            subjects = plan[m.unit]
            built = build(rust, subjects, target_dir, work / "mutants" / m.id)
        finally:
            _write(path, source)
        per_caller, builds = {}, {}
        for subj in subjects:
            b, r = built[subj], reference[subj]
            builds[subj] = asdict(b)
            if not b.ok:
                per_caller[subj] = "does-not-build"
            elif b.sha256 == r.sha256:
                continue  # this subject does not contain the mutated code
            elif b.imports != r.imports:
                per_caller[subj] = "gate-refused"
            else:
                per_caller[subj] = "built"
        cls = classify(per_caller)
        # a mutant that fails under every subject is `does-not-build`, and one that
        # builds only where it is absent is `not-in-any-subject`
        if not per_caller and not all(b["ok"] for b in builds.values()):
            cls = "does-not-build"
        records.append(
            {
                **{k2: v for k2, v in asdict(m).items() if k2 != "diff"},
                "class": cls,
                "per_caller": per_caller,
                "builds": {
                    s: {"ok": b["ok"], "sha256": b["sha256"], "imports": b["imports"]}
                    for s, b in builds.items()
                },
            }
        )
        say(f"{k}/{len(mutants)} {m.unit} {m.genre:16} {cls:20} {m.function}")
    # The reference again, after every mutant: it must come out byte for byte, or some
    # build above may have been of another version of a file.
    again = build(rust, all_subjects, target_dir, work / "reference-again")
    for subj in all_subjects:
        if again[subj].sha256 != reference[subj].sha256:
            raise SeederFault(f"the reference {subj} did not rebuild byte for byte")
    say("the reference rebuilt byte for byte")
    from .sets import SETS

    return {
        "set": set_name,
        **({"operators": list(by)} if (by := SETS[set_name].operators) != ("tool",) else {}),
        "tool": {"name": "cargo-mutants", "version": version, "operators": "default"},
        "build": f"cargo build --release --target {TARGET}; wasm-tools component new",
        "reference": {s: {"sha256": b.sha256, "imports": b.imports} for s, b in reference.items()},
        "units": {u: {"subjects": subs, "lines": code_lines(rust, u)} for u, subs in plan.items()},
        "mutants": records,
    }


def code_lines(rust: Path, unit: str) -> int:
    """Lines of code in a unit's sources: not blank, not wholly a comment."""
    n = 0
    for path in sorted((rust / unit / "src").rglob("*.rs")):
        for line in path.read_text().splitlines():
            s = line.strip()
            if s and not s.startswith("//"):
                n += 1
    return n


def summary(record: dict) -> dict:
    """Mutants per line per unit, and the classes' counts."""
    by_unit: dict[str, dict] = {}
    for unit, u in record["units"].items():
        ms = [m for m in record["mutants"] if m["unit"] == unit]
        counts: dict[str, int] = {}
        for m in ms:
            counts[m["class"]] = counts.get(m["class"], 0) + 1
        by_unit[unit] = {
            "mutants": len(ms),
            "lines": u["lines"],
            "lines_per_mutant": round(u["lines"] / len(ms), 1) if ms else None,
            "classes": counts,
        }
    total_m = sum(u["mutants"] for u in by_unit.values())
    total_l = sum(u["lines"] for u in by_unit.values())
    return {
        "units": by_unit,
        "mutants": total_m,
        "lines": total_l,
        "lines_per_mutant": round(total_l / total_m, 1) if total_m else None,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="poc.seeder")
    parser.add_argument("set", choices=("P", "PA", "T"))
    parser.add_argument("--unit", action="append", help="seed only these units")
    parser.add_argument("--out", help="write the record here (default: poc/seeds/<set>.json)")
    args = parser.parse_args(argv)
    work = REPO / "var" / "seeder" / args.set
    record = seed(args.set, work, units=args.unit)
    record["summary"] = summary(record)
    out = Path(args.out) if args.out else RECORDS / f"{args.set}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(record, indent=1, sort_keys=True) + "\n")
    print(json.dumps(record["summary"], indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
