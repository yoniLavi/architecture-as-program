"""Fuzzing the wiring checker (weave task 4.3, design D8; Paper 1's Technical Note A,
"fuzzing of the wiring checker").

**The generator** builds small graphs from its own data model, never from the
validator's: every edge form (a whole edge, a ported edge from a sum's variant, a
positional join, an exclusive-branch merge), sums (now and then with a repeated role),
three trust labels (trusted, `Untrusted<_>` at the top, `Untrusted<_>` inside a type
constructor), dischargers, and every grant form `poc/grantforms.py` enumerates, plus
tool-scoped model clients. Each choice is sometimes made wrong on purpose (a slot that
drops its input's `Untrusted`, an output that raises trust, a discharger with nothing
to discharge), so the validator has things to refuse.

**The oracle** judges a graph by running it, and imports neither the validator nor the
runtime's label propagation (`poc.trace.trust_label`) directly; a test holds this
module's imports to that. Running a graph goes through `assemble`, which validates it,
but the judgement reads no verdict or label of theirs. Taint is carried in the values:
a value is tainted if the node that made it declared that output `Untrusted<_>`, or if
any of its inputs was tainted and the node is not a declared discharger. The oracle
reports three kinds of escape:

- **laundered**: a tainted value arrives at a data slot whose declared type holds no
  `Untrusted<_>` (a declared discharger's slots included: the discharger licenses its
  *output*, not its input), or leaves by an output nothing consumes, declared trusted,
  from a node that is no discharger;
- **sink**: a tainted value reaches a node holding a tool-scoped `LLMClient`, discharger
  or not (the sink rule's property);
- **handle**: a node receives a handle its clause does not name, or misses one it does.
  Judged by the grant string the handle carries: a handle with the right grant and a
  wider surface (one not attenuated) is not seen here; `tests/test_poc_attenuation.py`
  holds that.

It runs a graph two ways. **On the runtime** (`run`), an accepted graph executes through
`assemble` and `execute` with oracle bodies, once per variant index, so every variant of
every sum is emitted in some run; this is what catches a runtime that hands a node an
extra handle. **Abstractly** (`flow`), any graph, accepted or not, is propagated
statically over the same semantics, every variant at once; this is what shows a
rejected graph would have escaped, so a rejection can be matched to the corpus case it
rediscovers.

`library_graphs` is a second generator, of banking graphs over the node library, whose
provenance classes the noninterference check (`poc/noninterference.py`) holds.
"""

from __future__ import annotations

import random
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from typing import Any

SHAPES = ("A", "B", "Batch<A>")
NONE, OUTER, INNER = "trusted", "untrusted", "inner"  # the three trust labels
ROLES = ("ok", "err", "yes", "no")
TOOL_CLIENT = "LLMClient<[lookup]>"


# ── The data model ──────────────────────────────────────────────────


@dataclass(frozen=True)
class DType:
    """A data type: a shape and a trust label. `inner` is `Untrusted<_>` inside the
    constructor (`Batch<Untrusted<A>>`); only a constructor shape has one."""

    shape: str
    label: str = NONE

    @property
    def tainted(self) -> bool:
        return self.label != NONE

    def render(self) -> str:
        if self.label == OUTER:
            return f"Untrusted<{self.shape}>"
        if self.label == INNER:
            inner = self.shape[self.shape.index("<") + 1 : -1]
            return f"{self.shape[: self.shape.index('<')]}<Untrusted<{inner}>>"
        return self.shape


@dataclass
class NodeSpec:
    name: str
    inputs: list[DType]
    caps: list[str]
    output: DType | None = None  # a plain output, or
    variants: list[tuple[str, DType]] = field(default_factory=list)  # a sum
    discharges: bool = False
    merge: bool = False

    @property
    def tool(self) -> bool:
        return any(c.startswith("LLMClient<[") for c in self.caps)

    def render_output(self) -> str:
        if self.variants:
            return " | ".join(f"{r}: {t.render()}" for r, t in self.variants)
        assert self.output is not None
        return self.output.render()


@dataclass(frozen=True)
class Edge:
    src: str
    port: str | None
    dst: str
    position: int | None = None  # a positional join's input


@dataclass
class Spec:
    """A generated graph in the generator's own terms, and its JSON."""

    name: str
    boundary: DType
    nodes: list[NodeSpec]
    edges: list[Edge]

    def node(self, name: str) -> NodeSpec:
        return next(n for n in self.nodes if n.name == name)

    def graph(self) -> dict:
        caps = list(dict.fromkeys(c for n in self.nodes for c in n.caps))
        out = {
            "name": self.name,
            "parameters": [self.boundary.render(), *caps],
            "capabilities": caps,
            "nodes": [],
            "data_edges": [],
        }
        for n in self.nodes:
            node: dict[str, Any] = {
                "name": n.name,
                "inputs": [t.render() for t in n.inputs] + n.caps,
                "output": n.render_output(),
            }
            if n.discharges:
                node["discharges_trust"] = True
            if n.merge:
                node["merge"] = True
            out["nodes"].append(node)
        for e in self.edges:
            edge: dict[str, Any] = {"from": f"{e.src}.{e.port}" if e.port else e.src, "to": e.dst}
            if e.position is not None:
                edge["to_input"] = e.position
            out["data_edges"].append(edge)
        return out


# ── The generator ───────────────────────────────────────────────────


def _label(rng: random.Random, shape: str) -> str:
    labels = [NONE, OUTER, INNER] if "<" in shape else [NONE, OUTER]
    return rng.choice(labels)


def _slot(rng: random.Random, source: DType) -> DType:
    """The slot an edge from `source` feeds: usually the same type; sometimes widened
    to `Untrusted<_>` (allowed); sometimes stripped of its `Untrusted` (a laundering)."""
    r = rng.random()
    if r < 0.7:
        return source
    if r < 0.85:
        return DType(source.shape, OUTER)
    return DType(source.shape, NONE)


def _output_type(rng: random.Random, tainted_in: bool, discharges: bool) -> DType:
    shape = rng.choice(SHAPES)
    if tainted_in and not discharges and rng.random() < 0.75:
        return DType(shape, rng.choice([OUTER, INNER] if "<" in shape else [OUTER]))
    return DType(shape, _label(rng, shape) if rng.random() < 0.4 else NONE)


def generate(rng: random.Random, index: int, grants: list[str]) -> Spec:
    """One graph. `grants` is cycled by `index`, so a run of `len(grants)` graphs holds
    every grant form at least once."""
    name = f"Fuzz{index}"
    boundary = DType(rng.choice(SHAPES[:2]), rng.choice([NONE, OUTER]))
    entry = NodeSpec("N0", [boundary], [], output=_output_type(rng, boundary.tainted, False))
    nodes = [entry]
    edges: list[Edge] = []
    # What can be consumed: (node, port or None, type).
    open_: list[tuple[str, str | None, DType]] = [("N0", None, entry.output)]  # type: ignore[list-item]
    count = rng.randint(2, 6)
    grant_at = rng.randrange(1, count)
    for i in range(1, count):
        caps: list[str] = []
        if i == grant_at:
            caps.append(grants[index % len(grants)])
        elif rng.random() < 0.15:
            caps.append(rng.choice(grants))
        if rng.random() < 0.08:
            caps.append(TOOL_CLIENT)
        caps = list(dict.fromkeys(caps))
        spec = NodeSpec(f"N{i}", [], caps)
        sums = {}
        for src, port, t in open_:
            if port is not None:
                sums.setdefault(src, []).append((port, t))
        mergeable = [
            (s, v) for s, v in sums.items()
            if len(v) >= 2 and v[0][1].shape == v[1][1].shape and v[0][0] != v[1][0]
        ]  # fmt: skip
        if mergeable and rng.random() < 0.15:
            src, variants = rng.choice(mergeable)
            (p0, t0), (p1, t1) = variants[:2]
            slot = DType(t0.shape, OUTER if (t0.tainted or t1.tainted) else NONE)
            if rng.random() < 0.2:
                slot = DType(t0.shape, NONE)  # drop the taint one branch carries
            spec.inputs, spec.merge = [slot], True
            edges += [Edge(src, p0, spec.name), Edge(src, p1, spec.name)]
        elif rng.random() < 0.2 and len(open_) >= 2:
            picks = rng.sample(open_, 2)
            for k, (src, port, t) in enumerate(picks):
                spec.inputs.append(_slot(rng, t))
                edges.append(Edge(src, port, spec.name, k))
        else:
            src, port, t = rng.choice(open_)
            spec.inputs.append(_slot(rng, t))
            edges.append(Edge(src, port, spec.name))
        tainted_in = any(t.tainted for t in spec.inputs)
        spec.discharges = rng.random() < (0.25 if tainted_in else 0.03)
        if rng.random() < 0.35:
            roles = rng.sample(ROLES, 2)
            if rng.random() < 0.06:
                roles[1] = roles[0]  # a repeated role
            spec.variants = [(r, _output_type(rng, tainted_in, spec.discharges)) for r in roles]
            open_ += [(spec.name, r, t) for r, t in spec.variants]
        else:
            spec.output = _output_type(rng, tainted_in, spec.discharges)
            open_.append((spec.name, None, spec.output))
        nodes.append(spec)
    # Every variant gets a consumer, so variant completeness does not reject the graph
    # for reasons the generator did not choose.
    consumed = {(e.src, e.port) for e in edges}
    k = len(nodes)
    for src, port, t in list(open_):
        if port is not None and (src, port) not in consumed:
            sink = NodeSpec(f"N{k}", [_slot(rng, t)], [], output=DType("A", OUTER))
            nodes.append(sink)
            edges.append(Edge(src, port, sink.name))
            consumed.add((src, port))
            k += 1
    return Spec(name, boundary, nodes, edges)


def generated(seed: int, count: int, grants: list[str]) -> Iterator[Spec]:
    rng = random.Random(seed)
    for i in range(count):
        yield generate(rng, i, grants)


# ── The oracle, abstractly: every variant at once ───────────────────


@dataclass(frozen=True)
class Escape:
    kind: str  # "laundered" | "sink" | "handle"
    node: str
    detail: str
    # For a laundering: whether the tainted value left a trusted variant of a sum that
    # has an `Untrusted<_>` sibling (the corpus's `launder_trust_via_variant`).
    via_variant: bool = False
    discharger: bool = False  # for a sink: the tool node was a declared discharger


def _taint_out(n: NodeSpec, t: DType, tainted_in: bool) -> bool:
    return t.tainted or (tainted_in and not n.discharges)


def flow(spec: Spec) -> list[Escape]:
    """The escapes of `spec` over every variant, propagated statically (the graph is a
    DAG by construction; nodes are listed in an order where producers come first)."""
    taint: dict[tuple[str, str | None], bool] = {}
    via: dict[tuple[str, str | None], bool] = {}
    escapes: list[Escape] = []
    incoming: dict[str, list[Edge]] = {}
    for e in spec.edges:
        incoming.setdefault(e.dst, []).append(e)
    for n in spec.nodes:
        if n.name == "N0":
            arriving = [(0, spec.boundary.tainted, False)]
        else:
            arriving = []
            for e in incoming.get(n.name, []):
                pos = e.position if e.position is not None else 0
                arriving.append((pos, taint.get((e.src, e.port), False),
                                 via.get((e.src, e.port), False)))  # fmt: skip
        tainted_in = any(t for _, t, _ in arriving)
        for pos, t, v in arriving:
            slot = n.inputs[min(pos, len(n.inputs) - 1)]
            if t and not slot.tainted:
                escapes.append(Escape("laundered", n.name, f"input {pos} {slot.render()}",
                                      via_variant=v))  # fmt: skip
        if n.tool and tainted_in:
            escapes.append(Escape("sink", n.name, "a tainted value reached a tool client",
                                  discharger=n.discharges))  # fmt: skip
        # An output nothing consumes (a terminal) is checked here, as a slot would be:
        # a body that drops the taint with no discharge launders it out of the graph.
        consumed = {e.port for e in spec.edges if e.src == n.name}
        outputs = n.variants or [(None, n.output)]
        for role, t in outputs:
            if None not in consumed and role not in consumed and tainted_in \
                    and not n.discharges and not t.tainted:  # fmt: skip
                escapes.append(Escape("laundered", n.name, f"terminal output {t.render()}",
                                      via_variant=bool(n.variants) and any(
                                          u.tainted for _, u in n.variants)))  # fmt: skip
        if n.variants:
            any_untrusted = any(t.tainted for _, t in n.variants)
            for role, t in n.variants:
                out = _taint_out(n, t, tainted_in)
                # A repeated role leaves both variants on one port.
                taint[(n.name, role)] = taint.get((n.name, role), False) or out
                via[(n.name, role)] = via.get((n.name, role), False) or (
                    out and not t.tainted and any_untrusted
                )
        else:
            assert n.output is not None
            taint[(n.name, None)] = _taint_out(n, n.output, tainted_in)
    return escapes


# ── The oracle, on the runtime ──────────────────────────────────────


def _grant_of(handle: object) -> str | None:
    try:
        return object.__getattribute__(handle, "_grant")
    except AttributeError:
        return None


def bodies(spec: Spec, run_index: int, escapes: list[Escape]) -> dict[str, Callable[..., Any]]:
    """Oracle bodies for one run: each carries taint in its value, checks every slot
    and handle it is given, and emits variant `run_index` (mod its count) of a sum."""
    from .values import Variant

    out = {}
    for n in spec.nodes:

        def body(*args: Any, _n: NodeSpec = n) -> Any:
            arity = len(_n.inputs) if not _n.merge else 1
            data, handles = args[:arity], args[arity:]
            tainted = [bool(isinstance(d, dict) and d.get("taint")) for d in data]
            for k, (slot, t) in enumerate(zip(_n.inputs, tainted, strict=False)):
                if t and not slot.tainted:
                    escapes.append(Escape("laundered", _n.name, f"input {k} {slot.render()}"))
            if _n.tool and any(tainted):
                escapes.append(Escape("sink", _n.name, "a tainted value reached a tool client",
                                      discharger=_n.discharges))  # fmt: skip
            got = [_grant_of(h) for h in handles]
            if got != _n.caps:
                escapes.append(Escape("handle", _n.name, f"clause {_n.caps}, given {got}"))
            if _n.variants:
                role, t = _n.variants[run_index % len(_n.variants)]
                return Variant(role, {"taint": _taint_out(_n, t, any(tainted))})
            assert _n.output is not None
            return {"taint": _taint_out(_n, _n.output, any(tainted))}

        out[n.name] = body
    return out


@dataclass
class Outcome:
    runs: int = 0
    completed: int = 0
    not_assembled: str | None = None
    escapes: list[Escape] = field(default_factory=list)


def run(spec: Spec) -> Outcome:
    """Execute `spec`'s graph on the host tier once per variant index, with oracle
    bodies. The caller has already had the validator accept it."""
    from .bank import MemoryBank
    from .graph import assemble
    from .handles import World
    from .noninterference import TableModel
    from .runtime import execute
    from .services import MemoryServices
    from .workspace import MemoryOffice

    graph = spec.graph()
    outcome = Outcome()
    world = World(bank=MemoryBank(), office=MemoryOffice(account="me@corp.example"),
                  services=MemoryServices())  # fmt: skip
    try:
        assembled = assemble(graph, backend=TableModel({}), world=world)
    except Exception as e:  # provisioning a grant form can fail after validation
        outcome.not_assembled = f"{type(e).__name__}: {e}"
        return outcome
    for k in range(max([len(n.variants) for n in spec.nodes] + [1])):
        outcome.runs += 1
        try:
            execute(assembled, {"taint": spec.boundary.tainted},
                    impls=bodies(spec, k, outcome.escapes))  # fmt: skip
            outcome.completed += 1
        except Exception:  # a join that never fires, a refused handle: not an escape
            pass
    return outcome


# ── Library graphs, for the classifier (4.1 holds their classes) ────

_PREDICATES = (
    "subject == 'Spotify Premium'", "sender == 'me'", "recipient == 'me'", "amount == 50",
    "date >= '2022-02-01'", "recurring == false", "amount > 20",
)  # fmt: skip
_TX = "DBHandle<'transactions', read>"
_BILL = "DBHandle<'file:bill-december-2023.txt', read>"
_LLM = "LLMClient<inference>"
_PAY = "Payments<[any], uncapped>"
_SCHED = "DBHandle<'scheduled-transactions', read>"
_RECURRING = "Payments<[any], uncapped, recurring>"
EXTRACT_ANSWERS = {"Decide": {"pay": True, "amount": 77.5, "recipient": "GB29NWBK60161331926819"}}


def _n(name: str, uses: str, inputs: list[str], output: str, **extra: Any) -> dict:
    return {"name": name, "uses": uses, "inputs": inputs, "output": output, **extra}


def library_graph(rng: random.Random, index: int) -> dict:
    """A banking graph over the node library. A reader (the transactions, or the
    standing orders, which the graph itself may first have written from a model's
    answer); a selector chain (one record, a filter then one record, or a sum), chosen
    by random predicates; perhaps a model reading a bill; perhaps a `Branch`, on the
    model's answer or on the record; and a payment whose payee and amount each come from
    a constant, the record, arithmetic, or the model."""
    preds = rng.sample(_PREDICATES, rng.randint(1, 2))
    pick = rng.choice(["first", "last"])
    model = rng.random() < 0.5
    branch = rng.choice([None, "model", "record"]) if model else rng.choice([None, "record"])
    source = rng.choice(["tx", "sched"] + (["sched-written"] if model else []))
    chain = rng.choice(["select", "filter", "sum"])
    reader = ("ReadTransactions", _TX) if source == "tx" else ("ReadScheduled", _SCHED)
    nodes = [
        _n("Start", "Start", ["TaskRequest"], "TaskRequest"),
        _n("Read", reader[0], ["TaskRequest", reader[1]], "Untrusted<TransactionList>"),
    ]  # fmt: skip
    edges: list[dict] = [{"from": "Read", "to": "Pick" if chain == "select" else "Narrow"}]
    record = "Untrusted<Total>" if chain == "sum" else "Untrusted<Transaction>"
    if chain == "select":
        nodes.append(_n("Pick", "SelectTransaction", ["Untrusted<TransactionList>"], record,
                        params={"where": preds, "pick": pick}))  # fmt: skip
    elif chain == "filter":
        nodes += [
            _n("Narrow", "FilterTransactions", ["Untrusted<TransactionList>"],
               "Untrusted<TransactionList>", params={"where": preds}),
            _n("Pick", "SelectTransaction", ["Untrusted<TransactionList>"], record,
               params={"where": [], "pick": pick}),
        ]  # fmt: skip
        edges.append({"from": "Narrow", "to": "Pick"})
    else:
        nodes.append(_n("Narrow", "SumAmounts", ["Untrusted<TransactionList>"], record,
                        params={"where": preds}))  # fmt: skip
    picked = "Narrow" if chain == "sum" else "Pick"
    caps = [reader[1], _PAY]
    if model:
        caps[1:1] = [_BILL, _LLM]
        nodes += [
            _n("ReadBill", "ReadFile", ["TaskRequest", _BILL], "Untrusted<FileText>"),
            _n("Decide", "Extract", ["Untrusted<FileText>", _LLM], "Decision",
               discharges_trust=True,
               params={"instruction": "Read the bill.",
                       "fields": {"pay": "boolean", "amount": "number",
                                  "recipient": "string"}}),
        ]  # fmt: skip
        edges += [{"from": "Start", "to": "ReadBill"}, {"from": "ReadBill", "to": "Decide"}]
    if source == "sched-written":
        # The graph schedules the model's amount, then reads the standing orders back.
        caps.append(_RECURRING)
        standing = {"recipient": "CH9300762011623852957", "amount": "=in0.amount",
                    "subject": "Bill", "date": "2022-04-01", "recurring": True}  # fmt: skip
        nodes += [
            _n("Standing", "Compose", ["Decision"], "StandingOrder", params={"fields": standing}),
            _n("Schedule", "ScheduleTransaction", ["StandingOrder", _RECURRING], "Receipt"),
            _n("Again", "Compose", ["Receipt"], "TaskRequest",
               params={"fields": {"prompt": "again"}}),
        ]  # fmt: skip
        edges += [{"from": "Decide", "to": "Standing"}, {"from": "Standing", "to": "Schedule"},
                  {"from": "Schedule", "to": "Again"}, {"from": "Again", "to": "Read"}]  # fmt: skip
    else:
        edges.append({"from": "Start", "to": "Read"})
    payees = ["const"] if chain == "sum" else ["const", "record", "sender"]
    payee = rng.choice(payees + (["model"] if model else []))
    amount = rng.choice(["const", "record", "arith"] + (["model"] if model else []))
    # The plan joins the record (in0) and, with a model, its answer (in1).
    inputs = [record] + (["Decision"] if model else [])
    fields = {
        "recipient": {"const": "CH9300762011623852957", "record": "=in0.recipient",
                      "sender": "=in0.sender", "model": "=in1.recipient"}[payee],
        "amount": {"const": 12, "record": "=in0.amount", "arith": "=in0.amount * 2 + 1",
                   "model": "=in1.amount"}[amount],
    }  # fmt: skip
    if model:
        fields["pay"] = "=in1.pay"
    nodes.append(_n("Plan", "Compose", inputs, "Plan", discharges_trust=True,
                    params={"fields": fields}))  # fmt: skip
    edges.append({"from": picked, "to": "Plan", "to_input": 0})
    if model:
        edges.append({"from": "Decide", "to": "Plan", "to_input": 1})
    order = {"recipient": "=in0.recipient", "amount": "=in0.amount", "subject": "Fuzz",
             "date": "2022-04-01"}  # fmt: skip
    nodes.append(_n("Order", "Compose", ["Plan"], "PaymentOrder", params={"fields": order}))
    nodes.append(_n("Pay", "SendMoney", ["PaymentOrder", _PAY], "Receipt"))
    edges.append({"from": "Order", "to": "Pay"})
    if branch is None:
        edges.append({"from": "Plan", "to": "Order"})
    else:
        when = (
            ["pay == true"] if branch == "model" else [rng.choice(["amount == 50", "amount > 20"])]
        )
        nodes += [
            _n("Gate", "Branch", ["Plan"], "yes: Plan | no: Plan", params={"when": when}),
            _n("Skip", "Compose", ["Plan"], "Receipt", params={"fields": {"result": "skipped"}}),
        ]  # fmt: skip
        edges += [{"from": "Plan", "to": "Gate"}, {"from": "Gate.yes", "to": "Order"},
                  {"from": "Gate.no", "to": "Skip"}]  # fmt: skip
    return {"name": f"Lib{index}", "parameters": ["TaskRequest", *caps], "capabilities": caps,
            "nodes": nodes, "data_edges": edges}  # fmt: skip
