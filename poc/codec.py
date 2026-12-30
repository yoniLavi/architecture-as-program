"""Values in the effect log: JSON with type tags, and back.

The effect log (`poc/trace.py`, `Effect`) records the arguments and responses of
every crossing, and a replay (`poc/effects.py`) must hand the same values back to
a node. So a logged value has to survive a round trip through JSON *with its
type*: a `DeliveryConfirmation` must come back a `DeliveryConfirmation`, an
`Untrusted[...]` still untrusted, an `Enum` member the same member.

The encoding is closed and small:

* `None`, booleans, integers, floats and strings are themselves;
* a list is a list; every other container is tagged (`tuple`, `frozenset`, `set`,
  `dict`), so a tuple does not come back a list;
* a dataclass is `{"$t": "module.Qualname", "fields": {...}}`, an `Enum` member
  `{"$t": ..., "enum": value}`, bytes `{"$t": "bytes", "hex": ...}`;
* an exception is `{"$t": "error", "type": ..., "classes": [...], "message": ...}`,
  with its class's MRO names, so a refusal can be classed without importing it;
* a callable (a tool implementation handed to `ToolLLM.respond`) is
  `{"$t": "callable", "name": ...}`. It is recorded and compared by name, and never
  decoded: nothing in a replay calls a logged function.

Decoding imports a class only from this package (`poc.`), so a log cannot name an
arbitrary module to import. Stdlib-only, like the trace's schema checker.
"""

from __future__ import annotations

import dataclasses
import decimal
import enum
import importlib
from typing import Any

_PACKAGE = __name__.rpartition(".")[0]  # "poc"


class CodecError(ValueError):
    """A value has no encoding, or an encoded value names no class it may decode to."""


def _qualname(cls: type) -> str:
    return f"{cls.__module__}.{cls.__qualname__}"


def encode(value: Any) -> Any:
    """`value` as tagged JSON. Raises `CodecError` for a value with no encoding."""
    if value is None or type(value) in (bool, int, float, str):
        return value
    # What a subclass holds, and not what it says of itself: its own `__eq__` or `value`
    # could make a contract read something other than what crossed.
    if isinstance(value, str):
        return str.__str__(value)
    if isinstance(value, int):
        return int.__int__(value)
    if isinstance(value, float):
        return float.__float__(value)
    if isinstance(value, enum.Enum):
        return {"$t": _qualname(type(value)), "enum": encode(value.value)}
    if dataclasses.is_dataclass(value) and not isinstance(value, type):
        fields = {f.name: encode(getattr(value, f.name)) for f in dataclasses.fields(value)}
        return {"$t": _qualname(type(value)), "fields": fields}
    if isinstance(value, list):
        return [encode(v) for v in value]
    if isinstance(value, tuple):
        return {"$t": "tuple", "items": [encode(v) for v in value]}
    if isinstance(value, frozenset | set):
        items = sorted((encode(v) for v in value), key=repr)
        return {"$t": type(value).__name__, "items": items}
    if isinstance(value, dict):
        return {"$t": "dict", "items": [[encode(k), encode(v)] for k, v in value.items()]}
    if isinstance(value, bytes):
        return {"$t": "bytes", "hex": value.hex()}
    if isinstance(value, decimal.Decimal):
        return {"$t": "decimal", "text": str(value)}
    if isinstance(value, BaseException):
        return {
            "$t": "error",
            "type": _qualname(type(value)),
            "classes": [c.__name__ for c in type(value).__mro__],
            "message": str(value),
        }
    if callable(value):
        return {"$t": "callable", "name": getattr(value, "__qualname__", type(value).__name__)}
    raise CodecError(f"no encoding for a value of type {type(value).__name__}")


# The modules whose classes are values a log may carry (their dataclasses). Enums and
# exceptions of the package decode wherever they are defined.
VALUE_MODULES = frozenset({"poc.values", "poc.llm"})
# What a clock and a page answer: no handle.
VALUES_ELSEWHERE = frozenset({"poc.handles.WallTime", "poc.handles.FetchResult"})


def _class(qualname: str) -> type:
    module, _, name = qualname.rpartition(".")
    if not (module == _PACKAGE or module.startswith(_PACKAGE + ".")):
        raise CodecError(f"{qualname!r} is outside {_PACKAGE!r}; a log may not name it")
    obj: Any = importlib.import_module(module)
    for part in name.split("."):
        obj = getattr(obj, part)
    if not isinstance(obj, type):
        raise CodecError(f"{qualname!r} is not a class")
    # Only a value or an error, named where it is defined: never a re-export (a stdlib
    # class bound in a `poc` module) and never a handle, which a tampered log could
    # otherwise hand a replayed node body (weave 1.7).
    if obj.__module__ != module:
        raise CodecError(f"{qualname!r} is defined in {obj.__module__!r}, not where named")
    known = module in VALUE_MODULES or qualname in VALUES_ELSEWHERE
    if not (known or issubclass(obj, BaseException | enum.Enum)):
        raise CodecError(
            f"{qualname!r} is neither a value class nor an error; a log may not name it"
        )
    return obj


def decode(data: Any) -> Any:
    """The value `encode` gave `data` for. An exception decodes to an instance of its
    class where that class is in this package, and to a `RuntimeError` naming it
    otherwise; a callable does not decode."""
    if data is None or isinstance(data, bool | int | float | str):
        return data
    if isinstance(data, list):
        return [decode(v) for v in data]
    if not isinstance(data, dict) or "$t" not in data:
        raise CodecError(f"not an encoded value: {data!r}")
    tag = data["$t"]
    if tag == "tuple":
        return tuple(decode(v) for v in data["items"])
    if tag == "frozenset":
        return frozenset(decode(v) for v in data["items"])
    if tag == "set":
        return {decode(v) for v in data["items"]}
    if tag == "dict":
        return {decode(k): decode(v) for k, v in data["items"]}
    if tag == "bytes":
        return bytes.fromhex(data["hex"])
    if tag == "decimal":
        return decimal.Decimal(data["text"])
    if tag == "error":
        try:
            cls = _class(data["type"])
        except (CodecError, ImportError, AttributeError):
            return RuntimeError(f"{data['type']}: {data['message']}")
        error = cls.__new__(cls)  # type: ignore[call-overload]
        BaseException.__init__(error, data["message"])
        return error
    if tag == "callable":
        raise CodecError(f"a logged callable ({data['name']!r}) is never decoded")
    cls = _class(tag)
    if "enum" in data:
        return cls(decode(data["enum"]))
    fields = {k: decode(v) for k, v in data["fields"].items()}
    init = {f.name for f in dataclasses.fields(cls) if f.init}
    obj = cls(**{k: v for k, v in fields.items() if k in init})
    for k, v in fields.items():
        if k not in init:
            object.__setattr__(obj, k, v)
    return obj


def classes_of(data: Any) -> list[str]:
    """The MRO class names of an encoded exception, or [] for any other value."""
    if isinstance(data, dict) and data.get("$t") == "error":
        return list(data["classes"])
    return []
