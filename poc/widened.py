"""V1: the vocabulary of the second coverage run (second-coverage-run, design D2).

V0's candidates (`poc/vocabulary.py`), all of them, and:

- **sent**: `sent.p == inK.q` on a node that holds any grant that writes, not payments
  alone;
- **element**: over each list on the output or in a write, the plain forms and path equality
  of its element, and `it in inK.q`;
- **guarded**: for a node whose output is a sum, any of these, or V0's output and relational
  forms, asked of one variant, over that variant's own paths.

**The literals are V0's**: types, the graph's own contracts, and 0. Nothing is taken from the
reference's behaviour but the call bound, as before. So a defect V0 covers, V1 covers.

An atom of a new form is kept only if the reference exercises it: some case writes the
field, returns the variant, or holds an element (`vocabulary._exercised`).
Each atom's kind is its new form, so what each form reaches is reported apart.
"""

from __future__ import annotations

import dataclasses
import re
import typing
from typing import Any

from type_parser import write_operations

from . import observe as o
from . import vocabulary as v

SENT, ELEMENT, GUARDED = "sent", "element", "guarded"
KINDS = (SENT, ELEMENT, GUARDED)
_LIST_ELEMENTS = {"strings": "string"}

# The crossings that write, as the observation names them. A test holds this to
# `type_parser.WRITE_OPERATIONS`, which the runtime's `sent` reads.
READS = frozenset({
    "kb-read.lookup", "state-read.get", "state-rw.get", "http-client.get", "http-client.fetch",
    "wall-clock.now", "wall-clock.resolution",
})  # fmt: skip


def write_ops() -> frozenset[str]:
    return frozenset(f"{i}.{op}" for i, op in o.ARGS) - READS


def extra(node: v.Node) -> list[v.Atom]:
    """What V1 adds to V0's candidates for this node."""
    made: dict[str, str] = {}

    def add(kind: str, sources: list[str]) -> None:
        for s in sources:
            made.setdefault(s, kind)

    writes = node.writes or node.pays
    add(SENT, _equalities("sent", writes, node))
    for at in node.elements:
        if at.startswith(("out", "sent")):
            add(ELEMENT, _elements(at, node))
    for role, paths in node.variants.items():
        inner = [f for p, base in paths if p for f in v.plain_forms(p, base, node)]
        inner += _equalities("out", paths, node) + _equalities("sent", writes, node)
        mine = {f"out.{p}" if p else "out" for p, _ in paths}
        for at in node.elements:
            if at in mine or at.startswith("sent"):
                inner += _elements(at, node)
        add(GUARDED, [f"when out is {role}: {f}" for f in inner])
    out = []
    for source, kind in made.items():
        out.append(dataclasses.replace(v._atom(source, node), kind=kind))
    return out


def _inputs(node: v.Node) -> list[v.Path]:
    return [
        (f"in{k}.{q}" if q else f"in{k}", t)
        for k, paths in enumerate(node.inputs)
        for q, t in paths
    ]


def _equalities(root: str, paths: typing.Iterable[v.Path], node: v.Node) -> list[str]:
    return [
        f"{root}.{p} == {right}" if p else f"{root} == {right}"
        for right, qt in _inputs(node)
        for p, pt in paths
        if pt == qt and pt != "any"
    ]


def _elements(at: str, node: v.Node) -> list[str]:
    inner: list[str] = []
    whole = ""
    for p, base in node.elements[at]:
        its = f"it.{p}" if p else "it"
        whole = whole or ("" if p else base)
        # `present(it)` holds of every element there is.
        inner += [f for f in v.plain_forms(its, base, node) if f != "present(it)"]
        inner += [f"{its} == {r}" for r, t in _inputs(node) if t == base and base != "any"]
    for r, paths in node.elements.items():
        if r.startswith("in") and whole and whole != "any" and ("", whole) in paths:
            inner.append(f"it in {r}")
    return [f"each {at}: {f}" for f in inner]


# ── a node, widened ──────────────────────────────────────────────────


def widen(node: v.Node, site: o.Site | None = None, set_name: str = "") -> v.Node:
    """`node` as V1 sees it."""
    made = _typed(node) if site is None else _library(node, site, set_name)
    return dataclasses.replace(node, version=v.V1, sent_ops=write_ops(), **made)


def _library(node: v.Node, site: o.Site, set_name: str) -> dict[str, Any]:
    """A library node: its writes take the fields of its own record."""
    entry = o.SETS[set_name]["catalogue"][site.entry]
    writes = node.inputs[0] if entry.family == o.WRITER else ()
    elements: dict[str, tuple[v.Path, ...]] = {}
    sides = [("out", node.outputs), ("sent", writes)]
    sides += [(f"in{k}", paths) for k, paths in enumerate(node.inputs)]
    for root, paths in sides:
        for p, base in paths:
            if base in _LIST_ELEMENTS:
                elements[f"{root}.{p}" if p else root] = (("", _LIST_ELEMENTS[base]),)
    return {"writes": writes, "elements": elements}


def _typed(node: v.Node) -> dict[str, Any]:
    """An F node: its types from its adapter, its writes from its clause. Every argument of
    those writes is a string (a key, a value, a message, a text)."""
    from . import feed_values
    from . import values as support_values
    from .generation.check import ADAPTERS
    from .generation.subjects import BY_NODE, graph_for
    from .observe_typed import _shapes

    subject = BY_NODE[node.name]
    spec = subject.node_dict()
    caps = graph_for(subject.graph)["capabilities"]
    writes: dict[v.Path, None] = {}
    for grant in (i for i in spec["inputs"] if i in caps):
        for fields in write_operations(grant).values():
            writes |= dict.fromkeys((f, "string") for f in fields)
    variants: dict[str, tuple[v.Path, ...]] = {}
    elements: dict[str, tuple[v.Path, ...]] = {}
    result = typing.get_type_hints(ADAPTERS[node.name]).get("return")
    members = dict(node.members)
    if result is support_values.Variant:
        for role, name in re.findall(r"(\w+)\s*:\s*(\w+)", spec["output"]):
            shape = getattr(support_values, name, None) or getattr(feed_values, name)
            variants[role] = tuple(v._type_paths(shape, members))
            elements |= _lists("out", shape, members)
    elif result is not None:
        elements |= _lists("out", result, members)
    for k, shape in enumerate(_shapes(subject)):
        elements |= _lists(f"in{k}", shape, members)
    return {"writes": tuple(writes), "variants": variants, "elements": elements,
            "members": members}  # fmt: skip


def _lists(root: str, shape: Any, members: dict, prefix: str = "") -> dict[str, tuple[v.Path, ...]]:
    """Every list in a value type, by rooted path, with its element's paths."""
    origin = typing.get_origin(shape)
    if origin is v.Untrusted:
        return _lists(root, typing.get_args(shape)[0], members, f"{prefix}value.")
    if origin is tuple:
        here = f"{root}.{prefix}".rstrip(".")
        return {here: tuple(v._type_paths(typing.get_args(shape)[0], members))}
    if not dataclasses.is_dataclass(shape):
        return {}
    hints = typing.get_type_hints(shape)
    out: dict[str, tuple[v.Path, ...]] = {}
    for f in dataclasses.fields(shape):
        out |= _lists(root, hints[f.name], members, f"{prefix}{f.name}.")
    return out
