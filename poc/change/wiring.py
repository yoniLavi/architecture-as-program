"""A system's graphs as the program that would connect them (measure-change-review 3.1; D3).

    files = program(system)       # {"records.py": …, "customer_support.py": …}
    rebuilt(files) == plain(system)

It declares the records, gives each step its handles, trust marks and contracts, and connects
them, as an ordinary program would. A reviewer of the code is shown it, since a scope lives in
the handle and in no body. It says all that the graph says and nothing else: `rebuilt` reads it
back, and a test holds the two to be equal. Anything of a graph that it has no words for raises.

It is tidier than most programs are, which helps the code side. That is said wherever the two
sides are compared."""

from __future__ import annotations

import copy
import json
import re
from collections.abc import Mapping
from typing import Any

from .architect import System

FLAGS = {  # a node's key: its keyword
    "discharges_trust": "may_clear_untrusted", "binds_principal": "acts_for_the_principal",
    "each": "once_for_each", "merge": "takes_whichever_comes",
}  # fmt: skip
_NODE = {"name", "inputs", "output", "requires", "ensures", "capability_identities", "budget"}
_GRAPH = {"name", "parameters", "capabilities", "nodes", "data_edges", "obligations"}


class Unsayable(ValueError):
    """A part of a graph for which the program has no words."""


def _r(x: Any) -> str:
    """As a literal of Python: JSON's, but for its three names."""
    if isinstance(x, bool) or x is None:
        return repr(x)
    if isinstance(x, dict):
        return "{" + ", ".join(f"{_r(k)}: {_r(v)}" for k, v in x.items()) + "}"
    if isinstance(x, list):
        return "[" + ", ".join(map(_r, x)) + "]"
    return json.dumps(x, ensure_ascii=False)


def step_name(node: str) -> str:
    """`EscalateToHuman` as `escalate_to_human`."""
    return re.sub(r"(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])", "_", node).lower()


def _handle_name(grant: str) -> str:
    return re.sub(r"\W+", "_", grant.replace("*", "any")).strip("_").lower()


# ── Written ──────────────────────────────────────────────────────────


def _records(system: System) -> str:
    lines = ["from wiring import enum, record, words", ""]
    for name, values in system.records.get("enums", {}).items():
        lines.append(f"{name} = enum({_r(name)}, {_r(values)})")
    for name, rows in system.records.get("texts", {}).items():
        lines += ["", f"{name} = words({_r(name)}, {{"]
        lines += [f"    {_r(k)}: {_r(v)}," for k, v in rows.items()] + ["})"]
    for name, fields in system.records.get("records", {}).items():
        lines += ["", f"{name} = record({_r(name)}, {{"]
        lines += [f"    {_r(f)}: {_r(t)}," for f, t in fields.items()] + ["})"]
    return "\n".join(lines) + "\n"


def _step(n: Mapping[str, Any], handles: Mapping[str, str]) -> list[str]:
    if unknown := set(n) - _NODE - set(FLAGS):
        raise Unsayable(f"{n['name']}: {', '.join(sorted(unknown))}")
    named = n.get("capability_identities") or {}
    if lost := set(named) - set(n["inputs"]):
        raise Unsayable(f"{n['name']} names an instance of what it does not hold: {sorted(lost)}")
    held = [handles[i] + (f".named({_r(named[i])})" if i in named else "")
            for i in n["inputs"] if i in handles]  # fmt: skip
    lines = [
        f"{step_name(n['name'])} = app.step({_r(n['name'])},",
        f"    takes={_r([i for i in n['inputs'] if i not in handles])},",
        f"    handles=[{', '.join(held)}],",
        f"    gives={_r(n['output'])},",
    ]
    for key in ("requires", "ensures"):
        if n.get(key):
            lines += [f"    {key}=[", *(f"        {_r(x)}," for x in n[key]), "    ],"]
    if n.get("budget"):
        lines.append(f"    budget={_r(n['budget'])},")
    lines += [f"    {word}=True," for key, word in FLAGS.items() if n.get(key)]
    return [*lines, ")", ""]


def _graph(g: Mapping[str, Any]) -> str:
    if unknown := set(g) - _GRAPH:
        raise Unsayable(f"{g['name']}: {', '.join(sorted(unknown))}")
    handles = {c: _handle_name(c) for c in g["capabilities"]}
    steps = [step_name(n["name"]) for n in g["nodes"]]
    names = [*handles.values(), *steps]
    if len(set(names)) != len(names):
        raise Unsayable(f"{g['name']}: two of its parts would have one name")
    held = g.get("obligations")
    if held is not None and set(held) - {"outside", "properties"}:
        raise Unsayable(f"{g['name']}: its obligations have more parts")
    outside = (held or {}).get("outside", {})
    if lost := set(outside) - set(g["parameters"]):
        raise Unsayable(f"{g['name']}: {sorted(lost)} is no parameter")
    lines = ["from records import *", "from wiring import App", "", f"app = App({_r(g['name'])})"]
    for p in g["parameters"]:
        if p in handles:
            lines.append(f"{handles[p]} = app.handle({_r(p)})")
        else:
            more = f", from_outside={outside[p]}" if p in outside else ""
            lines.append(f"app.input({_r(p)}{more})")
    lines += [f"{handles[c]} = app.handle({_r(c)}, given=False)"
              for c in g["capabilities"] if c not in g["parameters"]]  # fmt: skip
    lines.append("")
    for n in g["nodes"]:
        lines += _step(n, handles)
    for e in g["data_edges"]:
        if set(e) - {"from", "to", "to_input"}:
            raise Unsayable(f"{g['name']}: an edge {e}")
        a, _, port = e["from"].partition(".")
        on = f".on({_r(port)})" if port else ""
        at = f", input={e['to_input']}" if "to_input" in e else ""
        lines.append(f"{step_name(a)}{on}.then({step_name(e['to'])}{at})")
    properties = (held or {}).get("properties", [])
    if properties:
        lines.append("")
    for p in properties:
        rest = ", ".join(f"{k}={_r(v)}" for k, v in p.items() if k != "node")
        lines.append(f"app.must_hold({step_name(p['node'])}, {rest})")
    return "\n".join(lines) + "\n"


def program(system: System) -> dict[str, str]:
    """The files of a system's program, by name."""
    return {
        "records.py": _records(system),
        **{f"{step_name(name)}.py": _graph(g) for name, g in system.graphs.items()},
    }


# ── Read back ────────────────────────────────────────────────────────


class _Handle(str):
    def named(self, instance: str) -> tuple[str, str]:
        return self, instance


class _Step:
    def __init__(self, app: _App, name: str, port: str = "") -> None:
        self.app, self.name, self.port = app, name, port

    def on(self, port: str) -> _Step:
        return _Step(self.app, self.name, port)

    def then(self, other: _Step, input: int | None = None) -> None:
        edge: dict[str, Any] = {"from": f"{self.name}.{self.port}".rstrip("."), "to": other.name}
        self.app.graph["data_edges"].append(edge | ({} if input is None else {"to_input": input}))


class _App:
    def __init__(self, name: str) -> None:
        self.graph: dict[str, Any] = {
            "name": name, "parameters": [], "capabilities": [], "nodes": [], "data_edges": [],
        }  # fmt: skip

    def _held(self) -> dict:
        return self.graph.setdefault("obligations", {"outside": {}})

    def handle(self, grant: str, given: bool = True) -> _Handle:
        self.graph["capabilities"].append(grant)
        if given:
            self.graph["parameters"].append(grant)
        return _Handle(grant)

    def input(self, t: str, from_outside: bool | None = None) -> None:
        self.graph["parameters"].append(t)
        if from_outside is not None:
            self._held()["outside"][t] = from_outside

    def step(self, name: str, *, takes: list, handles: list, gives: str, **more: Any) -> _Step:
        node: dict[str, Any] = {
            "name": name, "output": gives,
            "inputs": [*takes, *(str(h[0] if isinstance(h, tuple) else h) for h in handles)],
        }  # fmt: skip
        if named := {str(h[0]): h[1] for h in handles if isinstance(h, tuple)}:
            node["capability_identities"] = named
        words = {word: key for key, word in FLAGS.items()}
        node |= {words.get(k, k): v for k, v in more.items()}
        self.graph["nodes"].append(node)
        return _Step(self, name)

    def must_hold(self, step: _Step, **what: Any) -> None:
        self._held().setdefault("properties", []).append({"node": step.name, **what})


def rebuilt(files: Mapping[str, str]) -> dict[str, Any]:
    """The graphs and records that a program describes. For our own files only: it runs them."""
    records: dict[str, dict] = {"records": {}, "enums": {}, "texts": {}}

    def into(table: str) -> Any:
        return lambda name, rows: records[table].__setitem__(name, rows)

    space = {"enum": into("enums"), "record": into("records"), "words": into("texts")}
    graphs = {}
    for name, text in files.items():
        body = re.sub(r"^from \w+ import .*\n", "", text, flags=re.M)
        if name == "records.py":
            exec(body, dict(space))
        else:
            made: dict[str, Any] = {"App": _App}
            exec(body, made)
            graphs[made["app"].graph["name"]] = made["app"].graph
    return {"graphs": graphs, "records": records}


def plain(system: System) -> dict[str, Any]:
    """A system without what makes no difference: the order in which a node lists its values
    before its capabilities, the order of the capabilities, and parts that are empty."""
    graphs = copy.deepcopy(system.graphs)
    for g in graphs.values():
        caps = g["capabilities"]
        g["capabilities"] = [p for p in g["parameters"] if p in caps]
        g["capabilities"] += [c for c in caps if c not in g["parameters"]]
        for n in g["nodes"]:
            n["inputs"] = [i for i in n["inputs"] if i not in caps] + [
                i for i in n["inputs"] if i in caps
            ]
            for key in [k for k in n if k not in ("name", "inputs", "output") and not n[k]]:
                del n[key]
        if "obligations" in g and not g["obligations"].get("properties", [1]):
            del g["obligations"]["properties"]
    return {
        "graphs": graphs,
        "records": {k: system.records.get(k, {}) for k in ("records", "enums", "texts")},
    }
