"""The shapes of the records a contract may name are the types that run (D5)."""

from __future__ import annotations

import dataclasses
import json
import re
import typing
from enum import Enum
from pathlib import Path

import graph_obligations as go
import pytest

from poc import feed_values, values
from poc.graph import load_graph_dict

ROOT = Path(__file__).resolve().parent.parent
SHAPES = go.load_shapes()
UNDER_OBLIGATION = ("customer-support", "feed-triage", "triage-item")

# A field that is configuration on the host tier and no part of the value.
HOST_ONLY = {("CustomerQuery", "MAX_QUESTION_LEN")}
# The one field the two tiers spell differently. A contract uses the host's spelling.
SPELT_OTHERWISE = {("DeliveryConfirmation", "session_id"): "session"}
# Records that never cross a WIT boundary today.
NOT_IN_WIT = {"CustomerRequest", "EscalationTicket"}


def _python_type(hint) -> str:
    plain = {str: "String", int: "Int", bool: "Bool"}
    if hint in plain:
        return plain[hint]
    if typing.get_origin(hint) is tuple:
        return f"List<{_python_type(typing.get_args(hint)[0])}>"
    return hint.__name__


def _python(name: str) -> dict[str, str]:
    cls = getattr(values, name, None) or getattr(feed_values, name)
    hints = typing.get_type_hints(cls)
    return {f.name: _python_type(hints[f.name]) for f in dataclasses.fields(cls)
            if (name, f.name) not in HOST_ONLY}  # fmt: skip


def _camel(kebab: str) -> str:
    return "".join("LLM" if p == "llm" else p.capitalize() for p in kebab.split("-"))


def _wit_type(src: str) -> str:
    plain = {"string": "String", "bool": "Bool", "u32": "Int", "u64": "Int"}
    if m := re.fullmatch(r"list<(.+)>", src):
        return f"List<{_wit_type(m.group(1))}>"
    return plain.get(src) or _camel(src)


def _wit() -> tuple[dict, dict]:
    text = "\n".join(p.read_text() for p in sorted((ROOT / "poc/sandbox/wit").glob("*.wit")))
    text = re.sub(r"//.*", "", text)
    records = {
        _camel(m.group(1)): {
            k.strip().replace("-", "_"): _wit_type(v.strip())
            for k, v in (f.split(":") for f in m.group(2).split(",") if f.strip())
        }
        for m in re.finditer(r"record ([\w-]+) \{([^}]*)\}", text)
    }
    enums = {
        _camel(m.group(1)): [
            x.strip().replace("-", "_") for x in m.group(2).split(",") if x.strip()
        ]
        for m in re.finditer(r"enum ([\w-]+) \{([^}]*)\}", text)
    }
    return records, enums


def _differs_from_python(shapes: go.Shapes) -> list[str]:
    return [n for n, fields in shapes.records.items() if fields != _python(n)]


def _differs_from_wit(shapes: go.Shapes) -> list[str]:
    records, _ = _wit()
    return [
        n
        for n, fields in shapes.records.items()
        if n not in NOT_IN_WIT
        and {SPELT_OTHERWISE.get((n, f), f): t for f, t in fields.items()} != records.get(n)
    ]


def test_every_record_is_the_python_type_and_the_wit_type():
    assert not _differs_from_python(SHAPES)
    assert not _differs_from_wit(SHAPES)


def test_every_enum_is_the_python_type_and_the_wit_type():
    _, wit = _wit()
    for name, members in SHAPES.enums.items():
        cls = getattr(values, name, None) or getattr(feed_values, name)
        assert issubclass(cls, Enum)
        assert members == [m.value for m in cls] == wit[name]


@pytest.mark.parametrize("name", sorted(SHAPES.records))
def test_a_field_taken_from_any_record_is_noticed(name):
    fields = SHAPES.records[name]
    for gone in fields:
        less = go.Shapes({**SHAPES.records, name: {f: t for f, t in fields.items() if f != gone}},
                         SHAPES.enums)  # fmt: skip
        assert name in _differs_from_python(less)
        assert name in NOT_IN_WIT or name in _differs_from_wit(less)


def test_the_records_not_held_to_wit_are_really_not_there():
    records, _ = _wit()
    assert not NOT_IN_WIT & set(records)


@pytest.mark.parametrize("stem", UNDER_OBLIGATION)
def test_every_record_a_graph_under_obligation_names_has_a_shape(stem):
    text = json.dumps(load_graph_dict(stem))
    graph = json.loads(text)
    names = set()
    for src in [p for p in graph["parameters"] if p not in graph["capabilities"]] + [
        n["output"] for n in graph["nodes"]
    ]:
        names |= set(re.findall(r"\b[A-Z]\w*", src)) - {"Untrusted", "List"}
    assert names <= set(SHAPES.records)


def test_the_shapes_are_not_read_as_a_graph():
    assert go.RECORDS_PATH.parent.name == "records"
    assert go.RECORDS_PATH not in set((ROOT / "graphs").glob("*.json"))
