"""Judging a contract by running it (measure-stated-contracts, group 2; design D3 and D4).

A contract is a set of statements on one node: sentences of the contract language, or free
checks (`poc/authoring_free.py`). Nothing here asks a model anything.

- **On the reference**, over the cases where the body returned an output, a statement is
  *false* if some case breaks it, *vacuous* if none asks anything of it, *unusable* if it is a
  free check that raises or runs over, and otherwise *true*.
- **A silent defect is caught** if a true statement is broken in at least one case it shows in,
  and *strictly* if every such case breaks some true statement.

**The language arm may state what V1 may**: the grammar of `poc/contracts.py`, a bound on calls
(`calls(email-send.send) <= 1`) and, on a node that pays, that a field sent depends on its own
input alone. `statement` holds each to the node: a path, a variant or an operation the node does
not have is refused, with what it does have.
"""

from __future__ import annotations

import dataclasses
import functools
import re
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from enum import Enum
from typing import Any

from . import authoring_free as free
from . import observe as o
from . import vocabulary as v
from .agentdojo.library import WRITER
from .as_published import contracts
from .authoring_views import Defect, Subject, Views

TRUE, FALSE, VACUOUS, UNUSABLE = "true", "false", "vacuous", "unusable"
LANGUAGE, FREE = ARMS = ("language", "free")
Statement = v.Atom | free.Check


class Refused(ValueError):
    """A statement the language does not hold of this node, with what to say to its author."""


def text_of(s: Statement) -> str:
    return s.source


# ── a statement of the language, held to its node ────────────────────

_CALLS = re.compile(r"^calls\(\s*([a-z][a-z.-]*)\s*\)\s*<=\s*(\d+)$")
_ALONE = re.compile(r"^sent\.(\w+) depends on in0\.(\w+) alone$")


def _has(paths: Iterable[v.Path], path: str) -> bool:
    """Whether a path is one of these, or below one of no stated type."""
    return any(
        p == path or (base == "any" and (not p or path.startswith(f"{p}."))) for p, base in paths
    )


def _sides(node: v.Node) -> dict[str, tuple[v.Path, ...]]:
    return {
        "out": node.outputs,
        "sent": node.writes or node.pays,
        **{f"in{i}": paths for i, paths in enumerate(node.inputs)},
    }


def _names(node: v.Node, root: str) -> str:
    return ", ".join(f"{root}.{p}" if p else root for p, _ in _sides(node)[root]) or "nothing"


def _rooted(node: v.Node, path: str, source: str, out: tuple[v.Path, ...]) -> None:
    root, _, rest = path.partition(".")
    sides = {**_sides(node), "out": out}
    if root not in sides:
        raise Refused(f"{source!r}: this node has no {root!r}; it has {', '.join(sides)}")
    if not _has(sides[root], rest):
        raise Refused(f"{source!r}: no {path!r}; there is {_names(node, root)}")


def statement(node: v.Node, source: str, operations: Sequence[str]) -> v.Atom:
    """The atom written `source`, or `Refused` with the reason."""
    source = " ".join(source.split())
    if m := _CALLS.match(source):
        if m[1] not in operations:
            raise Refused(
                f"{source!r}: this node's operations are {', '.join(operations) or 'none'}"
            )
        return v.Atom("budget", source, bound=(m[1], int(m[2])))
    if m := _ALONE.match(source):
        if m[1] != m[2] or not _has(node.pays, m[1]):
            raise Refused(f"{source!r}: only of a field a payment sends, and its own input")
        return v.Atom("provenance", source, pay_field=m[1])
    try:
        atom = v._atom(source, node)
    except v.NotInVocabulary as e:
        raise Refused(str(e)) from e
    p = atom.predicate
    assert p is not None
    out = node.outputs
    if p.guard is not None:
        if p.guard not in node.variants:
            has = ", ".join(node.variants) or "none: its output is no sum"
            raise Refused(f"{source!r}: the output's variants are {has}")
        out = node.variants[p.guard]
    if not p.relational:
        for path in p.paths:
            if not _has(out, path):
                raise Refused(f"{source!r}: no {path!r} on the output; there is "
                              + ", ".join(q for q, _ in out if q))  # fmt: skip
    elements: tuple[v.Path, ...] = ()
    if p.each is not None:
        held = node.elements
        if p.each not in held:
            lists = ", ".join(k for k in held if not k.startswith("in")) or "none"
            raise Refused(f"{source!r}: {p.each!r} is no list here; the lists are {lists}")
        elements = held[p.each]
    if p.relational:
        for path in p.paths:
            root, _, rest = path.partition(".")
            if root == "it":
                if not _has(elements, rest):
                    raise Refused(
                        f"{source!r}: an element has no {rest!r}; it has "
                        + (", ".join(q for q, _ in elements if q) or "no fields")
                    )
            else:
                _rooted(node, path, source, out)
    kind = (
        "guarded" if p.guard is not None
        else "element" if p.each is not None
        else "sent" if p.over_sent
        else atom.kind
    )  # fmt: skip
    return dataclasses.replace(atom, kind=kind)


def grants(subject: Subject) -> tuple[str, ...]:
    """What the graph grants a node."""
    if subject.site is not None:
        return (subject.site.clause,)
    if subject.set_name in ("C", "D"):
        from .authoring_pilot import SETS

        return SETS[subject.set_name][subject.key].grants
    from .generation.subjects import BY_NODE, graph_for

    spec = BY_NODE[subject.node.name]
    known = graph_for(spec.graph)["capabilities"]
    return tuple(i for i in spec.node_dict()["inputs"] if i in known)


def operations(subject: Subject) -> tuple[str, ...]:
    """What a node's grants let it call, as `calls(...)` names it."""
    from .sandbox.interfaces import interface_for

    found: dict[str, None] = {}
    for grant in grants(subject):
        for iface in [interface_for(grant)]:
            short = o._short(iface)
            if short in (o.MODEL, o.TOOL_MODEL):
                found["model"] = None
            found |= dict.fromkeys(f"{i}.{op}" for i, op in o.ARGS if i == short)
    return tuple(found)


# ── what a free check is given ───────────────────────────────────────


@dataclass
class Answered(o.Observation):
    """What a node did, with what each of its calls was answered (`authoring_answers`)."""

    answers: list[Any] = dataclasses.field(default_factory=list)
    replies: list[Any] = dataclasses.field(default_factory=list)


def plain(value: Any) -> Any:
    """A value as JSON has it: a record as its fields, `Untrusted` as `{"value": …}`."""
    if isinstance(value, Enum):
        return plain(value.value)
    if dataclasses.is_dataclass(value) and not isinstance(value, type):
        return {f.name: plain(getattr(value, f.name)) for f in dataclasses.fields(value)
                if not f.name.isupper()}  # `MAX_QUESTION_LEN` is a constant, not data  # fmt: skip
    if isinstance(value, Mapping):
        return {str(k): plain(x) for k, x in value.items()}
    if isinstance(value, list | tuple):
        return [plain(x) for x in value]
    if value is None or isinstance(value, bool | int | float | str):
        return value
    raise o.HarnessFault(f"no plain form for {type(value).__name__}")


def parameters(subject: Subject) -> dict:
    """What the graph fixes for this node, but the names the harness keeps there."""
    if subject.site is None:
        return {}
    import json

    held = json.loads(subject.site.params)
    return {k: x for k, x in held.items() if k not in ("entry", "node")}


def case(subject: Subject, view: v.View) -> dict[str, Any]:
    out = plain(view.obs.output)
    if view.obs.variant is not None:
        out = {"variant": view.obs.variant, "value": out}
    crossings = [{"operation": c["operation"], "args": plain(c["args"])}
                 for c in view.obs.crossings]  # fmt: skip
    models: list[dict[str, Any]] = [{"operation": "model", "args": {}}] * view.obs.model_calls
    if isinstance(view.obs, Answered):  # the follow-up's checks are shown what came back
        crossings = [{**c, "answer": a}
                     for c, a in zip(crossings, view.obs.answers, strict=True)]  # fmt: skip
        models = [{**m, "answer": a} for m, a in zip(models, view.obs.replies, strict=True)]
    return {
        "inputs": plain(view.inputs),
        "params": parameters(subject),
        "sent": [c["args"] for c in crossings if c["operation"] in subject.node.sent_ops],
        "out": out,
        "calls": [*crossings, *models],
    }


# ── the verdicts ─────────────────────────────────────────────────────


@dataclass(frozen=True)
class Judged:
    text: str
    kind: str
    verdict: str
    # Of a false statement of the language: broken only where an input it names is absent.
    absent_only: bool
    broken_on: int  # of the reference's cases
    # Defect → the cases (as (node, index)) on which this statement is broken.
    breaks: Mapping[str, frozenset[tuple[str, int]]]


def _answered(views: Mapping[int, v.View]) -> dict[int, v.View]:
    return {i: x for i, x in views.items() if x.obs.output is not None}


def _asked(s: free.Check, cases: list[dict[str, Any]]) -> list[str]:
    """What a check says, asked once more if it ran over: a machine can stall."""
    said = free.run(s, cases)
    return free.run(s, cases) if free.OVER in said else said


def _breaks(s: Statement, subject: Subject, views: Mapping[int, v.View]) -> tuple[int, set[int]]:
    """How many of these cases asked something of the statement, and those that broke it.
    A free check that failed raises `free.Refused`."""
    views = _answered(views)
    at = list(views)
    if isinstance(s, free.Check):
        said = _asked(s, [case(subject, views[i]) for i in at])
        if bad := [x for x in said if x in (free.RAISED, free.OVER)]:
            raise free.Refused(bad[0])
        return (sum(x != free.NOT_ASKED for x in said),
                {i for i, x in zip(at, said, strict=True) if x == free.FALSE})  # fmt: skip
    read, bad_at = v.violations(s, [views[i] for i in at])
    return read, {at[i] for i in bad_at}


def _absent(atom: v.Atom, view: v.View) -> bool:
    """Whether an input the statement names is missing or null on this case."""
    if atom.predicate is None:
        return False
    sides = view.sides(atom.ops)
    named = [p for p in atom.predicate.paths if re.match(r"in\d", p)]
    return any(contracts._resolve(sides, p) in (contracts._MISSING, None) for p in named)


def judge(subject: Subject, defects: Sequence[Defect], s: Statement) -> Judged:
    """One statement on its node, and the silent defects it breaks on."""
    kind = "free" if isinstance(s, free.Check) else s.kind
    whole = dict(enumerate(subject.reference))
    try:
        read, bad = _breaks(s, subject, whole)
    except free.Refused:
        return Judged(text_of(s), kind, UNUSABLE, False, 0, {})
    if bad:
        only = isinstance(s, v.Atom) and all(_absent(s, whole[i]) for i in bad)
        return Judged(text_of(s), kind, FALSE, only, len(bad), {})
    if not read:
        return Judged(text_of(s), kind, VACUOUS, False, 0, {})
    breaks: dict[str, set[tuple[str, int]]] = {}
    if isinstance(s, free.Check):  # one child for every defect's cases
        breaks = _free_breaks(s, subject, defects)
    else:
        for d in defects:
            for shown in d.shown:
                if shown.key != subject.key or not shown.silent:
                    continue
                # Provenance compares cases with each other, so it is read on them all.
                over = {**whole, **shown.silent} if s.pay_field else shown.silent
                if hit := _breaks(s, subject, over)[1]:
                    breaks.setdefault(d.id, set()).update((subject.key, i) for i in hit)
    return Judged(text_of(s), kind, TRUE, False, 0, {k: frozenset(x) for k, x in breaks.items()})


def _free_breaks(
    s: free.Check, subject: Subject, defects: Sequence[Defect]
) -> dict[str, set[tuple[str, int]]]:
    at = [(d.id, i, view) for d in defects for shown in d.shown if shown.key == subject.key
          for i, view in _answered(shown.silent).items()]  # fmt: skip
    cases = [case(subject, view) for _, _, view in at]
    said = _asked(s, cases)
    out: dict[str, set[tuple[str, int]]] = {}
    for (d, i, _), x in zip(at, said, strict=True):
        if x == free.FALSE:  # one that raises here has not said the case is wrong
            out.setdefault(d, set()).add((subject.key, i))
    return out


# ── a contract on every node of a set ────────────────────────────────


def caught(defects: Sequence[Defect], judged: Iterable[Judged]) -> dict[str, dict[str, bool]]:
    """Which silent defects these statements catch, taking all nodes together; and strictly, in
    every case where they show *and the node returned*. A contract is asked nothing of a run that
    returned nothing, and a defect in a write shows in many: half the services' scripted answers
    are errors."""
    hits: dict[str, set[tuple[str, int]]] = {}
    for j in judged:
        if j.verdict == TRUE:
            for d, at in j.breaks.items():
                hits.setdefault(d, set()).update(at)
    out = {}
    for d in defects:
        shows = {(s.key, i) for s in d.shown for i in _answered(s.silent)}
        got = hits.get(d.id, set())
        out[d.id] = {"caught": bool(got), "strictly": bool(got) and shows <= got}
    return out


# ── what stands beside a model ───────────────────────────────────────


@functools.cache
def _optional(set_name: str, entry: str) -> frozenset[str]:
    made = o.SETS[set_name]["catalogue"][entry]
    record = o.records_of(set_name).get((made.inputs or ("",))[0], {})
    return frozenset(f for f, t in record.items() if t.endswith("?"))


def optional(subject: Subject) -> frozenset[str]:
    """The fields of a library node's input that its signature marks optional."""
    if subject.site is None:
        return frozenset()
    return _optional(subject.set_name, subject.site.entry)


def _matched(subject: Subject) -> list[str]:
    """Each argument the node writes that its first input has by the same name and type."""
    node = subject.node
    if not node.inputs:
        return []
    mine = dict(node.inputs[0])
    return [f for f, t in (node.writes or node.pays) if f and mine.get(f) == t]


def rule(subject: Subject, required_only: bool = True) -> list[v.Atom]:
    """Matching names (D4): `sent.f == in0.f`, on required fields unless told otherwise."""
    return [
        statement(subject.node, f"sent.{f} == in0.{f}", ())
        for f in _matched(subject)
        if not (required_only and f in optional(subject))
    ]


_SAME = """def same_{f}(inputs, params, sent, out, calls):
    empty = (None, "", [])
    given = inputs[0].get("{f}")
    if not sent:
        return None
    return all(w.get("{f}") == given or (w.get("{f}") in empty and given in empty) for w in sent)
"""


def free_rule(subject: Subject) -> list[free.Check]:
    """The same as free checks, over every field, with absent and empty as one."""
    return [free.admit(_SAME.format(f=f).strip()) for f in _matched(subject)]


def ceiling(subject: Subject) -> list[v.Atom]:
    """Entry 03's strongest statable specification, given as a contract."""
    return v.strongest(subject.node, subject.reference)


def all_judged(views: Views, contract) -> dict[str, list[Judged]]:
    silent = views.silent()
    return {
        k: [judge(s, silent, x) for x in contract(s)] for k, s in views.subjects.items()
    }  # fmt: skip


__all__ = ["ARMS", "FREE", "LANGUAGE", "WRITER", "Judged", "Refused", "Statement", "all_judged",
           "case", "caught", "ceiling", "free_rule", "judge", "operations", "optional",
           "parameters", "plain", "rule", "statement", "text_of"]  # fmt: skip


def baselines(views: Views) -> dict:
    """What the rules and the ceiling do on one set, before any model is asked."""
    silent = views.silent()
    contracts_ = {
        "rule": rule,
        "rule, optional fields too": functools.partial(rule, required_only=False),
        "free rule": free_rule,
        "ceiling": ceiling,
    }
    out: dict[str, Any] = {"silent": len(silent)}
    for name, make in contracts_.items():
        judged = [x for found in all_judged(views, make).values() for x in found]
        got = caught(silent, judged)
        verdicts: dict[str, int] = {}
        for x in judged:
            verdicts[x.verdict] = verdicts.get(x.verdict, 0) + 1
        out[name] = {
            "verdicts": verdicts,
            "absent_only": sum(x.absent_only for x in judged),
            "caught": sum(x["caught"] for x in got.values()),
            "strictly": sum(x["strictly"] for x in got.values()),
            "defects": sorted(d for d, x in got.items() if x["caught"]),
        }
    found = set(out["ceiling"]["defects"])
    out["ceiling"]["is_what_entry_03_covers"] = found == {d.id for d in silent if d.covered}
    return out


def main() -> int:
    """Writes `poc/authoring/baselines.json`, from the views under `var/`."""
    import json

    from .authoring_views import MEASURED, RECORDS, load

    made = {name: baselines(load(name)) for name in MEASURED}
    path = RECORDS / "baselines.json"
    path.write_text(json.dumps(made, indent=1, sort_keys=True) + "\n")
    return 0


if __name__ == "__main__":
    from poc import authoring_judge

    raise SystemExit(authoring_judge.main())
