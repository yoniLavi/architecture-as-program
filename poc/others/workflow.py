"""An n8n workflow as steps, and what its settings say of values (try-lists-on-others-systems,
D3 and `RULES.md`). Reads the JSON that n8n exports; knows nothing of our graphs."""

from __future__ import annotations

import re
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Any

from . import definitions

Fields = tuple[str, ...]
OLD_TRIGGERS = {"cron", "interval", "start"}  # gone from n8n's packages


class Refused(Exception):
    """The workflow cannot be put as a graph of ours. The reason is one of a few, for counting."""


@dataclass(frozen=True)
class Path:
    """A value handed on as it is: a field of what comes in (`step` None), or of a named step."""

    step: str | None
    fields: Fields


@dataclass(frozen=True)
class Computed:
    """Anything else an expression does. The steps it names are kept, since it may use them."""

    steps: frozenset[str]


Part = str | Path | Computed

_NAMED = (
    r"\$\(\s*(?P<q1>['\"`])(?P<n1>.*?)(?P=q1)\s*\)"
    r"|\$node\[\s*(?P<q2>['\"`])(?P<n2>.*?)(?P=q2)\s*\]"
    r"|\$node\.(?P<n4>[A-Za-z_]\w*)"
)
_PICK = r"(?:\s*\??\.(?:item|first\(\)|last\(\)|all\(\)\[0\]))?"
_ROOT = re.compile(
    rf"\s*(?:\$(?P<here>json|binary)\b|\$input{_PICK}\s*\??\.(?P<in>json|binary)\b|"
    rf"(?:{_NAMED}){_PICK}\s*\??\.(?P<of>json|binary)\b)",
    re.S,
)
_FIELD = re.compile(
    r"\s*(?:\?\.\s*(?=\[))?(?:\??\.\s*(?P<name>[A-Za-z_$][\w$]*)(?!\s*\()"
    r"|\[\s*(?P<q>['\"`])(?P<text>.*?)(?P=q)\s*\]|\[\s*(?P<n>\d+)\s*\])",
    re.S,
)
_REFERS = re.compile(rf"{_NAMED}|\$items\(\s*(?P<q3>['\"`])(?P<n3>.*?)(?P=q3)", re.S)


_WORKED_OUT = re.compile(r"(?<![\w$])\$(\(|node\b|items\(\s*[^)\s])")


def _name(m: re.Match) -> str | None:
    found = m["n1"] or m["n2"] or m["n4"]
    return found and re.sub(r"\\(.)", r"\1", found)


def named(text: str) -> frozenset[str]:
    """The steps that a piece of code or an expression names."""
    # In code that reads pages, `$` is what picks a piece of one.
    if "cheerio" not in text and _WORKED_OUT.search(_REFERS.sub("", text)):
        raise Refused("a step named in a way that is worked out")
    return frozenset(re.sub(r"\\(.)", r"\1", m["n3"]) if m["n3"] else _name(m) or ""
                     for m in _REFERS.finditer(text))  # fmt: skip


def field_path(name: str) -> Fields | None:
    """The field that a step sets, by the name it is given; None if we cannot read it."""
    if "[" not in name:
        return tuple(name.split("."))
    at, fields = 0, []
    while m := _FIELD.match(f".{name}", at):
        fields.append(m["name"] or m["text"] or m["n"] or "")
        at = m.end()
    return tuple(fields) if at == len(name) + 1 else None


def expression(text: str) -> Path | Computed:
    m = _ROOT.match(text)
    if m:
        at, fields = m.end(), [] if "json" in (m["here"], m["in"], m["of"]) else ["binary"]
        while (f := _FIELD.match(text, at)) and f["name"] != "length":  # worked out, no field
            fields.append(f["name"] or f["text"] or f["n"] or "")
            at = f.end()
        if not text[at:].strip():
            return Path(_name(m), tuple(fields))
    return Computed(named(text))


def value(v: Any) -> list[Part]:
    """A setting's value in parts. n8n reads a text as an expression if it begins with `=`."""
    if not isinstance(v, str) or not v.startswith("="):
        return [str(v)]
    parts: list[Part] = []
    for i, piece in enumerate(re.split(r"\{\{(.*?)\}\}", v[1:], flags=re.S)):
        if i % 2:
            parts.append(expression(piece))
        elif piece:
            parts.append(piece)
    return parts or [""]


def settings(p: Any, at: str = "") -> list[tuple[str, Any]]:
    if isinstance(p, dict):
        return [x for k, v in p.items() for x in settings(v, f"{at}.{k}")]
    if isinstance(p, list):
        return [x for v in p for x in settings(v, f"{at}[]")]
    return [(at, p)]


@dataclass
class Step:
    name: str
    type: str
    version: float
    params: dict
    raw: dict
    # Each output's targets, by its number, as (step, input); and what feeds each input.
    outs: dict[int, list[tuple[str, int]]] = field(default_factory=lambda: defaultdict(list))
    into: dict[int, list[tuple[str, int]]] = field(default_factory=lambda: defaultdict(list))
    helpers: list[Step] = field(default_factory=list)  # a model, a tool or a memory joined to it

    @property
    def short(self) -> str:
        return self.type.rsplit(".", 1)[-1]

    @property
    def trigger(self) -> bool:
        said = definitions.of(self.type, self.version)
        return (
            said["trigger"]
            if said
            else (self.short.lower().endswith("trigger") or self.short in OLD_TRIGGERS)
        )

    @property
    def off(self) -> bool:
        return bool(self.flag("disabled"))

    def flag(self, name: str) -> Any:
        return self.raw.get(name)


@dataclass
class Workflow:
    steps: dict[str, Step]  # those that a trigger reaches, triggers among them
    triggers: list[str]
    unreached: int
    files_within: bool = False  # the setting by which n8n keeps an item's files in its fields

    def after(self, start: str, output: int | None = None) -> set[str]:
        """The steps that can run after one, or after one of its outputs."""
        s = self.steps[start]
        todo = [t for i, ts in s.outs.items() if output in (None, i) for t, _ in ts]
        seen: set[str] = set()
        while todo:
            if (n := todo.pop()) not in seen:
                seen.add(n)
                todo += [t for ts in self.steps[n].outs.values() for t, _ in ts]
        return seen


NOT_STEPS = {"stickyNote"}


def read(data: dict, loops: bool = False) -> Workflow:
    """From what n8n exports: `nodes` and `connections`. A loop is refused, unless only the wiring
    is wanted."""
    steps: dict[str, Step] = {}
    for n in data["nodes"]:
        kind, version = str(n["type"]), float(n.get("typeVersion") or 1)
        given = n.get("parameters")
        given = given if isinstance(given, dict) else {}
        s = Step(str(n["name"]), kind, version, definitions.filled(kind, version, given), n)
        if s.short in NOT_STEPS:
            continue
        if s.name in steps:
            raise Refused("two steps of one name")
        steps[s.name] = s
    helpers = set()
    for name, kinds in (data.get("connections") or {}).items():
        if name not in steps:
            continue
        for kind, outs in kinds.items():
            for i, targets in enumerate(outs or []):
                for t in targets or []:
                    if t["node"] not in steps:
                        continue
                    if kind == "main" and i and steps[name].off:
                        continue  # what is switched off hands on by its first way alone
                    if kind == "main":
                        steps[name].outs[i].append((t["node"], t.get("index") or 0))
                        steps[t["node"]].into[t.get("index") or 0].append((name, i))
                    else:
                        steps[t["node"]].helpers.append(steps[name])
                        helpers.add(name)
    starts = [s.name for s in steps.values() if s.trigger and s.outs and not s.off]
    if not starts:
        raise Refused("no trigger")
    whole = Workflow(steps, starts, 0)
    runs = set(starts).union(*(whole.after(s) for s in starts))
    for n in runs:
        if not loops and n in whole.after(n):
            raise Refused("a loop")
    for s in steps.values():
        for k in s.into:
            s.into[k] = [(a, i) for a, i in s.into[k] if a in runs]
    lost = [n for n in steps if n not in runs and n not in helpers]
    within = (data.get("settings") or {}).get("binaryMode") == "combined"
    return Workflow({n: s for n, s in steps.items() if n in runs}, starts, len(lost), within)
