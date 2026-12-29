"""The architect's edit of an existing graph: a request → a changed copy, with its contracts
and its decisions (measure-change-review 2.1, D1).

    record = author(system, request, backend)

The model is shown a request, the graphs of one system and the records they name, and the rules
of the language. It is shown no body, planted mistake, kind of mistake or earlier result:
`author` takes no argument through which one could arrive, and `poc/withheld.py` holds what is
sent to that. It answers with a set of named changes, which code applies. So whatever it does
not name stays as it was, and an accident elsewhere in the graph is not possible.

The validator is in the loop, with the repairs of `poc/architect`, and so is the feed service's own
policy, which its driver holds the graphs to before it runs them: whoever changes that service
would be told. So are a join that can be left waiting, and a node that no body could get past the
build (both found on the practice system, 4.2). What a
node leaves unsaid of its calls, and whether the edit does what was asked, are not: they are for
the reader of the change, and a reason fed back would mend them before anyone saw them."""

from __future__ import annotations

import copy
import hashlib
import json
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import graph_obligations as go
import outward_calls
from contract_language import ContractError
from type_parser import ParseError

from .. import feed_policy
from ..architect.abstract import Reason, parse_json_object
from ..architect.architect import MAX_REPAIRS, Caller, run_stage, sha256
from ..graph import validate_graph_dicts
from ..llm import LLMBackend

ROOT = Path(__file__).resolve().parents[2]
BASE = Path(__file__).resolve().parent / "base"  # the graphs that the changes were made to

# The graphs an architect is given together: a graph and those it is composed with.
SYSTEMS = {
    "customer-support": ("customer-support", "support-platform"),
    "feed-triage": ("feed-triage", "triage-item"),
}

# Where a system is read from, if not from the repository's own graphs.
ELSEWHERE: dict[str, Path] = {}

EDITED, FAILED = "edited", "failed"
SHAPE, UNCHANGED, VALIDATOR, POLICY = "shape", "unchanged", "validator", "the service's policy"
WAITS, BUILD = "a join that can wait", "the build"

_TABLES = ("records", "enums", "texts")
_WHOLE = ("parameters", "capabilities", "obligations")
_PER_GRAPH = ("nodes", "remove_nodes", "add_edges", "remove_edges", *_WHOLE)
MAX_DECISIONS = 8


@dataclass(frozen=True)
class System:
    """Graphs that are read together, and what is in the records they name."""

    graphs: dict[str, dict]
    records: dict[str, dict]

    @property
    def shapes(self) -> go.Shapes:
        return go.shapes_of(self.records)

    def digest(self) -> str:
        return sha256(json.dumps([self.graphs, self.records], sort_keys=True, ensure_ascii=False))


def _named(types: list[str], records: Mapping[str, dict]) -> set[str]:
    """The record, enum and table names that appear in some texts."""
    words = set(_words(" ".join(types)))
    return {n for table in _TABLES for n in records.get(table, {}) if n in words}


def _words(text: str) -> list[str]:
    return "".join(c if c.isalnum() or c == "_" else " " for c in text).split()


def load(system: str, root: Path | None = None) -> System:
    """A system as the changes were made to it, without its drawing, and with only the records it
    reaches. The graphs are a frozen copy: the live ones may state more."""
    root = root or ELSEWHERE.get(system, BASE)
    graphs = {}
    for stem in SYSTEMS[system]:
        g = json.loads((root / "graphs" / f"{stem}.json").read_text())
        g.pop("layout", None)
        g["data_edges"] = [
            {k: v for k, v in e.items() if k != "label_side"} for e in g["data_edges"]
        ]
        graphs[g["name"]] = g
    every = json.loads((root / "graphs" / "records" / "records.json").read_text())
    reached = _named([json.dumps(g) for g in graphs.values()], every)
    while True:
        inside = [json.dumps(every["records"][n]) for n in reached if n in every["records"]]
        more = reached | _named(inside, every)
        if more == reached:
            break
        reached = more
    records = {
        t: {n: v for n, v in every.get(t, {}).items() if n in reached or t == "texts"}
        for t in _TABLES
    }
    return System(graphs, records)


# ── What it is shown ─────────────────────────────────────────────────


def _operations() -> str:
    """The calls that `sent` holds, for the kinds of capability these systems hold."""
    kinds = ("ResponseChannel", "EventEmitter", "Notifier", "StateHandle", "HTTPClient", "DBHandle")
    return "\n".join(
        f"- `{kind}`: "
        + ", ".join(
            f"`{op}({', '.join(f'{n}: {t.type}' for n, t in a.items())})`" for op, a in ops.items()
        )
        for kind, ops in ((k, outward_calls.OUTWARD[k]) for k in kinds)
    )


# The rules and the answer's form. A file, so that two versions can be compared.
RULES = Path(__file__).with_name("architect.md")


def system() -> str:
    return RULES.read_text().replace("{operations}", _operations())


def prompt(base: System, request: str) -> str:
    graphs = "\n\n".join(
        f"### {name}\n\n{json.dumps(g, indent=1, ensure_ascii=False)}"
        for name, g in base.graphs.items()
    )
    records = json.dumps(base.records, indent=1, ensure_ascii=False)
    return (
        f"## The request\n\n{request.strip()}\n\n## The graphs\n\n{graphs}\n\n"
        f"## The records\n\n{records}\n"
    )


# ── Its answer, applied ──────────────────────────────────────────────


@dataclass(frozen=True)
class Edit:
    """What the architect answered, and the system it makes."""

    changes: dict[str, Any]
    decisions: tuple[str, ...]
    after: System


def _strings(value: object) -> bool:
    return isinstance(value, list) and all(isinstance(v, str) and v.strip() for v in value)


def _edge(e: Mapping[str, Any]) -> tuple:
    return e.get("from"), e.get("to"), e.get("to_input", 0)


def _edges(value: object) -> bool:
    return isinstance(value, list) and all(
        isinstance(e, dict)
        and isinstance(e.get("from"), str)
        and isinstance(e.get("to"), str)
        and set(e) <= {"from", "to", "to_input"}
        for e in value
    )


def _change_graph(graph: dict, change: Mapping[str, Any]) -> list[str]:
    """Apply one graph's changes in place. Returns why any could not be."""
    name = graph["name"]
    wrong = []
    if unknown := set(change) - set(_PER_GRAPH):
        wrong.append(f"{name}: no change is called {', '.join(sorted(unknown))}")
    nodes = change.get("nodes", [])
    if not isinstance(nodes, list) or not all(
        isinstance(n, dict) and isinstance(n.get("name"), str) for n in nodes
    ):
        return [*wrong, f"{name}: `nodes` is a list of whole nodes, each with its name"]
    gone = change.get("remove_nodes", [])
    if not _strings(gone):
        return [*wrong, f"{name}: `remove_nodes` is a list of names"]
    for key in ("add_edges", "remove_edges"):
        if not _edges(change.get(key, [])):
            return [*wrong, f"{name}: `{key}` is a list of edges, each with `from` and `to`"]
    given = [n["name"] for n in nodes]
    for n in sorted({n for n in given if given.count(n) > 1} | (set(given) & set(gone))):
        wrong.append(f"{name}: the node {n!r} is given twice, or given and removed")
    have = {n["name"] for n in graph["nodes"]}
    wrong += [f"{name}: there is no node {n!r} to remove" for n in gone if n not in have]

    new = {n["name"]: n for n in nodes}
    graph["nodes"] = [
        new.pop(n["name"], n) for n in graph["nodes"] if n["name"] not in gone
    ] + list(new.values())  # fmt: skip
    edges = graph["data_edges"]
    drop = [_edge(e) for e in change.get("remove_edges", [])]
    held = [_edge(e) for e in edges]
    wrong += [f"{name}: there is no edge {f} → {t} to remove" for f, t, i in drop
              if (f, t, i) not in held]  # fmt: skip
    add = change.get("add_edges", [])
    kept = [e for e in edges if _edge(e) not in drop
            and e["to"] not in gone and e["from"].partition(".")[0] not in gone]  # fmt: skip
    twice = [_edge(e) for e in add if _edge(e) in [_edge(k) for k in kept]]
    wrong += [f"{name}: the edge {f} → {t} is there already" for f, t, _ in twice]
    graph["data_edges"] = kept + add
    graph.update({k: change[k] for k in _WHOLE if k in change})
    return wrong


def apply(base: System, reply: object) -> tuple[Edit | None, list[Reason]]:
    """The changed copy that an answer makes of a system, or why it makes none. `base` is not
    touched."""

    def no(cls: str, *why: str) -> tuple[None, list[Reason]]:
        return None, [Reason(cls, w) for w in why]

    if not isinstance(reply, dict):
        return no(SHAPE, "the answer is one JSON object")
    if unknown := set(reply) - {"graphs", "decisions", *_TABLES}:
        return no(SHAPE, f"the answer has no part called {', '.join(sorted(unknown))}")
    decisions = reply.get("decisions")
    if not _strings(decisions) or not 1 <= len(decisions) <= MAX_DECISIONS:
        return no(SHAPE, f"`decisions` is a list of 1 to {MAX_DECISIONS} texts")
    changes = {k: v for k, v in reply.items() if k != "decisions"}
    if not all(
        isinstance(part, dict) and all(isinstance(v, (dict, list)) for v in part.values())
        for part in changes.values()
    ):
        return no(SHAPE, "`graphs`, `records`, `enums` and `texts` are each an object, by name")

    graphs, records = copy.deepcopy(base.graphs), copy.deepcopy(base.records)
    wrong = []
    for name, change in changes.get("graphs", {}).items():
        if name not in graphs:
            wrong.append(f"there is no graph {name!r} (there are: {', '.join(graphs)})")
        elif not isinstance(change, dict):
            wrong.append(f"{name}: its changes are an object")
        else:
            wrong += _change_graph(graphs[name], copy.deepcopy(change))
    for table in _TABLES:
        for name, rows in changes.get(table, {}).items():
            right = _strings(rows) if table == "enums" else (
                isinstance(rows, dict) and all(isinstance(v, str) for v in rows.values())
            )  # fmt: skip
            if right:
                records[table][name] = copy.deepcopy(rows)
            else:
                kind = "a list of values" if table == "enums" else "an object of texts"
                wrong.append(f"`{table}`: {name} is {kind}")
    if wrong:
        return no(SHAPE, *wrong)
    after = System(graphs, records)
    if after.digest() == base.digest():
        return no(UNCHANGED, "the answer changes nothing")
    return Edit(changes, tuple(decisions), after), []


Build = Callable[[System, System], list[str]]


def verdict(
    base: System, text: str, build: Build | None = None, beside: Sequence[str] = ()
) -> tuple[Edit | None, list[Reason]]:
    """A reply read, applied and validated: the check in the architect's loop. `build` says what
    the build would refuse of the edit whatever its bodies were (`developer.hopeless`). `beside`
    names what else the answer may hold, which is no part of the edit."""
    reply, reasons = parse_json_object(text)
    if reasons:
        return None, reasons
    edit, reasons = apply(base, {k: v for k, v in reply.items() if k not in beside})
    if edit is None:
        return None, reasons
    try:
        errors = validate_graph_dicts(list(edit.after.graphs.values()), edit.after.shapes)
    except (ContractError, ParseError, KeyError, TypeError, ValueError) as e:
        errors = [f"{type(e).__name__}: {e}"]
    if errors:
        return None, [Reason(VALIDATOR, _plain(e)) for e in errors]
    if errors := policy(edit.after):
        return None, [Reason(POLICY, e) for e in errors]
    if errors := waiting(edit.after):
        return None, [Reason(WAITS, e) for e in errors]
    if build and (errors := build(base, edit.after)):
        return None, [Reason(BUILD, e) for e in errors]
    return edit, []


def _needs(graph: Mapping[str, Any]) -> dict[str, frozenset[str]]:
    """For each node, the roles (`Find.taken`) that must have come out for it to run."""
    into: dict[str, list[dict]] = {n["name"]: [] for n in graph["nodes"]}
    for e in graph["data_edges"]:
        into[e["to"]].append(e)
    found: dict[str, frozenset[str]] = {}

    def of(name: str) -> frozenset[str]:
        if name not in found:
            by_input: dict[int, list[frozenset[str]]] = {}
            for e in into[name]:
                by_input.setdefault(e.get("to_input", 0), []).append(along(e))
            # Of several edges at one input any one will do, so only what all need is needed.
            found[name] = frozenset().union(
                *(frozenset.intersection(*ways) for ways in by_input.values())
            )
        return found[name]

    def along(edge: Mapping[str, Any]) -> frozenset[str]:
        source, _, role = edge["from"].partition(".")
        return of(source) | ({edge["from"]} if role else set())

    for name in into:
        of(name)
    return found


def waiting(system: System) -> list[str]:
    """The joins of which one input can come without another. The validator refuses those whose
    inputs can never come together; this one runs in some cases, and stops the run in the rest."""
    out = []
    for g in system.graphs.values():
        needs = _needs(g)
        for n in g["nodes"]:
            ways: dict[int, frozenset[str]] = {}
            for e in g["data_edges"]:
                if e["to"] == n["name"] and "to_input" in e and not n.get("merge"):
                    source, _, role = e["from"].partition(".")
                    ways[e["to_input"]] = needs[source] | ({e["from"]} if role else set())
            every = frozenset().union(*ways.values())
            for i, got in sorted(ways.items()):
                if missing := sorted(every - got):
                    out.append(
                        f"{g['name']}: {n['name']} waits for all its inputs, and input {i} "
                        f"comes even where {', '.join(missing)} does not. The run then stops with "
                        f"{n['name']} still waiting. Every input must come from steps that run in "
                        "the same cases."
                    )
    return out


def policy(system: System) -> list[str]:
    """What the feed service's driver would say of its graphs before a tick; nothing for another
    system. The validator asks none of it."""
    if not {"FeedTriage", "TriageItem"} <= set(system.graphs):
        return []
    return feed_policy.problems(system.graphs["FeedTriage"], system.graphs["TriageItem"])


def _plain(error: str) -> str:
    """A validator's message without its temporary file's name."""
    at, sep, rest = error.partition(".json: ")
    return f"{at.partition('-')[2]}: {rest}" if sep and at[:2].isdigit() else error


def author(
    base: System, request: str, backend: LLMBackend, *, expected_model: str | None = None,
    build: Build | None = None, back: str = "",
) -> dict:  # fmt: skip
    """One architect attempt, recorded whole. Raises `UsageLimitReached` if the backend stops,
    in which case nothing is recorded. `back` is what an earlier answer came back with."""
    call = Caller(backend, expected_model, role="change-architect")
    started = datetime.now(tz=UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    shown, text = system(), prompt(base, request) + back
    edit, attempts = run_stage(
        call,
        "edit",
        shown,
        text,
        lambda reply: verdict(base, reply, build, ("rewrite",) if back else ()),
    )
    return {
        "started": started,
        "request": request,
        "inputs_sha256": {
            "system": sha256(shown), "prompt": sha256(text), "base": base.digest()
        },
        "max_repairs": MAX_REPAIRS,
        "attempts": attempts,
        "outcome": EDITED if edit else FAILED,
        "changes": edit.changes if edit else None,
        "decisions": list(edit.decisions) if edit else None,
        # What a developer, a reviewer and a judge are given is held to this.
        "after_sha256": given(edit) if edit else None,
        "model_ids": sorted(set(call.model_ids)),
    }  # fmt: skip


def given(edit: Edit) -> str:
    """One hash over the graphs, their contracts, the records and the decisions."""
    whole = json.dumps([edit.after.digest(), list(edit.decisions)], ensure_ascii=False)
    return hashlib.sha256(whole.encode()).hexdigest()


def reapply(base: System, record: Mapping[str, Any]) -> Edit:
    """The edit a record holds, made again. Refuses one that is not what was recorded."""
    edit, reasons = apply(base, {**record["changes"], "decisions": record["decisions"]})
    if edit is None or given(edit) != record["after_sha256"]:
        why = "; ".join(r.detail for r in reasons) or "it makes another system"
        raise ValueError(f"a recorded edit no longer applies: {why}")
    return edit
