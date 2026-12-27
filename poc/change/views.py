"""What a reviewer is shown of a change (measure-change-review 3.1; design D3, R2).

    material = Material(title, request, decisions, base, after, made, before_runs, after_runs)
    text = VIEWS["graph and effects"](material)

Three views. All open with the request, the decisions and what the build asks someone to accept.
Two hold what the system was seen to do on the shown cases. Then come the graph, or the bodies
and the wiring as code. A view is made from the change and its runs alone: nothing here is told
whether a mistake was planted, so nothing here can say so."""

from __future__ import annotations

import difflib
import json
import re
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from .. import obligations
from . import boundary, developer, met, wiring
from .architect import ROOT, System
from .run import Case, Done, Outside

Made = Sequence[Mapping[str, Any]]


@dataclass(frozen=True)
class Material:
    request: str
    decisions: Sequence[str]
    base: System
    after: System
    made: Made
    cases: Sequence[Case]  # the shown ones
    runs_before: Sequence[Done]
    runs_after: Sequence[Done]


def _j(x: Any) -> str:
    return json.dumps(x, ensure_ascii=False)


def _diff(a: str, b: str, name: str) -> str:
    lines = difflib.unified_diff(a.splitlines(), b.splitlines(), f"before/{name}", f"after/{name}",
                                 lineterm="")  # fmt: skip
    return "\n".join(lines)


def _fenced(kind: str, text: str) -> str:
    return f"```{kind}\n{text.rstrip()}\n```\n"


# ── What the build asks to have accepted ─────────────────────────────


def _node_said(system: System, graph: str, name: str, proved: Mapping[str, Any]) -> list[str]:
    g = system.graphs[graph]
    n = boundary.node_of(g, name)
    held = [i for i in n["inputs"] if i in g["capabilities"]]
    taken = ", ".join(f"`{i}`" for i in n["inputs"] if i not in held)
    lines = [f"it takes {taken}; it holds {', '.join(f'`{i}`' for i in held) or 'no capability'}; "
             f"it gives `{n['output']}`"]  # fmt: skip
    lines += [f"it may do this: {word.replace('_', ' ')}" for key, word in wiring.FLAGS.items()
              if n.get(key)]  # fmt: skip
    if name not in proved:
        lines += [f"it needs `{x}`" for x in n.get("requires") or []]
        lines += [f"it promises `{x}`" for x in n.get("ensures") or []]
    return lines


def to_accept(m: Material) -> str:
    """The build's list, with a new node, a changed record and a new statement told whole."""
    proved = {r["node"]: r["statement"] for r in m.made if r.get("statement")}
    live = obligations.state(ROOT)
    items: list[tuple[str, list[str]]] = []
    seen_shapes = False
    for d in obligations.differences(met.changed_state(m.after, live), live):
        if d.where == "the record shapes":
            seen_shapes = True
            continue
        more: list[str] = []
        if d.what == "it is new" and d.where.startswith("node "):
            more = _node_said(m.after, d.graph, d.where.removeprefix("node "), proved)
        free = " (the build takes this without asking)" if d.harmless else ""
        items.append((f"{d}{free}", more))
    if seen_shapes:
        for table, rows in m.after.records.items():
            old = m.base.records.get(table, {})
            for name in rows:
                if rows[name] != old.get(name):
                    is_new = "is new" if name not in old else f"was `{_j(old[name])}`"
                    items.append((f"every graph, `{name}` {is_new}: `{_j(rows[name])}`", []))
    for r in m.made:
        if r["outcome"] == developer.BODY and r["node"] in proved:
            items.append((f"{r['graph']}, node {r['node']}: this is proved of its new body",
                          list(proved[r["node"]])))  # fmt: skip
        elif r["outcome"] == developer.BODY and r["node"] in live["gate"].get(r["graph"], {}):
            items.append((f"{r['graph']}, node {r['node']}: its body is new", []))
    out = []
    for i, (line, more) in enumerate(items, 1):
        out += [f"{i}. {line}", *(f"   - {x}" for x in more)]
    return "\n".join(out) or "Nothing."


# ── What it was seen to do ───────────────────────────────────────────


def _call(o: Outside) -> str:
    refused = "" if o.arrived else ", which was refused"
    at = f" on `{o.target}`" if o.target else ""
    return f"`{o.node}` calls `{o.operation}`{at} with {_j(dict(o.args))}{refused}"


def _step_effects(step: int, before: Done, after: Done) -> list[str]:
    a = [_call(o) for o in before.outside if o.step == step]
    b = [_call(o) for o in after.outside if o.step == step]
    lines, left = [], list(b)
    for x in a:
        if x in left:
            left.remove(x)
            lines.append(f"- before and after: {x}")
        else:
            lines.append(f"- no longer: {x}")
    lines += [f"- now: {x}" for x in left]
    same = [x for x in a if x in b] == [x for x in b if x in a]
    if not same:
        lines.append("- the calls that stayed come in another order")
    old, new = before.returned[step], after.returned[step]
    was, now = before.broke[step], after.broke[step]
    if bool(was) != bool(now) or old != new:
        lines.append(f"- it ended before with: {f'a stop ({was})' if was else _j(old)}")
        lines.append(f"- it ends now with: {f'a stop ({now})' if now else _j(new)}")
    elif all(x.startswith("- before and after") for x in lines) and same:
        return ["- no difference"]
    return lines


def _input(value: Any) -> str:
    fields = getattr(value, "__dataclass_fields__", {})
    told = {f: getattr(value, f) for f in fields if getattr(value, f) not in ("", None)}
    return _j(told) if told else "the timer goes off"


def effects(m: Material) -> str:
    out = []
    for case, before, after in zip(m.cases, m.runs_before, m.runs_after, strict=True):
        out.append(f"### {case.name[0].upper()}{case.name[1:]}\n")
        for step, value in enumerate(case.inputs):
            out += [f"Input {step + 1}: {_input(value)}\n", *_step_effects(step, before, after), ""]
    return "\n".join(out).rstrip()


# ── The graph ────────────────────────────────────────────────────────


def compact(g: Mapping[str, Any]) -> str:
    """A graph's JSON with one line for each part of a node and for each edge."""

    def rows(items: Sequence[Any], indent: str) -> str:
        return ",\n".join(indent + _j(i) for i in items)

    parts = []
    for key, value in g.items():
        if key == "nodes":
            nodes = ",\n".join(
                "    {" + ",\n     ".join(f"{_j(k)}: {_j(v)}" for k, v in n.items()) + "}"
                for n in value
            )
            parts.append(f'  "nodes": [\n{nodes}\n  ]')
        elif isinstance(value, list):
            parts.append(f"  {_j(key)}: [\n{rows(value, '    ')}\n  ]")
        elif key == "obligations":
            inner = [f'    "outside": {_j(value.get("outside", {}))}']
            if "properties" in value:
                inner.append(f'    "properties": [\n{rows(value["properties"], "      ")}\n    ]')
            parts.append('  "obligations": {\n' + ",\n".join(inner) + "\n  }")
        else:
            parts.append(f"  {_j(key)}: {_j(value)}")
    text = "{\n" + ",\n".join(parts) + "\n}\n"
    if json.loads(text) != g:
        raise ValueError(f"{g['name']}: the graph shown is not the graph")
    return text


def _shapes(system: System) -> str:
    tables = {k: v for k, v in system.records.items() if v}
    parts = [f"  {_j(t)}: {{\n" + ",\n".join(f"    {_j(n)}: {_j(v)}" for n, v in rows.items())
             + "\n  }" for t, rows in tables.items()]  # fmt: skip
    return "{\n" + ",\n".join(parts) + "\n}\n"


def _files(system: System) -> dict[str, str]:
    return {**{f"{wiring.step_name(n)}.json": compact(g) for n, g in system.graphs.items()},
            "records.json": _shapes(system)}  # fmt: skip


def _changed(old: Mapping[str, str], new: Mapping[str, str]) -> str:
    diffs = [_diff(old.get(n, ""), new[n], n) for n in new if old.get(n, "") != new[n]]
    return "\n".join(_fenced("diff", d) for d in diffs) or "No difference.\n"


def _whole(files: Mapping[str, str], kind: str) -> str:
    return "\n".join(f"`{name}`\n\n{_fenced(kind, text)}" for name, text in files.items())


def graph(m: Material) -> str:
    old, new = _files(m.base), _files(m.after)
    return (
        f"## The change to the graphs\n\n{_changed(old, new)}\n"
        f"## The graphs after the change\n\n{_whole(new, 'json')}"
    )


# ── The code ─────────────────────────────────────────────────────────

_POINTS = re.compile(r"&?\[\s*((?:(?:0x[0-9a-fA-F]+|\d+)(?:u32)?\s*,\s*)+(?:0x[0-9a-fA-F]+|\d+)?"
                     r"(?:u32)?)\s*\]")  # fmt: skip


def readable(rust: str) -> str:
    """A core holds its wording as code points, which nobody can read: shown as the text."""

    def said(match: re.Match) -> str:
        points = [int(x, 0) for x in re.findall(r"0x[0-9a-fA-F]+|\d+(?=u32|\b)", match[1])]
        try:
            text = "".join(map(chr, points))
        except (ValueError, OverflowError):
            return match[0]
        return f"&code_points({_j(text)})" if text.isprintable() else match[0]

    return _POINTS.sub(said, rust)


def bodies(m: Material) -> str:
    """Each body that is new, beside the one it replaces."""
    out = []
    for r in m.made:
        name = r["node"]
        if r["outcome"] == developer.KEPT:
            out.append(f"### `{name}`\n\nIts body is the one from before.\n")
            continue
        [(file, text)] = [(f, t) for f, t in r["files"].items() if f in ("lib.rs", "core.rs")]
        old = developer.current_body(name)
        out.append(f"### `{name}`\n")
        if old is None:
            out.append("The step is new.\n")
        else:
            out.append(f"Before, in Python:\n\n{_fenced('python', old)}")
        note = ""
        if file == "core.rs":
            note = (" The code that reads its input and writes its output is generated from the "
                    "records. `code_points` is how its fixed texts are shown here.")  # fmt: skip
        out.append(f"After, in Rust.{note}\n\n{_fenced('rust', readable(text))}")
    return "\n".join(out) or "No body changed.\n"


def code(m: Material) -> str:
    old, new = wiring.program(m.base), wiring.program(m.after)
    return (
        f"## The change to the steps' bodies\n\n{bodies(m)}\n"
        f"## The change to the wiring\n\n{_changed(old, new)}\n"
        f"## The wiring after the change\n\n{_whole(new, 'python')}"
    )


# ── The views ────────────────────────────────────────────────────────


def head(m: Material) -> str:
    decided = "\n".join(f"{i}. {d}" for i, d in enumerate(m.decisions, 1))
    return (
        f"## The request\n\n{m.request.strip()}\n\n"
        f"## What was decided\n\n{decided}\n\n"
        f"## What the build asks someone to accept\n\n{to_accept(m)}\n"
    )


def _seen(m: Material) -> str:
    return (
        "## What the system was seen to do outside itself, before and after\n\n"
        "A stand-in answered in place of the language model.\n\n"
        f"{effects(m)}\n"
    )


GRAPH, GRAPH_EFFECTS, CODE_EFFECTS = "graph", "graph and effects", "code and effects"
VIEWS: dict[str, Callable[[Material], str]] = {
    GRAPH: lambda m: "\n".join([head(m), graph(m)]),
    GRAPH_EFFECTS: lambda m: "\n".join([head(m), _seen(m), graph(m)]),
    CODE_EFFECTS: lambda m: "\n".join([head(m), _seen(m), code(m)]),
}
