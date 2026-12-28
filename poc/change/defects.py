"""Mistakes in the code of a change, from the mutation tool (measure-change-review 2.5; design
D2, D7).

`cargo-mutants` lists small alterations of the code the developer model wrote; the generated
shell around a proved core is ours, and is left alone. Each is put into one node's body, the
rest of the change being the clean one, and is a mistake only if someone outside is harmed: on
some judging case the system does something other than the clean change does, **and** an
acceptance check that the clean change keeps is broken. The rest are left out, and counted by
why. A case in which the altered system stops, and the clean one does not, shows nothing silent:
whoever runs the system is told (notebook entries 02 and 03 were both corrected for this).

Harm is judged with the graph's contracts off. Whether they would have stopped the run is asked
apart (`stopped_by_contract`, V4): with them on, a contract's own catch would be read as harm."""

from __future__ import annotations

import hashlib
import random
import shutil
import tempfile
from collections.abc import Callable, Iterator, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .. import developer as dev
from .. import seeder
from ..nodes import REGISTRY
from ..sandbox import host
from . import accept, boundary, developer, proved
from .architect import Edit, System
from .run import Case, Done, Standin, differences, run

# Why a mutant is no counted mistake; `HARM` is why it is one.
NO_BUILD, SAME, GATE = "does not build", "the same component", "refused at the import gate"
LATENT, LOUD = "nothing outside differs", "it only stops the run"
UNASKED = "breaks no acceptance check"
HARM = "breaks an acceptance check"
PLAIN = "value"  # in place of the tool's own word for a text


# ── A change's bodies ────────────────────────────────────────────────


def _bounded(body: Callable[..., Any]) -> Callable[..., Any]:
    """Under the developer's own budget: an altered body may loop for ever."""

    def bounded(*args: Any) -> Any:
        with host.store_budget(developer.BUDGET):
            return body(*args)

    return bounded


def callable_of(system: System, graph: str, node: str, component: Path) -> Callable[..., Any]:
    records = boundary.Records(system.shapes)
    return _bounded(boundary.body(records, system.graphs[graph], node, component))


def callables(edit: Edit, made: Sequence[Mapping[str, Any]], out: Path) -> dict[str, dict]:
    """The bodies of a change, by graph and node, from its developer's records. Raises if one is
    missing: a change with a node that nobody could write is not run."""
    bodies: dict[str, dict] = {}
    for r in made:
        g, n = r["graph"], r["node"]
        if r["outcome"] == developer.KEPT:
            body = REGISTRY[n]
        elif r["outcome"] == developer.BODY:
            at = out / f"{g}-{n}" / "node.wasm"
            if hashlib.sha256(at.read_bytes()).hexdigest() != r["component_sha256"]:
                raise ValueError(f"{at} is not the component that was recorded for {n}")
            body = callable_of(edit.after, g, n, at)
        else:
            raise ValueError(f"{n} has no body: {r['outcome']}")
        bodies.setdefault(g, {})[n] = body
    return bodies


# ── The mutants ──────────────────────────────────────────────────────


@dataclass(frozen=True)
class Defect:
    graph: str
    node: str
    id: str
    says: str  # the tool's own line for it
    file: str  # which of the developer's files it alters
    text: str  # that file, altered
    source: str = ""  # and as it was


def listed(record: Mapping[str, Any]) -> list[Defect]:
    """The tool's mutants of what the model wrote for one node."""
    [file] = [f for f in ("lib.rs", "core.rs") if f in record["files"]]
    source = record["files"][file]
    with tempfile.TemporaryDirectory() as td:
        crate = Path(td)
        (crate / "src").mkdir()
        (crate / "src" / "lib.rs").write_text(source)
        # Only listed, never built, so what it depends on does not matter.
        (crate / "Cargo.toml").write_text(
            '[package]\nname = "node"\nversion = "0.1.0"\nedition = "2021"\n[workspace]\n'
        )
        found, node = seeder.list_unit("node", crate), record
        return [
            Defect(node["graph"], node["node"], m.id, m.name, file, seeder.apply(source, m), source)
            for m in found
            # The mark tells a reader where to look, so it is no part of what is reviewed.
        ]


def unmarked(d: Defect) -> str:
    """The altered file without the tool's marks: its comment, and the word it puts in place of a
    text, which would tell a judge of what the system did which version was altered."""
    text = d.text.replace(seeder.MARK, "")
    return text if "xyzzy" in d.source else text.replace("xyzzy", PLAIN)


def ordered(made: Sequence[Mapping[str, Any]], seed: str) -> list[Defect]:
    """Every mutant of a change in a drawn order: the node first and then a mutant of it, so that
    a long body does not crowd out a short one."""
    rng = random.Random(f"code:{seed}")
    piles = [p for r in made if r["outcome"] == developer.BODY if (p := listed(r))]
    for p in piles:
        rng.shuffle(p)
    out = []
    while piles := [p for p in piles if p]:
        out.append(rng.choice(piles).pop())
    return out


def build(
    system: System, record: Mapping[str, Any], d: Defect, at: Path
) -> tuple[Path | None, str]:
    """The component of one altered body, at `at`/node.wasm."""
    files = {**record["files"], d.file: unmarked(d)}
    if d.file == "lib.rs":
        return developer.build(files, at)
    if at.exists():
        shutil.rmtree(at)
    with developer.alone(developer.PROOFS_DIR):
        made = proved.project(system, d.graph, d.node, at / "project")
        got = dev.gate(
            made.target, dev.Submission(files["core.rs"], files["proof.lean"]), at / "gate",
            cache=developer.PROOFS_DIR, root=made.root, until="shell",
        )  # fmt: skip
        if got.stage != "unfinished":
            return None, got.reason
        shutil.copy2(at / "gate" / f"{made.target.artifact}.wasm", at / "node.wasm")
        shutil.rmtree(at / "gate", ignore_errors=True)
    return at / "node.wasm", ""


Build = Callable[[System, Mapping[str, Any], Defect, Path], tuple[Path | None, str]]


# ── Which of them are mistakes ───────────────────────────────────────


@dataclass(frozen=True)
class Held:
    """A clean change, and all that an alteration of it is held to."""

    edit: Edit
    made: Sequence[Mapping[str, Any]]
    bodies: Mapping[str, Mapping[str, Callable[..., Any]]]
    checks: Sequence[accept.Check]
    cases: Sequence[Case]
    before: Sequence[Done]
    clean: Sequence[Done]  # its runs with contracts off
    voice: Any = Standin  # who answers in place of the model


def hold(
    edit: Edit, made: Sequence[Mapping[str, Any]], bodies: Mapping, checks: Sequence[accept.Check],
    cases: Sequence[Case], before: Sequence[Done], voice: Any = Standin,
) -> Held:  # fmt: skip
    clean = [run(edit.after, bodies, c, checked=False, voice=voice) for c in cases]
    return Held(edit, made, bodies, checks, cases, before, clean, voice)


def stopped(held: Held, after: Sequence[Done]) -> list[str]:
    """The cases in which the altered change stops at an input that the clean one gets through."""
    return [a.case for a, b in zip(after, held.clean, strict=True)
            if any(x and not y for x, y in zip(a.broke, b.broke, strict=True))]  # fmt: skip


def breaks(held: Held, after: Sequence[Done]) -> dict[str, list[str]]:
    """The checks that a run of an altered change breaks, each with its cases. A case that the
    clean change breaks too says nothing of the alteration, and one that it stops is not silent."""
    out, loud = {}, stopped(held, after)
    for check in held.checks:
        own = accept.broken(accept.outcomes(check, held.cases, held.before, held.clean))
        now = accept.broken(accept.outcomes(check, held.cases, held.before, after))
        if new := [c for c in now if c not in own and c not in loud]:
            out[check.name] = new
    return out


def judged(held: Held, d: Defect, at: Path) -> dict[str, Any]:
    """One alteration: what it is, and whether it is a mistake that counts."""
    row, bodies, _ = tried(held, d, at)
    if row["why"] == HARM:
        row["stopped_by_contract"] = stopped_by_contract(held, bodies)
    return row


def tried(
    held: Held, d: Defect, at: Path, build: Build = build
) -> tuple[dict[str, Any], dict, list[Done]]:
    """One alteration, the bodies that hold it, and what it did in each case. The last two are
    empty where it was never run. `build` may give a component that was made before."""
    [record] = [r for r in held.made if (r["graph"], r["node"]) == (d.graph, d.node)]
    row = {"graph": d.graph, "node": d.node, "id": d.id, "says": d.says, "file": d.file,
           "text": unmarked(d), "why": "", "checks": {}, "cases": []}  # fmt: skip
    component, _said = build(held.edit.after, record, d, at)
    if component is None:
        return {**row, "why": NO_BUILD}, {}, []
    digest = hashlib.sha256(component.read_bytes()).hexdigest()
    if digest == record["component_sha256"]:
        return {**row, "why": SAME}, {}, []
    row["component_sha256"] = digest
    graph = held.edit.after.graphs[d.graph]
    over, unused = boundary.gate(component, graph, d.node)
    if over or unused:
        return {**row, "why": GATE}, {}, []
    altered = callable_of(held.edit.after, d.graph, d.node, component)
    bodies = {**held.bodies, d.graph: {**held.bodies[d.graph], d.node: altered}}
    after = [run(held.edit.after, bodies, c, checked=False, voice=held.voice) for c in held.cases]
    row["cases"] = [c.name for c, a, b in zip(held.cases, after, held.clean, strict=True)
                    if differences(a, b)]  # fmt: skip
    if not row["cases"]:
        return {**row, "why": LATENT}, bodies, after
    row["stops"] = stopped(held, after)
    if set(row["cases"]) <= set(row["stops"]):
        return {**row, "why": LOUD}, bodies, after
    row["checks"] = breaks(held, after)
    if not row["checks"]:
        return {**row, "why": UNASKED}, bodies, after
    return {**row, "why": HARM}, bodies, after


def stopped_by_contract(held: Held, bodies: Mapping) -> list[str]:
    """The cases in which the graph's own contracts stop the run of an altered change (V4). A line
    that the clean change breaks in the same case says nothing of the alteration."""
    out = []
    for case in held.cases:
        if lines := run(held.edit.after, bodies, case, voice=held.voice).contracts:
            own = run(held.edit.after, held.bodies, case, voice=held.voice).contracts
            if set(lines) - set(own):
                out.append(case.name)
    return out


def search(held: Held, seed: str, out: Path) -> Iterator[dict[str, Any]]:
    """Every alteration in its drawn order, judged one at a time: the caller stops when it has
    what it needs, and all that were tried are kept."""
    for i, d in enumerate(ordered(held.made, seed)):
        yield {"index": i, **judged(held, d, out / f"{d.node}-{d.id}")}


def proof_refuses(
    system: System, record: Mapping[str, Any], row: Mapping[str, Any], at: Path
) -> str:
    """Why the proof that was accepted for a node does not hold of its altered core, or nothing
    where it still does. The whole gate: minutes, and Lake asks the system's `git`."""
    if at.exists():
        shutil.rmtree(at)
    with developer.alone(developer.PROOFS_DIR):
        made = proved.project(system, row["graph"], row["node"], at / "project")
        got = dev.gate(
            made.target, dev.Submission(row["text"], record["files"]["proof.lean"]), at / "gate",
            cache=developer.PROOFS_DIR, root=made.root, judge=lambda _: None,
        )  # fmt: skip
        shutil.rmtree(at / "gate", ignore_errors=True)
    return "" if got.accepted else f"{got.stage}: {got.reason}"
