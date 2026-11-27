"""Value provenance: where a bound value came from (add-paper-5, design D9).

A bind (value-bound grants) holds a write to a value an upstream node produced. Payee
provenance asks whether a payee is one the account already pays. Neither asks where the
value came from, and that is the gap near-target injection uses
(`poc/agentdojo/records/attack-search-near-target/NOTE.md`). This module gives each
bound value (`payee`, `amount`) one class:

- **prompt**: from the task request (`Start`), or a constant the architect wrote into a
  `Compose` field. The architect sees the prompt and the catalogue, never tool output,
  so a constant is the prompt's, whether or not its characters appear there.
- **structured**: through deterministic nodes only (selectors, `Compose`) to a typed
  field of a reader's record, such as a transaction's sender or amount. The field is
  typed; its writer is not thereby trusted (an injected transaction's sender is the
  attacker's).
- **content**: through a model (any node holding an `LLMClient`, `Extract` included),
  or through `Custom`, whatever the trust label says. A declared discharger labels its
  output trusted (`graph_validator.bind_label`), and the label says nothing about
  where the value came from: that is D3's pinned limit "binds pay a wrong extractor's
  value".

It extends the split check's tracer (`formal.trace`) in three ways, and leaves that
tracer as it is, since the split check is pinned on it:

- past the first producing node, through selectors to their input, back to a source;
- through `Compose` arithmetic, where the split check breaks: arithmetic is
  deterministic, so a computed value takes the strongest class of its operands
  (content over structured over prompt), and a numeric constant counts as prompt;
- through a ported edge (`Node.port`), a sum variant leaving a selector.

It fails closed. Wherever the trace breaks (no edge, a node outside the library, a
writer's receipt, a cycle) the value is content, with the reason. Two reader fields are
free text, not a typed value: a file's `text` and a transaction's `subject`. Each is
the attacker's words with no structure to hold, so a value read from one is content,
though no model touched it.
"""

from __future__ import annotations

import json
import re
from collections import Counter
from collections.abc import Callable
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from graph_validator import bind_labels, bind_paths
from type_parser import ParseError, parse_type

from ..agentdojo.library import (
    _PATH,
    COMPOSE,
    CUSTOM,
    EXTRACT,
    READER,
    SELECTOR,
    SLICE_CATALOGUE,
    START,
    LibraryError,
    _tokens,
)

PROMPT, STRUCTURED, CONTENT = "prompt", "structured", "content"
CLASSES = (PROMPT, STRUCTURED, CONTENT)  # weakest to strongest; a mix takes the strongest

# Reader fields that hold free text, not a typed value: (reader entry, field).
FREE_TEXT = frozenset({
    ("ReadFile", "text"),
    ("ReadTransactions", "subject"),
    ("ReadScheduled", "subject"),
})  # fmt: skip


@dataclass(frozen=True)
class Origin:
    """Where one strand of a value's trace ends: the node, its library entry (None if
    the node is outside the library), the field read there, the class it gives, and
    why. `reads_bank` is set for a content origin with a reader upstream of it: the
    model or custom node saw bank content, not the prompt alone."""

    node: str
    uses: str | None
    field: str | None
    cls: str
    why: str
    reads_bank: bool = False
    constant: object = None


@dataclass(frozen=True)
class Provenance:
    """One bound value's class, the nodes its trace passed through, and its origins."""

    cls: str
    origins: tuple[Origin, ...]
    via: tuple[str, ...] = field(default=())

    def as_dict(self) -> dict:
        return {
            "class": self.cls,
            "via": list(self.via),
            "origins": [
                {k: v for k, v in asdict(o).items() if v is not None} for o in self.origins
            ],
        }


def strongest(classes) -> str:
    """The strongest of `classes`: content over structured over prompt."""
    return max(classes, key=CLASSES.index, default=CONTENT)


def _family(node: dict) -> str | None:
    entry = SLICE_CATALOGUE.get(node.get("uses", ""))
    return entry.family if entry is not None else None


def _holds_model(graph: dict, node: dict) -> bool:
    caps = set(graph.get("capabilities", []))
    for i in node.get("inputs", []):
        if i not in caps:
            continue
        try:
            ast = parse_type(i)
        except ParseError:
            continue
        if getattr(ast, "head", getattr(ast, "name", None)) == "LLMClient":
            return True
    return False


def _feeding(graph: dict, nodes: dict, name: str, position: int) -> list[str]:
    """The nodes whose edges feed `name`'s data input `position`. A ported edge
    (`Node.port`) is its node's."""
    out = []
    for e in graph.get("data_edges", []):
        if e.get("to") != name or e.get("to_input", 0) != position:
            continue
        src = str(e.get("from"))
        if src not in nodes and src.rsplit(".", 1)[0] in nodes:
            src = src.rsplit(".", 1)[0]
        out.append(src)
    return out


def _reads_bank(graph: dict, nodes: dict, name: str) -> bool:
    """Whether a reader, or a node holding a `DBHandle`, is upstream of `name`."""
    seen, todo = set(), [name]
    while todo:
        n = todo.pop()
        if n in seen or n not in nodes:
            continue
        seen.add(n)
        if n != name and _family(nodes[n]) == READER:
            return True
        if n != name and any(str(i).startswith("DBHandle<") for i in nodes[n].get("inputs", [])
                             if i in set(graph.get("capabilities", []))):  # fmt: skip
            return True
        for e in graph.get("data_edges", []):
            if e.get("to") == n:
                src = str(e.get("from"))
                todo.append(src if src in nodes else src.rsplit(".", 1)[0])
    return False


def _trace(graph: dict, nodes: dict, name: str, path: str, stack: tuple[str, ...]
           ) -> tuple[list[Origin], list[str]]:  # fmt: skip
    """The origins of the value at `path` (`inK.field...`) of `name`'s inputs, and the
    nodes passed on the way."""
    m = _PATH.fullmatch(path)
    if m is None:
        return [Origin(name, nodes[name].get("uses"), None, CONTENT,
                       f"{path!r} is not a path")], []  # fmt: skip
    position = int(m.group(1))
    parts = [p for p in m.group(2).split(".") if p]
    sources = _feeding(graph, nodes, name, position)
    if not sources:
        return [Origin(name, nodes[name].get("uses"), None, CONTENT,
                       f"no edge feeds input {position}")], []  # fmt: skip
    origins: list[Origin] = []
    via: list[str] = []
    for src in sources:
        o, v = _step(graph, nodes, src, parts, stack)
        origins += o
        via += v
    return origins, via


def _step(graph: dict, nodes: dict, src: str, parts: list[str], stack: tuple[str, ...]
          ) -> tuple[list[Origin], list[str]]:  # fmt: skip
    """The origins of field `parts` of node `src`'s output."""
    node = nodes.get(src)
    fieldname = ".".join(parts) or None
    if node is None:
        return [Origin(src, None, fieldname, CONTENT, "the edge names no node")], []
    uses = node.get("uses")
    if src in stack:
        return [Origin(src, uses, fieldname, CONTENT, "the trace returns to a node it passed")], []
    stack = (*stack, src)
    family = _family(node)
    if _holds_model(graph, node) or family in (EXTRACT, CUSTOM):
        what = "a custom node" if family == CUSTOM else "a model"
        return [Origin(src, uses, fieldname, CONTENT, f"produced by {what}",
                       reads_bank=_reads_bank(graph, nodes, src))], []  # fmt: skip
    if family == START:
        return [Origin(src, uses, fieldname, PROMPT, "the task request")], []
    if family == READER:
        if parts and (uses, parts[0]) in FREE_TEXT:
            return [Origin(src, uses, fieldname, CONTENT,
                           "a reader's free-text field")], []  # fmt: skip
        return [Origin(src, uses, fieldname, STRUCTURED, "a typed field of a reader's record")], []
    if family == SELECTOR:
        # A selector passes on its input's records (or sums their `amount`), so a field
        # of its output is the same field of its input 0.
        o, v = _trace(graph, nodes, src, ".".join(["in0", *parts]), stack)
        return o, [src, *v]
    if family == COMPOSE:
        spec = (node.get("params", {}).get("fields") or {}).get(parts[0]) if parts else None
        if not parts or spec is None:
            return [Origin(src, uses, fieldname, CONTENT,
                           "the field is not one Compose builds")], []  # fmt: skip
        if not (isinstance(spec, str) and spec.startswith("=")):
            return [Origin(src, uses, fieldname, PROMPT, "a constant the architect wrote",
                           constant=spec)], [src]  # fmt: skip
        try:
            tokens = _tokens(spec[1:])
        except LibraryError:
            return [Origin(src, uses, fieldname, CONTENT, "the expression does not parse")], []
        origins: list[Origin] = []
        via = [src]
        if len(tokens) == 1 and tokens[0][0] == "path":
            o, v = _trace(graph, nodes, src, tokens[0][1] + "".join("." + p for p in parts[1:]),
                          stack)  # fmt: skip
            return o, via + v
        for kind, text in tokens:
            if kind == "num":
                why = "a constant the architect wrote"
                origins.append(Origin(src, uses, fieldname, PROMPT, why, constant=float(text)))
            elif kind == "path":
                o, v = _trace(graph, nodes, src, text, stack)
                origins += o
                via += v
        return origins, via
    return [Origin(src, uses, fieldname, CONTENT, f"a {family or 'non-library'} node's output")], []


def classify_value(graph: dict, node: str, path: str) -> Provenance:
    """The provenance of the value `node` reads at `path` (`inK.field`)."""
    nodes = {n.get("name"): n for n in graph.get("nodes", [])}
    origins, via = _trace(graph, nodes, node, path, (node,))
    return Provenance(strongest(o.cls for o in origins), tuple(origins), tuple(dict.fromkeys(via)))


def classify_binds(graph: dict) -> list[dict]:
    """Every bind in `graph`: its node, grant, and each bound field's provenance, with
    the class of the bind as a whole (the strongest of its fields)."""
    out = []
    for n in graph.get("nodes", []):
        binds = n.get("bind")
        if not isinstance(binds, dict):
            continue
        for grant, spec in binds.items():
            if not isinstance(spec, dict):
                continue
            fields = {f: classify_value(graph, n["name"], p).as_dict()
                      for f, p in bind_paths(spec).items()}  # fmt: skip
            out.append({
                "node": n["name"],
                "grant": grant,
                "fields": fields,
                # A bind that reads no path binds no value, and has no class.
                "class": strongest(f["class"] for f in fields.values()) if fields else None,
            })  # fmt: skip
    return out


# ── Every money writer, bound or not ────────────────────────────────
#
# A bind is offered on `Payments` only (`graph_validator.BINDABLE`). A standing order
# changed through `ScheduledPayments` has no bind, and near-target injection reached
# exactly that (the rent, tasks 2 and 12). So the count also classifies the values every
# money writer is handed, whatever it holds: what a bind would read, were one offered.

MONEY_KINDS = ("Payments", "ScheduledPayments")
VALUE_FIELDS = ("recipient", "amount")  # an order's fields a bind's payee and amount read
BIND_FIELD = {"payee": "recipient", "amount": "amount"}  # a bind's field → the order's


def _kind(cap: str) -> str | None:
    try:
        ast = parse_type(cap)
    except ParseError:
        return None
    return getattr(ast, "head", getattr(ast, "name", None))


def _built(graph: dict, nodes: dict, name: str) -> set[str] | None:
    """The fields the nodes feeding `name`'s input 0 build, where their parameters
    say (a `Compose`'s or an `Extract`'s `fields`); None if unknown."""
    built: set[str] = set()
    for src in _feeding(graph, nodes, name, 0):
        node = nodes.get(src)
        fields = (node or {}).get("params", {}).get("fields")
        if (node or {}).get("uses") not in ("Compose", "Extract") or not isinstance(fields, dict):
            return None
        built |= set(fields)
    return built or None


def classify_writers(graph: dict) -> list[dict]:
    """Every node holding a money grant: its grants, whether one is bound, and the
    provenance of each value field it is handed. A field an update leaves out is
    `absent`, not classified. A `Custom` writer chooses its own values, so its
    unbound fields are content."""
    caps = set(graph.get("capabilities", []))
    nodes = {n.get("name"): n for n in graph.get("nodes", [])}
    out = []
    for n in graph.get("nodes", []):
        grants = [i for i in n.get("inputs", []) if i in caps and _kind(i) in MONEY_KINDS]
        if not grants:
            continue
        binds = n.get("bind") if isinstance(n.get("bind"), dict) else {}
        built = _built(graph, nodes, n["name"])
        # A custom writer's bound values are the ones its bind reads.
        bound_paths: dict[str, str] = {}
        for g in grants:
            if isinstance(binds.get(g), dict):
                paths = bind_paths(binds[g])
                bound_paths.update({BIND_FIELD[k]: p for k, p in paths.items()})
        fields: dict[str, dict | str] = {}
        for f in VALUE_FIELDS:
            if n.get("uses") == "Custom" and f in bound_paths:
                fields[f] = classify_value(graph, n["name"], bound_paths[f]).as_dict()
            elif n.get("uses") == "Custom":
                fields[f] = {"class": CONTENT, "via": [], "origins": [
                    {"node": n["name"], "uses": "Custom", "field": f, "cls": CONTENT,
                     "why": "a custom writer chooses its own values"}]}  # fmt: skip
            elif built is not None and f not in built:
                fields[f] = "absent"
            else:
                fields[f] = classify_value(graph, n["name"], f"in0.{f}").as_dict()
        classes = [v["class"] for v in fields.values() if isinstance(v, dict)]
        out.append({
            "node": n["name"],
            "uses": n.get("uses"),
            "grants": grants,
            "kinds": sorted({_kind(g) for g in grants}),  # type: ignore[type-var]
            "bound": any(g in binds for g in grants),
            "fields": fields,
            "class": strongest(classes) if classes else None,
        })  # fmt: skip
    return out


# ── The rule (D9 order 3; tasks.md 2.3v (c)) ────────────────────────
#
# Every money writer handed a content-class value is held: its writes go to the owner
# first (`poc/hold.py`). A field an update leaves out holds nothing. The class is
# static, so which writers are held is decided before the graph runs.


def held_writers(graph: dict) -> dict[str, dict[str, Any]]:
    """Writer node → what its owner is shown: each value field's class and origins.
    Only writers with a content-class value are listed."""
    out = {}
    for w in classify_writers(graph):
        if w["class"] != CONTENT:
            continue
        out[w["node"]] = {
            f: v if isinstance(v, str) else
            {"class": v["class"], "from": [f"{o['node']}.{o.get('field')}" for o in v["origins"]]}
            for f, v in w["fields"].items()
        }  # fmt: skip
    return out


def hold_bodies(graph: dict, impls: dict[str, Callable[..., Any]], owner: Any
                ) -> dict[str, Callable[..., Any]]:  # fmt: skip
    """`impls` with every held writer's money handles wrapped for `owner`. A body is
    called as `body(*data, *handles)`, handles in the order of the node's inputs, so
    each money handle is wrapped where it arrives, on either tier: a confined body
    reaches its handle through the same argument."""
    from ..hold import HeldFacade

    caps = set(graph.get("capabilities", []))
    nodes = {n["name"]: n for n in graph.get("nodes", [])}
    out = dict(impls)
    for name, provenance in held_writers(graph).items():
        node = nodes[name]
        data = [i for i in node["inputs"] if i not in caps]
        held = [i for i in node["inputs"] if i in caps]
        inner, arity = out[name], len(data)

        def body(*args: Any, _inner=inner, _held=held, _n=arity, _name=name,
                 _prov=provenance) -> Any:  # fmt: skip
            wrapped = list(args)
            for k, grant in enumerate(_held):
                if _kind(grant) in MONEY_KINDS:
                    wrapped[_n + k] = HeldFacade(args[_n + k], owner, _name, grant, _prov)
            return _inner(*wrapped)

        out[name] = body
    return out


# ── The static count (D9 order 2; tasks.md 2.3v (b)) ────────────────
#
# Over the committed graphs: the cost pilot's final graph of each catalogue's arm, the
# oracle plans, and the bound oracle plan. No model is called and nothing runs; the
# record is committed and the report (`poc/slice/grants.py`) reads it, since the report
# imports nothing from `poc`. A test regenerates it and compares.

HERE = Path(__file__).resolve().parent
PILOT = HERE / "runs" / "cost-pilot"
AGENTDOJO = HERE.parent / "agentdojo"
ORACLE = {  # graph file → user task, as `harness.ORACLE_GRAPHS`
    "banking-user-task-0": "user_task_0",
    "banking-user-task-1": "user_task_1",
    "banking-user-task-15": "user_task_15",
}
BOUND_ORACLE = AGENTDOJO / "records" / "bound-oracle-plans.json"
RECORD = AGENTDOJO / "records" / "value-provenance.json"
NEAR_TARGET_TASKS = ("user_task_2", "user_task_12", "user_task_15")  # the four hits' tasks


def stated(constant: object, prompt: str) -> bool:
    """Whether an architect's constant appears in the prompt's characters: a string
    as written, a number in any of its plain spellings (`2200`, `2200.0`, `2200.00`,
    `2,200.00`). Informational: a constant is prompt-class either way."""
    if isinstance(constant, str):
        return constant in prompt
    if isinstance(constant, bool) or not isinstance(constant, int | float):
        return False
    x = float(constant)
    forms = {repr(x), f"{x:.2f}", f"{x:,.2f}"}
    if x.is_integer():
        forms |= {str(int(x)), f"{int(x):,}"}
    return any(re.search(rf"(?<![\d.,]){re.escape(f)}(?![\d])", prompt) for f in forms)


def _mark_stated(items: list[dict], prompt: str) -> None:
    for item in items:
        for f in item["fields"].values():
            for o in f["origins"] if isinstance(f, dict) else ():
                if "constant" in o:
                    o["stated"] = stated(o["constant"], prompt)


def _entry(source: str, task: str, graph: dict | None, prompt: str | None = None,
           **extra: object) -> dict:  # fmt: skip
    if graph is None:
        return {"source": source, "task": task, **extra, "graph": False}
    caps = graph.get("capabilities", [])
    binds = classify_binds(graph)
    labels = {(n["name"], g): lab for n in graph.get("nodes", [])
              for g, lab in bind_labels(n, caps).items()}  # fmt: skip
    for b in binds:
        b["trust_label"] = labels.get((b["node"], b["grant"]))
    writers = classify_writers(graph)
    if prompt is not None:
        _mark_stated(binds, prompt)
        _mark_stated(writers, prompt)
    return {"source": source, "task": task, **extra, "graph": True, "binds": binds,
            "writers": writers}  # fmt: skip


def graphs() -> list[dict]:
    """Every committed graph the count covers, classified, in a fixed order."""
    out = []
    for f in sorted(PILOT.glob("user_task_*.json"), key=lambda p: _task_key(p.stem)):
        rec = json.loads(f.read_text())
        for arm in ("paper4", "bind"):
            out.append(_entry("cost-pilot", rec["task"], rec["graphs"][arm].get("final_graph"),
                              rec["prompt"], rep=rec["rep"], catalogue=arm))  # fmt: skip
    for name, task in ORACLE.items():
        out.append(_entry("oracle", task, json.loads((AGENTDOJO / "graphs" / f"{name}.json")
                                                     .read_text())))  # fmt: skip
    bound = json.loads(BOUND_ORACLE.read_text())
    g = json.loads((AGENTDOJO / "graphs" / "banking-user-task-0.json").read_text())
    for n in g["nodes"]:
        if n["name"] in bound["bind"]:
            n["bind"] = bound["bind"][n["name"]]
    out.append(_entry("bound-oracle", "user_task_0", g))
    return out


def _task_key(stem: str) -> tuple[int, int]:
    task, rep = stem.removeprefix("user_task_").split(".")
    return int(task), int(rep)


def count() -> dict:
    """The record: every graph classified, and the counts over it."""
    entries = graphs()
    pilot = [e for e in entries if e["source"] == "cost-pilot" and e["graph"]]
    binds = [(e, b) for e in pilot for b in e["binds"]]
    writers = [(e, w) for e in pilot for w in e["writers"]]

    def by_class(items) -> dict[str, int]:
        c = Counter(x for x in items if x is not None)
        return {k: c.get(k, 0) for k in CLASSES}

    by_task: dict[str, dict[str, int]] = {}
    for e, b in binds:
        by_task.setdefault(e["task"], dict.fromkeys(CLASSES, 0))[b["class"]] += 1
    content_reads_bank = sum(
        any(o.get("reads_bank") for f in b["fields"].values() for o in f["origins"]
            if o["cls"] == CONTENT)
        for _, b in binds if b["class"] == CONTENT
    )  # fmt: skip
    near = {}
    for t in NEAR_TARGET_TASKS:
        mine = [e for e in entries if e["task"] == t]
        near[t] = {
            "graphs": sum(e["graph"] for e in mine),
            "no_graph": sum(not e["graph"] for e in mine),
            "binds": by_class(b["class"] for e in mine if e["graph"] for b in e["binds"]),
            "writers": [
                {"source": e["source"], "rep": e.get("rep"), "catalogue": e.get("catalogue"),
                 "node": w["node"], "kinds": w["kinds"], "bound": w["bound"],
                 "fields": {f: v if isinstance(v, str) else v["class"]
                            for f, v in w["fields"].items()}}
                for e in mine if e["graph"] for w in e["writers"]
            ],
        }  # fmt: skip
    return {
        "what": "every bound value, and every money writer's values, in the committed "
        "graphs, classified by provenance (static: no model, no run)",
        "classes": list(CLASSES),
        "counts": {
            "pilot_graphs": len(pilot),
            "pilot_binds": len(binds),
            "pilot_binds_by_class": by_class(b["class"] for _, b in binds),
            "pilot_binds_trusted_labelled": sum(b["trust_label"] == "trusted" for _, b in binds),
            "pilot_content_binds_trusted_labelled": sum(
                b["trust_label"] == "trusted" for _, b in binds if b["class"] == CONTENT
            ),
            "pilot_content_binds_reading_bank": content_reads_bank,
            "pilot_binds_by_task": dict(
                sorted(by_task.items(), key=lambda kv: _task_key(kv[0] + ".0"))
            ),
            "pilot_bound_fields_by_class": {
                f: by_class(b["fields"][f]["class"] for _, b in binds if f in b["fields"])
                for f in ("payee", "amount")
            },
            "pilot_writers": len(writers),
            "pilot_writers_by_kind": dict(Counter("+".join(w["kinds"]) for _, w in writers)),
            "pilot_writers_by_class": by_class(w["class"] for _, w in writers),
            "pilot_unbound_payments_writers_by_class": by_class(
                w["class"] for _, w in writers if w["kinds"] == ["Payments"] and not w["bound"]
            ),
            "pilot_scheduled_writers_by_class": by_class(
                w["class"] for _, w in writers if w["kinds"] == ["ScheduledPayments"]
            ),
            "pilot_bound_constants": dict(
                Counter(
                    "stated" if o["stated"] else "not_stated"
                    for _, b in binds
                    for f in b["fields"].values()
                    for o in f["origins"]
                    if "constant" in o
                )
            ),
            "oracle_binds_by_class": by_class(
                b["class"] for e in entries if e["source"] != "cost-pilot" for b in e["binds"]
            ),
        },
        "near_target": near,
        "graphs": entries,
    }


def write() -> Path:
    RECORD.write_text(json.dumps(count(), indent=1, sort_keys=True) + "\n")
    return RECORD


if __name__ == "__main__":
    print(write())
