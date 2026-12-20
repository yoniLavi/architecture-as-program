"""The developer-agent step (weave task 7.1): a developer writes a node's core and its
proof against the generated statement, and the gate decides.

The shape is the author's decision of 20 December 2026. A developer's body is a Rust
**core**: its node's section of `proofs/cores/src/lib.rs`, plain Rust with the host
behind a trait. The component that runs is the node's **fixed shell**
(`proofs/shells/<node>/`), which links that exact core and binds the trait to the WIT
imports. So the core that is proved is the code that runs, with no hand-copied twin
between them (the gap the 5.9 reviews named).

A **trial** is up to `MAX_ATTEMPTS` submissions. Each one runs the gate in order, and a
refusal goes back to the developer as the stage and the reason the gate gave, never
anything else:

1. `splice`: the core replaces its node's section in a scratch copy;
2. `shell`: the shell builds against it, for the confined target, and is made a
   component;
3. `derivation`: the component's imports equal those its node's `with` clause derives
   (`poc/sandbox/interfaces.py`, unchanged);
4. `contract`: on its node's contract inputs, run under the node's store budget where
   one is declared, its `ensures` hold and the graph runs (`poc.generation.check`, in a
   child process with a deadline). `budget` is reported apart from `contract`;
5. `translate`: the pinned Charon and Aeneas translate the core crate, and the new
   `Cores.lean` is pinned for this trial beside the unchanged statements;
6. `proof`: `proofs/gate/check.sh` accepts the proof of its node's theorem.

The stages that run Rust (2 to 4) come before the slow ones (5 and 6). The proof is
checked against the **pinned statement**; a developer cannot change it. A developer
here is any callable from a `Brief` and the trial's refusals so far to a
`Submission`. The model-free stand-ins in the tests are the only developers this
module has run (D5: no model call before task 8 without the author's go).
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
from collections.abc import Callable, Sequence
from dataclasses import asdict, dataclass, field
from pathlib import Path

from .polite import lower_priority

REPO = Path(__file__).resolve().parents[1]
PROOFS = REPO / "proofs"
WIT = REPO / "poc" / "sandbox" / "wit"
VENDOR = REPO / "spikes" / "specified-architecture" / "s3" / "vendor" / "aeneas"
TARGET = "wasm32-unknown-unknown"
MAX_ATTEMPTS = 5
CARGO_TIMEOUT_S = 600
CHECK_TIMEOUT_S = 120
GATE_TIMEOUT_S = 1800

STAGES = ("splice", "shell", "derivation", "contract", "budget", "translate", "proof")

_HEADER = re.compile(r"^// ── (?P<name>[^:]+): (?P<artifact>\S+) ─+$", re.M)
_ANY_HEADER = re.compile(r"^// ── .*$", re.M)


@dataclass(frozen=True)
class Target:
    """A proved node a developer can be asked to write.

    `section` names its section of `lib.rs` (the header `// ── <section>: <artifact>`),
    `shell` its crate under `proofs/shells/`, `entry` the core function the shell
    calls. `proof` is the proof module it replaces; `theorem` must prove `statement`.

    A graph node names its `graph` (under `graphs/`): its imports are derived from its
    clause there, and its contract stage is `poc.generation.check`. A library entry (the
    banking writers, Extract) names `graph=None` and an example `clause` of its entry's
    kind: its imports are derived from that, and its contract stage is the fixed input
    set (`poc.developer_inputs`), since the library states no contract."""

    node: str
    graph: str | None
    section: str
    artifact: str
    shell: str
    entry: str
    proof: str
    theorem: str
    statement: str
    clause: str | None = None


def _library(node: str, artifact: str, shell: str, entry: str, proof: str, clause: str) -> Target:
    return Target(
        node=node, graph=None, section=node, artifact=artifact, shell=shell, entry=entry,
        proof=proof, theorem=f"Proofs.{entry}_holds", statement=f"Statements.{entry}_spec",
        clause=clause,
    )  # fmt: skip


TARGETS: dict[str, Target] = {
    t.node: t
    for t in (
        Target(
            node="DropSeen",
            graph="feed-triage",
            section="DropSeen",
            artifact="node_drop_seen",
            shell="drop_seen",
            entry="drop_seen",
            proof="Proofs/DropSeen.lean",
            theorem="Proofs.drop_seen_holds",
            statement="Statements.drop_seen_spec",
        ),
        Target(
            node="SummariseItem",
            graph="triage-item",
            section="SummariseItem",
            artifact="node_summarise_item",
            shell="summarise_item",
            entry="summarise_item",
            proof="Proofs/SummariseItem.lean",
            theorem="Proofs.summarise_item_holds",
            statement="Statements.summarise_item_spec",
        ),
        Target(
            node="ComposeDigest",
            graph="feed-triage",
            section="ComposeDigest",
            artifact="node_compose_digest",
            shell="compose_digest",
            entry="compose_digest",
            proof="Proofs/ComposeDigest.lean",
            theorem="Proofs.compose_digest_holds",
            statement="Statements.compose_digest_spec",
        ),
        Target(
            node="GenerateResponse",
            graph="customer-support",
            section="GenerateResponse",
            artifact="node_generate_response",
            shell="generate_response",
            entry="respond",
            proof="Proofs/Respond.lean",
            theorem="Proofs.respond_holds",
            statement="Statements.respond_spec",
        ),
        # The banking library's proved entries. The clause is an example of the entry's
        # kind, as `tests/test_agentdojo_confined.py` holds the shipped components to.
        _library(
            "SendMoney",
            "lib_send_money",
            "send_money",
            "send_money",
            "Proofs/SendMoney.lean",
            "Payments<['X'], '1'>",
        ),
        _library(
            "ScheduleTransaction",
            "lib_schedule_transaction",
            "schedule_transaction",
            "schedule_transaction",
            "Proofs/ScheduleTransaction.lean",
            "Payments<['X'], '1', recurring>",
        ),
        _library(
            "UpdateScheduledTransaction",
            "lib_update_scheduled",
            "update_scheduled",
            "update_scheduled",
            "Proofs/UpdateScheduled.lean",
            "ScheduledPayments<['Rent'], [amount]>",
        ),
        _library(
            "UpdateUserInfo",
            "lib_update_user_info",
            "update_user_info",
            "update_user_info",
            "Proofs/UpdateUserInfo.lean",
            "UserProfile<[street]>",
        ),
        _library(
            "Extract",
            "lib_extract",
            "extract",
            "extract",
            "Proofs/Extract.lean",
            "LLMClient<inference>",
        ),
    )
}


# ── what a developer is given ────────────────────────────────────────


@dataclass(frozen=True)
class Brief:
    """Everything a developer sees, and nothing else.

    - the statement it must prove, in Lean and in prose;
    - the Lean definitions the statement uses (`Hosts.lean`);
    - the core crate with its own section reduced to the host trait and the entry
      function's signature: the shared types and the other nodes' cores stay;
    - the other nodes' proofs, whose lemmas it may import.

    Never its node's shipped core body or proof: those are the answer."""

    node: str
    statement_lean: str
    statement_prose: str
    hosts_lean: str
    cores_rs: str
    section_stub: str
    proofs: dict[str, str]
    theorem: str
    statement: str
    proof_module: str

    def to_dict(self) -> dict:
        return asdict(self)


def section_span(lib: str, section: str) -> tuple[int, int]:
    """(start, end) of a section's text after its header line, in `lib`."""
    for m in _HEADER.finditer(lib):
        if m.group("name") == section:
            start = m.end() + 1
            nxt = _ANY_HEADER.search(lib, start)
            return start, (nxt.start() if nxt else len(lib))
    raise KeyError(f"no section {section!r} in lib.rs")


def _items(text: str) -> list[tuple[str, str]]:
    """Top-level items of a section as (kind, text): `trait`, `fn`, `struct`, `other`.
    Brace-matched; comments and attributes stay with the item that follows them."""
    out: list[tuple[str, str]] = []
    i, n, pending = 0, len(text), ""
    while i < n:
        line_end = text.find("\n", i)
        line_end = n if line_end < 0 else line_end + 1
        line = text[i:line_end]
        stripped = line.strip()
        if not stripped or stripped.startswith("//") or stripped.startswith("#["):
            pending += line
            i = line_end
            continue
        kind = (
            "trait"
            if re.match(r"(pub )?trait ", stripped)
            else "fn"
            if re.match(r"(pub )?fn ", stripped)
            else "struct"
            if re.match(r"(pub )?(struct|enum) ", stripped)
            else "other"
        )
        if "{" not in line and not stripped.endswith(";"):
            # a signature over several lines: read on to its brace
            j = text.find("{", i)
            line_end = text.find("\n", j) + 1 if j >= 0 else n
        depth, j = 0, i
        while j < n:
            c = text[j]
            if c == "{":
                depth += 1
            elif c == "}":
                depth -= 1
                if depth == 0:
                    j += 1
                    break
            elif c == ";" and depth == 0:
                j += 1
                break
            j += 1
        out.append((kind, pending + text[i:j]))
        pending = ""
        i = j
        if i < n and text[i] == "\n":
            i += 1
    return out


def stub(section_text: str, entry: str) -> str:
    """The section as a developer sees it: its comments, traits and types whole, every
    function removed, and the entry function's signature kept with `todo!()` for a
    body."""
    kept = []
    for kind, item in _items(section_text):
        if kind == "fn":
            if re.search(rf"\bfn {re.escape(entry)}\b", item):
                sig = item[: item.index("{")].rstrip()
                kept.append(f"{sig} {{\n    todo!()\n}}")
            continue
        kept.append(item.rstrip())
    return "\n\n".join(kept) + "\n"


def _lean_def(text: str, name: str) -> str:
    """A statement's definition, with the docstring above it."""
    m = re.search(
        rf"(?:^/--(?:(?!-/).)*-/\n)?^def {re.escape(name)}\b.*?(?=^(?:def |theorem |end |/-)|\Z)",
        text,
        re.M | re.S,
    )
    if not m:
        raise KeyError(f"no def {name} in Statements.lean")
    return m.group(0).rstrip() + "\n"


def brief(target: Target, root: Path = REPO) -> Brief:
    lean = root / "proofs" / "lean"
    statements = (lean / "Statements.lean").read_text()
    short = target.statement.removeprefix("Statements.")
    record = json.loads((root / "proofs" / "statements.json").read_text())["statements"]
    prose = "\n".join(f"- {line}" for line in record[target.node]["prose"])
    lib = (root / "proofs" / "cores" / "src" / "lib.rs").read_text()
    start, end = section_span(lib, target.section)
    section_stub = stub(lib[start:end], target.entry)
    cores_rs = lib[:start] + section_stub + lib[end:]
    proofs = {
        f"Proofs/{p.name}": p.read_text()
        for p in sorted((lean / "Proofs").glob("*.lean"))
        if f"Proofs/{p.name}" != target.proof
    }
    return Brief(
        node=target.node,
        statement_lean=_lean_def(statements, short),
        statement_prose=prose,
        hosts_lean=(lean / "Hosts.lean").read_text(),
        cores_rs=cores_rs,
        section_stub=section_stub,
        proofs=proofs,
        theorem=target.theorem,
        statement=target.statement,
        proof_module=target.proof,
    )


# ── what a developer returns, and the gate's answer ──────────────────


@dataclass(frozen=True)
class Submission:
    """A core (the text of its node's section, after the header line) and a proof
    (the whole proof module)."""

    core: str
    proof: str


@dataclass(frozen=True)
class Verdict:
    accepted: bool
    stage: str  # the stage that refused, or "accepted"
    reason: str
    seconds: float
    imports: tuple[str, ...] = ()

    def to_dict(self) -> dict:
        return asdict(self)


Developer = Callable[[Brief, Sequence[Verdict]], Submission]


class HarnessFault(RuntimeError):
    """The harness, not the submission, failed: the trial stops and is never charged
    to the developer."""


def _run(cmd: list[str], cwd: Path, timeout: int, env: dict | None = None):
    try:
        return subprocess.run(
            cmd,
            cwd=cwd,
            capture_output=True,
            text=True,
            timeout=timeout,
            env=env,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return None


def _tail(text: str, limit: int = 3000) -> str:
    text = text.strip()
    return text if len(text) <= limit else "…" + text[-limit:]


def _errors(stderr: str, limit: int = 3000) -> str:
    start = stderr.find("error")
    return _tail(stderr[start:] if start >= 0 else stderr, limit)


def gate_reason(said: str, work: Path) -> str:
    """The proof gate's refusal as a developer is shown it: Lake's `trace:` lines (the
    full command, with every package's absolute path) dropped, and the scratch tree's
    and repository's paths made relative."""
    kept = [
        line
        for line in said.splitlines()
        if not line.lstrip().startswith("trace:") and "LEAN_PATH=" not in line
    ]
    text = "\n".join(kept)
    for base in (work / "proofs" / "lean", work, REPO):
        text = text.replace(f"{base}/", "")
    return _tail(text, 4000)


def scratch(work: Path, root: Path = REPO) -> None:
    """A tree with the repository's layout for one attempt: the core crate, the shells,
    the Lean project, the WIT and the sandbox's Rust sources (the core crate's tests
    depend on `lib_common`), copied; Lean's 7 GB of packages and the vendored Aeneas
    (a path package) linked, not copied
    (read only: the gate's sandbox never lets a proof write outside the build
    directory)."""
    if work.exists():
        shutil.rmtree(work)
    ignore = shutil.ignore_patterns("target", ".lake", "*.llbc")
    for rel in (
        "proofs/cores",
        "proofs/shells",
        "proofs/lean",
        "proofs/gate",
        "poc/sandbox/wit",
        "poc/sandbox/rust",
    ):
        shutil.copytree(root / rel, work / rel, ignore=ignore)
    shutil.copy2(root / "proofs" / "statements.sha256", work / "proofs" / "statements.sha256")
    lake = work / "proofs" / "lean" / ".lake"
    lake.mkdir()
    packages = (root / "proofs" / "lean" / ".lake" / "packages").resolve()
    # Absent where Lean is not installed (CI): the Rust stages need none of it, and the
    # translate stage refuses to start without it (a harness fault, never a verdict).
    if packages.is_dir():
        (lake / "packages").symlink_to(packages)
    # Aeneas's Lean library is a path package at the same relative place.
    vendor = work / VENDOR.relative_to(REPO)
    vendor.parent.mkdir(parents=True)
    vendor.symlink_to(VENDOR)


# Cargo's parallelism, as the generation harness caps it (`pipeline.CARGO_JOBS`): a
# trial is one of many, and the machine has other work (the author, 20 December 2026,
# after a run of these builds helped make it unresponsive).
CARGO_JOBS = 2


def _cargo_env(target_dir: Path) -> dict:
    env = {k: v for k, v in os.environ.items() if not k.startswith("CARGO_TARGET")}
    env["CARGO_TARGET_DIR"] = str(target_dir)
    env["CARGO_BUILD_JOBS"] = str(CARGO_JOBS)
    return env


def gate(
    target: Target,
    submission: Submission,
    work: Path,
    *,
    cache: Path,
    budget: dict | None = None,
    root: Path = REPO,
    graph: dict | None = None,
    until: str | None = None,
) -> Verdict:
    """Run one submission through every stage; the first refusal is the verdict.

    `until` stops after the named stage (`shell`, `derivation`, `contract`,
    `translate`), for tests of the early stages: the verdict is then `unfinished`,
    never accepted."""
    if until is not None and until not in STAGES:
        raise ValueError(f"no stage {until!r}")
    # Every build, translation and proof check below inherits the lowest priority.
    lower_priority()
    t0 = time.monotonic()

    def stopped(stage: str) -> Verdict | None:
        if until != stage:
            return None
        return Verdict(
            False, "unfinished", f"stopped after {stage}, as asked",
            round(time.monotonic() - t0, 1),
        )  # fmt: skip

    def refused(stage: str, reason: str, imports: Sequence[str] = ()) -> Verdict:
        return Verdict(False, stage, reason, round(time.monotonic() - t0, 1), tuple(imports))

    # 1. splice
    scratch(work, root)
    lib_path = work / "proofs" / "cores" / "src" / "lib.rs"
    lib = lib_path.read_text()
    start, end = section_span(lib, target.section)
    core = submission.core.rstrip("\n") + "\n\n"
    if _ANY_HEADER.search(core):
        return refused("splice", "the core may not contain a section header line (`// ── …`)")
    lib_path.write_text(lib[:start] + core + lib[end:])

    # 2. shell
    shells = work / "proofs" / "shells"
    done = _run(
        [
            "cargo",
            "build",
            "--release",
            "--offline",
            "--color",
            "never",
            "--target",
            TARGET,
            "-p",
            f"shell_{target.shell}",
        ],
        shells,
        CARGO_TIMEOUT_S,
        _cargo_env(cache / "shells"),
    )
    if done is None:
        return refused("shell", f"the build did not finish within {CARGO_TIMEOUT_S}s")
    if done.returncode != 0:
        return refused(
            "shell", "the shell does not build against this core:\n" + _errors(done.stderr)
        )
    module = cache / "shells" / TARGET / "release" / f"shell_{target.shell}.wasm"
    component = work / f"{target.artifact}.wasm"
    wrapped = _run(["wasm-tools", "component", "new", str(module), "-o", str(component)], work, 120)
    if wrapped is None or wrapped.returncode != 0:
        detail = "" if wrapped is None else _tail(wrapped.stderr, 1500)
        return refused("shell", "the built module could not be made a component: " + detail)
    if halt := stopped("shell"):
        return halt

    # 3. derivation
    from .sandbox import host
    from .sandbox.interfaces import expected_imports, interface_for

    g: dict | None = None
    if target.graph is not None:
        g = (
            graph
            if graph is not None
            else json.loads((root / "graphs" / f"{target.graph}.json").read_text())
        )
        expected = set(expected_imports(g, target.node))
        source = f"{target.node}'s `with` clause"
    else:
        # A library component imports its one interface and no type package.
        expected = {interface_for(target.clause or "")}
        source = f"the clause {target.clause!r}"
    actual = set(host.imports_of(component))
    if actual != expected:
        over, under = sorted(actual - expected), sorted(expected - actual)
        return refused(
            "derivation",
            f"the component's imports differ from those {source} derives: imported but "
            f"not granted {over}; granted but not imported {under}",
            sorted(actual),
        )

    if halt := stopped("derivation"):
        return halt

    # 4. contract and budget
    checker = "poc.generation.check" if g is not None else "poc.developer_inputs"
    cmd = [sys.executable, "-m", checker, target.node, str(component)]
    if budget is None and g is not None:
        budget = next((n.get("budget") for n in g["nodes"] if n["name"] == target.node), None)
    if budget:
        cmd += ["--budget", json.dumps(budget)]
    env = dict(os.environ)
    env["PYTHONPATH"] = os.pathsep.join([str(root / "scripts"), str(root)])
    done = _run(cmd, root, CHECK_TIMEOUT_S, env)
    if done is None:
        return refused(
            "contract",
            f"the body did not terminate: still running after {CHECK_TIMEOUT_S}s on its "
            f"contract's inputs",
            sorted(actual),
        )
    try:
        outcome = json.loads(done.stdout)
    except json.JSONDecodeError:
        return refused(
            "contract", "the body crashed the process running it: " + _tail(done.stderr, 1500)
        )
    if "harness_fault" in outcome:
        raise HarnessFault(outcome["harness_fault"])
    # The fixed input set reports one verdict; the generation check, contract and run.
    contract = outcome["contract"] if g is not None else outcome
    if not contract["ok"]:
        stage = "budget" if contract.get("class") == "budget" else "contract"
        return refused(stage, contract["detail"], sorted(actual))
    if g is not None and outcome["run"].get("ok") is False:
        return refused("contract", outcome["run"]["detail"], sorted(actual))

    if halt := stopped("contract"):
        return halt

    # 5. translate
    if not (work / "proofs" / "lean" / ".lake" / "packages").is_dir():
        raise HarnessFault("proofs/lean/.lake/packages is missing: run `lake build` there once")
    cores = work / "proofs" / "cores"
    charon = _run(
        [str(VENDOR / "charon" / "bin" / "charon"), "cargo", "--preset=aeneas"],
        cores,
        CARGO_TIMEOUT_S,
        _cargo_env(cache / "charon"),
    )
    if charon is None or charon.returncode != 0:
        return refused(
            "translate",
            "Charon could not read the core: " + _errors("" if charon is None else charon.stderr),
        )
    lean = work / "proofs" / "lean"
    aeneas = _run(
        [
            str(VENDOR / "bin" / "aeneas"),
            "-backend",
            "lean",
            "-dest",
            str(lean),
            str(cores / "cores.llbc"),
        ],
        work,
        CARGO_TIMEOUT_S,
    )
    if aeneas is None or aeneas.returncode != 0:
        return refused(
            "translate",
            "Aeneas could not translate the core: "
            + _errors("" if aeneas is None else aeneas.stderr),
        )
    pins = work / "proofs" / "statements.sha256"
    new_hash = hashlib.sha256((lean / "Cores.lean").read_bytes()).hexdigest()
    lines = [
        f"{new_hash}  Cores.lean" if line.endswith("  Cores.lean") else line
        for line in pins.read_text().splitlines()
    ]
    if not any(line.endswith("  Cores.lean") for line in lines):
        raise HarnessFault("statements.sha256 does not pin Cores.lean")
    pins.write_text("\n".join(lines) + "\n")

    if halt := stopped("translate"):
        return halt

    # 6. proof
    (lean / target.proof).write_text(submission.proof)
    done = _run(
        [
            "bash",
            str(work / "proofs" / "gate" / "check.sh"),
            str(lean),
            str(pins),
            "Aeneas",
            "Proofs",
            f"{target.theorem}={target.statement}",
        ],
        work,
        GATE_TIMEOUT_S,
    )
    if done is None:
        return refused(
            "proof", f"the proof gate did not finish within {GATE_TIMEOUT_S}s", sorted(actual)
        )
    said = (done.stdout + done.stderr).strip()
    if done.returncode != 0 or "ACCEPTED" not in said:
        return refused("proof", gate_reason(said, work), sorted(actual))
    return Verdict(True, "accepted", "", round(time.monotonic() - t0, 1), tuple(sorted(actual)))


# ── a trial ──────────────────────────────────────────────────────────


@dataclass
class Trial:
    node: str
    attempts: list[dict] = field(default_factory=list)
    accepted_on: int | None = None

    def to_dict(self) -> dict:
        return asdict(self)


def trial(
    developer: Developer,
    target: Target,
    work: Path,
    *,
    cache: Path,
    max_attempts: int = MAX_ATTEMPTS,
    budget: dict | None = None,
    until: str | None = None,
    progress: Callable[[str], None] = lambda line: print(line, file=sys.stderr, flush=True),
    root: Path = REPO,
) -> Trial:
    """Up to `max_attempts` submissions. Each refusal goes back to the developer, which
    sees the stage and the reason and nothing else."""
    the_brief = brief(target, root)
    record = Trial(target.node)
    refusals: list[Verdict] = []
    t0 = time.monotonic()
    for k in range(1, max_attempts + 1):
        submission = developer(the_brief, tuple(refusals))
        verdict = gate(
            target, submission, work / f"attempt-{k}",
            cache=cache, budget=budget, root=root, until=until,
        )  # fmt: skip
        record.attempts.append({"submission": asdict(submission), "verdict": verdict.to_dict()})
        progress(
            f"[{target.node}] attempt {k}/{max_attempts}: {verdict.stage} "
            f"({verdict.seconds}s; {time.monotonic() - t0:.0f}s elapsed)"
        )
        if verdict.accepted:
            record.accepted_on = k
            break
        refusals.append(verdict)
    return record
