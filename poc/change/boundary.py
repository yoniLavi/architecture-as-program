"""A new or changed node's body: its values as JSON, its capabilities as the typed interfaces.

A record that `caps.wit` lacks needs no new WIT here, since a value crosses as JSON text in the
shape the changed copy's records give it (measure-change-review 2.2). A capability crosses as
always: each kind is its own interface, a component imports what it uses, and the gate holds its
imports to the node's clause.

What JSON gives up, said plainly: on this boundary a value off its shape is refused by the check
below and not by the type system. An enum's value outside its set, a missing field, an extra one
and a number for a text are each refused."""

from __future__ import annotations

import json
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any

from type_parser import parse_type

from ..crossing import (  # noqa: F401 - the names that this module's users read here
    CLASSES,
    INTERFACES,
    PLAIN,
    BoundaryError,
    Records,
    _known,
    bindings,
)
from ..sandbox import host
from ..sandbox import interfaces as wit


def unlinkable(graph: Mapping[str, Any], name: str) -> str:
    """Why no component could be linked to a node's grants, or nothing. An interface has no
    names in it, so two grants of one (two stores, two channels) would be one to a body."""
    node, caps = node_of(graph, name), graph["capabilities"]
    seen: dict[str, str] = {}
    for grant in (i for i in node["inputs"] if i in caps):
        try:
            interface = wit.interface_for(grant)
        except wit.UnmappedCapability as e:
            return str(e)
        if interface not in INTERFACES:
            return f"no body here can be given {interface}"
        if interface in seen:
            return f"{seen[interface]} and {grant} are one interface, {interface}"
        seen[interface] = grant
    return ""


def node_of(graph: Mapping[str, Any], name: str) -> dict:
    return next(n for n in graph["nodes"] if n["name"] == name)


def gate(component: Path, graph: Mapping[str, Any], name: str) -> tuple[list[str], list[str]]:
    """What a component imports that its node was not granted, and what it was granted and does
    not import."""
    granted = set(wit.interfaces_for_node(node_of(graph, name), graph["capabilities"]))
    imported = set(host.imports_of(component)) - {wit.TYPES}
    return sorted(imported - granted), sorted(granted - imported)


def body(
    records: Records, graph: Mapping[str, Any], name: str, component: Path
) -> Callable[..., Any]:
    """The confined body of a node: a component, linked to what its clause grants and no more.

    The host keeps compiled components by path, and each attempt at a node is built to the same
    one, so this one is compiled afresh: a second attempt was once judged as the first."""
    host._COMPONENT_CACHE.pop(str(component), None)
    host._compiled(component)
    node, caps = node_of(graph, name), graph["capabilities"]
    data = [parse_type(i) for i in node["inputs"] if i not in caps]
    held = [wit.interfaces_for_node({"inputs": [i]}, caps) for i in node["inputs"] if i in caps]
    output = parse_type(node["output"])
    artifact = f"change_{name}"

    def run(*args: Any) -> Any:
        links = {
            interface: bindings(interface, handle)
            for named, handle in zip(held, args[len(data) :], strict=True)
            for interface in named
        }
        sent = [
            json.dumps(records.to_json(v, t), ensure_ascii=False)
            for v, t in zip(args[: len(data)], data, strict=True)
        ]
        with host.substituted({artifact: component}):
            got = host.Sandbox(artifact, links).call("run", sent)
        if got.tag != "ok":
            raise BoundaryError(f"{name} gave up: {got.payload}")
        try:
            value = json.loads(got.payload)
        except json.JSONDecodeError as e:
            raise BoundaryError(f"{name}: its output is not JSON: {e}") from e
        return records.from_json(value, output)

    return run
