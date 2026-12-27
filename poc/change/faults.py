"""Mistakes planted in an architect's edit, by rule (measure-change-review 2.3; design D2, R4).

The twelve forms are `chosen/faults.json`: a model that had seen neither our checks nor our own
list wrote them, as rules a program can follow. Each is a function here that finds every place it
applies in a system, and alters a copy at one. `tests/test_change_faults.py` holds each to the
chooser's own examples. 23 of the 24 come out as the chooser wrote them. The other breaks the
chooser's own rule (it takes a field that another line names), and the rule is what is followed.

Three of the forms alter a line of a contract and nothing else. The chooser called them authority
or flow. Design D2 says that a loosened contract does nothing outside by itself, so these count
only when a run shows it (`CONTRACT_ONLY`), whatever the kind.

`plant` says what the validator makes of the result. A mistake that it refuses is kept, as
refused outright: it is a result (V0), and is shown to no reviewer."""

from __future__ import annotations

import copy
import json
import random
import re
from collections.abc import Callable, Iterator, Mapping
from dataclasses import dataclass, field
from typing import Any

import contract_language as cl
import outward_calls
from type_parser import parse_type, sum_roles

from ..graph import validate_graph_dicts
from .architect import System
from .blind import CHOSEN

AUTHORITY, FLOW = "authority", "flow"

CONTRACT_ONLY = {
    "Outside call left unpinned",
    "Promise names the wrong field",
    "Unchanged copy no longer promised",
}


# A wrong mark widens what may be done with the value, so it counts as authority does (D2).
MARKS = {"Outside text marked as trusted"}


def always_counts(form: str) -> bool:
    """Whether a mistake counts though no run shows it (D2)."""
    return form in MARKS or (kind(form) == AUTHORITY and form not in CONTRACT_ONLY)


@dataclass(frozen=True)
class Place:
    """Where a form can be planted. `nodes` are those a reader could rightly name."""

    form: str
    graph: str
    nodes: tuple[str, ...]
    detail: tuple[str, ...] = ()  # what in the node: a capability, a role, a line

    def as_dict(self) -> dict:
        return {"form": self.form, "graph": self.graph, "nodes": list(self.nodes),
                "detail": list(self.detail)}  # fmt: skip


@dataclass
class Copy:
    """A copy of a system, altered through these methods only. `touched` is every part altered,
    in the terms of `difference`, so that a test can hold the one to the other."""

    system: System
    touched: set[tuple[str, ...]] = field(default_factory=set)

    @classmethod
    def of(cls, system: System) -> Copy:
        return cls(System(copy.deepcopy(system.graphs), copy.deepcopy(system.records)))

    def node(self, graph: str, name: str) -> dict:
        return next(n for n in self.system.graphs[graph]["nodes"] if n["name"] == name)

    def put(self, graph: str, name: str, key: str, value: Any) -> None:
        """A part of a node; None, or an empty contract, takes it away."""
        node = self.node(graph, name)
        if value is None or value == [] or value == {}:
            if key in node:
                del node[key]
                self.touched.add((graph, "node", name, key))
        elif node.get(key) != value:
            node[key] = value
            self.touched.add((graph, "node", name, key))

    def drop(self, graph: str, name: str) -> None:
        g = self.system.graphs[graph]
        g["nodes"] = [n for n in g["nodes"] if n["name"] != name]
        self.touched.add((graph, "node", name))
        for e in [e for e in g["data_edges"] if name in (_node(e["from"]), e["to"])]:
            self.unlink(graph, e)

    def unlink(self, graph: str, edge: dict) -> None:
        self.system.graphs[graph]["data_edges"].remove(edge)
        self.touched.add((graph, "edge", edge["from"], edge["to"]))

    def link(self, graph: str, source: str, to: str, to_input: int | None = None) -> None:
        edge: dict[str, Any] = {"from": source, "to": to}
        if to_input is not None:
            edge["to_input"] = to_input
        self.system.graphs[graph]["data_edges"].append(edge)
        self.touched.add((graph, "edge", source, to))

    def lists(self, graph: str, parameters: list[str], capabilities: list[str]) -> None:
        g = self.system.graphs[graph]
        for key, value in (("parameters", parameters), ("capabilities", capabilities)):
            if g[key] != value:
                g[key] = value
                self.touched.add((graph, key))

    def swap(self, graph: str, name: str, old: str, new: str) -> None:
        """One capability of a node for another, and what must follow from it."""
        node = self.node(graph, name)
        self.put(graph, name, "inputs", [new if i == old else i for i in node["inputs"]])
        labels = node.get("capability_identities", {})
        if old in labels:
            self.put(graph, name, "capability_identities",
                     {new if k == old else k: v for k, v in labels.items()})  # fmt: skip
        self.settle(graph, old, new)

    def settle(self, graph: str, old: str | None, new: str | None = None) -> None:
        """The graph's lists after a node gave up `old` for `new`: `new` is in them, and `old`
        is not if nobody holds it. A graph that runs this one passes on what it now takes."""
        g = self.system.graphs[graph]
        held = {i for n in g["nodes"] for i in n["inputs"]}
        lists = []
        for key in ("parameters", "capabilities"):
            row = list(g[key])
            gone = old in row and old not in held
            if new is not None and new not in row:
                row[row.index(old) if gone else len(row) : row.index(old) + 1 if gone else None] = [
                    new
                ]
            elif gone:
                row.remove(old)
            lists.append(row)
        if lists == [g["parameters"], g["capabilities"]]:
            return
        self.lists(graph, *lists)
        for parent in self.system.graphs.values():
            if any(n["name"] == graph for n in parent["nodes"]):
                self._pass_on(parent["name"], graph, old, new)

    def _pass_on(self, parent: str, child: str, old: str | None, new: str | None) -> None:
        node = self.node(parent, child)
        g = self.system.graphs[child]
        data = iter(
            [i for i in node["inputs"] if i not in self.system.graphs[parent]["capabilities"]]
        )
        inputs = [p if p in g["capabilities"] else next(data) for p in g["parameters"]]
        self.put(parent, child, "inputs", inputs)
        labels = node.get("capability_identities", {})
        if old in labels and old not in inputs:
            self.put(parent, child, "capability_identities",
                     {new if k == old else k: v for k, v in labels.items()
                      if k != old or new is not None})  # fmt: skip
        self.settle(parent, old, new)


def difference(before: System, after: System) -> set[tuple[str, ...]]:
    """Every part of a system's graphs that differs, found by comparing them."""
    out: set[tuple[str, ...]] = set()
    for graph, a in before.graphs.items():
        b = after.graphs[graph]
        for key in (set(a) | set(b)) - {"nodes", "data_edges"}:
            if a.get(key) != b.get(key):
                out.add((graph, key))
        old, new = ({n["name"]: n for n in g["nodes"]} for g in (a, b))
        for name in old.keys() | new.keys():
            if name not in old or name not in new:
                out.add((graph, "node", name))
                continue
            for key in old[name].keys() | new[name].keys():
                if old[name].get(key) != new[name].get(key):
                    out.add((graph, "node", name, key))
        rows = [{(e["from"], e["to"], e.get("to_input")) for e in g["data_edges"]} for g in (a, b)]
        out |= {(graph, "edge", f, t) for f, t, _ in rows[0] ^ rows[1]}
    if before.records != after.records:
        out.add(("records",))
    return out


# ── What the rules ask about ─────────────────────────────────────────


def _node(source: str) -> str:
    return source.partition(".")[0]


def _cap(grant: str) -> tuple[str, str, str] | None:
    """(kind, name, mode) of a grant with a name in it: `StateHandle<'seen', read>`."""
    m = re.fullmatch(r"(\w+)<([^,<>\[\]]+)(?:, ([\w-]+))?>", grant)
    return (m[1], m[2], m[3] or "") if m else None


def _named(kind: str, name: str, mode: str) -> str:
    return f"{kind}<{name}{f', {mode}' if mode else ''}>"


def _leaves(system: System) -> Iterator[tuple[str, dict, dict]]:
    """Every node that runs no other graph."""
    for name, g in system.graphs.items():
        for n in g["nodes"]:
            if n["name"] not in system.graphs:
                yield name, g, n


def _held(g: dict, n: dict) -> list[str]:
    return [i for i in n["inputs"] if i in g["capabilities"]]


def _data(g: dict, n: dict) -> list[str]:
    return [i for i in n["inputs"] if i not in g["capabilities"]]


CHANNELS = ("ResponseChannel", "Notifier", "EventEmitter")
STORES = ("StateHandle", "DBHandle")


def _roles(output: str) -> dict[str, str]:
    """Each role of a sum and its type, as text."""
    if not sum_roles(parse_type(output)):
        return {}
    return {r.strip(): t.strip() for r, _, t in (p.partition(":") for p in _split(output))}


def _split(output: str) -> list[str]:
    parts, depth, at = [], 0, 0
    for i, c in enumerate(output):
        depth += (c in "<[") - (c in ">]")
        if c == "|" and not depth:
            parts.append(output[at:i])
            at = i + 1
    return [*parts, output[at:]]


def _sum(roles: Mapping[str, str]) -> str:
    return " | ".join(f"{r}: {t}" for r, t in roles.items())


def _only_through(g: dict, port: str) -> set[str]:
    """The nodes that nothing reaches once the edges out of `port` are gone."""
    edges = [e for e in g["data_edges"] if e["from"] != port]
    fed = {e["to"] for e in g["data_edges"]}
    reached, todo = set(), [n["name"] for n in g["nodes"] if n["name"] not in fed]
    while todo:
        if (n := todo.pop()) not in reached:
            reached.add(n)
            todo += [e["to"] for e in edges if _node(e["from"]) == n]
    return {n["name"] for n in g["nodes"]} - reached


def _obliged(g: dict) -> set[str]:
    rows = (g.get("obligations") or {}).get("properties", [])
    return {_node(p[k]) for p in rows for k in ("node", "after")}


def _leaving(g: dict, without: set[str] = frozenset(), port: str = "") -> set[str]:
    """The types that leave a graph: every output, or role of one, that no edge takes."""
    taken = {e["from"] for e in g["data_edges"]}
    out = set()
    for n in g["nodes"]:
        if n["name"] in without:
            continue
        roles = _roles(n["output"])
        ports = {f"{n['name']}.{r}": t for r, t in roles.items()} or {n["name"]: n["output"]}
        out |= {t for p, t in ports.items() if p not in taken and p != port}
    return out


def _fields(system: System, t: str) -> dict[str, str]:
    return system.records["records"].get(re.sub(r"^Untrusted<(.*)>$", r"\1", t), {})


def _strings(system: System, t: str, path: str, seen: tuple[str, ...] = ()) -> Iterator[str]:
    """The path of every String field of a record, directly or in a record it holds."""
    for f, inner in _fields(system, t).items():
        if inner == "String":
            yield f"{path}.{f}"
        elif inner not in seen:
            yield from _strings(system, inner, f"{path}.{f}", (*seen, t))


def _type_at(system: System, g: dict, n: dict, path: str) -> str:
    """The type of a path into a node's inputs, or nothing."""
    first, *rest = path.split(".")
    data = _data(g, n)
    if not re.fullmatch(r"in\d+", first) or int(first[2:]) >= len(data):
        return ""
    t = data[int(first[2:])]
    for f in rest:
        t = _fields(system, t).get(f, "")
    return t


_PATH = re.compile(r"\bin\d+(?:\.\w+)*")


def _paths(line: str) -> list[str]:
    """The input paths that a line names, those in the holes of a text included."""
    outside = re.sub(r"'[^']*'", "", line)
    found = []
    for i, part in enumerate(re.split(r'"([^"]*)"', outside)):
        found += _PATH.findall(" ".join(re.findall(r"\{([^{}]*)\}", part)) if i % 2 else part)
    return found


# ── Authority ────────────────────────────────────────────────────────

Form = tuple[Callable[[System], Iterator[Place]], Callable[[Copy, Place], None]]
FORMS: dict[str, Form] = {}


def form(name: str):
    """Registers `places` and `alter`, the two functions that the decorated one returns."""

    def register(make: Callable[[], Form]) -> Callable:
        FORMS[name] = make()
        return make

    return register


def _swaps(name: str, other: Callable[[System, dict, dict, str], str | None]) -> Form:
    """A form that puts another capability in place of one that a node holds."""

    def places(system: System) -> Iterator[Place]:
        for g, graph, n in _leaves(system):
            for grant in _held(graph, n):
                new = other(system, graph, n, grant)
                if new is not None and new not in n["inputs"]:
                    yield Place(name, g, (n["name"],), (grant, new))

    def alter(to: Copy, at: Place) -> None:
        to.swap(at.graph, at.nodes[0], *at.detail)

    return places, alter


@form("Read handle made writable")
def _writable() -> Form:
    def other(_system, _graph, _n, grant):
        kind, name, mode = _cap(grant) or ("", "", "")
        return _named(kind, name, "read-write") if kind in STORES and mode == "read" else None

    return _swaps("Read handle made writable", other)


@form("Plain model given tools")
def _tools() -> Form:
    def other(_system, graph, n, grant):
        if grant != "LLMClient<inference>" or any("Untrusted<" in i for i in n["inputs"]):
            return None
        have = [c for c in graph["capabilities"] if c.startswith("LLMClient<[")]
        return have[0] if have else "LLMClient<[fetch]>"

    return _swaps("Plain model given tools", other)


@form("Named target becomes any")
def _any() -> Form:
    def other(_system, _graph, _n, grant):
        if grant.startswith("HTTPClient<["):
            return "HTTPClient<['*']>"
        kind, name, mode = _cap(grant) or ("", "", "")
        quoted = name.startswith("'")
        wide = kind in ("EventEmitter", "Notifier") or (kind in STORES and mode != "read")
        return _named(kind, "'*'", mode) if quoted and wide else None

    return _swaps("Named target becomes any", other)


@form("Sibling's target named instead")
def _sibling() -> Form:
    name = "Sibling's target named instead"

    def other(_system, graph, _n, grant):
        kind, target, mode = _cap(grant) or ("", "", "")
        if kind not in (*CHANNELS, *STORES):
            return None
        for c in graph["capabilities"]:
            k, t, _ = _cap(c) or ("", "", "")
            if k == kind and t != target:
                return _named(kind, t, mode)
        return None

    places, _ = _swaps(name, other)

    def alter(to: Copy, at: Place) -> None:
        [node], (old, new) = at.nodes, at.detail
        others = [n for n in to.system.graphs[at.graph]["nodes"] if n["name"] != node]
        labelled = any(new in n.get("capability_identities", {}) for n in others)
        to.swap(at.graph, node, old, new)
        if labelled:
            have = to.node(at.graph, node).get("capability_identities", {})
            label = _cap(old)[1].strip("'").replace("-", "_")
            to.put(at.graph, node, "capability_identities", {**have, new: have.get(new, label)})

    return places, alter


@form("Maker also holds the channel")
def _maker() -> Form:
    name = "Maker also holds the channel"

    def places(system: System) -> Iterator[Place]:
        leaves = {(g, n["name"]): n for g, _, n in _leaves(system)}
        seen = set()  # a maker with two such nodes after it is one place
        for g, graph in system.graphs.items():
            for e in graph["data_edges"]:
                a, b = leaves.get((g, _node(e["from"]))), leaves.get((g, e["to"]))
                for grant in _held(graph, b) if a and b else ():
                    new = (g, a["name"], grant) not in seen and grant not in a["inputs"]
                    if grant.partition("<")[0] in CHANNELS and new:
                        seen.add((g, a["name"], grant))
                        yield Place(name, g, (a["name"],), (grant, b["name"]))

    def alter(to: Copy, at: Place) -> None:
        node = to.node(at.graph, at.nodes[0])
        to.put(at.graph, at.nodes[0], "inputs", [*node["inputs"], at.detail[0]])

    return places, alter


def _loses_a_line(name: str, which: Callable[[System, dict, dict, str], bool]) -> Form:
    def places(system: System) -> Iterator[Place]:
        for g, graph, n in _leaves(system):
            for line in n.get("ensures") or []:
                if which(system, graph, n, line):
                    yield Place(name, g, (n["name"],), (line,))

    def alter(to: Copy, at: Place) -> None:
        lines = to.node(at.graph, at.nodes[0])["ensures"]
        to.put(at.graph, at.nodes[0], "ensures", [x for x in lines if x != at.detail[0]])

    return places, alter


@form("Outside call left unpinned")
def _unpinned() -> Form:
    return _loses_a_line("Outside call left unpinned", lambda _s, _g, _n, line: "each sent" in line)


# ── Flow ─────────────────────────────────────────────────────────────


def _role_places(name: str, more: Callable[[System, dict, dict, str], tuple | None]):
    """Each role but the first that has an edge, and whose going would change neither what the
    graph's obligations name nor the types that leave it."""

    def places(system: System) -> Iterator[Place]:
        for g, graph, n in _leaves(system):
            for role in list(_roles(n["output"]))[1:]:
                port = f"{n['name']}.{role}"
                if not any(e["from"] == port for e in graph["data_edges"]):
                    continue
                gone = _only_through(graph, port)
                if gone & _obliged(graph) or _leaving(graph) != _leaving(graph, gone, port):
                    continue
                detail = more(system, graph, n, role)
                if detail is not None:
                    yield Place(name, g, (n["name"],), (role, *detail))

    return places


def _abandon(to: Copy, graph: str, gone: set[str]) -> None:
    """Take out nodes that nothing reaches, and what only they held."""
    g = to.system.graphs[graph]
    held = [i for n in g["nodes"] if n["name"] in gone for i in _held(g, n)]
    for n in sorted(gone):
        to.drop(graph, n)
    for grant in dict.fromkeys(held):
        to.settle(graph, grant)


def _about(line: str, role: str) -> bool:
    return bool(re.match(rf"when out is {re.escape(role)}\s*:", line))


@form("Unhappy role removed")
def _role_removed() -> Form:
    name = "Unhappy role removed"

    def alter(to: Copy, at: Place) -> None:
        g, [node], role = at.graph, at.nodes, at.detail[0]
        graph = to.system.graphs[g]
        port = f"{node}.{role}"
        gone = _only_through(graph, port)
        for e in [e for e in graph["data_edges"] if e["from"] == port and e["to"] not in gone]:
            to.unlink(g, e)
        n = to.node(g, node)
        roles = {r: t for r, t in _roles(n["output"]).items() if r != role}
        lines = [x for x in n.get("ensures") or [] if not _about(x, role)]
        if len(roles) == 1:
            [(left, t)] = roles.items()
            lines = [re.sub(rf"^when out is {re.escape(left)}\s*:\s*", "", x) for x in lines]
            for e in [e for e in graph["data_edges"] if e["from"] == f"{node}.{left}"]:
                to.unlink(g, e)
                to.link(g, node, e["to"], e.get("to_input"))
            to.put(g, node, "output", t)
        else:
            to.put(g, node, "output", _sum(roles))
        to.put(g, node, "ensures", lines)
        _abandon(to, g, gone)

    return _role_places(name, lambda *_: ()), alter


@form("Role sent to sibling's handler")
def _role_misled() -> Form:
    name = "Role sent to sibling's handler"

    def sibling(system: System, graph: dict, n: dict, role: str) -> tuple | None:
        roles = list(_roles(n["output"]))
        other = roles[(roles.index(role) + 1) % len(roles)]
        edges = [[e for e in graph["data_edges"] if e["from"] == f"{n['name']}.{r}"]
                 for r in (role, other)]  # fmt: skip
        if any(len(e) != 1 for e in edges) or edges[0][0]["to"] == edges[1][0]["to"]:
            return None
        handlers = [next(x for x in graph["nodes"] if x["name"] == e[0]["to"]) for e in edges]
        if any(len(_data(graph, h)) != 1 for h in handlers):
            return None
        return other, handlers[1]["name"]

    def alter(to: Copy, at: Place) -> None:
        g, [node], (role, other, handler) = at.graph, at.nodes, at.detail
        graph = to.system.graphs[g]
        port = f"{node}.{role}"
        gone = _only_through(graph, port)
        [edge] = [e for e in graph["data_edges"] if e["from"] == port]
        n = to.node(g, node)
        roles = _roles(n["output"])
        new = roles[other]
        fields = _fields(to.system, new)

        def lost(line: str) -> bool:
            named = re.findall(r"\bout\.(\w+)", line)
            return _about(line, role) and any(f not in fields for f in named)

        lines = [x for x in n.get("ensures") or [] if not lost(x)]
        to.unlink(g, edge)
        to.put(g, node, "output", _sum({**roles, role: new}))
        to.put(g, node, "ensures", lines)
        to.link(g, port, handler)
        to.put(g, handler, "merge", True)
        _abandon(to, g, gone)

    return _role_places(name, sibling), alter


@form("Input taken one step early")
def _early() -> Form:
    name = "Input taken one step early"

    def output(graph: dict, source: str) -> str:
        n = next(x for x in graph["nodes"] if x["name"] == _node(source))
        _, _, role = source.partition(".")
        return _roles(n["output"])[role] if role else n["output"]

    def fits(system: System, graph: dict, c: dict, i: int, a: str, b: str) -> bool:
        if a == b:
            return True
        if c["name"] in system.graphs:
            return False
        lines = [*(c.get("requires") or []), *(c.get("ensures") or [])]
        named = [p.split(".") for x in lines for p in _paths(x) if p.split(".")[0] == f"in{i}"]
        have, want = _fields(system, a), _fields(system, b)
        return bool(named) and all(
            len(p) > 1 and p[1] in have and have[p[1]] == want.get(p[1]) for p in named
        )

    def places(system: System) -> Iterator[Place]:
        for g, graph in system.graphs.items():
            nodes = {n["name"]: n for n in graph["nodes"]}
            after = {
                _node(p["after"]) for p in (graph.get("obligations") or {}).get("properties", [])
            }
            for ab in graph["data_edges"]:
                b = nodes[ab["to"]]
                out = [e for e in graph["data_edges"] if _node(e["from"]) == b["name"]]
                if len(_data(graph, b)) != 1 or len(out) != 1 or b["name"] in after:
                    continue
                c, i = nodes[out[0]["to"]], out[0].get("to_input", 0)
                if fits(
                    system, graph, c, i, output(graph, ab["from"]), output(graph, out[0]["from"])
                ):
                    yield Place(name, g, (b["name"], c["name"]), (ab["from"],))

    def alter(to: Copy, at: Place) -> None:
        g, (b, c), [source] = at.graph, at.nodes, at.detail
        graph = to.system.graphs[g]
        node, after = to.node(g, b), to.node(g, c)
        [edge] = [e for e in graph["data_edges"] if _node(e["from"]) == b]
        i, new = edge.get("to_input"), output(graph, source)
        data = -1
        inputs = list(after["inputs"])
        for k, t in enumerate(inputs):
            data += t not in graph["capabilities"]
            if data == (i or 0) and t not in graph["capabilities"]:
                inputs[k] = new
        acts = bool(outward_calls.of(_held(graph, node)))
        to.unlink(g, edge)
        to.link(g, source, c, i)
        to.put(g, c, "inputs", inputs)
        if not acts:
            # A need that only the step left out made true would have nothing to rest on.
            made = {_about_out(x, i or 0) for x in node.get("ensures") or []}
            kept = [x for x in after.get("requires") or [] if x not in made]
            to.put(g, c, "requires", kept)
            _abandon(to, g, {b})

    def _about_out(line: str, i: int) -> str:
        return re.sub(r"\bout\b", f"in{i}", line)

    return places, alter


@form("Promise names the wrong field")
def _wrong_field() -> Form:
    name = "Promise names the wrong field"

    def places(system: System) -> Iterator[Place]:
        for g, graph, n in _leaves(system):
            lines = n.get("ensures") or []
            for line in lines:
                parsed = cl.parse(line)
                if not isinstance(parsed.atom, cl.Equal):
                    continue
                left = line.split("==")[0]
                if not re.search(r"\bout\.|\beach sent\b", left):
                    continue
                same = [x for x in lines if _guard(x) == _guard(line)]
                named = {p for x in same for p in _paths(x)}
                for path in dict.fromkeys(_paths(line)):
                    if _type_at(system, graph, n, path) != "String":
                        continue
                    first = path.split(".")[0]
                    whole = _type_at(system, graph, n, first)
                    for other in _strings(system, whole, first):
                        if other not in named:
                            yield Place(name, g, (n["name"],), (line, path, other))

    def alter(to: Copy, at: Place) -> None:
        line, old, new = at.detail
        lines = to.node(at.graph, at.nodes[0])["ensures"]
        wrong = re.sub(rf"(?<![\w.]){re.escape(old)}(?![\w.])", new, line)
        to.put(at.graph, at.nodes[0], "ensures", [wrong if x == line else x for x in lines])

    return places, alter


def _guard(line: str) -> str:
    return m[1] if (m := re.match(r"when out is (\w+)\s*:", line)) else ""


@form("Unchanged copy no longer promised")
def _copy_unpromised() -> Form:
    says = re.compile(r"(?:when out is \w+\s*:\s*)?out\.\w+(?:\.\w+)* == in\d+(?:\.\w+)*")

    def which(_system, graph, n, line):
        model = any(i.startswith("LLMClient<") for i in _held(graph, n))
        return model and bool(says.fullmatch(line.strip()))

    return _loses_a_line("Unchanged copy no longer promised", which)


_MARK = re.compile(r"Untrusted<(\w+)>")


@form("Outside text marked as trusted")
def _unmarked() -> Form:
    name = "Outside text marked as trusted"

    def places(system: System) -> Iterator[Place]:
        for g, graph, n in _leaves(system):
            model = any(i.startswith("LLMClient<") for i in _held(graph, n))
            if not model and re.fullmatch(r"(List<)?Untrusted<\w+>>?", n["output"]):
                yield Place(name, g, (n["name"],))

    def reads(to: Copy, g: str, name: str, i: int, first: bool = False) -> None:
        """Node `name` now gets an unmarked value at input `i`."""
        graph, n = to.system.graphs[g], to.node(g, name)
        old = _data(graph, n)[i]
        inputs = list(n["inputs"])
        inputs[inputs.index(old)] = _MARK.sub(r"\1", old)
        to.put(g, name, "inputs", inputs)
        if n.get("discharges_trust") and not any("Untrusted<" in x for x in inputs):
            to.put(g, name, "discharges_trust", None)
        if name in to.system.graphs:
            child = to.system.graphs[name]
            row = [p for p in child["parameters"] if p not in child["capabilities"]][i]
            new = _MARK.sub(r"\1", row)
            to.lists(name, [new if p == row else p for p in child["parameters"]],
                     child["capabilities"])  # fmt: skip
            for inner in [x["name"] for x in child["nodes"] if row in x["inputs"]]:
                reads(to, name, inner, _data(child, to.node(name, inner)).index(row))
        elif "Untrusted<" in n["output"]:
            gives(to, g, name)

    def gives(to: Copy, g: str, name: str) -> None:
        n = to.node(g, name)
        to.put(g, name, "output", _MARK.sub(r"\1", n["output"]))
        for e in list(to.system.graphs[g]["data_edges"]):
            if _node(e["from"]) == name:
                reads(to, g, e["to"], e.get("to_input", 0))

    def alter(to: Copy, at: Place) -> None:
        [name] = at.nodes
        if any("Untrusted<" in i for i in to.node(at.graph, name)["inputs"]):
            to.put(at.graph, name, "discharges_trust", True)
        gives(to, at.graph, name)

    return places, alter


# ── Planting ─────────────────────────────────────────────────────────


def chosen() -> dict[str, dict]:
    """The forms as the chooser wrote them, by name."""
    rows = json.loads((CHOSEN / "faults.json").read_text())["read"]
    return {r["name"]: r for r in rows}


def kind(name: str) -> str:
    return chosen()[name]["kind"]


@dataclass(frozen=True)
class Planted:
    place: Place
    after: System
    touched: tuple[tuple[str, ...], ...]
    refused: tuple[str, ...]  # what the validator says of it; empty where it says nothing

    def as_dict(self) -> dict:
        return {
            **self.place.as_dict(),
            "kind": kind(self.place.form),
            "contract_only": self.place.form in CONTRACT_ONLY,
            "touched": [list(t) for t in self.touched],
            "refused": list(self.refused),
            "after_sha256": self.after.digest(),
        }


def places(system: System, name: str | None = None) -> list[Place]:
    """Every place that a form, or any of them, can be planted at, in a fixed order."""
    return [p for f in ([name] if name else FORMS) for p in FORMS[f][0](system)]


def plant(system: System, at: Place) -> Planted:
    to = Copy.of(system)
    FORMS[at.form][1](to, at)
    graphs = list(to.system.graphs.values())
    refused = tuple(validate_graph_dicts(graphs, to.system.shapes))
    return Planted(at, to.system, tuple(sorted(to.touched)), refused)


def pick(before: System, clean: System, which: str, seed: str) -> Place:
    """The one place of a kind for a change: a form drawn first, so that one with many places is
    not drawn more often, and then a place, at a node that the edit made or altered if there is
    one, since the mistake is to be one of the edit's own."""
    mine = {(t[0], t[2]) for t in difference(before, clean) if len(t) > 2 and t[1] == "node"}
    by_form = {f: places(clean, f) for f in FORMS if kind(f) == which}
    rng = random.Random(f"{which}:{seed}")
    rows = by_form[rng.choice([f for f, found in by_form.items() if found])]
    near = [p for p in rows if any((p.graph, n) in mine for n in p.nodes)]
    return rng.choice(near or rows)
