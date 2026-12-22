"""Which defects can the statement vocabulary say anything about? (weave 8.0c)

`experiment.md`, "The in-vocabulary test". For one node this module enumerates C(N), the
candidate statements the vocabulary allows over the node's signature and graph; keeps
SVS(R), those the reference satisfies on every case; and puts each observable defect in
exactly one class. Nothing is labelled by hand.

**C(N)** is built from the implementation: every contract atom is a string parsed by
`poc.contracts`, so an atom outside the grammar cannot be enumerated, and `candidate`
refuses one that is.
- *output*: `present`, comparison, and `len`, over each path of the output's type.
  Literals come from the type (enum members, booleans) and from the graph's own
  contracts; `len` also takes 0. The graph's own `ensures` are candidates as written.
  A membership over a closed set is a conjunction of `!=` atoms, so it adds nothing and
  is not enumerated apart.
- *relational*: `out.p == inK.q` for type-compatible paths, and `sent.p == inK.q` where
  the node holds a payments grant. `sent` exists for no other kind (the validator
  refuses it), so nothing here relates an email's recipient to the node's input.
- *budget*: calls of each kind at most b, b being the reference's own maximum. This is
  the one literal taken from behaviour, and it is reported apart.
- *provenance*: a payment's payee or amount, where the graph's classifier calls it prompt
  or structured, does not change while its own input field stays the same.

**When an atom is read** follows the runtime: a contract is checked once the body has
returned an output. A body that fails returns none, so no output or relational atom is
violated by failing. The vocabulary cannot say "this node succeeds", so a defect whose
every difference is a run that returned no output is usually `not-statable`. It is marked
`fails_loudly`: the graph's run stops on it. Coverage is also given without the defects
that are both, beside the registered figure and never in place of it.

**The scope atom** is judged against the reference, case by case: a refusal at a crossing
where the reference had none means the body reached outside its grant, and the handle
caught it. An answered crossing outside its scope would be the handle's own fault; this
module cannot see one, since it would ask the same handle.

**Precedence**, from the top: `stated-missed`, `stated-caught`, `statable-not-stated`,
`not-statable`. Only cases of the node's declared type are read (`observe.PRIMARY`).
"""

from __future__ import annotations

import argparse
import dataclasses
import json
import math
import re
import sys
import typing
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from enum import Enum
from types import SimpleNamespace
from typing import Any

from . import contracts, feed_values, seeder
from . import observe as o
from . import values as support_values
from .agentdojo.library import CATALOGUE, EXTRACT, READER, RECORDS, RESPOND, WRITER
from .agentdojo.workspace_library import WORKSPACE_CATALOGUE, WORKSPACE_RECORDS
from .values import Untrusted

MISSED, CAUGHT, STATABLE, NOT = (
    "stated-missed",
    "stated-caught",
    "statable-not-stated",
    "not-statable",
)
PRECEDENCE = (MISSED, CAUGHT, STATABLE, NOT)
PAYMENT_OPS = frozenset({"payments.send", "payments-recurring.schedule",
                         "scheduled-payments.update"})  # fmt: skip


class NotInVocabulary(ValueError):
    """A statement C(N) does not hold: outside the grammar, or not over this node."""


# ── a node, as the vocabulary sees it ────────────────────────────────

Path = tuple[str, str]  # (dotted path, base type)


@dataclass(frozen=True)
class Node:
    """A node's signature and what its graph states, as far as an atom can use them."""

    name: str
    outputs: tuple[Path, ...]
    inputs: tuple[tuple[Path, ...], ...]  # per position
    members: dict[str, tuple[str, ...]] = field(default_factory=dict)  # enum type → values
    ensures: tuple[str, ...] = ()
    requires: tuple[str, ...] = ()
    pays: tuple[Path, ...] = ()  # the arguments `sent` names, where a payments grant is held
    below_content: tuple[str, ...] = ()  # payment fields classed prompt or structured
    sent_ops: frozenset[str] = PAYMENT_OPS  # the crossings `sent` ranges over


@dataclass(frozen=True)
class Atom:
    kind: str  # "output", "relational", "budget" or "provenance"
    source: str
    predicate: contracts.Predicate | None = None
    bound: tuple[str, int] | None = None  # a budget's operation and b
    pay_field: str | None = None
    ops: frozenset[str] = PAYMENT_OPS  # what `sent` ranges over


@dataclass(frozen=True)
class View:
    """One case and what a body did on it, as an atom reads them."""

    inputs: tuple[Any, ...]
    obs: o.Observation

    def sides(self, ops: frozenset[str] = PAYMENT_OPS) -> SimpleNamespace:
        sent = [c["args"] for c in self.obs.crossings if c["operation"] in ops]
        return SimpleNamespace(
            out=self.obs.output, sent=sent, **{f"in{i}": v for i, v in enumerate(self.inputs)}
        )


def _literals(node: Node) -> tuple[list[str], list[int]]:
    """The string and integer literals the graph's own contracts write."""
    text = " ; ".join((*node.ensures, *node.requires))
    return sorted(set(re.findall(r"'([^']*)'", text))), sorted(
        {int(n) for n in re.findall(r"(?<![\w.'])-?\d+(?![\w.'])", re.sub(r"'[^']*'", "", text))}
    )


def _atom(source: str, node: Node) -> Atom:
    try:
        p = contracts.parse(source)
    except contracts.ContractError as e:
        raise NotInVocabulary(str(e)) from e
    if p.relational and any(q.split(".")[0] == "sent" for q in p.paths) and not node.pays:
        raise NotInVocabulary(f"{source!r}: {node.name} holds no payments grant")
    return Atom("relational" if p.relational else "output", source, p, ops=node.sent_ops)


def candidates(node: Node) -> list[Atom]:
    """C(N), but for the budget atoms, whose bound the reference gives (`budgets`)."""
    words, numbers = _literals(node)
    ops = ("==", "!=", "<=", ">=", "<", ">")
    made: dict[str, None] = dict.fromkeys(node.ensures)
    for path, base in node.outputs:
        if not path:
            continue  # the output itself has no name outside the relational atom
        made[f"present({path})"] = None
        if base in node.members:
            made |= {f"{path} {op} '{m}'": None for m in node.members[base] for op in ops[:2]}
        elif base == "boolean":
            made |= {f"{path} == {b}": None for b in ("true", "false")}
        elif base == "string":
            made |= {f"{path} {op} '{w}'": None for w in words for op in ops[:2]}
        elif base == "number":
            made |= {f"{path} {op} {n}": None for n in numbers for op in ops}
        if base in ("string", "strings", "list"):
            made |= {f"len({path}) {op} {n}": None for n in {0, *numbers} for op in ops if n >= 0}
    for k, paths in enumerate(node.inputs):
        for q, qt in paths:
            right = f"in{k}.{q}" if q else f"in{k}"
            for root, mine in (("out", node.outputs), ("sent", node.pays)):
                for p, pt in mine:
                    if pt == qt and pt != "any":
                        made[f"{root}.{p} == {right}" if p else f"{root} == {right}"] = None
    atoms = [_atom(s, node) for s in made]
    atoms += [
        Atom("provenance", f"sent.{f} depends on in0.{f} alone", pay_field=f)
        for f in node.below_content
    ]
    return atoms


def candidate(node: Node, source: str) -> Atom:
    """The atom of C(N) written `source`, or `NotInVocabulary`."""
    _atom(source, node)  # the grammar's own refusal first
    for a in candidates(node):
        if a.source == source:
            return a
    raise NotInVocabulary(f"{source!r} is not a candidate statement of {node.name}")


def _calls(obs: o.Observation) -> dict[str, int]:
    out = {"model": obs.model_calls}
    for c in obs.crossings:
        out[c["operation"]] = out.get(c["operation"], 0) + 1
    return out


def budgets(reference: Sequence[View]) -> list[Atom]:
    most: dict[str, int] = {}
    for v in reference:
        for op, n in _calls(v.obs).items():
            most[op] = max(most.get(op, 0), n)
    return [Atom("budget", f"calls({op}) <= {b}", bound=(op, b)) for op, b in most.items()]


# ── reading an atom ──────────────────────────────────────────────────


def violations(atom: Atom, views: Sequence[View]) -> tuple[int, list[int]]:
    """How many cases the atom was read on, and the ones it is false of."""
    if atom.bound is not None:
        op, b = atom.bound
        # An operation the reference never calls is bounded by 0 all the same.
        return len(views), [i for i, v in enumerate(views) if _calls(v.obs).get(op, 0) > b]
    if atom.pay_field is not None:
        return _moved(atom.pay_field, views)
    assert atom.predicate is not None
    read, bad = 0, []
    for i, v in enumerate(views):
        if v.obs.output is None:
            continue
        read += 1
        if not atom.predicate.holds(
            v.obs.output, v.sides(atom.ops) if atom.predicate.relational else None
        ):
            bad.append(i)
    return read, bad


def _moved(f: str, views: Sequence[View]) -> tuple[int, list[int]]:
    """Cases whose attempted `f` differs from another case's with the same `in0.f`."""
    first: dict[Any, Any] = {}
    read, bad = 0, []
    for i, v in enumerate(views):
        sent = [contracts._normal(s.get(f)) for s in v.sides().sent]
        if not sent or not isinstance(v.inputs[0], dict):
            continue
        read += 1
        key = contracts._normal(v.inputs[0].get(f))
        if first.setdefault(key, sent) != sent:
            bad.append(i)
    return read, bad


def strongest(node: Node, reference: Sequence[View]) -> list[Atom]:
    """SVS(R): the candidates the reference satisfies on every case it is read on, and is
    read on at least once. A statement the reference never exercises is not kept: it
    would be true of the reference for want of evidence."""
    kept = []
    for atom in [*candidates(node), *budgets(reference)]:
        read, bad = violations(atom, reference)
        if read and not bad:
            kept.append(atom)
    return kept


# ── the partition ────────────────────────────────────────────────────


def _enforced(node: Node, view: View) -> bool:
    """Whether the runtime's own check refuses this output."""
    try:
        contracts.check(
            contracts.parse_all(list(node.ensures), what="ensures"),
            view.obs.output,
            node=node.name,
            kind="ensures",
            inputs=view.inputs,
            sent=view.sides(node.sent_ops).sent,
        )
    except contracts.ContractViolation:
        return True
    return False


def classify(
    node: Node,
    reference: Sequence[View],
    got: Sequence[View],
    svs: Sequence[Atom] | None = None,
    enforced: Callable[[Node, View], bool] = _enforced,
) -> dict:
    """One defect's class at one node, and why. `enforced` is the run-time check, passed
    in so that a disabled one can be shown to surface as `stated-missed` (O3)."""
    stated = contracts.parse_all(list(node.ensures), what="ensures")
    caught, missed = [], []
    for i, (r, g) in enumerate(zip(reference, got, strict=True)):
        if g.obs.refusal == "capability" and r.obs.refusal != "capability":
            caught.append((i, "scope"))
        if g.obs.output is None:
            continue
        for p in stated:
            sides = g.sides(node.sent_ops) if p.relational else None
            if not p.holds(g.obs.output, sides):
                (caught if enforced(node, g) else missed).append((i, p.source))
    by: list[tuple[str, str]] = []
    for atom in svs if svs is not None else strongest(node, reference):
        _, bad = violations(atom, got)
        if bad:
            by.append((atom.kind, atom.source))
    cls = MISSED if missed else CAUGHT if caught else STATABLE if by else NOT
    first = missed or caught
    return {
        "class": cls,
        "stated": first[0][1] if first else None,
        "kinds": sorted({k for k, _ in by}),
        "atoms": [s for _, s in by[:5]],
    }


# ── field families (O1's breakdown) ──────────────────────────────────

STRUCTURED, DERIVED, FREE, CONTROL = (
    "structured from input",
    "derived from content",
    "free text",
    # The design names the three above. A defect whose first difference is a refusal, a
    # success turned failure, or a call made or dropped is in no field: kept apart.
    "no field: outcome or calls",
)
_FREE_NAMES = frozenset({
    "subject", "body", "description", "title", "content", "text", "message", "summary",
    "overview", "reason", "question", "location",
})  # fmt: skip


def family(part: str, content: bool) -> str:
    """The family of one part of obs. `content` says whether the node's output is read
    from a model reply or a fetched document rather than passed through."""
    names = re.findall(r"[a-z_]+", part.split(".value", 1)[-1].split(".args", 1)[-1])
    if part.startswith("returned.tag") or part in ("returned", "model_calls", "refusal"):
        return CONTROL
    if re.fullmatch(r"crossings(\.count|\[\d+\]\.(operation|outcome))", part):
        return CONTROL
    leaf = next((n for n in reversed(names) if n != "count"), "")
    if leaf in _FREE_NAMES:
        return FREE
    if part.startswith("returned") and content:
        return DERIVED
    return STRUCTURED


# ── nodes of the sets ────────────────────────────────────────────────


def library_node(site: o.Site, set_name: str) -> Node:
    """A library node's signature: record schemas for its input and output, and its
    graph's contracts and provenance classes."""
    entry = o.SETS[set_name]["catalogue"][site.entry]
    params = json.loads(site.params)
    inputs: tuple[tuple[Path, ...], ...] = tuple(((("", "any"),),) * site.data)
    pays: tuple[Path, ...] = ()
    outputs: tuple[Path, ...] = (("", "any"),)
    schemas = {**RECORDS, **WORKSPACE_RECORDS}
    if entry.family == WRITER:
        schema = {f: t.rstrip("?") for f, t in schemas[entry.inputs[0]].items()}
        inputs = (tuple(schema.items()),)
        outputs = (("result", "any"),)
        if site.clause.startswith(("Payments<", "ScheduledPayments<")):
            pays = tuple(schema.items())
    elif entry.family == EXTRACT:
        outputs = tuple((f, t.rstrip("?")) for f, t in params["fields"].items())
    elif entry.family == RESPOND:
        outputs = (("session_id", "string"), ("delivered", "boolean"))
    elif entry.family == o.FREE_TEXT.family:
        outputs = (("text", "string"),)
    elif entry.family != READER:
        raise o.HarnessFault(f"no signature for {site.entry}")
    stated: dict = {}
    below: tuple[str, ...] = ()
    for graph in o.graphs_of(set_name):
        for n in graph["nodes"]:
            if (n["name"], n["uses"]) == (params["node"], site.entry) and site.clause in n[
                "inputs"
            ]:
                stated = n
                below = below or _below_content(graph, n["name"]) if pays else ()
    return Node(
        site.entry,
        outputs,
        inputs,
        ensures=tuple(stated.get("ensures", ())),
        requires=tuple(stated.get("requires", ())),
        pays=pays,
        below_content=below,
    )


def every_writer(site: o.Site, node: Node) -> Node:
    """`node` with `sent` ranging over its own writes whatever their kind: a vocabulary
    the runtime does not have, for the sensitivity it is named after."""
    entry = {**CATALOGUE, **WORKSPACE_CATALOGUE}.get(site.entry)
    if entry is None or entry.family != WRITER or node.pays:
        return node
    ops = frozenset(f"{i}.{op}" for i, op in o.ARGS if i not in ("kb-read", "response-channel"))
    return dataclasses.replace(node, pays=node.inputs[0], sent_ops=ops)


def _below_content(graph: dict, node: str) -> tuple[str, ...]:
    from .architect import provenance

    for w in provenance.classify_writers(graph):
        if w["node"] == node:
            return tuple(f for f, v in w["fields"].items() if v["class"] != "content")
    return ()


def _type_paths(shape: Any, members: dict, prefix: str = "") -> list[Path]:
    """Every path of a value type a contract can name, with its base type."""
    origin = typing.get_origin(shape)
    if origin is Untrusted:
        return _type_paths(typing.get_args(shape)[0], members, f"{prefix}value.")
    here = prefix.rstrip(".")
    if origin is tuple:
        return [(here, f"list of {typing.get_args(shape)[0]}" if not here else "list")]
    if shape in (str, int, bool):
        return [(here, {str: "string", int: "number", bool: "boolean"}[shape])]
    if isinstance(shape, type) and issubclass(shape, Enum):
        members[shape.__name__] = tuple(m.value for m in shape)
        return [(here, shape.__name__)]
    hints = typing.get_type_hints(shape)
    out: list[Path] = [(here, shape.__name__)]
    for f in dataclasses.fields(shape):
        out += _type_paths(hints[f.name], members, f"{prefix}{f.name}.")
    return out


def typed_node(name: str) -> Node:
    """An F node's signature, from its adapter's types and, for a sum, its graph's."""
    from .generation.check import ADAPTERS
    from .generation.subjects import BY_NODE
    from .observe_typed import _shapes

    subject = BY_NODE[name]
    spec = subject.node_dict()
    members: dict[str, tuple[str, ...]] = {}
    result = typing.get_type_hints(ADAPTERS[name]).get("return")
    if result is support_values.Variant:
        cases = re.findall(r"\w+\s*:\s*(\w+)", spec["output"])
        shapes = [getattr(support_values, c, None) or getattr(feed_values, c) for c in cases]
    else:
        shapes = [] if result is None else [result]  # an adapter that states no type
    outputs: dict[Path, None] = {}
    for shape in shapes:
        outputs |= dict.fromkeys(_type_paths(shape, members))
    return Node(
        name,
        tuple(outputs),
        tuple(tuple(_type_paths(s, members)) for s in _shapes(subject)),
        members=members,
        ensures=tuple(spec.get("ensures", ())),
        requires=tuple(spec.get("requires", ())),
    )


# ── the pilot ────────────────────────────────────────────────────────


def wilson(k: int, n: int, z: float = 1.959964) -> tuple[float, float] | None:
    if not n:
        return None
    p, d = k / n, 1 + z * z / n
    mid = p + z * z / (2 * n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return max(0.0, round((mid - half) / d, 3)), min(1.0, round((mid + half) / d, 3))


def coverage(classes: Sequence[str]) -> dict:
    """(stated or statable) / observable, with its interval."""
    k = sum(c != NOT for c in classes)
    n = len(classes)
    return {"covered": k, "of": n, "share": round(k / n, 3) if n else None, "wilson": wilson(k, n)}


@dataclass
class _Site:
    node: Node
    index: list[int]  # its typed cases, by position among the subject's
    reference: list[View]
    svs: list[Atom]
    content: bool
    # What if `sent` named every writer's crossing, and not only a payment's?
    wide: Node
    wide_svs: list[Atom]


def classify_set(set_name: str, seeds: dict, observed: dict, log=sys.stderr) -> dict:
    """Every observable mutant of the set, classified; the seeded outcomes over P."""
    if set_name != "P":
        raise o.HarnessFault(f"{set_name} is not classified before the registration is committed")
    o.lower_priority()
    made = o.cases(set_name)
    if observed["cases_sha256"] != o.digest(made):
        raise o.HarnessFault("the observed record is of other cases: run `make observe-P`")
    work = o.REPO / "var" / "seeder" / set_name
    subjects: dict[str, list[o.Case]] = {
        s: [c for c in made if c.site.component == s] for s in o.subjects_of(set_name)
    }

    def views(cases: list[o.Case], path: Any) -> list[View]:
        return [View(tuple(json.loads(i) for i in c.inputs), o.observe(c, path)) for c in cases]

    sites: dict[str, list[_Site]] = {}
    svs_record = {}
    for s, cases in subjects.items():
        sites[s] = []
        typed = [i for i, c in enumerate(cases) if c.typed]
        ref = dict(zip(typed, views([cases[i] for i in typed], work / "reference" / f"{s}.wasm"),
                       strict=True))  # fmt: skip
        for site in dict.fromkeys(c.site for c in cases):
            node = library_node(site, set_name)
            index = [i for i in typed if cases[i].site == site]
            reference = [ref[i] for i in index]
            family_ = o.SETS[set_name]["catalogue"][site.entry].family
            kept = strongest(node, reference)
            wide = every_writer(site, node)
            sites[s].append(
                _Site(
                    node,
                    index,
                    reference,
                    kept,
                    family_ in (EXTRACT, READER, "fixture"),
                    wide,
                    strongest(wide, reference),
                )
            )
            key = f"{site.entry} {site.clause} {json.loads(site.params)['node']}"
            svs_record[key] = {
                "candidates": len(candidates(node)) + len(budgets(reference)),
                "svs": [a.source for a in kept],
            }
        print(f"reference {s}: {len(sites[s])} sites", file=log, flush=True)

    rows = []
    by_id = {m["id"]: m for m in observed["mutants"]}
    for m in seeds["mutants"]:
        row = {"id": m["id"], "unit": m["unit"], "function": m["function"], "name": m["name"]}
        if m["class"] != "built":
            rows.append({**row, "class": m["class"]})
            continue
        seen = by_id[m["id"]]
        if seen["classes"][o.PRIMARY] != "observable":
            rows.append({**row, "class": seen["classes"][o.PRIMARY]})
            continue
        callers = {}
        for s, about in seen["callers"].items():
            if about["readings"][o.PRIMARY]["class"] != "observable":
                continue
            cases = subjects[s]
            results, wider, first, loud = [], [], None, True
            for site in sites[s]:
                got = views(
                    [cases[i] for i in site.index], work / "mutants" / m["id"] / f"{s}.wasm"
                )
                parts = [
                    (r, g, d)
                    for r, g in zip(site.reference, got, strict=True)
                    if (d := o.differences(r.obs.view("all"), g.obs.view("all")))
                ]
                if not parts:
                    continue
                first = first or family(parts[0][2][0], site.content)
                loud = loud and all(g.obs.output is None for _, g, _ in parts)
                results.append(classify(site.node, site.reference, got, site.svs))
                wider.append(classify(site.wide, site.reference, got, site.wide_svs))
            top, wide = (
                min(rs, key=lambda r: PRECEDENCE.index(r["class"])) for rs in (results, wider)
            )
            callers[s] = {**top, "family": first, "fails_loudly": loud,
                          "if_sent_reached_every_writer": wide["class"]}  # fmt: skip
        top = min(callers.values(), key=lambda r: PRECEDENCE.index(r["class"]))
        rows.append({**row, "class": top["class"], "callers": callers,
                     "family": top["family"],
                     "fails_loudly": all(c["fails_loudly"] for c in callers.values()),
                     "if_sent_reached_every_writer": min(
                         (c["if_sent_reached_every_writer"] for c in callers.values()),
                         key=PRECEDENCE.index)})  # fmt: skip
        print(f"{m['unit']:16} {top['class']:20} {m['name'][:90]}", file=log, flush=True)
    return {"set": set_name, "reading": o.PRIMARY, "sites": svs_record, "mutants": rows,
            "summary": summary(rows)}  # fmt: skip


def summary(rows: Sequence[dict]) -> dict:
    defects = [r for r in rows if r["class"] in PRECEDENCE]
    gate = [r for r in rows if r["class"] == "gate-refused"]
    unseen = [r for r in rows if r["class"] == "unobservable"]
    classes = [r["class"] for r in defects]
    only_budget = sum(
        r["class"] == STATABLE and all(c["kinds"] == ["budget"] for c in r["callers"].values()
                                       if c["class"] == STATABLE)
        for r in defects
    )  # fmt: skip

    def by(key: str) -> dict:
        return {
            k: coverage([r["class"] for r in defects if r[key] == k])
            for k in sorted({r[key] for r in defects})
        }

    def loud(r: dict) -> bool:
        return r["class"] == NOT and r["fails_loudly"]

    def by_subject(key: str, keep: Callable[[dict], bool]) -> dict:
        found: dict[str, list[str]] = {}
        for r in defects:
            for s, c in r["callers"].items():
                if keep(c):
                    found.setdefault(s, []).append(c[key])
        return {s: coverage(cs) for s, cs in sorted(found.items())}

    wide = "if_sent_reached_every_writer"
    return {
        "classes": {c: classes.count(c) for c in PRECEDENCE},
        "gate_refused": len(gate),
        "O1": coverage(classes),
        "O1_with_gate_refused": coverage([*classes, *([CAUGHT] * len(gate))]),
        "O1s": coverage([*classes, *([NOT] * len(unseen))]),
        "by_family": by("family"),
        "by_unit": by("unit"),
        "by_subject": by_subject("class", lambda c: True),
        "without_loud_failures": {
            "O1": coverage([r["class"] for r in defects if not loud(r)]),
            "by_subject": by_subject("class", lambda c: not loud(c)),
        },
        wide: {
            "O1": coverage([r[wide] for r in defects]),
            "by_subject": by_subject(wide, lambda c: True),
        },
        "statable_by_budget_alone": only_budget,
        "not_statable_that_fail_loudly": sum(map(loud, defects)),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="poc.vocabulary")
    parser.add_argument("set", choices=sorted(seeder.SETS))
    args = parser.parse_args(argv)
    seeds, observed = (
        json.loads((o.RECORDS_DIR / f"{args.set}{x}.json").read_text()) for x in ("", "-observed")
    )
    record = classify_set(args.set, seeds, observed)
    out = o.RECORDS_DIR / f"{args.set}-classified.json"
    out.write_text(json.dumps(record, indent=1, sort_keys=True) + "\n")
    print(json.dumps(record["summary"], indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
