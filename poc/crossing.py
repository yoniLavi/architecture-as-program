"""How a graph's values and capabilities cross to a body that has no adapter of its own: a value
as JSON in the shape its record has in the graph, a capability as its typed interface.

Moved here from `poc/change/boundary.py`, which wrote it for changed systems, when the runtime came
to need it (say-which-code-to-read, D10)."""

from __future__ import annotations

import dataclasses
import json
import re
from collections.abc import Callable, Mapping
from enum import Enum
from typing import Any

import graph_obligations as go
from type_parser import TApp, TName, Type, parse_type, sum_roles, sum_variant_type, unparse

from . import feed_values, values
from .sandbox import host
from .sandbox import interfaces as wit
from .values import Untrusted, Variant

PLAIN: dict[str, type] = {"String": str, "Int": int, "Bool": bool}


class BoundaryError(ValueError):
    """A value that is not of its shape, or a body's own `Err`."""


CLASSES = [values, feed_values]  # where a record's class is looked for


def _known(name: str) -> type | None:
    return next((c for m in CLASSES if (c := getattr(m, name, None))), None)


def _inside(t: Type, head: str) -> Type | None:
    return t.args[0] if isinstance(t, TApp) and t.head == head and len(t.args) == 1 else None


class Records:
    """The Python classes and the JSON of one system's records.

    A record that the runtime's classes hold as it is keeps its class; a new or changed one gets
    a class of its own. A node that handles a changed record is written again, but for one that
    cannot be and whose shipped body still serves (`developer.still_serves`): so a record that
    only gained fields is a kind of the one it was."""

    def __init__(self, shapes: go.Shapes) -> None:
        self.shapes = shapes
        self._made: dict[str, type] = {}

    def record(self, name: str) -> type:
        if name not in self._made:
            self._made[name] = self._record(name)
        return self._made[name]

    def _record(self, name: str) -> type:
        shape = self.shapes.records[name]
        old = _known(name)
        # A field left out of comparison is a constant the class carries, no part of the value.
        kept = {f.name for f in dataclasses.fields(old) if f.compare} if old else set()
        if old and kept == set(shape) and self._holds_the_same(shape):
            return old
        bases = (old,) if old and kept <= set(shape) else ()
        fields = [
            (f, self.python(parse_type(t)), dataclasses.field(kw_only=bool(bases)))
            for f, t in shape.items()
        ]
        return dataclasses.make_dataclass(
            name, fields, bases=bases, frozen=True, namespace={"__module__": __name__}
        )

    def _holds_the_same(self, shape: Mapping[str, str]) -> bool:
        """Whether every record and enum inside a record is the runtime's own: one that holds a
        changed record is another too, though its own fields are what they were."""
        names = {n for t in shape.values() for n in re.findall(r"\w+", t)}
        return all(self.record(n) is _known(n) for n in names & set(self.shapes.records)) and all(
            self.enum(n) is _known(n) for n in names & set(self.shapes.enums)
        )

    def enum(self, name: str) -> type:
        if name not in self._made:
            named = self.shapes.enums[name]
            old = _known(name)
            same = old is not None and {m.value for m in old} == set(named)
            self._made[name] = old if same else Enum(name, {v.upper(): v for v in named})
        return self._made[name]

    def python(self, t: Type) -> Any:
        """The Python type of a graph type, as a generator of cases reads it."""
        if (inner := _inside(t, "Untrusted")) is not None:
            return Untrusted[self.python(inner)]
        if (inner := _inside(t, "List")) is not None:
            return tuple[self.python(inner), ...]
        if not isinstance(t, TName):
            raise BoundaryError(f"{unparse(t)} is no value that crosses")
        if t.name in PLAIN:
            return PLAIN[t.name]
        if t.name in self.shapes.enums:
            return self.enum(t.name)
        if t.name not in self.shapes.records:
            raise BoundaryError(f"the record {t.name} has no shape")
        return self.record(t.name)

    def blank(self, t: Type) -> Any:
        """The value that stands for one that a node's code is not given, the same in every run."""
        if (inner := _inside(t, "Untrusted")) is not None:
            return Untrusted(self.blank(inner))
        if _inside(t, "List") is not None:
            return ()
        if isinstance(t, TName) and t.name in PLAIN:
            return PLAIN[t.name]()
        if isinstance(t, TName) and t.name in self.shapes.enums:
            return next(iter(self.enum(t.name)))
        if isinstance(t, TName) and t.name in self.shapes.records:
            shape = self.shapes.records[t.name]
            return self.record(t.name)(**{f: self.blank(parse_type(s)) for f, s in shape.items()})
        raise BoundaryError(f"there is no blank for {unparse(t)}")

    def only(self, value: Any, t: Type, paths: list[tuple[str, ...]]) -> Any:
        """A value with a blank in place of every field that no path names. It is made anew, so
        that nothing goes along that the shape does not have."""
        if () in paths:
            return value
        if not paths:
            return self.blank(t)
        if (inner := _inside(t, "Untrusted")) is not None:
            held = value.value if isinstance(value, Untrusted) else value
            return Untrusted(self.only(held, inner, [p[1:] for p in paths]))
        if not isinstance(t, TName) or t.name not in self.shapes.records:
            raise BoundaryError(f"{unparse(t)} has no fields")
        shape = {f: parse_type(s) for f, s in self.shapes.records[t.name].items()}
        below = {f: [p[1:] for p in paths if p[0] == f] for f in shape}
        if isinstance(value, Mapping):  # a graph whose values have no classes of their own
            return {
                f: self.only(value[f], s, below[f]) if below[f] else self.to_json(self.blank(s), s)
                for f, s in shape.items()
            }
        return self.record(t.name)(
            **{f: self.only(getattr(value, f), s, below[f]) for f, s in shape.items()}
        )

    def to_json(self, value: Any, t: Type) -> Any:
        if roles := sum_roles(t):
            if not isinstance(value, Variant) or value.role not in roles:
                raise BoundaryError(f"a value of {unparse(t)} has one of its roles")
            inner = sum_variant_type(t, value.role)
            return {"role": value.role, "value": self.to_json(value.value, inner)}
        if (inner := _inside(t, "Untrusted")) is not None:
            return self.to_json(value.value if isinstance(value, Untrusted) else value, inner)
        if (inner := _inside(t, "List")) is not None:
            return [self.to_json(v, inner) for v in value]
        if isinstance(t, TName) and t.name in self.shapes.records:
            shape = self.shapes.records[t.name]
            if missing := [f for f in shape if not hasattr(value, f)]:
                raise BoundaryError(f"a {t.name} arrived without {', '.join(missing)}")
            return {f: self.to_json(getattr(value, f), parse_type(s)) for f, s in shape.items()}
        return value.value if isinstance(value, Enum) else value

    def from_json(self, j: Any, t: Type) -> Any:
        if roles := sum_roles(t):
            if not isinstance(j, dict) or set(j) != {"role", "value"} or j["role"] not in roles:
                raise BoundaryError(
                    f'an output of several forms is {{"role": …, "value": …}}, the role one of '
                    f"{', '.join(roles)}"
                )
            return Variant(j["role"], self.from_json(j["value"], sum_variant_type(t, j["role"])))
        if (inner := _inside(t, "Untrusted")) is not None:
            return Untrusted(self.from_json(j, inner))
        if (inner := _inside(t, "List")) is not None:
            if not isinstance(j, list):
                raise BoundaryError(f"{_brief(j)} is no {unparse(t)}")
            return tuple(self.from_json(v, inner) for v in j)
        if not isinstance(t, TName):
            raise BoundaryError(f"{unparse(t)} is no value that crosses")
        if t.name in self.shapes.records:
            shape = self.shapes.records[t.name]
            if not isinstance(j, dict) or set(j) != set(shape):
                raise BoundaryError(f"a {t.name} has exactly {', '.join(shape)}, not {_brief(j)}")
            fields = {f: self.from_json(j[f], parse_type(s)) for f, s in shape.items()}
            return self.record(t.name)(**fields)
        if t.name in self.shapes.enums:
            if j not in self.shapes.enums[t.name]:
                raise BoundaryError(f"{_brief(j)} is no {t.name}")
            return self.enum(t.name)(j)
        if type(j) is not PLAIN.get(t.name):
            raise BoundaryError(f"{_brief(j)} is no {t.name}")
        return j

    def held(self, value: Any, t: Type) -> Any:
        """What a node returned, held to its declared type: no field more or less, and each value
        of its kind. A contract speaks of the fields that the type declares, and calls 5 and 5.0
        equal, so without this code could hand on what no line speaks of. A mapping comes back
        with its fields in the type's order. Of a record with no shape nothing is known, and it
        is handed on as it is: the checker lists who returns one (`deciding._Asking.loose`)."""
        if roles := sum_roles(t):
            if not isinstance(value, Variant) or value.role not in roles:
                raise BoundaryError(f"a value of {unparse(t)} has one of its roles")
            inner = self.held(value.value, sum_variant_type(t, value.role))
            return value if inner is value.value else Variant(value.role, inner)
        if (inside := _inside(t, "Untrusted")) is not None:
            if not isinstance(value, Untrusted):
                return self.held(value, inside)
            inner = self.held(value.value, inside)
            return value if inner is value.value else Untrusted(inner)
        if (inside := _inside(t, "List")) is not None:
            if not isinstance(value, list | tuple):
                raise BoundaryError(f"{value!r:.80} is no {unparse(t)}")
            items = [self.held(v, inside) for v in value]
            same = all(a is b for a, b in zip(items, value, strict=True))
            return value if same else type(value)(items)
        if not isinstance(t, TName):
            raise BoundaryError(f"{unparse(t)} is no value that crosses")
        if t.name in self.shapes.records:
            shape = self.shapes.records[t.name]
            if isinstance(value, Mapping):
                has = list(value)
            elif dataclasses.is_dataclass(value):
                has = [f.name for f in dataclasses.fields(value) if f.compare]
            else:
                raise BoundaryError(f"{value!r:.80} is no {t.name}")
            if set(has) != set(shape):
                raise BoundaryError(f"a {t.name} has exactly {', '.join(shape)}, not {has}")
            if not isinstance(value, Mapping):
                kept = {f: getattr(value, f) for f in shape}
                fields = {f: self.held(kept[f], parse_type(s)) for f, s in shape.items()}
                same = all(fields[f] is kept[f] for f in shape)
                return value if same else dataclasses.replace(value, **fields)
            fields = {f: self.held(value[f], parse_type(s)) for f, s in shape.items()}
            same = has == list(shape) and all(fields[f] is value[f] for f in shape)
            return value if same else fields
        if t.name in self.shapes.enums:
            if getattr(value, "value", value) not in self.shapes.enums[t.name]:
                raise BoundaryError(f"{value!r:.80} is no {t.name}")
            return value
        if t.name in PLAIN and type(value) is not PLAIN[t.name]:
            raise BoundaryError(f"{value!r:.80} is no {t.name}")
        return value


def _brief(value: Any) -> str:
    text = json.dumps(value, ensure_ascii=False)
    return text if len(text) <= 80 else text[:77] + "…"


# ── The capabilities ─────────────────────────────────────────────────


def bindings(interface: str, handle: Any) -> dict[str, Callable[..., Any]]:
    """Every function of one interface, over a granted handle. Whole, always: a body may call
    any function of an interface it was granted, and one left unbound would be charged to it."""

    def infer(system: str, prompt: str, task: str) -> str:
        return handle.infer(system=system, prompt=prompt, task=task)

    def generate(system: str, prompt: str) -> Any:
        reply = handle.step(system=system, prompt=prompt)
        if not reply.tool_calls:
            return reply.text
        call = reply.tool_calls[0]
        return host.record(tool=call.name, query=str((call.arguments or {}).get("query", "")))

    def send(text: str) -> Any:
        done = handle.send(text)
        return host.record(session=done.session_id, delivered=done.delivered)

    def emit(event: str) -> bool:
        handle.emit(event)
        return True

    def notify(message: str) -> bool:
        handle.notify(message)
        return True

    def fetch(url: str) -> Any:
        from wasmtime.component import Variant as Case

        got = handle.fetch(url)
        return Case("ok", got.body) if got.ok else Case("err", got.error)

    def now() -> Any:
        t = handle.now()
        return host.record(seconds=t.seconds, nanoseconds=t.nanoseconds)

    def resolution() -> Any:
        return host.record(seconds=0, nanoseconds=1)

    table: dict[str, Callable[[], dict[str, Callable[..., Any]]]] = {
        wit.INFERENCE_LLM: lambda: {"infer": infer},
        wit.TOOL_LLM: lambda: {"generate": generate},
        wit.KB_READ: lambda: {"lookup": handle.read},
        wit.RESPONSE_CHANNEL: lambda: {"send": send},
        wit.EVENT_EMITTER: lambda: {"emit": emit},
        wit.NOTIFIER: lambda: {"notify": notify},
        wit.HTTP_CLIENT: lambda: {"get": handle.get, "fetch": fetch},
        wit.CLOCK: lambda: {"now": now, "resolution": resolution},
        wit.STATE_READ: lambda: {"get": handle.get},
        wit.STATE_RW: lambda: {"get": handle.get, "put": handle.put, "delete": handle.delete},
    }
    if interface not in table:
        raise BoundaryError(f"no body here can be given {interface}")
    return table[interface]()


INTERFACES = (
    wit.INFERENCE_LLM, wit.TOOL_LLM, wit.KB_READ, wit.RESPONSE_CHANNEL, wit.EVENT_EMITTER,
    wit.NOTIFIER, wit.HTTP_CLIENT, wit.CLOCK, wit.STATE_READ, wit.STATE_RW,
)  # fmt: skip
