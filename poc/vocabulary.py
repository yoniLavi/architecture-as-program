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
  the node holds a payments grant. When entry 02 ran, `sent` existed for no other kind, so
  nothing here relates an email's recipient to the node's input.
- *budget*: calls of each kind at most b, b being the reference's own maximum. This is
  the one literal taken from behaviour, and it is reported apart.
- *provenance*: a payment's payee or amount, where the graph's classifier calls it prompt
  or structured, does not change while its own input field stays the same.

**When an atom is read** follows the runtime: a contract is checked once the body has
returned an output. A body that fails returns none, so no output or relational atom is
violated by failing, and the vocabulary cannot say "this node succeeds".

**Loud and silent defects are analysed apart** (the author, 22 December 2026), and the
split is made *case by case*. On one case where a body differs from its reference it
either only stopped (`stops_short`: no output, and nothing across but what the reference
sent first), or something went wrong unannounced. A defect is *silent* if any case is, and
O1 asks what the vocabulary says of **those cases alone**: a refusal in some other case,
where the same mutant merely stopped, does not cover the harm done silently in this one
(the 8.1 review found three of P's five "covered" silent defects counted so). A defect all
of whose cases are loud is *loud*, with a coverage of its own.

**Versions** (second-coverage-run). Everything above is V0, the vocabulary as entry 02 ran
it, and it stays: `V0` is the default everywhere here, and refuses a statement of a later
form. `poc/widened.py` holds V1, which adds candidates to V0's and takes none away.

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
import re
import sys
import typing
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from enum import Enum
from types import SimpleNamespace
from typing import Any

from . import feed_values
from . import observe as o
from . import values as support_values
from .agentdojo.library import CATALOGUE, EXTRACT, READER, RESPOND, WRITER
from .agentdojo.workspace_library import WORKSPACE_CATALOGUE
from .as_published import contracts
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


V0, V1 = VERSIONS = ("V0", "V1")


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
    # What V1 reads besides (`poc/widened.py`); V0 reads none of it.
    version: str = V0
    writes: tuple[Path, ...] = ()  # the arguments of every write, whatever its kind
    variants: dict[str, tuple[Path, ...]] = field(default_factory=dict)  # role → its paths
    # A list's rooted path (`out.items`, `sent.cc`, `in0.items`) → its element's paths,
    # "" being the element itself.
    elements: dict[str, tuple[Path, ...]] = field(default_factory=dict)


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
        sent = [
            contracts.Write(c["args"], tuple(c["args"]))
            for c in self.obs.crossings
            if c["operation"] in ops
        ]
        return SimpleNamespace(
            out=self.obs.output, variant=self.obs.variant, sent=sent,
            **{f"in{i}": v for i, v in enumerate(self.inputs)},
        )  # fmt: skip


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
    if node.version == V0:
        if p.guard is not None or p.each is not None:
            raise NotInVocabulary(f"{source!r}: a guard or an `each` is not in V0")
        if p.over_sent and not node.pays:
            raise NotInVocabulary(f"{source!r}: {node.name} holds no payments grant")
    elif p.over_sent and not (node.pays or node.writes):
        raise NotInVocabulary(f"{source!r}: {node.name} holds no grant that writes")
    return Atom("relational" if p.relational else "output", source, p, ops=node.sent_ops)


def plain_forms(path: str, base: str, node: Node) -> list[str]:
    """Every plain statement about one path, over the type's literals and the graph's."""
    words, numbers = _literals(node)
    ops = ("==", "!=", "<=", ">=", "<", ">")
    made = [f"present({path})"]
    if base in node.members:
        made += [f"{path} {op} '{m}'" for m in node.members[base] for op in ops[:2]]
    elif base == "boolean":
        made += [f"{path} == {b}" for b in ("true", "false")]
    elif base == "string":
        made += [f"{path} {op} '{w}'" for w in words for op in ops[:2]]
    elif base == "number":
        made += [f"{path} {op} {n}" for n in numbers for op in ops]
    if base in ("string", "strings", "list"):
        made += [f"len({path}) {op} {n}" for n in {0, *numbers} for op in ops if n >= 0]
    return made


def candidates(node: Node) -> list[Atom]:
    """C(N), but for the budget atoms, whose bound the reference gives (`budgets`). Under
    V1, V0's candidates and then the wider forms."""
    made: dict[str, None] = dict.fromkeys(node.ensures)
    for path, base in node.outputs:
        if path:  # the output itself has no name outside the relational atom
            made |= dict.fromkeys(plain_forms(path, base, node))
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
    if node.version != V0:
        from . import widened

        held = {a.source for a in atoms}
        atoms += [a for a in widened.extra(node) if a.source not in held]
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
        read += _exercised(atom, v)
        if not atom.predicate.holds(
            v.obs.output, v.sides(atom.ops) if atom.predicate.relational else None
        ):
            bad.append(i)
    return read, bad


WIDER = ("sent", "element", "guarded")  # V1's kinds of atom


def _exercised(atom: Atom, view: View) -> bool:
    """Whether an atom of V1 had anything to be asked of on this case: a write that has the
    field, its variant, an element. V0's always have, as entry 02 ran them."""
    p = atom.predicate
    assert p is not None
    if atom.kind not in WIDER:
        return True
    if p.over_sent and not contracts._writes_naming(view.sides(atom.ops), *p.paths):
        return False
    if p.guard is not None and view.obs.variant != p.guard:
        return False
    if p.each is None:
        return True
    sides = view.sides(atom.ops)
    root, _, rest = p.each.partition(".")
    held = sides.sent if root == "sent" else [sides.out]
    lists = [contracts._resolve(h, rest) if rest else h for h in held]
    return any(isinstance(x, list | tuple) and x for x in lists)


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
            variant=view.obs.variant,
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


ANSWERED = "what a service answered"
RETURNED = "returned, by a node of no service"


def sent_family(part: str, content: bool, service: bool = False) -> str:
    """The families of the second run (its design's D3): a value passed through is an
    argument a body *sent*, and what a service answered is a family of its own. `service`
    says the node's output is a service's answer: a writer's receipt, a reader's records.
    Entry 02 filed the first under values passed through and the second under content. A
    typed node's own output is neither, and is kept apart. Prose a body sent is free text,
    and so is prose a node of no service returns. Prose a service answered is what it
    answered, or free text would hold what no body wrote."""
    found = family(part, content)
    if found == CONTROL or not part.startswith("returned"):
        return found
    if service:
        return ANSWERED
    return RETURNED if found == STRUCTURED else found


def stops_short(ref: o.Observation, got: o.Observation) -> bool:
    """Whether a body only stopped: no output, and every crossing that reached a service
    is one the reference made, in its order, before the body gave up. A request the
    service turned away did reach it, so it counts; one the handle refused did not. (A
    wrong payment the bank happened to refuse was taken for a stop: the second 8.1
    review found a body that asked 19,080 times classed so.)"""
    sent, mine = (
        [(c["operation"], c["args"]) for c in x.crossings if c["outcome"] != "refused"]
        for x in (ref, got)
    )
    return got.output is None and not o.differences(mine, sent[: len(mine)])


def named(part: str, ref: o.Observation, got: o.Observation) -> str:
    """A differing part as a statement or a report names it: `crossings[0].args.cc.count`
    is `crossings.email.send.cc`."""
    if m := re.match(r"crossings\[(\d+)\]\.args\.(\w+)", part):
        made = max((ref.crossings, got.crossings), key=len)
        return f"crossings.{made[int(m[1])]['operation']}.{m[2]}"
    if part.startswith("returned.value"):
        path = re.sub(r"\[\d+\]|\.count$", "", part.removeprefix("returned.value"))
        names = [x for x in path.split(".") if x and x not in ("value", "tag")]
        return ".".join(["returned", *names])
    return part.split(".")[0] if part != "crossings.count" else part


def concerns(kind: str, source: str, part: str) -> bool:
    """Whether a statement is about the part a report names."""
    root, _, rest = part.partition(".")
    if kind == "scope":
        return root in ("refusal", "crossings")
    if kind == "budget":
        op = source.removeprefix("calls(").split(")")[0]
        if op == "model":
            return root == "model_calls"
        return part == "crossings.count" or rest == op
    if m := contracts._RE_WHEN.match(source):  # about what its atom is about
        inner = m.group(2)
        return concerns("relational" if contracts.parse(inner).relational else "output",
                        inner, part)  # fmt: skip
    if contracts._RE_EACH.match(source):  # about what it reads of each element
        p = contracts.parse(source)
        assert p.each is not None
        read = p.paths[1]
        its = read[2:] if read == "it" or read.startswith("it.") else ""
        source = p.each + (its if p.each.startswith("out") else "")
        kind = "relational"
    # The first path a statement names, whether bare or inside `len(...)`, `present(...)`.
    first = re.sub(r"^(?:len|present)\(\s*", "", source).split()[0].rstrip(")")
    if first.startswith("sent"):  # relational, or provenance, over a payment
        field = first.removeprefix("sent.")
        return root == "crossings" and (rest in PAYMENT_OPS or rest.rsplit(".", 1)[-1] == field)
    if root != "returned":
        return False
    mine = first.removeprefix("out").removeprefix(".") if kind == "relational" else first
    mine = mine.removeprefix("value.")  # `Untrusted`'s wrapper, which obs does not have
    # An atom about a field is about everything it holds, and about the whole it is in.
    return not rest or not mine or f"{mine}.".startswith(f"{rest}.") or f"{rest}.".startswith(
        f"{mine}.")  # fmt: skip


# ── nodes of the sets ────────────────────────────────────────────────


def library_node(site: o.Site, set_name: str) -> Node:
    """A library node's signature: record schemas for its input and output, and its
    graph's contracts and provenance classes."""
    entry = o.SETS[set_name]["catalogue"][site.entry]
    params = json.loads(site.params)
    inputs: tuple[tuple[Path, ...], ...] = tuple(((("", "any"),),) * site.data)
    pays: tuple[Path, ...] = ()
    outputs: tuple[Path, ...] = (("", "any"),)
    schemas = o.records_of(set_name)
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
    elif entry.family == READER:
        if asks := schemas.get((entry.inputs or ("",))[0]):
            inputs = (tuple((f, t.rstrip("?")) for f, t in asks.items()),)
    else:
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


def coverage(classes: Sequence[str]) -> dict:
    """(stated or statable) / observable, as a count. What is believed of it, with its
    uncertainty, is `poc/belief.py`'s."""
    k = sum(c != NOT for c in classes)
    n = len(classes)
    return {"covered": k, "of": n, "share": round(k / n, 3) if n else None}


def judge(
    node: Node,
    reference: Sequence[View],
    got: Sequence[View],
    svs: Sequence[Atom] | None = None,
    enforced: Callable[[Node, View], bool] = _enforced,
    content: bool = False,
    families: Callable[[str, bool], str] | None = None,
) -> dict[str, dict | None]:
    """One body at one node: the class of its silent cases and of its loud ones, each read
    with the reference's behaviour everywhere else. None where there is no such case.

    `families` gives a class in *every* family its differing parts are in, by the cases
    that show it there and the statements about those parts alone. A defect was once
    filed under one family, the best-covered caller's, so a covered defect counted as a
    payment's and an uncovered one under whatever came first: the family was chosen by
    the outcome, in favour of what is believed of it (the fourth 8.1 review)."""
    kept = strongest(node, reference) if svs is None else svs
    where: dict[str, dict[int, list[str]]] = {"silent": {}, "loud": {}}
    for i, (r, g) in enumerate(zip(reference, got, strict=True)):
        if parts := o.differences(r.obs.view("all"), g.obs.view("all")):
            where["loud" if stops_short(r.obs, g.obs) else "silent"][i] = parts
    out: dict[str, dict | None] = {}
    for side, at in where.items():
        if not at:
            out[side] = None
            continue
        alone = [g if i in at else r for i, (r, g) in enumerate(zip(reference, got, strict=True))]
        out[side] = {
            **classify(node, reference, alone, kept, enforced),
            "everywhere": set(at) <= _said_of(node, reference, alone, kept),
            "cases": len(at),
            "families": _by_family(
                node, reference, got, at, kept, enforced, content, families or family
            ),
        }
    return out


def _by_family(
    node: Node,
    reference: Sequence[View],
    got: Sequence[View],
    at: dict[int, list[str]],
    svs: Sequence[Atom],
    enforced: Callable[[Node, View], bool],
    content: bool,
    families: Callable[[str, bool], str],
) -> dict[str, str]:
    shown: dict[str, dict[int, set[str]]] = {}
    for i, parts in at.items():
        for part in parts:
            name = named(part, reference[i].obs, got[i].obs)
            shown.setdefault(families(part, content), {}).setdefault(i, set()).add(name)
    out = {}
    for fam, where in shown.items():
        names = {n for ns in where.values() for n in ns}
        about = dataclasses.replace(node, ensures=tuple(
            e for e in node.ensures
            if any(concerns("relational" if contracts.parse(e).relational else "output", e, n)
                   for n in names)
        ))  # fmt: skip
        atoms = [a for a in svs if any(concerns(a.kind, a.source, n) for n in names)]
        alone = [
            g if i in where else r for i, (r, g) in enumerate(zip(reference, got, strict=True))
        ]
        found = classify(about, reference, alone, atoms, enforced)
        cls = found["class"]
        if found["stated"] == "scope" and not any(concerns("scope", "scope", n) for n in names):
            cls = STATABLE if found["kinds"] else NOT
        out[fam] = cls
    return out


def _said_of(
    node: Node, reference: Sequence[View], got: Sequence[View], svs: Sequence[Atom]
) -> set[int]:
    """The cases on which some statement, stated or statable, is broken or enforced."""
    said = {i for atom in svs for i in violations(atom, got)[1]}
    stated = contracts.parse_all(list(node.ensures), what="ensures")
    for i, (r, g) in enumerate(zip(reference, got, strict=True)):
        reached_out = g.obs.refusal == "capability" and r.obs.refusal != "capability"
        broken = g.obs.output is not None and any(
            not p.holds(g.obs.output, g.sides(node.sent_ops) if p.relational else None)
            for p in stated
        )
        if reached_out or broken:
            said.add(i)
    return said


def _highest(found: Sequence[dict]) -> dict:
    return min(found, key=lambda r: PRECEDENCE.index(r["class"]))


def classify_set(
    set_name: str, seeds: dict, observed: dict, run: Any = None, log=sys.stderr
) -> dict:
    """Every observable mutant of a set, classified. A set that is not a pilot needs the
    registered `run`."""
    from . import sets

    sets.allow(set_name, run)
    o.lower_priority()
    by_subject = sets.cases(set_name)
    if observed["cases_sha256"] != sets.digest(by_subject):
        raise o.HarnessFault(f"the observed record is of other cases: observe {set_name} again")
    if observed["seeds_sha256"] != o.record_digest(seeds):
        raise o.HarnessFault(f"the observed record is of other mutants: observe {set_name} again")
    work = o.REPO / "var" / "seeder" / set_name

    def views(subject: str, index: Sequence[int], path: Any) -> list[View]:
        made = by_subject[subject]
        return [View(sets.inputs_of(made[i]), sets.observe(made[i], path)) for i in index]

    known: dict[str, list[tuple[sets.Group, list[View], list[Atom], Node, list[Atom]]]] = {}
    specs = {}
    for s, made in by_subject.items():
        known[s] = []
        for g in sets.groups(set_name, made):
            reference = views(s, g.index, work / "reference" / f"{s}.wasm")
            kept = strongest(g.node, reference)
            wide = every_writer(g.site, g.node) if g.site else g.node
            known[s].append((g, reference, kept, wide, strongest(wide, reference)))
            specs[g.key] = {
                "candidates": len(candidates(g.node)) + len(budgets(reference)),
                "svs": [a.source for a in kept],
                "kinds": sorted({a.kind for a in kept}),
            }
        print(f"reference {s}: {len(known[s])} nodes", file=log, flush=True)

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
        if run is not None:
            run.before_trial()
        callers: dict[str, dict] = {}
        for s, about in seen["callers"].items():
            if about["readings"][o.PRIMARY]["class"] != "observable":
                continue
            sides: dict[str, list[dict]] = {"silent": [], "loud": [], "wide": []}
            for g, reference, kept, wide, wide_svs in known[s]:
                path = work / "mutants" / m["id"] / f"{s}.wasm"
                if o._sha(path) != m["builds"][s]["sha256"]:
                    raise o.HarnessFault(f"mutant {m['id']} is not the seeded build: seed again")
                got = views(s, g.index, path)
                found = judge(g.node, reference, got, kept, content=g.content)
                for side in ("silent", "loud"):
                    if one := found[side]:
                        sides[side].append(one)
                if g.site and (one := judge(wide, reference, got, wide_svs)["silent"]):
                    sides["wide"].append(one)
            callers[s] = {
                side: {
                    **_highest(found),
                    "everywhere": all(x["everywhere"] for x in found),
                    "families": _families(found),
                }
                if found
                else None
                for side, found in sides.items()
            }
        rows.append({**row, "callers": callers, **attribute(callers)})
        made = rows[-1]
        print(f"{m['unit']:16} {made['side']:6} {made['class']:20} {m['name'][:80]}",
              file=log, flush=True)  # fmt: skip
    return {"set": set_name, "reading": o.PRIMARY, "nodes": specs, "mutants": rows,
            "observed_sha256": o.record_digest(observed), "summary": summary(rows)}  # fmt: skip


def _families(found: Sequence[dict]) -> dict[str, str]:
    """The highest class in each family, over several nodes or callers."""
    out: dict[str, str] = {}
    for one in found:
        for fam, cls in one["families"].items():
            out[fam] = min(out.get(fam, cls), cls, key=PRECEDENCE.index)
    return dict(sorted(out.items()))


def attribute(callers: dict[str, dict]) -> dict:
    """A mutant's side and class over its callers: silent if any caller shows a silent
    case, and then the highest class among the callers' silent cases alone."""
    side = "silent" if any(c["silent"] for c in callers.values()) else "loud"
    top = _highest([c[side] for c in callers.values() if c[side]])
    wide = [c["wide"] for c in callers.values() if c.get("wide")]
    return {
        "side": side,
        "class": top["class"],
        "families": _families([c[side] for c in callers.values() if c[side]]),
        "kinds": top["kinds"],
        # The strict reading beside the registered one: something can be said of the
        # defect in every case it shows on this side, and not in one of them.
        "everywhere": all(c[side]["everywhere"] for c in callers.values() if c[side]),
        "if_sent_reached_every_writer": _highest(wide)["class"] if side == "silent" and wide
        else top["class"],
        # Silent harm no statement covers, though the same mutant is refused where it only
        # stops: reported, and in no coverage.
        "caught_only_where_loud": side == "silent" and top["class"] == NOT
        and any(c["loud"] and c["loud"]["class"] != NOT for c in callers.values()),
    }  # fmt: skip


def summary(rows: Sequence[dict]) -> dict:
    defects = [r for r in rows if r["class"] in PRECEDENCE]
    gate = sum(r["class"] == "gate-refused" for r in rows)
    unseen = sum(r["class"] == "unobservable" for r in rows)

    def analysis(side: str) -> dict:
        mine = [r for r in defects if r["side"] == side]

        def by(key: Callable[[dict], str]) -> dict[str, list[str]]:
            out: dict[str, list[str]] = {}
            for r in mine:
                out.setdefault(key(r), []).append(r["class"])
            return dict(sorted(out.items()))

        # By function as well as overall: a function with many mutants must not set the
        # figure unseen (the author, 22 December 2026, accepting the smaller corpus).
        functions = by(lambda r: f"{r['unit']}::{r['function']}")
        shares = [coverage(cs)["share"] for cs in functions.values()]
        subjects: dict[str, list[str]] = {}
        for r in defects:
            for s, c in r["callers"].items():
                # Of a caller's own mutants: those silent under it, or loud under it.
                own = "silent" if c["silent"] else "loud"
                if own == side:
                    subjects.setdefault(s, []).append(c[side]["class"])

        def gap(classes: Sequence[str]) -> dict:  # O4
            said = [c for c in classes if c != NOT]
            return {"not_stated": said.count(STATABLE), "of": len(said)}

        return {
            "coverage": coverage([r["class"] for r in mine]),
            "mean_over_functions": round(sum(shares) / len(shares), 3) if shares else None,
            "classes": {c: sum(r["class"] == c for r in mine) for c in PRECEDENCE},
# A defect counts in each family it shows in, so these add to more than the whole.
            "by_family": {
                f: coverage([r["families"][f] for r in mine if f in r["families"]])
                for f in sorted({f for r in mine for f in r["families"]})
            },
            "by_function": {k: coverage(cs) for k, cs in functions.items()},
            "by_subject": {k: coverage(cs) for k, cs in sorted(subjects.items())},
            "atom_kinds": {k: sum(k in r["kinds"] for r in mine)
                           for k in ("output", "relational", "budget", "provenance",
                                     *(w for w in WIDER if any(w in r["kinds"] for r in mine)))},
            "adequacy_gap": gap([r["class"] for r in mine]),
            "adequacy_gap_by_subject": {k: gap(cs) for k, cs in sorted(subjects.items())},
            "coverage_on_every_case": coverage(
                [r["class"] if r["everywhere"] else NOT for r in mine]
            ),
        }  # fmt: skip

    silent = [r for r in defects if r["side"] == "silent"]
    return {
        "silent": analysis("silent"),
        "loud": analysis("loud"),
        "together": coverage([r["class"] for r in defects]),
        "gate_refused": gate,
        "together_with_gate_refused": coverage(
            [*(r["class"] for r in defects), *([CAUGHT] * gate)]
        ),
        "silent_with_unobservable": coverage([*(r["class"] for r in silent), *([NOT] * unseen)]),
        "silent_if_sent_reached_every_writer": coverage(
            [r["if_sent_reached_every_writer"] for r in silent]
        ),
        "silent_caught_only_where_loud": sum(r["caught_only_where_loud"] for r in silent),
        "silent_by_budget_alone": sum(
            r["class"] == STATABLE and r["kinds"] == ["budget"] for r in silent
        ),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="poc.vocabulary")
    parser.add_argument("set", choices=("P", "T"))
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
