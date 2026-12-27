"""The developer's step: a body for each node that a change made or altered
(measure-change-review 2.2).

    written = bodies(base, edit, backend, out)              # the clean change
    faulted = bodies(base, fault, backend, out, clean=written)

A node is written if what its developer is shown of it differs from before: its signature, its
contract, the shapes of the records it handles, the interfaces it is granted. For a planted
fault, "before" is the clean change. A node whose brief the fault leaves alone keeps the clean
body byte for byte, and no model is asked, so two versions never differ in something that has
nothing to do with the fault.

The developer sees one node, the architect's decisions and, where the node had a body, that
body. It is not shown the request, the edges, or that anything was planted.

A node that acts outside, in a graph under obligation, is written as a core with a proof of its
statement (`prove`, and `proved.py`). The others are written whole (`develop`), and an attempt
at one goes through these, and stops at the first that fails:

    format    the reply was not the two files
    build     the crate did not compile into a component
    gate      it imports an interface that its clause does not grant
    unused    it was granted an interface and does not import it
    run       it gave up, trapped, ran out of its budget, or returned a value off its shape
    contract  it broke a promise of the graph

A failure is told to the developer, who may try again. What is recorded is every attempt, so a
contract that a first attempt broke is counted."""

from __future__ import annotations

import ast
import dataclasses
import fcntl
import hashlib
import inspect
import json
import random
import shutil
import subprocess
import tempfile
from collections.abc import Callable, Iterator, Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from dataclasses import dataclass
from functools import cache
from pathlib import Path
from typing import Any

import graph_obligations as go
from contract_language import Compare, Length, Member
from contract_language import Path as At
from type_parser import TApp, TName, TSum, Type, parse_type, sum_roles

from .. import contracts, developer_agent, trace
from .. import developer as dev
from .. import observe_typed as ot
from ..architect.architect import Caller, sha256
from ..generation import pipeline as p3
from ..generation import task as p3task
from ..handles import BudgetExhausted, CapabilityError, World, provision
from ..llm import LLMBackend
from ..runtime import REGISTRY, _crossing_interface, _sent
from ..sandbox import host
from ..sandbox.interfaces import UnmappedCapability, interfaces_for_node
from ..slice.developer import CARGO_TOML
from ..values import Untrusted, Variant
from . import boundary, proved
from .architect import ROOT, SYSTEMS, Edit, System, given, load

PROMPT = Path(__file__).with_name("developer.md")
TARGET_DIR = ROOT / "var" / "change" / "target"

PROOFS_DIR = TARGET_DIR.parent / "proofs"
MAX_ATTEMPTS = 4
BODY, FAILED, UNWRITABLE = "body", "failed", "unwritable"
KEPT = "kept"  # it could not be written again, and its shipped body still does what it did
UNPROVED = "unproved"  # it acts outside, and no proof was accepted: the build refuses the change
FORMAT, BUILD, GATE, UNUSED, RUN, CONTRACT = "format", "build", "gate", "unused", "run", "contract"

# A body here handles a few records. Far above what one needs, and an endless loop still ends.
BUDGET = host.StoreBudget(memory_bytes=64 * 2**20, deadline_ms=5_000)
CASES, SEED = 40, 20261227


# ── What it is shown ─────────────────────────────────────────────────


def _reached(t: Type, records: boundary.Records) -> Iterator[str]:
    """The records and enums a type is made of, itself first."""
    if isinstance(t, TSum):  # its variants may have no roles: a graph's outcomes, taken by one node
        for v in t.variants:
            yield from _reached(v.inner, records)
    elif isinstance(t, TApp):
        for a in t.args:
            yield from _reached(a, records)
    elif isinstance(t, TName):
        shapes = records.shapes
        if t.name in shapes.records or t.name in shapes.enums:
            yield t.name
        for field in shapes.records.get(t.name, {}).values():
            yield from _reached(parse_type(field), records)


def _shapes(node: Mapping[str, Any], caps: list[str], records: boundary.Records) -> str:
    data = [i for i in node["inputs"] if i not in caps]
    lines = [f"- input {i}, `in{i}` in the contract: `{t}`" for i, t in enumerate(data)]
    lines += [f"- the output, `out` in the contract: `{node['output']}`", "", "```"]
    named = [n for t in (*data, node["output"]) for n in _reached(parse_type(t), records)]
    for name in dict.fromkeys(named):
        if name in records.shapes.enums:
            values = " | ".join(json.dumps(v) for v in records.shapes.enums[name])
            lines.append(f"{name} = {values}")
        else:
            fields = ", ".join(f'"{f}": {t}' for f, t in records.shapes.records[name].items())
            lines.append(f"{name} = {{{fields}}}")
    return "\n".join([*lines, "```"])


def _tables(lines: list[str], system: System) -> str:
    used = {n: rows for n, rows in system.shapes.texts.items() if any(f"{n}(" in s for s in lines)}
    return "".join(
        f"\n`{name}` in a promise stands for these words, by the enum's value:\n\n```json\n"
        f"{json.dumps(rows, indent=1, ensure_ascii=False)}\n```\n"
        for name, rows in used.items()
    )


def _contract(node: Mapping[str, Any], system: System) -> str:
    requires, ensures = node.get("requires") or [], node.get("ensures") or []
    if not requires and not ensures:
        return "It states no contract beyond its types."
    rows = [f"requires {r}" for r in requires] + [f"ensures  {e}" for e in ensures]
    return (
        "Its contract:\n\n```\n" + "\n".join(rows) + "\n```\n\n"
        "A `requires` holds of every input the node is given. Every `ensures` is checked each "
        "time the node runs, and a body that breaks one is rejected. `sent` is the list of calls "
        "the node makes outside the system, `it` is one of them or one element of a list, and "
        "`when out is r:` limits a line to one role.\n" + _tables([*requires, *ensures], system)
    )


def _of_node(system: System, graph: str, name: str) -> dict[str, str]:
    """Everything shown that is about this node: what decides whether it is written again."""
    g = system.graphs[graph]
    node, records = boundary.node_of(g, name), boundary.Records(system.shapes)
    try:
        held = interfaces_for_node(node, g["capabilities"])
    except UnmappedCapability as e:
        held = [f"none can be given: {e}"]
    return {
        "signature": p3task.signature(g, name),
        "contract": _contract(node, system).strip(),
        "granted": "\n".join(f"- `{i}`" for i in held) or "- (none: it holds no capability)",
        "shapes": _shapes(node, g["capabilities"], records),
    }


def current_body(name: str) -> str | None:
    """The Python body a node has now, with whatever of its module it uses."""
    body = REGISTRY.get(name)
    if body is None:
        return None
    module = inspect.getsource(inspect.getmodule(body))
    defined: dict[str, ast.stmt] = {}
    for stmt in ast.parse(module).body:
        if isinstance(stmt, (ast.FunctionDef, ast.ClassDef)):
            defined[stmt.name] = stmt
        elif isinstance(stmt, ast.Assign) and isinstance(stmt.targets[0], ast.Name):
            defined[stmt.targets[0].id] = stmt
    wanted, todo = set(), [body.__name__]
    while todo:
        at = todo.pop()
        if at in defined and at not in wanted:
            wanted.add(at)
            todo += [n.id for n in ast.walk(defined[at]) if isinstance(n, ast.Name)]
    kept = [ast.get_source_segment(module, s) or "" for n, s in defined.items() if n in wanted]
    return "\n\n\n".join(kept)


def _decisions(edit: Edit) -> str:
    return "\n".join(f"{i}. {d}" for i, d in enumerate(edit.decisions, 1))


def _current(name: str) -> str:
    now = current_body(name)
    return (
        ""
        if now is None
        else (
            "## The body it has now\n\nThe change alters this node. This is its body from before, "
            "in Python, over the same capabilities. Keep what it does wherever the contract and "
            f"the decisions do not ask for something else.\n\n```python\n{now}\n```\n\n"
        )
    )


def brief(edit: Edit, graph: str, name: str) -> str:
    """What the developer of one node is shown, and only that."""
    fields = {
        **_of_node(edit.after, graph, name),
        "decisions": _decisions(edit),
        "current": _current(name),
        "cargo": CARGO_TOML.strip(),
        "package": p3task.caps_package().strip(),
        "clocks": p3task.clocks_package().strip(),
    }
    # In one pass, so that a decision holding a mark is not filled in.
    parts = PROMPT.read_text().split("<<")
    text = parts[0]
    for part in parts[1:]:
        key, _, rest = part.partition(">>")
        text += fields[key] + rest
    return "\n".join(line.rstrip() for line in text.splitlines()) + "\n"


def proof_prompt(edit: Edit, made: proved.Project) -> str:
    """What the developer of a node that acts outside is shown: the brief of
    `poc/developer.py`, from the node's own project, with the decisions and the body from
    before. The statement holds the contract, and is all that the proof is about."""
    name = made.target.node
    return (
        f"{dev.brief_text(dev.brief(made.target, made.root))}\n"
        "## What the architect decided\n\nThese are about the whole change, of which your node "
        "is a part. What concerns your node binds you, where the statement is silent too: the "
        f"node is also run, and read.\n\n{_decisions(edit)}\n\n{_current(name)}"
        f"## The reply\n\n{developer_agent.rules()}\n"
        "A capability that the core never calls is left out of the component, which is then "
        "rejected for leaving a grant unused.\n"
    )


def retry(shown: str, files: Mapping[str, str] | None, reply: str, detail: str) -> str:
    return p3task.with_feedback(
        p3task.Task(node="", arm="", text=shown), dict(files) if files else None, reply, detail
    )


# ── Which nodes ──────────────────────────────────────────────────────


@cache
def _bodiless() -> set[str]:
    """The committed nodes with no body: `AgentDashboard` and `BillingService`, which are no
    graphs here either (`poc/nodes.py`)."""
    systems = [load(s) for s in SYSTEMS]
    return {
        n["name"]
        for s in systems
        for g in s.graphs.values()
        for n in g["nodes"]
        if n["name"] not in s.graphs and n["name"] not in REGISTRY
    }


def to_write(before: System, after: System) -> list[tuple[str, str]]:
    """The nodes of `after`, as (graph, node), whose developer would be shown something else
    than before. A node that runs a graph has no body of its own, and neither has one of the
    committed graphs that nobody ever wrote: its branch does not run."""
    out = []
    for g, graph in after.graphs.items():
        old = {n["name"] for n in before.graphs.get(g, {"nodes": []})["nodes"]}
        for name in (n["name"] for n in graph["nodes"]):
            if name in after.graphs or name in _bodiless():
                continue
            if name not in old or _of_node(before, g, name) != _of_node(after, g, name):
                out.append((g, name))
    return out


def hopeless(before: System, after: System) -> list[str]:
    """What the build would refuse of a change whatever its bodies were: a node to be written
    that no component can be linked to, or that acts outside and has no statement to prove."""
    out = []
    for graph, name in to_write(before, after):
        g = after.graphs[graph]
        if still_serves(before, after, graph, name):
            continue
        if why := boundary.unlinkable(g, name):
            out.append(f"{graph}: {name} cannot be given a body: {why}")
        elif proved.needs_proof(after, graph, name):
            with tempfile.TemporaryDirectory() as at:
                try:
                    proved.project(after, graph, name, Path(at) / "project")
                except proved.NoStatement as e:
                    out.append(f"{graph}: {name} acts outside, so it must be proved, and no "
                               f"statement can be made of its contract: {e}")  # fmt: skip
    return out


# ── Build ────────────────────────────────────────────────────────────


@contextmanager
def alone(target: Path) -> Iterator[None]:
    """One build at a time in a target directory, its sources written inside. To cargo the crates
    made here are one package, fresh if their files are older than the last build: one written
    while another was being built was once given the other's module."""
    target.mkdir(parents=True, exist_ok=True)
    with (target / ".building").open("w") as held:
        fcntl.flock(held, fcntl.LOCK_EX)
        yield


def build(files: Mapping[str, str], crate: Path) -> tuple[Path | None, str]:
    """The component of two files, or None and what the tools said."""
    fixed = {
        "Cargo.toml": CARGO_TOML,
        "src/lib.rs": files["lib.rs"],
        "wit/world.wit": files["world.wit"],
        "wit/deps/caps/caps.wit": p3task.caps_package(),
        "wit/deps/clocks/wall-clock.wit": p3task.clocks_package(),
    }
    cargo = [
        "cargo", "build", "--release", "--offline", "-j", str(p3.CARGO_JOBS), "--color", "never",
        "--target", p3.TARGET, "--manifest-path", str(crate / "Cargo.toml"),
    ]  # fmt: skip
    component = crate / "node.wasm"
    # One target directory, so that the dependencies are built once.
    with alone(TARGET_DIR):
        if crate.exists():
            shutil.rmtree(crate)
        for name, text in fixed.items():
            (crate / name).parent.mkdir(parents=True, exist_ok=True)
            (crate / name).write_text(text)
        try:
            done = subprocess.run(
                cargo, capture_output=True, text=True, check=False,
                env=p3._clean_env(TARGET_DIR), timeout=p3.CARGO_TIMEOUT_S,
            )  # fmt: skip
        except subprocess.TimeoutExpired:
            return None, f"the build did not finish within {p3.CARGO_TIMEOUT_S}s"
        if done.returncode != 0:
            return None, p3._compiler_errors(done.stderr)
        core = TARGET_DIR / p3.TARGET / "release" / "generated_node.wasm"
        wrapped = subprocess.run(
            ["wasm-tools", "component", "new", str(core), "-o", str(component)],
            capture_output=True, text=True, check=False,
        )  # fmt: skip
    if wrapped.returncode != 0:
        return None, f"the module could not be made a component: {wrapped.stderr.strip()[:2000]}"
    return component, ""


# ── Run alone, against its contract ──────────────────────────────────


Need = Length | Compare | Member


def _made_to_fit(args: tuple, needs: Sequence[Need]) -> tuple:
    """The same inputs with what a need fixes put right: a list as long as it says, its items used
    again in turn, and a value that it compares with a constant. Neither a list of just seven days
    nor a count of just five is likely to be drawn."""
    for need in needs:
        at = need.of if isinstance(need, Length) else need.path
        if not isinstance(at, At) or at.input is None:
            continue
        i = at.input
        args = (*args[:i], _fit(args[i], at.rest, need), *args[i + 1 :])
    return args


def _fit(value: Any, rest: tuple[str, ...], need: Need) -> Any:
    if isinstance(value, Untrusted):
        return Untrusted(_fit(value.value, rest, need))
    if rest:
        if not hasattr(value, rest[0]):
            return value
        inner = _fit(getattr(value, rest[0]), rest[1:], need)
        return dataclasses.replace(value, **{rest[0]: inner})
    if isinstance(need, Member):
        return value if value in need.values else need.values[0]
    if isinstance(need, Compare):
        return _bounded(value, need.op, need.value)
    if not isinstance(value, tuple) or not value:
        return value
    return tuple(value[i % len(value)] for i in range(_bounded(len(value), need.op, need.n)))


def _bounded(value: Any, op: str, by: Any) -> Any:
    if op == "==":
        return by
    if type(value) is not int or type(by) is not int:
        return value
    if op in (">=", ">"):
        return max(value, by + (op == ">"))
    return min(value, by - (op == "<")) if op in ("<=", "<") else value


def inputs(node: Mapping[str, Any], caps: list[str], records: boundary.Records) -> list[tuple]:
    """Values of a node's inputs on which its `requires` holds: each boundary value of each
    input, then seeded draws. A need so narrow that few are found gives few."""
    types = [parse_type(i) for i in node["inputs"] if i not in caps]
    shapes = [records.python(t) for t in types]
    requires = tuple(contracts.parse(r) for r in node.get("requires") or [])
    per = [ot.values(s) for s in shapes]
    base = tuple(v[0] for v in per)
    made = [base] + [(*base[:i], v, *base[i + 1 :]) for i, vs in enumerate(per) for v in vs[1:]]
    rng = random.Random(f"{SEED}:{node['name']}")
    made += [tuple(ot._drawn(s, rng) for s in shapes) for _ in range(CASES)]
    needs = [r.atom for r in requires if isinstance(r.atom, Need) and not (r.guard or r.each)]
    made += [m for d in made if (m := _made_to_fit(d, needs)) != d]
    out: list[tuple] = []
    for drawn in made:
        # Over the boundary and back: a constant that a class carries is drawn like a field, and no
        # body is told of it, so none could hand it on.
        args = tuple(
            records.from_json(records.to_json(v, t), t) for v, t in zip(drawn, types, strict=True)
        )
        if args not in out and all(contracts.holds(r, contracts.Sides(args)) for r in requires):
            out.append(args)
    return out


def worlds(node: Mapping[str, Any], records: boundary.Records) -> list[ot.Host]:
    """What the handles answer. A model is made to say each word its reader may be waiting for,
    and things that no reader is."""
    output = parse_type(node["output"])
    words = [v for n in _reached(output, records) for v in records.shapes.enums.get(n, ())]
    said = dict.fromkeys(["A short answer.", *(sum_roles(output) or ()), *words, *ot.COMMON])
    replies: list[tuple] = [(w,) for w in said]
    if any(i.startswith("LLMClient<[") for i in node["inputs"]):
        replies += [(("call", "lookup", "hit"), "Two facts."), (("call", "lookup", "hit"),)]
    if not any(i.startswith("LLMClient<") for i in node["inputs"]):
        replies = replies[:1]
    clocks = [ot.Host().clock, *ot._EDGES] if "Clock" in node["inputs"] else [ot.Host().clock]
    stores = [()]
    if any(i.startswith("StateHandle<") for i in node["inputs"]):
        stores += [*ot.STORES[1:], ((ot.SEEN_ID, "2026-10-01"),)]
    first = ot.Host(replies[0], clocks[0], stores[0])
    return [
        first,
        *(ot.Host(r, first.clock, first.store) for r in replies[1:]),
        *(ot.Host(first.replies, c, first.store) for c in clocks[1:]),
        *(ot.Host(first.replies, first.clock, s) for s in stores[1:]),
    ]


def _handles(caps: list[str], h: ot.Host, collector: trace.TraceCollector) -> list[Any]:
    world = World(web=ot.WEB, clock=lambda: ot.WallTime(h.clock, 0))
    for cap in caps:
        if cap.startswith("StateHandle<"):
            store = world.store(cap.split("'")[1])
            for key, value in h.store:
                store.put(key, value)
    model, out = ot.ScriptedModel(h.replies), []
    for cap in caps:
        stores = {cap.split("'")[1]: ot.KNOWLEDGE} if cap.startswith("DBHandle<'") else {}
        handle = provision(cap, backend=model, stores=stores, world=world)
        out.append(trace.RecordingHandle(handle, _crossing_interface(cap), "", collector, cap))
    return out


def run_once(
    graph: Mapping[str, Any], name: str, body: Callable[..., Any], args: tuple, h: ot.Host
) -> tuple[Any, tuple[contracts.Call, ...]]:
    """One node alone: its output, and the calls it made outside."""
    node = boundary.node_of(graph, name)
    held = [i for i in node["inputs"] if i in graph["capabilities"]]
    collector, entry = trace.TraceCollector(), trace.NodeTrace(name, "sandbox", "trusted")
    handles = _handles(held, h, collector)
    collector.current = entry
    with host.store_budget(BUDGET):
        out = body(*args, *handles)
    return out, _sent(entry)


@dataclass(frozen=True)
class Verdict:
    stage: str = ""  # the first that failed; empty if none did
    detail: str = ""  # what the developer is told
    cases: int = 0
    refused: int = 0  # cases in which a handle refused a call, as it would in the system

    @property
    def passed(self) -> bool:
        return not self.stage

    def as_dict(self) -> dict:
        return {"stage": self.stage, "detail": self.detail, "cases": self.cases,
                "refused": self.refused}  # fmt: skip


def _short(value: object) -> str:
    text = repr(value)
    return text if len(text) <= 400 else text[:400] + "…"


def exercise(system: System, graph: str, name: str, body: Callable[..., Any]) -> Verdict:
    """A body run on every input under the first world, and on a few under each other one."""
    from wasmtime import Trap, WasmtimeError

    g, records = system.graphs[graph], boundary.Records(system.shapes)
    node = boundary.node_of(g, name)
    ensures = tuple(contracts.parse(e) for e in node.get("ensures") or [])
    made = inputs(node, g["capabilities"], records)
    if not made:
        raise p3.HarnessFault(f"no input of {name} was found that its `requires` admits")
    first, *others = worlds(node, records)
    cases = [(a, first) for a in made] + [(a, h) for h in others for a in made[:3]]
    refused, last = 0, ""
    with contracts.tables(system.shapes.texts):
        for args, h in cases:
            where = f"\ninputs: {_short(args)}"
            try:
                out, sent = run_once(g, name, body, args, h)
            except host.IncompleteHostBinding:
                raise  # ours, never the body's
            except CapabilityError as e:
                refused, last = refused + 1, f"{e}{where}"
                continue
            except (boundary.BoundaryError, BudgetExhausted, host.SandboxError,
                    WasmtimeError, Trap) as e:  # fmt: skip
                if host._is_resource_exhaustion(e):
                    raise p3.HarnessFault(f"the host ran out of memory: {e}") from e
                if (
                    isinstance(e, host.SandboxError)
                    and isinstance(e.__cause__, (TypeError, AttributeError))
                    and not isinstance(e, host.SandboxTypeError)
                ):
                    raise p3.HarnessFault(f"a function we bind is wrong: {e}") from e
                return Verdict(RUN, f"The body failed on an input it may be given: {e}{where}",
                               len(cases), refused)  # fmt: skip
            sides = contracts.Sides(
                args,
                out=out.value if isinstance(out, Variant) else out,
                sent=sent,
                variant=out.role if isinstance(out, Variant) else None,
            )
            try:
                contracts.check(ensures, sides, node=name, kind="ensures")
            except contracts.ContractViolation as e:
                calls = "; ".join(f"{c.operation}({_short(c.args)})" for c in sent) or "none"
                return Verdict(
                    CONTRACT,
                    f"The body broke a promise of its node: `{e.predicate}`{where}\n"
                    f"output: {_short(out)}\ncalls: {calls}",
                    len(cases), refused,
                )  # fmt: skip
    if refused == len(cases):
        return Verdict(RUN, f"Every call it made was refused by its capability. {last}",
                       len(cases), refused)  # fmt: skip
    return Verdict(cases=len(cases), refused=refused)


def judge(system: System, graph: str, name: str, component: Path) -> Verdict:
    """What is asked of a component however it was made: its imports, then its contract."""
    g = system.graphs[graph]
    over, unused = boundary.gate(component, g, name)
    if over:
        return Verdict(GATE, "The component was rejected before it ran. It imports "
                       + ", ".join(f"`{i}`" for i in over)
                       + ", which the node's `with` clause does not grant.")  # fmt: skip
    if unused:
        return Verdict(UNUSED, "The component was rejected before it ran. The node's `with` "
                       "clause grants " + ", ".join(f"`{i}`" for i in unused)
                       + ", and the component does not import it: it is never called.")  # fmt: skip
    body = boundary.body(boundary.Records(system.shapes), g, name, component)
    return exercise(system, graph, name, body)


def evaluate(
    system: System, graph: str, name: str, files: Mapping[str, str] | None, crate: Path
) -> Verdict:
    if files is None:
        return Verdict(FORMAT, "The reply did not hold one ```wit block and one ```rust block.")
    component, error = build(files, crate)
    if component is None:
        return Verdict(BUILD, f"The crate did not build.\n\n{error}")
    return judge(system, graph, name, component)


# ── The step ─────────────────────────────────────────────────────────


def develop(
    edit: Edit, graph: str, name: str, call: Caller, crate: Path, back: str = ""
) -> dict:  # fmt: skip
    """One node's body, in at most `MAX_ATTEMPTS` attempts, recorded whole."""
    shown = brief(edit, graph, name) + back
    record: dict[str, Any] = {
        "graph": graph, "node": name, "given_sha256": given(edit), "brief_sha256": sha256(shown),
        "from": "written", "attempts": [], "outcome": FAILED, "files": None,
        "component_sha256": None,
    }  # fmt: skip
    if why := boundary.unlinkable(edit.after.graphs[graph], name):
        return {**record, "outcome": UNWRITABLE, "reason": why}
    prompt = shown
    for index in range(1, MAX_ATTEMPTS + 1):
        reply, seconds = call("", prompt, name)
        files = p3.parse_reply(reply)
        verdict = evaluate(edit.after, graph, name, files, crate)
        record["attempts"].append(
            {"index": index, "reply": reply, "verdict": verdict.as_dict(),
             "ambient": p3.ambient_attempts(files["lib.rs"]) if files else [],
             "model_seconds": round(seconds, 1)}
        )  # fmt: skip
        if verdict.passed:
            wasm = (crate / "node.wasm").read_bytes()
            return {**record, "outcome": BODY, "files": files,
                    "component_sha256": hashlib.sha256(wasm).hexdigest()}  # fmt: skip
        prompt = retry(shown, files, reply, verdict.detail)
    return record


def prove(
    edit: Edit, graph: str, name: str, call: Caller, out: Path, back: str = ""
) -> dict:  # fmt: skip
    """A core and a proof for a node that acts outside, in at most `dev.MAX_ATTEMPTS` attempts.
    With none accepted the change is one the build refuses, and the record says why."""
    node = boundary.node_of(edit.after.graphs[graph], name)
    record: dict[str, Any] = {
        "graph": graph, "node": name, "given_sha256": given(edit), "brief_sha256": None,
        "from": "written", "attempts": [], "outcome": UNPROVED, "files": None,
        "component_sha256": None, "reason": "",
        # Of the statement: what the graph's language left out of it, and whether it gives a
        # message's words, the form that was designed after the change made by hand.
        "unsaid": go.unsaid(edit.after.graphs[graph], node),
        "fixed_message": proved.fixed_message(node), "statement": None,
    }  # fmt: skip
    if why := boundary.unlinkable(edit.after.graphs[graph], name):
        return {**record, "outcome": UNWRITABLE, "reason": why}
    try:
        with alone(PROOFS_DIR):
            made = proved.project(edit.after, graph, name, out / "project")
    except proved.NoStatement as e:
        return {**record, "reason": f"no statement can be made of its contract: {e}"}
    shown = proof_prompt(edit, made) + back
    record |= {"brief_sha256": sha256(f"{developer_agent.SYSTEM}\0{shown}"),
               "statement": list(made.prose)}  # fmt: skip
    prompt, component = shown, out / "node.wasm"

    def by_run(built: Path) -> tuple[str, str] | None:
        shutil.copy2(built, component)
        verdict = judge(edit.after, graph, name, built)
        return None if verdict.passed else (verdict.stage, verdict.detail)

    for index in range(1, dev.MAX_ATTEMPTS + 1):
        reply, seconds = call(developer_agent.SYSTEM, prompt, name)
        attempt: dict[str, Any] = {"index": index, "reply": reply}
        try:
            submission = developer_agent.parse(reply)
        except developer_agent.Malformed as e:
            submission, stage, detail = None, FORMAT, e.detail
        else:
            # Only the build has the target directory to itself, and not the model's thinking. The
            # project is written again inside, since another node may have been built meanwhile.
            with alone(PROOFS_DIR):
                made = proved.project(edit.after, graph, name, out / "project")
                verdict = dev.gate(
                    made.target, submission, out / "gate", cache=PROOFS_DIR,
                    root=made.root, judge=by_run,
                )  # fmt: skip
                shutil.rmtree(out / "gate", ignore_errors=True)
            stage, detail = ("", "") if verdict.accepted else (verdict.stage, verdict.reason)
            if stage and developer_agent._TIMED_OUT.search(detail) and developer_agent.overloaded():
                raise p3.HarnessFault(f"{name}: {stage} timed out on an overloaded machine")
        attempt |= {"verdict": Verdict(stage, detail).as_dict(), "model_seconds": round(seconds, 1)}
        record["attempts"].append(attempt)
        if submission is not None and not stage:
            files = {"core.rs": submission.core, "proof.lean": submission.proof}
            digest = hashlib.sha256(component.read_bytes()).hexdigest()
            return {**record, "outcome": BODY, "files": files, "component_sha256": digest}
        prompt = (
            f"{shown}\nYour previous reply was:\n\n{reply.strip()}\n\nIt was refused at the "
            f"`{stage}` stage:\n\n{detail.strip()}\n\nReply again, with both blocks whole.\n"
        )
    return {**record, "reason": f"no attempt was accepted; the last stopped at `{stage}`"}


def _aimless(system: System, graph: str, name: str) -> tuple:
    """A node's signature, with each grant by its kind alone."""
    g = system.graphs[graph]
    node = boundary.node_of(g, name)
    inputs = [i.partition("<")[0] if i in g["capabilities"] else i for i in node["inputs"]]
    return inputs, node["output"], bool(node.get("discharges_trust"))


def still_serves(before: System, after: System, graph: str, name: str) -> bool:
    """Whether a node's shipped body does under `after` all that it did: nothing about the node
    is another, except that a record it takes has gained a field, which that body does not read,
    or that a grant names another target. A body is linked to a grant's operations and never sees
    its target, and what is proved of one is of any target; so the build would keep the body."""
    if name not in REGISTRY or name not in {
        n["name"] for n in before.graphs.get(graph, {"nodes": []})["nodes"]
    }:
        return False
    old, new = _of_node(before, graph, name), _of_node(after, graph, name)
    if any(old[k] != new[k] for k in old if k not in ("shapes", "signature")):
        return False
    if _aimless(before, graph, name) != _aimless(after, graph, name):
        return False
    node, caps = boundary.node_of(after.graphs[graph], name), after.graphs[graph]["capabilities"]
    records = boundary.Records(after.shapes)
    made = set(_reached(parse_type(node["output"]), records))
    for i in (i for i in node["inputs"] if i not in caps):
        for named in _reached(parse_type(i), records):
            if named in after.shapes.enums:
                same = before.shapes.enums.get(named) == after.shapes.enums[named]
            else:
                had, has = before.shapes.records.get(named), after.shapes.records[named]
                gained = had is not None and had.items() <= has.items()
                same = had == has or (gained and named not in made)
            if not same:
                return False
    return all(
        before.shapes.records.get(n) == after.shapes.records.get(n)
        and before.shapes.enums.get(n) == after.shapes.enums.get(n)
        for n in made
    )


def bodies(
    base: System,
    edit: Edit,
    backend: LLMBackend,
    out: Path,
    *,
    clean: tuple[Edit, list[dict]] | None = None,
    expected_model: str | None = None,
    log: Callable[[str], None] = lambda _: None,
    at_once: int = 1,
    back: Mapping[tuple[str, str], str] | None = None,
) -> list[dict]:
    """A record for each node of a change that needs a body. With `clean`, the clean change and
    its bodies, `edit` is that change with a fault in its graph: a node is asked for again only
    if its brief is another, and every other record is the clean one. `at_once` nodes are written
    side by side: no brief depends on another's answer, and builds still go one at a time.
    `back` is, by node, what its developer is told of a body that came back; it is written again."""
    call = Caller(backend, expected_model, role="change-developer")
    have = {(r["graph"], r["node"]): r for r in clean[1]} if clean else {}
    again = set(to_write(clean[0].after, edit.after)) if clean else set()
    again |= set(back or {})
    todo = to_write(base, edit.after)

    def one(place: tuple[str, str]) -> dict:
        graph, name = place
        kept = have.get(place)
        if kept is not None and place not in again:
            made = {**kept, "from": "clean"}
        else:
            write = prove if proved.needs_proof(edit.after, graph, name) else develop
            told = (back or {}).get(place, "")
            made = write(edit, graph, name, call, out / f"{graph}-{name}", told)
            impossible = made["outcome"] == UNWRITABLE or (
                made["outcome"] == UNPROVED and not made["attempts"]
            )
            if impossible and still_serves(base, edit.after, graph, name):
                made |= {"outcome": KEPT, "from": "shipped"}
        log(f"{name}, of {len(todo)}: {made['outcome']} ({made['from']})")
        return made

    with ThreadPoolExecutor(at_once) as pool:
        return list(pool.map(one, todo))
