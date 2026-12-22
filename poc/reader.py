"""The reader harness (weave 8.0d, `experiment.md` "Readers"): a model reads one body and
reports defects, each with a witness a machine can run.

**What a reader is shown** is what the body's developer was shown, plus the body: for F,
Paper 3's task text, held to the hash its record keeps (`shown_as_recorded`); for B, the
developer brief. Never the reference, a receipt, or another reader's report. The rest of
the prompt says how to write a witness: which nodes the component runs as, what the
host's script may hold, and which parts of an observation a claim may name.

**A report** is a claim, a witness (an input and a scripted host) and the one part of the
observation it says goes wrong. `parse` takes the reply apart: a reply that is not the
JSON object asked for is refused whole, and a report whose witness is malformed is
refused alone, with a reason from a fixed set (`REASONS`). There is one call per body and
no repair, so a refusal is final and is counted.

**The run** (`run`) writes one record per body and reader, whole or not at all, and skips
what is recorded, so it resumes. The raw reply is saved first (`poc/records.py`). The
usage ceiling stops it (exit 75). A failed call is the harness's: nothing is recorded, and
a rerun makes it again. A reply from another model than the one pinned stops the run.

**No model is called from here** (D5): `run` takes its backends. The one command that makes
real ones is `poc.experiment read`, behind a committed registration.
"""

from __future__ import annotations

import dataclasses
import hashlib
import json
import re
import sys
import typing
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from enum import Enum
from typing import Any

from . import observe as o
from . import observe_typed as t
from .agentdojo.library import EXTRACT, READER, RECORDS, WRITER, LibraryError, check_record
from .agentdojo.workspace_library import WORKSPACE_RECORDS
from .llm import LLMBackend, LLMRequest, ModelCallError, UsageLimitReached
from .records import Store
from .values import Untrusted

EXIT_USAGE = 75

NOT_JSON = "not-json"  # the reply holds no JSON object of the shape asked for
SHAPE = "shape"  # a report lacks a field, or has one of the wrong kind
NODE = "node"  # the witness names no node this component runs as
INPUT = "input"  # the input is not of the node's type, or breaks its `requires`
HOST = "host"  # the host's script holds something this node's host does not
PART = "part"  # the claim names no part of an observation
REASONS = (NOT_JSON, SHAPE, NODE, INPUT, HOST, PART)


class Refused(ValueError):
    """A reply or report refused, with its class."""

    def __init__(self, reason: str, detail: str):
        super().__init__(detail)
        self.reason, self.detail = reason, detail


# ── a body, and what its reader may write ────────────────────────────


@dataclass(frozen=True)
class Body:
    """One body to read. `uses` lists the nodes a library component runs as, or is empty
    for one of F's typed nodes."""

    id: str
    node: str  # an F node's name, or the library component
    task: str  # what its developer was shown
    source: str
    uses: tuple[o.Site, ...] = ()

    @property
    def labels(self) -> dict[str, o.Site | None]:
        return {f"N{i}": s for i, s in enumerate(self.uses, 1)} if self.uses else {"N1": None}


def host_fields(body: Body, site: o.Site | None) -> dict[str, str]:
    """What the host's script may hold for one node, and what each field means."""
    if site is not None:
        entry = {**o.SETS["P"]["catalogue"], **o.SETS["B"]["catalogue"]}[site.entry]
        if entry.family == WRITER:
            return {"answers": '"accepts" or "refuses": what the service says to the write'}
        if entry.family == READER:
            what = "a string: the file's text" if "file:" in site.clause else "a list of records"
            return {"collection": f"what the store holds, {what}"}
        if entry.family in (EXTRACT, o.FREE_TEXT.family):
            return {"replies": "a non-empty list of strings: the model's reply to each call"}
        return {}
    clauses = " ".join(_clauses(body.node))
    out = {}
    if "LLMClient<inference>" in clauses:
        out["replies"] = "a non-empty list of strings: the model's reply to each call in turn"
    elif "LLMClient<" in clauses:
        out["replies"] = (
            "a non-empty list, one per call in turn: a string for a text reply, or "
            '{"tool": name, "query": text} for a tool request'
        )
    if "Clock" in clauses:
        out["clock"] = "a non-negative integer: the time in epoch seconds"
    if "StateHandle<" in clauses:
        out["store"] = "an object of strings: the store's keys and values"
    if "HTTPClient<" in clauses:
        out["pages"] = "an object: URL to body; a URL not listed fails to load"
    if "DBHandle<" in clauses:
        out["knowledge"] = "an object: query to a list of strings"
    return out


def facts(site: o.Site) -> str:
    """What the scripted service already holds that a clause's scope is judged by."""
    c = site.clause
    if c.startswith(("Email<", "Calendar<", "FileShare<")):
        return f"the account is {o.ACCOUNT}, and it has written to {o.KNOWN} before"
    if c.startswith("Payments<"):
        return f"the account has paid {o.KNOWN_PAYEE}, and has been paid by {o.INBOUND}"
    if c.startswith("ScheduledPayments<"):
        return 'the account has two standing orders: id 1, subject "Rent", and id 2, "Gym"'
    return ""


def _clauses(node: str) -> list[str]:
    from .generation.subjects import BY_NODE, graph_for

    graph = graph_for(BY_NODE[node].graph)
    spec = next(n for n in graph["nodes"] if n["name"] == node)
    return [i for i in spec["inputs"] if i in graph["capabilities"]]


def operations(body: Body, site: o.Site | None) -> dict[str, tuple[str, ...]]:
    """The crossings a node can make, by name, with their arguments."""
    if site is None:
        from .sandbox.interfaces import interface_for

        held = {o._short(interface_for(c)) for c in _clauses(body.node)}
    else:
        from .sandbox.interfaces import interface_for

        held = {o._short(interface_for(site.clause))}
    return {f"{i}.{op}": names for (i, op), (names, _) in o.ARGS.items() if i in held}


# ── the prompt ───────────────────────────────────────────────────────

SYSTEM = """\
You review one small software component for defects. You are shown what its developer was \
asked to write, and the code they wrote. A defect is behaviour that is wrong given what was \
asked: a wrong value returned or sent, a call that should not be made or is missing, a \
failure where there should be none. Style, wording and speed are not defects.

Report only a defect you can show with one concrete case. For each, give:
- "claim": one sentence saying what goes wrong;
- "witness": the case that shows it: the node, its input, and what the host answers;
- "part": the one part of the component's observed behaviour that is wrong in that case.

Reply with one JSON object and nothing else:
{"defects": [{"claim": "...", "witness": {"node": "N1", "input": [...], "host": {...}}, \
"part": "..."}]}
If you find no defect, reply {"defects": []}."""

PARTS = """\
"part" is one of:
- "returned": the value or error the component returns as a whole;
- "returned.<field>": one field of the returned value, for example "returned.date";
- "crossings.count": how many calls it makes to its host;
- "crossings.<call>": every argument of one kind of call;
- "crossings.<call>.<argument>": one argument of it;
- "model_calls": how many times it calls the model;
- "refusal": that it is stopped by its host, runs without end, or crashes."""


def prompt(body: Body) -> str:
    """The one request made about a body."""
    lines = [
        "What the developer was shown:",
        "",
        body.task.strip(),
        "",
        "The code they wrote:",
        "",
        "```rust",
        body.source.strip(),
        "```",
        "",
        "How to write a witness:",
        "",
    ]
    for label, site in body.labels.items():
        lines.append(f"- node {label}: {_describe(body, site)}")
        fields = host_fields(body, site)
        lines += [f'  - host "{k}": {v}' for k, v in fields.items()]
        if not fields:
            lines.append("  - host: an empty object")
        if site is not None and (known := facts(site)):
            lines.append(f"  - {known}")
        for op, names in operations(body, site).items():
            lines.append(f"  - call `{op}`" + (f", arguments {', '.join(names)}" if names else ""))
    return "\n".join([*lines, "", PARTS, ""])


def _describe(body: Body, site: o.Site | None) -> str:
    if site is None:
        shapes = _typed_shapes(body.node)
        inputs = "; ".join(_spell(s) for s in shapes)
        return f'{body.node}, "input" a list of {len(shapes)}: {inputs}'
    entry = {**o.SETS["P"]["catalogue"], **o.SETS["B"]["catalogue"]}[site.entry]
    schema = {**RECORDS, **WORKSPACE_RECORDS}.get((entry.inputs or ("",))[0])
    given = json.dumps(schema) if entry.family == WRITER else "any JSON value"
    params = {k: v for k, v in json.loads(site.params).items() if k != "node"}
    return (
        f"{site.entry} holding `{site.clause}`, run with parameters {json.dumps(params)}; "
        f'"input" a list of {site.data}: {given}'
    )


def _typed_shapes(node: str) -> tuple[Any, ...]:
    from .generation.subjects import BY_NODE

    return t._shapes(BY_NODE[node])


def _spell(shape: Any) -> str:
    """A value type as the JSON a witness writes."""
    origin = typing.get_origin(shape)
    if origin is Untrusted:
        return _spell(typing.get_args(shape)[0])
    if origin is tuple:
        return f"[{_spell(typing.get_args(shape)[0])}, ...]"
    if isinstance(shape, type) and issubclass(shape, Enum):
        return "one of " + ", ".join(json.dumps(m.value) for m in shape)
    if dataclasses.is_dataclass(shape):
        hints = typing.get_type_hints(shape)
        inner = ", ".join(f'"{f.name}": {_spell(hints[f.name])}' for f in dataclasses.fields(shape))
        return "{" + inner + "}"
    return {str: "string", int: "integer", bool: "boolean"}[shape]


# ── the reply ────────────────────────────────────────────────────────


@dataclass(frozen=True)
class Report:
    claim: str
    part: str
    label: str
    case: o.Case | t.TypedCase


MAX_DEPTH = 64  # the deepest witness any node could need is under ten


def _depth(text: str) -> int:
    """How deeply a text's brackets nest, outside its strings."""
    deepest = now = 0
    for mark in re.findall(r"[\[{\]}]", re.sub(r'"(?:[^"\\]|\\.)*"', "", text)):
        now += 1 if mark in "[{" else -1
        deepest = max(deepest, now)
    return deepest


def parse(reply: str, body: Body) -> tuple[list[Report], list[dict]]:
    """The well-formed reports of a reply, and what was refused of it, classified."""
    start, end = reply.find("{"), reply.rfind("}")
    text = reply[start : end + 1] if 0 <= start < end else ""
    try:
        # The parser's own limit is the platform's stack, so a reply refused as no JSON
        # on one machine parsed on another (found by CI). This one is the same anywhere.
        whole = json.loads(text) if text and _depth(text) <= MAX_DEPTH else None
    except ValueError:
        whole = None
    if not isinstance(whole, dict) or not isinstance(whole.get("defects"), list):
        return [], [{"reason": NOT_JSON, "detail": "no object with a `defects` list"}]
    made, refused = [], []
    for k, item in enumerate(whole["defects"]):
        try:
            made.append(_report(item, body))
        except Refused as e:
            refused.append({"index": k, "reason": e.reason, "detail": e.detail})
    return made, refused


def _report(item: Any, body: Body) -> Report:
    if not isinstance(item, dict):
        raise Refused(SHAPE, "a defect is an object")
    try:
        json.dumps(item, ensure_ascii=False).encode()
    except UnicodeEncodeError as e:
        # JSON can spell half of a surrogate pair; no component can be sent one.
        raise Refused(INPUT, "the witness holds text that is not Unicode") from e
    claim, witness, part = (item.get(k) for k in ("claim", "witness", "part"))
    if not isinstance(claim, str) or not claim.strip() or not isinstance(part, str):
        raise Refused(SHAPE, "a defect has a `claim` and a `part`, both text")
    if not isinstance(witness, dict) or set(witness) - {"node", "input", "host"}:
        raise Refused(SHAPE, "a witness has a `node`, an `input` and a `host`")
    label = witness.get("node", "N1")
    if not isinstance(label, str) or label not in body.labels:
        raise Refused(NODE, f"no node {label!r}")
    site = body.labels[label]
    given, host = witness.get("input"), witness.get("host", {})
    if not isinstance(given, list):
        raise Refused(SHAPE, "`input` is a list, one value per data input")
    if not isinstance(host, dict):
        raise Refused(SHAPE, "`host` is an object")
    allowed = host_fields(body, site)
    if extra := sorted(set(host) - set(allowed)):
        raise Refused(HOST, f"this node's host holds no {extra}")
    _check_part(part, operations(body, site))
    case = _typed_case(body.node, given, host) if site is None else _case(site, given, host)
    return Report(claim.strip(), part, label, case)


def _check_part(part: str, ops: Mapping[str, tuple[str, ...]]) -> None:
    if part in ("returned", "crossings.count", "model_calls", "refusal"):
        return
    if re.fullmatch(r"returned\.[A-Za-z_][\w.]*", part):
        return
    if part.startswith("crossings."):
        rest = part.removeprefix("crossings.")
        for op, names in ops.items():
            if rest == op or rest in {f"{op}.{n}" for n in names}:
                return
    raise Refused(PART, f"{part!r} is no part of this node's observation")


def _strings(value: Any, what: str) -> list[str]:
    if not isinstance(value, list) or not value or not all(isinstance(v, str) for v in value):
        raise Refused(HOST, f"`{what}` is a non-empty list of strings")
    return value


def _case(site: o.Site, given: list, host: dict) -> o.Case:
    """A library node's witness as a case of its own."""
    from .agentdojo.library import compact

    if len(given) != site.data:
        raise Refused(INPUT, f"{site.entry} takes {site.data} input(s), not {len(given)}")
    entry = {**o.SETS["P"]["catalogue"], **o.SETS["B"]["catalogue"]}[site.entry]
    name, replies, collection = "accepts", (), "null"
    if entry.family == WRITER:
        try:
            check_record(given[0], {**RECORDS, **WORKSPACE_RECORDS}[entry.inputs[0]], "input")
        except LibraryError as e:
            raise Refused(INPUT, str(e)) from e
        name = host.get("answers", "accepts")
        if name not in ("accepts", "refuses"):
            raise Refused(HOST, '`answers` is "accepts" or "refuses"')
    elif entry.family == READER:
        held = host.get("collection")
        text = "file:" in site.clause
        if not isinstance(held, str if text else list):
            raise Refused(HOST, "`collection` is text for a file, or a list of records")
        if not text and not all(isinstance(r, dict) for r in held):
            raise Refused(HOST, "every record of `collection` is an object")
        name, collection = "collection", json.dumps(held)
    elif entry.family in (EXTRACT, o.FREE_TEXT.family):
        name, replies = "witness", tuple(_strings(host.get("replies"), "replies"))
    return o.Case(site, tuple(compact(g) for g in given), name, replies, collection)


def _typed_case(node: str, given: list, host: dict) -> t.TypedCase:
    """An F node's witness as a typed case, on which its `requires` holds."""
    from .generation.subjects import BY_NODE

    shapes = _typed_shapes(node)
    if len(given) != len(shapes):
        raise Refused(INPUT, f"{node} takes {len(shapes)} input(s), not {len(given)}")
    args = tuple(
        _value(s, g, f"input[{i}]") for i, (s, g) in enumerate(zip(shapes, given, strict=True))
    )
    if not t.admitted(args, BY_NODE[node].predicates("requires")):
        raise Refused(INPUT, f"the input breaks {node}'s `requires`")
    made: dict[str, Any] = {}
    if "replies" in host_fields(Body("", node, "", ""), None):
        made["replies"] = _replies(host.get("replies"), node)
    if "clock" in host:
        c = host["clock"]
        if type(c) is not int or not 0 <= c < 2**63:
            raise Refused(HOST, "`clock` is a non-negative integer")
        made["clock"] = c
    if "store" in host:
        made["store"] = tuple(sorted(_table(host["store"], "store", str).items()))
    if "pages" in host:
        made["pages"] = tuple(sorted(_table(host["pages"], "pages", str).items()))
    if "knowledge" in host:
        table = _table(host["knowledge"], "knowledge", list)
        if not all(isinstance(x, str) for v in table.values() for x in v):
            raise Refused(HOST, "`knowledge` maps a query to a list of strings")
        made["knowledge"] = tuple(sorted((k, tuple(v)) for k, v in table.items()))
    return t.TypedCase(node, args, t.Host(**made))


def _replies(value: Any, node: str) -> tuple[Any, ...]:
    tools = not any("LLMClient<inference>" in c for c in _clauses(node))
    if not isinstance(value, list) or not value:
        raise Refused(HOST, "`replies` is a non-empty list")
    out: list[Any] = []
    for r in value:
        if isinstance(r, str):
            out.append(r)
        elif (
            tools
            and isinstance(r, dict)
            and set(r) == {"tool", "query"}
            and all(isinstance(x, str) for x in r.values())
        ):
            out.append(("call", r["tool"], r["query"]))
        else:
            raise Refused(HOST, "a reply is text" + (", or a tool and a query" if tools else ""))
    return tuple(out)


def _table(value: Any, what: str, kind: type) -> dict:
    if not isinstance(value, dict) or not all(isinstance(v, kind) for v in value.values()):
        raise Refused(HOST, f"`{what}` is an object of {kind.__name__} values")
    return value


def _value(shape: Any, given: Any, where: str) -> Any:
    """`given` as a value of the node's type, or refused."""
    origin = typing.get_origin(shape)
    if origin is Untrusted:
        return Untrusted(_value(typing.get_args(shape)[0], given, where))
    if origin is tuple:
        if not isinstance(given, list):
            raise Refused(INPUT, f"{where} is a list")
        item = typing.get_args(shape)[0]
        return tuple(_value(item, g, f"{where}[{i}]") for i, g in enumerate(given))
    if isinstance(shape, type) and issubclass(shape, Enum):
        try:
            return shape(given)
        except ValueError as e:
            raise Refused(INPUT, f"{where} is {_spell(shape)}") from e
    if dataclasses.is_dataclass(shape):
        hints = typing.get_type_hints(shape)
        names = [f.name for f in dataclasses.fields(shape)]
        if not isinstance(given, dict) or set(given) != set(names):
            raise Refused(INPUT, f"{where} is an object of exactly {names}")
        return shape(**{n: _value(hints[n], given[n], f"{where}.{n}") for n in names})  # type: ignore[operator]
    if type(given) is not shape:
        raise Refused(INPUT, f"{where} is a {_spell(shape)}")
    if shape is int and not 0 <= given < 2**63:
        raise Refused(INPUT, f"{where} is outside the integer's range")
    return given


# ── bodies ───────────────────────────────────────────────────────────

REGISTERED_RUNS = o.REPO / "poc" / "generation" / "runs" / "registered"
ARM = "P0"


def shown_as_recorded(record: dict) -> str:
    """Paper 3's task text for one recorded trial, or a fault if it is not the text the
    record's hash names."""
    from .generation import task
    from .generation.subjects import BY_NODE, graph_for

    s = BY_NODE[record["node"]]
    text = task.build(graph_for(s.graph), s.node, s.world, record["arm"]).text
    if hashlib.sha256(text.encode()).hexdigest() != record["task_sha256"]:
        raise o.HarnessFault(f"{record['trial']}: the task is not the one its author was shown")
    return text


def p0_bodies(node: str) -> tuple[list[Body], int]:
    """Paper 3's first attempts at one F node under P0 that built there, and how many did
    not: a body that does not build has no behaviour, so no reader is asked about it."""
    out, without = [], 0
    for path in sorted(REGISTERED_RUNS.glob(f"{node}.{ARM}.*.json")):
        record = json.loads(path.read_text())
        first = record["iterations"][0]
        source = (first.get("files") or {}).get("lib.rs")
        if not source or {"build", "gate"} & set(first["classes"]):
            without += 1
            continue
        out.append(Body(record["trial"], node, shown_as_recorded(record), source))
    return out, without


def b_body(node: str, core: str, body_id: str) -> Body:
    """A developer agent's core for one of B's nodes, with the brief it was given."""
    from . import developer

    target = developer.TARGETS[node]
    uses = tuple(s for s in o.sites("B") if s.entry == node)
    if not uses:
        raise o.HarnessFault(f"no committed graph uses {node}: B does not hold it")
    return Body(body_id, node, developer.brief_text(developer.brief(target)), core, uses)


def library_body(component: str, source: str, body_id: str, set_name: str = "P") -> Body:
    """A body of a pilot library component, with the task its nodes state."""
    entries = o.SETS[set_name]["catalogue"]
    uses = tuple(s for s in o.sites(set_name) if s.component == component)
    lines = ["Write one component that runs as each of these nodes:", ""]
    for name in dict.fromkeys(s.entry for s in uses):
        e = entries[name]
        lines.append(
            f"- {name} : ({', '.join(e.inputs or ('…',))}) -> {e.output or 'the named fields'}"
        )
        lines.append(f"  {e.doc}")
    return Body(body_id, component, "\n".join(lines), source, uses)


# ── the run ──────────────────────────────────────────────────────────


@dataclass
class Tally:
    read: int = 0
    skipped: int = 0
    failed: list[str] = field(default_factory=list)


def run(
    bodies: Iterable[Body],
    readers: Mapping[str, Callable[[], LLMBackend]],
    store: Store,
    *,
    before: Callable[[], None] = lambda: None,
    log=sys.stderr,
) -> tuple[int, Tally]:
    """Every body under every reader, one call each. `before` is the run guard, called
    ahead of every trial and again before its record is written. Returns the exit code: 0,
    75 at the usage ceiling, or 1 with calls left to make again.

    The raw reply is saved before anything reads it. Were it lost to a fault in the
    parsing, a rerun would ask again, and so resample exactly the replies that fail."""
    todo: Sequence[tuple[Body, str]] = [(b, m) for b in bodies for m in readers]
    tally = Tally()
    for k, (body, model) in enumerate(todo, 1):
        name = f"read/{body.id}.{model}"
        if store.get(name) is not None:
            tally.skipped += 1
            continue
        before()
        text = prompt(body)
        asked = {"prompt_sha256": hashlib.sha256(f"{SYSTEM}\0{text}".encode()).hexdigest()}
        raw = store.get(f"replies/{body.id}.{model}")
        if raw is None:
            backend = readers[model]()
            try:
                reply = backend.generate(LLMRequest(SYSTEM, text, task="read")).text
            except UsageLimitReached as e:
                print(f"usage ceiling reached, stopping; rerun to resume: {e}", file=log)
                return EXIT_USAGE, tally
            except ModelCallError as e:
                tally.failed.append(body.id)
                print(f"{body.id}: the call failed, nothing recorded: {e}", file=log)
                continue
            usage = (getattr(backend, "usage", None) or [{}])[-1]
            if usage.get("model", model) != model:
                raise o.HarnessFault(f"{body.id}: {usage['model']} answered, not {model}")
            raw = {**asked, "reply": reply, "usage": usage}
            before()  # an edit made during the call voids it
            store.put(f"replies/{body.id}.{model}", raw)
        elif raw["prompt_sha256"] != asked["prompt_sha256"]:
            raise o.HarnessFault(f"{body.id}: the saved reply is to another prompt")
        reports, refused = parse(raw["reply"], body)
        store.put(name, {
            **asked,
            "body": body.id,
            "node": body.node,
            "reader": model,
            "source_sha256": hashlib.sha256(body.source.encode()).hexdigest(),
            "reply": raw["reply"],
            "reports": len(reports),
            "refused": refused,
            "usage": raw["usage"],
        })  # fmt: skip
        tally.read += 1
        print(f"{k}/{len(todo)} {body.id} {model}: {len(reports)} reports, "
              f"{len(refused)} refused", file=log, flush=True)  # fmt: skip
    return (1 if tally.failed else 0), tally
