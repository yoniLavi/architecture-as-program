"""Signal-graph executor.

Propagates a boundary input value through an `AssembledGraph`. Execution is a
data-driven walk: deliver a value to a node, run its implementation with its
declared capability handles, then route the output along the matching edges
(selecting the variant for sum-typed outputs).

Fan-in exists in two restricted forms, and no others. A **join** is a node with
several data inputs, each fed by exactly one edge naming its position; it runs
once, when every position holds a value, and receives them by position. A
**per-item map** is a sub-graph node declaring `each`: the sub-graph is run once
per element of a list, each element in its own isolated run. What is still
refused is a second arrival at one input — merging streams, where the result
would depend on arrival order.

A node whose name resolves to another graph is a **sub-graph node**: its body is
that graph. It is executed by assembling and running the referenced graph as a
nested unit — the same `assemble`, the same `execute` — so composition adds no
second execution model. What the parent routes to that node is exactly what the
sub-graph gets: the handles are supplied to the nested assembly, and since
`execute` holds no backend to provision from, a sub-graph *cannot* mint authority
of its own. Confinement across the boundary is a property of the plumbing rather
than a rule someone has to remember. A handle wider than the sub-graph declares is
attenuated on the way in (`poc/attenuate.py`), so the child holds the authority
its own signature names, not the parent's.

The executor records a trace of which nodes ran and what each received, so tests
and the demo can inspect exactly what reached each node — in particular, what the
tool-capable node received as input.
"""

from __future__ import annotations

import copy
import time
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field

import outward_calls
from type_parser import TApp, TList, TName, TString, parse_type

from . import contracts, proved
from .attenuate import AttenuationError, BindError, attenuate, bind_from
from .graph import (
    TIER_CONTRACT,
    TIER_GRAPH,
    TIER_SANDBOX,
    AssembledGraph,
    AssemblyError,
    Node,
    assemble,
    graphs_by_name,
    validate_graph_dicts,
)
from .handles import BudgetExhausted, WallTime, arrived, clock_of, time_limit
from .nodes import REGISTRY
from .remaining import Left, Plan
from .sandbox.feed_nodes import FEED_SANDBOX_REGISTRY
from .sandbox.interfaces import UnmappedCapability, interface_for
from .sandbox.nodes import SANDBOX_REGISTRY
from .sandbox.proved_nodes import PROVED_SANDBOX_REGISTRY
from .trace import CROSSED, GraphTrace, NodeTrace, RecordingHandle, TraceCollector, trust_label
from .values import Variant

# Every confined-tier port the executor can run: the customer-support graph's, the
# feed-triage graphs', and the shells around proved cores. The registries stay separate at
# their source because they are reported by different evaluations.
_CONFINED = {**SANDBOX_REGISTRY, **FEED_SANDBOX_REGISTRY, **PROVED_SANDBOX_REGISTRY}

# How a sub-graph reference resolves to a graph. Defaults to the canonical graphs
# on disk (by declared name, not filename); tests supply their own.
GraphResolver = Callable[[str], "dict | None"]
Bodies = Mapping[str, Mapping[str, Callable[..., object]]]  # graph → node → its body


@dataclass
class ExecutionResult:
    terminals: dict[str, object] = field(default_factory=dict)
    # node name → the data value it received as input
    received: dict[str, object] = field(default_factory=dict)
    order: list[str] = field(default_factory=list)
    # node name → the enforcement tier that ran it ("host" | "sandbox" | "graph")
    tiers: dict[str, str] = field(default_factory=dict)
    # sub-graph node name → the nested run's own result, so a composed execution
    # can be inspected at both altitudes.
    subgraphs: dict[str, ExecutionResult] = field(default_factory=dict)
    # per-item node name → one nested result per list element, in list order.
    elements: dict[str, list[ExecutionResult]] = field(default_factory=dict)
    # The structured, schema-pinned trace of this run: nodes in execution order,
    # their tiers, trust labels, and capability crossings, with sub-graph runs
    # nested. The machine-readable form of what the fields above expose piecemeal.
    # `execute` always replaces this; the empty default keeps it non-optional for
    # readers (a bare `ExecutionResult()` has an empty, well-formed trace).
    trace: GraphTrace = field(default_factory=lambda: GraphTrace(graph=""))


class ExecutionError(RuntimeError):
    pass


# ── Crossing attribution: interface and instance name for the trace ──────────


def _crossing_interface(cap_type: str) -> str:
    """The interface name a crossing of `cap_type` records.

    The WIT interface where the capability is realised on the confined tier — so a
    host-tier and a confined-tier crossing of the same capability name the *same*
    interface — falling back to the capability type string for a host-only
    capability (append/read-write `DBHandle`) that this tier does not model as WIT."""
    try:
        return interface_for(cap_type)
    except UnmappedCapability:
        return cap_type


def _scope_of(cap_type: str) -> str:
    """The scope baked into a capability type, used to name an instance that carries
    no declared identity: `ResponseChannel<user-session>` → `user-session`,
    `DBHandle<'knowledge-base', read>` → `knowledge-base`, `LLMClient<inference>` →
    `inference`, `LLMClient<[lookup]>` → `lookup`."""
    ast = parse_type(cap_type)
    if isinstance(ast, TApp) and ast.args:
        arg = ast.args[0]
        if isinstance(arg, TString):
            return arg.value
        if isinstance(arg, TName):
            return arg.name
        if isinstance(arg, TList):
            # A tool list holds names; an HTTP allowlist holds string literals.
            names = sorted(
                i.name if isinstance(i, TName) else i.value
                for i in arg.items
                if isinstance(i, TName | TString)
            )
            if names:
                return "+".join(names)
    return cap_type


def _instance_name(graph: AssembledGraph, node: Node, cap_type: str) -> str:
    """The name a crossing of `cap_type` by `node` records: the graph-declared
    identity label where the node declares one (so identity routing is visible in
    the trace), otherwise the capability's scope."""
    return graph.identities.get(node.name, {}).get(cap_type) or _scope_of(cap_type)


def _wrap(
    handle: object,
    cap_type: str,
    graph: AssembledGraph,
    node: Node,
    collector: TraceCollector,
) -> object:
    """Wrap a handle so its use records a crossing — unless it is already wrapped.

    A handle routed in from a parent graph arrives already wrapped, carrying the
    parent's declared instance label (`customer_session`). Re-wrapping it here would
    re-name that crossing by the child's scope and lose the routing, so an
    already-wrapped handle is passed through untouched."""
    if isinstance(handle, RecordingHandle):
        return handle
    return RecordingHandle(
        handle,
        _crossing_interface(cap_type),
        _instance_name(graph, node, cap_type),
        collector,
        cap_type,
    )


def _resolver(graphs: GraphResolver | Mapping[str, dict] | None) -> GraphResolver:
    """Normalise the sub-graph lookup: a callable, a name→graph mapping, or the
    canonical graphs on disk.

    The disk index is built once here rather than per node — `load_graph_by_name`
    rescans the directory on each call, which a graph-walk would otherwise pay for
    every node it visits. Nested runs are handed the resolved callable, so a
    composed execution scans once in total."""
    if graphs is None:
        return graphs_by_name().get
    if callable(graphs):
        return graphs
    return graphs.get


def _capability_handles(
    graph: AssembledGraph, node: Node, collector: TraceCollector, data: tuple = ()
) -> list[object]:
    """The node's capability handles, in the order they appear in its inputs, each
    wrapped so its use records a crossing against the running node.

    Resolved through `handle_for`, so a node that declared a distinct capability
    identity at assembly time receives its own instance rather than the
    shared-by-type default. A grant the node binds is narrowed to `data`, this
    activation's input values (`_bound`)."""
    return [
        _bound(graph.handle_for(node, inp), inp, graph, node, collector, data)
        for inp in node.inputs
        if inp in graph.handles
    ]


def _bound(
    handle: object,
    cap_type: str,
    graph: AssembledGraph,
    node: Node,
    collector: TraceCollector,
    data: tuple,
) -> object:
    """`handle`, wrapped to record crossings, and bound for this activation if the
    node binds `cap_type` (value-bound grants).

    The bind's paths are resolved against `data`, so a fresh facade, with its own
    use count, is built every time the node runs: one per activation, and under a
    per-item map one per item. A path that does not resolve, or resolves to a value
    of the wrong type, fails the run before the node runs; nothing falls back to the
    grant's static bound. The bound facade sits outermost over whatever routing
    produced, and inside the recording proxy, under the instance label the handle
    already carried, as a routing-point facade does (`_attenuated`)."""
    spec = node.bind.get(cap_type)
    if spec is None:
        return _wrap(handle, cap_type, graph, node, collector)
    if isinstance(handle, RecordingHandle):
        target = object.__getattribute__(handle, "_target")
        instance = object.__getattribute__(handle, "_instance")
    else:
        target, instance = handle, _instance_name(graph, node, cap_type)
    try:
        bound = bind_from(target, cap_type, spec, data)
    except BindError as e:
        raise ExecutionError(
            f"node {node.name!r}: its bind on {cap_type!r} cannot be applied: {e}"
        ) from e
    return RecordingHandle(bound, _crossing_interface(cap_type), instance, collector, cap_type)


def _route_handles(
    parent: AssembledGraph,
    node: Node,
    child: dict,
    collector: TraceCollector,
    value: object = None,
) -> dict[str, object]:
    """Bind the handles the parent provisioned for `node` to the child's capability
    parameters, position by position.

    This is routing option (i) of the research agenda's *hierarchical capability
    routing*: the sub-graph exposes a flat parameter list, the parent matches it by
    position and type, and fan-out to the sub-graph's internal nodes is the
    sub-graph's own business (its `with` clauses). Options (ii) named slots and
    (iii) structural matching remain open.

    Positions are keyed by the *child's* parameter string, not the parent's input
    string: the two can legitimately differ where the parent supplies a handle with
    more authority than the sub-graph asks for (capability narrowing, which the
    cross-graph validator has already checked at assembly). The wider handle is
    **attenuated** to the child's declared type here: the child receives a facade
    (`poc/attenuate.py`) with the declared type's surface and scope, holding the
    parent's handle as routed, so a caretaker behind it still revokes and rotates
    the child's view. Narrowing is checked at validation and enforced at this
    point. A handle routed at its declared type passes through. The handle itself is resolved
    through `handle_for`, so a parent that declared a distinct identity for this
    node routes *that instance* across the boundary — which is what gives the
    assembly-time identity routing an executable consequence."""
    params = child["parameters"]
    child_caps = set(child["capabilities"])
    if len(node.inputs) != len(params):
        raise ExecutionError(
            f"sub-graph node {node.name!r} has arity {len(node.inputs)} but graph "
            f"{child['name']!r} declares {len(params)} parameters"
        )

    routed: dict[str, object] = {}
    for provided, expected in zip(node.inputs, params, strict=True):
        if expected not in child_caps:
            continue  # the data position; the parent's signal fills it
        if provided not in parent.handles:
            raise ExecutionError(
                f"sub-graph node {node.name!r} must supply a handle for the "
                f"{expected!r} parameter of {child['name']!r}, but its {provided!r} "
                f"input is not a capability of the parent graph"
            )
        handle = parent.handle_for(node, provided)
        routed[expected] = _attenuated(handle, provided, expected, parent, node, collector)
        if provided in node.bind:
            # A bind on a sub-graph node narrows what the child receives, resolved
            # against this run's input: under `each`, against one element, so every
            # item's child run gets its own facade and its own count.
            data = value if len(parent.data_inputs(node)) > 1 else (value,)
            routed[expected] = _rebound(
                routed[expected],
                expected,
                node.bind[provided],
                node,
                data,  # type: ignore[arg-type]
            )
    return routed


def _rebound(handle: object, cap_type: str, spec: dict, node: Node, data: tuple) -> object:
    """A routed (already recording) handle, bound by the node's bind for this run.
    Bound at the child's declared type, which the routed handle already holds."""
    target = object.__getattribute__(handle, "_target")
    try:
        bound = bind_from(target, cap_type, spec, data)
    except BindError as e:
        raise ExecutionError(
            f"node {node.name!r}: its bind on {cap_type!r} cannot be applied: {e}"
        ) from e
    return RecordingHandle(
        bound,
        object.__getattribute__(handle, "_interface"),
        object.__getattribute__(handle, "_instance"),
        object.__getattribute__(handle, "_collector"),
        cap_type,
    )


def _attenuated(
    handle: object,
    provided: str,
    expected: str,
    parent: AssembledGraph,
    node: Node,
    collector: TraceCollector,
) -> object:
    """The routed handle narrowed to `expected`, wrapped so its use records a crossing.

    Wrapped at the routing point, keyed by the *parent's* input and node, so the
    crossing this handle records inside the child carries the parent's declared
    instance label (e.g. `customer_session`). The child receives it already wrapped
    and passes it through, so the label survives the boundary.

    The facade goes *inside* the recording proxy: the trace records what the child
    node reaches for, not the facade's own forwarding. A handle routed in from a
    grandparent arrives already wrapped; it is unwrapped, narrowed, and re-wrapped
    under the label it carried. A narrowed crossing names the interface the child
    declared, which is the one it now goes through."""
    if isinstance(handle, RecordingHandle):
        target = object.__getattribute__(handle, "_target")
        instance = object.__getattribute__(handle, "_instance")
    else:
        target = handle
        instance = _instance_name(parent, node, provided)
    try:
        narrowed = attenuate(target, provided, expected)
    except AttenuationError as e:
        raise ExecutionError(f"sub-graph node {node.name!r}: {e}") from e
    if narrowed is target:
        return _wrap(handle, provided, parent, node, collector)
    return RecordingHandle(narrowed, _crossing_interface(expected), instance, collector, expected)


def _boundary_output(name: str, sub: ExecutionResult) -> object:
    """The single value a sub-graph hands back to its parent.

    Deliberately narrow: exactly one terminal must have been reached. A run ending
    at several terminals — or at terminals of differing type — is the multi-terminal
    *aggregation* question, which this runtime does not answer. Raising here keeps
    that boundary visible instead of silently picking a winner, which would make the
    parent's declared output type a fiction (see the research agenda, "Sub-graph output
    aggregation")."""
    if len(sub.terminals) != 1:
        reached = ", ".join(sorted(sub.terminals)) or "none"
        raise ExecutionError(
            f"sub-graph {name!r} finished at {len(sub.terminals)} terminals ({reached}); "
            f"a sub-graph node requires exactly one boundary output. Collapsing several "
            f"terminals into one boundary value is multi-terminal aggregation, which the "
            f"runtime does not implement (see the paper's research agenda)."
        )
    return next(iter(sub.terminals.values()))


def _run_subgraph(
    parent: AssembledGraph,
    node: Node,
    child: dict,
    value: object,
    resolve: GraphResolver,
    sandbox: Mapping[str, Iterable[str]] | None,
    stack: tuple[str, ...],
    collector: TraceCollector,
    acting_as: tuple[str, ...] = (),
    bodies: Bodies | None = None,
    begun: list[ExecutionResult] | None = None,
) -> tuple[object, ExecutionResult]:
    """Execute a node whose body is another graph, and lift its output back.

    Note what is *not* passed: no backend, no stores. The child is assembled purely
    from the handles the parent routed, so it can exercise the parent's authority
    and nothing besides — which is why confinement across the boundary holds for
    free, and holds *whichever tier* the child's nodes run on: `sandbox` names which
    of the child's nodes run confined, but supplies no way to provision authority,
    so a confined child node still gets exactly the handles the parent routed."""
    _check_composition(parent, node, child, stack, resolve)
    return _run_child(
        parent, node, child, value, resolve, sandbox, stack, collector, acting_as, bodies, begun
    )


def _check_composition(
    parent: AssembledGraph, node: Node, child: dict, stack: tuple[str, ...], resolve: GraphResolver
) -> None:
    """Refuse a composition the cross-graph analyses reject, before running it. With it go the
    other graphs that these run, since a graph's list of which code to read speaks of them."""
    if node.name in stack:
        chain = " → ".join([*stack, node.name])
        raise ExecutionError(
            f"sub-graph {node.name!r} references itself ({chain}); refusing to recurse "
            f"without bound"
        )

    # Assembly checked the parent against the canonical graphs; a caller may resolve
    # sub-graphs through its own mapping, so check the parent against the child
    # actually resolved before running it. The runtime must not execute a
    # composition the cross-graph analyses reject, whoever supplied the child.
    if child.get("name") != node.name:
        # The validator resolves a sub-graph by name; a child under another name
        # would be checked against nothing (or against the parent itself).
        raise AssemblyError(
            [
                f"sub-graph node {node.name!r} resolved to a graph named "
                f"{child.get('name')!r}; a sub-graph must carry its node's name"
            ]
        )
    if parent.source:
        whole = {parent.source["name"]: parent.source, child["name"]: child}
        todo = [parent.source, child]
        while todo:
            for n in todo.pop()["nodes"]:
                if n["name"] not in whole and (below := resolve(n["name"])) is not None:
                    whole[n["name"]] = below
                    todo.append(below)
        errors = validate_graph_dicts(list(whole.values()))
        if errors:
            raise AssemblyError(errors)


def _run_child(
    parent: AssembledGraph,
    node: Node,
    child: dict,
    value: object,
    resolve: GraphResolver,
    sandbox: Mapping[str, Iterable[str]] | None,
    stack: tuple[str, ...],
    collector: TraceCollector,
    acting_as: tuple[str, ...] = (),
    bodies: Bodies | None = None,
    begun: list[ExecutionResult] | None = None,
) -> tuple[object, ExecutionResult]:
    """One nested assembly and run of `child` on `value`: the whole of what a
    sub-graph node does, and one element's worth of what a per-item node does. The run is
    added to `begun` before it starts, so that one that stops leaves its trace as far as it went."""
    child_sandbox = sandbox.get(child["name"], ()) if sandbox else ()
    # The principal crosses the composition boundary with the routed handles: a
    # sub-graph acts on behalf of whoever the parent is acting for, and — like the
    # handles themselves — cannot widen it, because the child is assembled with the
    # parent's principal rather than provisioning one of its own.
    nested = assemble(
        child,
        handles=_route_handles(parent, node, child, collector, value),
        sandbox=child_sandbox,
        principal=parent.principal,
    )
    inner = ExecutionResult()
    if begun is not None:
        begun.append(inner)
    try:
        # Share the collector: the child sets its own current node as it runs, so a
        # crossing inside the child attaches to the child's node, and the routed
        # handles (wrapped above) record into the child's trace, not the parent's.
        sub = execute(
            nested,
            value,
            graphs=resolve,
            sandbox=sandbox,
            _stack=(*stack, node.name),
            _collector=collector,
            _acting_as=acting_as,
            _result=inner,
            bodies=bodies,
        )
    except ExecutionError as e:
        # Minimal comprehension aid: name the boundary the failure happened behind,
        # so a parent-level reader is not handed a bare node name from two altitudes
        # down. The richer story (research agenda, "Graph-scale comprehension")
        # is deferred.
        raise ExecutionError(f"in sub-graph {node.name!r}: {e}") from e
    return _boundary_output(node.name, sub), sub


def _run_each(
    parent: AssembledGraph,
    node: Node,
    child: dict,
    values: object,
    resolve: GraphResolver,
    sandbox: Mapping[str, Iterable[str]] | None,
    stack: tuple[str, ...],
    collector: TraceCollector,
    acting_as: tuple[str, ...] = (),
    bodies: Bodies | None = None,
    begun: list[ExecutionResult] | None = None,
) -> tuple[tuple[object, ...], list[ExecutionResult]]:
    """The per-item map: run the sub-graph once per element, each in its own run.

    Isolation is the point, and it is structural. Each element gets a fresh
    assembly of the child and its own execution; the child receives one element
    as its boundary input and nothing else, so no node inside it can be handed a
    second. What an instruction hidden in one feed item can reach is therefore
    that item — there is no wiring by which it could see the others. (The child
    runs do share the handles the parent routed: one model client, by design. They
    share no *data*.)

    Elements run in list order and results are collected in that order. A failing
    element fails the whole node, naming its index, and no partial list is
    emitted: a list one short would silently misalign with whatever consumes it."""
    if not isinstance(values, list | tuple):
        raise ExecutionError(
            f"per-item node {node.name!r} expects a list, got {type(values).__name__}"
        )
    _check_composition(parent, node, child, stack, resolve)
    outputs: list[object] = []
    runs: list[ExecutionResult] = []
    for index, element in enumerate(values):
        try:
            output, sub = _run_child(
                parent, node, child, element, resolve, sandbox, stack, collector, acting_as, bodies,
                begun,
            )  # fmt: skip
        except Exception as e:
            raise ExecutionError(
                f"element {index} of per-item node {node.name!r} failed: {e}"
            ) from e
        outputs.append(output)
        runs.append(sub)
    return tuple(outputs), runs


def _schedule_rank(graph: AssembledGraph) -> dict[str, tuple[int, str]]:
    """A fixed order to run ready nodes in: by depth (the longest path from the
    entry), then by name.

    With fan-out, several nodes can be ready at once, and which the worklist
    happened to hold first would otherwise depend on the order edges were listed
    in. Ranking by a property of the graph's shape makes a run's order — and so
    its trace — the same however the JSON is arranged, which is what lets a join
    be described as commutative: its inputs are delivered by position, and nothing
    else about the run moves with their arrival order either."""
    predecessors: dict[str, list[str]] = {n: [] for n in graph.nodes}
    for e in graph.edges:
        predecessors[e.dst_node].append(e.src_node)
    depth: dict[str, int] = {}

    def of(name: str, visiting: frozenset[str]) -> int:
        if name not in depth:
            if name in visiting:  # unreachable: validation rejects a cycle
                return 0
            sources = predecessors[name]
            depth[name] = 1 + max((of(s, visiting | {name}) for s in sources), default=-1)
        return depth[name]

    return {name: (of(name, frozenset()), name) for name in graph.nodes}


def _entry_node(graph: AssembledGraph) -> Node:
    """The graph's one entry: the node no edge reaches, which takes the boundary
    data parameter. Chosen by the edges, never by file order, which once let a
    validated gate listed after the node it guards be skipped."""
    data_params = [p for p in graph.parameters if p not in graph.capabilities]
    if len(data_params) != 1:
        raise ExecutionError(f"expected exactly one boundary data parameter, got {data_params}")
    boundary = data_params[0]
    targets = {e.dst_node for e in graph.edges}
    entries = [n for name, n in graph.nodes.items() if name not in targets]
    if len(entries) != 1:
        raise ExecutionError(
            f"expected exactly one entry node, got {sorted(n.name for n in entries)}"
        )
    if graph.data_input_type(entries[0]) != boundary:
        raise ExecutionError(
            f"entry node {entries[0].name!r} does not consume boundary input {boundary!r}"
        )
    return entries[0]


def _asked(entry: NodeTrace) -> tuple[contracts.Call, ...]:
    """As `_sent`, for the calls that only asked: what a contract reads as `asked`."""
    return _calls_of(entry, outward_calls.ASKING)


def _sent(entry: NodeTrace) -> tuple[contracts.Call, ...]:
    """The calls a node's leaf body made outside, in order: what a contract reads as `sent`.
    Every call logged against the node to an operation in `outward_calls.OUTWARD`, whatever
    came of it, a refusal too, and at any depth: on the host tier a call made from a tool
    callback is logged inside the model's (depth 1), where the confined tier logs it at
    depth 0. Each is one entry, through however many facades (`tests/test_poc_sent.py`).

    Each holds what it was answered, as it passed the handle: the log keeps a copy, which the
    body cannot reach. An argument left out is null. A sub-graph node has no leaf body, and
    `sent` is refused on one. On the host tier a body that reaches past its handles logs
    nothing, as everywhere there, and a thread it leaves running may call after its promises
    were checked."""
    return _calls_of(entry, outward_calls.OUTWARD)


def _calls_of(entry: NodeTrace, table: Mapping[str, Mapping]) -> tuple[contracts.Call, ...]:
    from . import codec

    sent = []
    for e in entry.effects:
        if e.kind != "call" or not e.grant:
            continue
        kind = outward_calls.granted(e.grant)[0]
        declared = table.get(kind, {}).get(e.operation)
        if declared is None:
            continue
        args = {a: codec.decode(e.args.get(a)) for a in declared}
        answer = (
            {"answer": contracts.Kept(codec.decode, e.response)} if e.outcome == CROSSED else {}
        )
        sent.append(contracts.Call(kind, e.operation, args, **answer))
    return tuple(sent)


def _call_guard(
    node: Node, entry: NodeTrace, inputs: tuple, refused: list[contracts.ContractViolation]
) -> Callable[[], None]:
    """What the node's handles ask before a call is passed on: is a promise already broken,
    this call included? It is in the log by then, so a body that goes on after a refusal is
    refused every later call too."""

    def guard() -> None:
        try:
            sides = contracts.Sides(inputs, sent=_sent(entry), asked=_asked(entry))
            contracts.check_call(node.ensures, sides, node=node.name)
        except contracts.ContractViolation as violation:
            refused.append(violation)
            raise

    return guard


def _closed(node: Node) -> Callable[[], None]:
    """The guard of a node that has returned: nothing more is passed on. On the host tier an
    output may be an object that acts when it is read."""

    def guard() -> None:
        raise ExecutionError(f"node {node.name!r} made a call after it had returned")

    return guard


def _blamed(
    graph: AssembledGraph,
    node: Node,
    violation: contracts.ContractViolation,
    supplied: Callable[..., object] | None,
) -> contracts.ContractViolation:
    """The violation as it is to be raised. A proved ensures is still checked (weave D9).
    Failing on the shipped confined body, which is what the proof is about, it is a
    trusted-base fault. A library node's body is passed in: it is the shipped one if
    `confined.body` built it, which marks it with its entry (weave 5.9)."""
    proof = None
    if node.tier == TIER_SANDBOX and not supplied:
        proof = proved.proof_of(graph.name, node.name, violation.predicate)
    elif (lib := getattr(supplied, "shipped_entry", None)) is not None:
        proof = proved.proof_of_library(lib, violation.predicate)
    if proof is None:
        return violation
    return contracts.TrustedBaseFault(
        node=node.name,
        kind="ensures",
        predicate=violation.predicate,
        blame=contracts.BLAME_TRUSTED_BASE,
        proof=proof,
    )


def _left_handles(
    graph: AssembledGraph, node: Node, plan: Plan, handles: list, collector: TraceCollector
) -> list[object]:
    """The handles that a body still needs, once the runtime makes the calls that its contract
    states: a store that it only reads is a store to read."""
    held = dict(zip(plan.held, handles, strict=True))
    return [
        held[grant]
        if kept == grant
        else _attenuated(held[grant], grant, kept, graph, node, collector)
        for grant, kept in plan.kept.items()
    ]


def _completed(
    node: Node, plan: Plan, inputs: tuple, left: object, granted: list, entry: NodeTrace
) -> object:
    """The output that a body's remaining type and the node's contract make, and the calls that
    the contract states, made once every promise about the output has held."""
    if not isinstance(left, Left):
        raise ExecutionError(
            f"node {node.name!r} is to return only what its contract leaves open, as `Left`, "
            f"and returned {type(left).__name__}"
        )
    output = plan.whole(inputs, left)
    calls = plan.calls(inputs, output)
    # What a body sent by a handle it keeps is in the log. The rest is checked before it is
    # sent, all of it at once: two lines that ask for different things stop it here.
    sent = [contracts.Call(outward_calls.granted(g)[0], op, args) for g, op, args in calls]
    contracts.check(
        node.ensures,
        contracts.Sides(
            inputs,
            out=output.value if isinstance(output, Variant) else output,
            sent=(*_sent(entry), *sent),
            variant=output.role if isinstance(output, Variant) else None,
            asked=_asked(entry),
        ),
        node=node.name,
        kind="ensures",
    )
    handles = dict(zip(plan.held, granted, strict=True))
    closed, entry.guard = entry.guard, None
    for grant, operation, args in calls:
        getattr(handles[grant], operation)(**args)
    entry.guard = closed
    return output


def _spent(error: Exception) -> bool:
    """Whether a node was stopped because its fuel or its time ran out, and by nothing else."""
    return isinstance(error, BudgetExhausted) and error.kind in ("Fuel", "Deadline")


def _run_budgeted(node: Node, impl: Callable[..., object], data: tuple, handles: list) -> object:
    """Run a leaf node under its store budget (weave B3.1). Only the confined tier can
    enforce one: a budget on a host-tier node is refused, and a confined-labelled body
    that built no store fails the run, so a budget is never silently unenforced. A
    sub-graph or per-item node may not declare one (the validator refuses it)."""
    if node.tier != TIER_SANDBOX:
        raise ExecutionError(
            f"node {node.name!r} declares a budget, which only the confined tier enforces; "
            f"it runs on the {node.tier} tier"
        )
    from .sandbox.host import StoreBudget, store_budget

    output, spent = None, None
    with (
        store_budget(StoreBudget.of(node.budget)) as built,
        time_limit(node.budget.get("deadline_ms")),
    ):
        try:
            output = impl(*data, *handles)
        except BudgetExhausted as error:
            spent = error
    if built[0] == 0:
        # The body ran, but in no store: a Python body under a confined label. The
        # budget bounded nothing, so the run fails rather than report it as held.
        raise ExecutionError(
            f"node {node.name!r} declares a budget, but its body built no confined store, "
            f"so nothing enforced it"
        ) from spent
    if spent is not None:
        raise spent
    return output


def _time_now(graph: AssembledGraph) -> WallTime | None:
    """The time by the graph's own clock, or None if it holds none. A clock bound to a node by
    name goes first: the graph holds one without a name too, which no node may have. A clock that
    a replay answers from its log is left alone: the log holds what each node read."""
    held = (*graph.instances.values(), *graph.handles.values())
    clock = next(filter(None, map(clock_of, held)), None)
    return None if clock is None else clock.now()


def execute(
    graph: AssembledGraph,
    boundary_value: object,
    *,
    graphs: GraphResolver | Mapping[str, dict] | None = None,
    sandbox: Mapping[str, Iterable[str]] | None = None,
    record_timing: bool = False,
    impls: Mapping[str, Callable[..., object]] | None = None,
    bodies: Bodies | None = None,
    _stack: tuple[str, ...] = (),
    _collector: TraceCollector | None = None,
    _acting_as: tuple[str, ...] = (),
    _result: ExecutionResult | None = None,
    at: WallTime | None = None,
) -> ExecutionResult:
    """Run the graph from its boundary input. Returns terminal outputs and a
    structured trace (`result.trace`). Branching is handled by following only edges
    whose port matches the variant a node actually emitted.

    `record_timing` populates each node's optional `timing_us`; it is off by
    default so trace structure stays deterministic (timing is excluded from every
    structural comparison and from the schema's required fields).

    A node whose name resolves to a graph is run as a sub-graph (nested assembly +
    run); every other node runs its registered host- or sandbox-tier
    implementation. `graphs` overrides how a reference resolves — a callable or a
    name→graph mapping — and defaults to the canonical graphs on disk.

    `sandbox` makes composition tier-aware: it maps a (sub-)graph's name to the set
    of *its* nodes that run on the confined tier, so a host-tier parent can nest a
    child whose nodes resolve to their own tiers. The parent graph passed here was
    assembled with its own tiers already fixed; this only reaches the children the
    runtime assembles, and it carries no backend, so a confined child node is still
    confined to the handles the parent routed. `_stack` carries the chain of
    sub-graphs currently being executed, which is what the recursion guard checks.

    `impls` supplies a leaf node's body by node name ahead of the registries: a
    graph composed from a node library (`poc/agentdojo/library.py`) binds each
    node's body from its parameters, so its bodies are per graph, not global. It
    applies to this graph only; a sub-graph resolves its own nodes as before. `bodies` is the
    same by graph and then node, and does reach every graph below this one.

    `at` is when the input arrived. Every clock in the run answers it, so that no node can
    move what another reads by taking its time. Without it the run's clock is read here, once.
    A caller whose inputs wait for one another gives it, or a slow run moves the next."""
    if _collector is None:
        with arrived(at if at is not None else _time_now(graph)):
            return execute(
                graph, boundary_value, graphs=graphs, sandbox=sandbox,
                record_timing=record_timing, impls=impls, bodies=bodies, _stack=_stack,
                _collector=TraceCollector(), _acting_as=_acting_as, _result=_result,
            )  # fmt: skip
    impls = {**(bodies or {}).get(graph.name, {}), **(impls or {})}
    resolve = _resolver(graphs)
    # One collector is shared across a whole nested execution; a top-level run mints
    # it, a sub-graph run inherits the parent's so crossings land in the right node.
    collector = _collector
    # `_result`: the effect log's (`poc/effects.py`), so that a run that raises still
    # leaves its partial trace with the caller (a held or refused run is logged too).
    result = _result if _result is not None else ExecutionResult()
    trace = GraphTrace(graph=graph.name)
    result.trace = trace
    # Worklist of (node_name, input_value) pairs ready to run.
    # Each item carries the delegation chain in force for that node: a binder
    # extends the chain for everything downstream of itself, and the chain travels
    # with the value rather than being a single cursor, so two branches descending
    # from different binders cannot pick up each other's delegates.
    # An item is (node, input position, value, chain): one value arriving at one
    # of a node's data inputs.
    pending: list[tuple[str, int, object, tuple[str, ...]]] = [
        (_entry_node(graph).name, 0, boundary_value, tuple(_acting_as))
    ]
    rank = _schedule_rank(graph)
    # Joins part-way to firing: node → position → (value, chain).
    waiting: dict[str, dict[int, tuple[object, tuple[str, ...]]]] = {}

    # Precompute outgoing edges per source node.
    out_edges: dict[str, list] = {n: [] for n in graph.nodes}
    for e in graph.edges:
        out_edges[e.src_node].append(e)

    while pending:
        # The ready item of lowest rank, not the oldest: see `_schedule_rank`.
        pending.sort(key=lambda item: (rank[item[0]], item[1]))
        node_name, position, value, acting_as = pending.pop(0)
        if node_name in result.received:
            # Each node runs once per run. A second arrival at a position is a
            # *merge* of streams — the order-sensitive fan-in this model does not
            # address — so it is refused rather than run again.
            raise ExecutionError(
                f"node {node_name!r} would run a second time; merging several "
                f"arrivals at one input is unaddressed, so a run reaching a node "
                f"twice is refused"
            )
        node = graph.nodes[node_name]

        # A join holds each arriving value until every position has one, then runs
        # once on all of them, delivered by position. Nothing about the result
        # depends on which arrived first.
        arity = len(graph.data_inputs(node))
        is_join = arity > 1
        if is_join:
            held = waiting.setdefault(node_name, {})
            if position in held:
                raise ExecutionError(
                    f"join {node_name!r} received a second value at position {position}; "
                    f"each position of a join takes exactly one"
                )
            held[position] = (value, acting_as)
            if len(held) < arity:
                continue
            del waiting[node_name]
            value = tuple(held[i][0] for i in range(arity))
            # The join acts for everyone its inputs were acting for.
            acting_as = tuple(dict.fromkeys(d for i in range(arity) for d in held[i][1]))

        result.received[node_name] = value
        result.order.append(node_name)

        # Open this node's trace entry and make it the collector's current node, so
        # any capability crossing during its run is attributed here.
        # The principal this node acts on behalf of, and the chain of delegates
        # acting for it. The principal is bound once at assembly and never widened
        # here; only a node declaring `binds_principal` extends the chain, and it
        # extends it for the work *downstream* of itself, which is what makes the
        # hop auditable rather than ambient.
        entry = NodeTrace(
            node=node_name,
            tier="",
            input_trust=trust_label(value),
            principal=graph.principal,
            acting_as=list(acting_as),
        )
        trace.nodes.append(entry)
        collector.current = entry
        started = time.perf_counter() if record_timing else 0.0

        # Contracts bracket the body: preconditions before, postconditions after,
        # each carrying blame so a violation names the side that broke the
        # agreement rather than only the fact of breakage. The precondition is
        # checked before either branch, so a sub-graph node's `requires` is
        # evaluated exactly as a leaf's is.
        inputs = tuple(value) if is_join else (value,)  # type: ignore[arg-type]
        contracts.check(node.requires, contracts.Sides(inputs), node=node_name, kind="requires")
        if any(p.input is not None for x in node.ensures for p in x.paths):
            # The body is handed `value` itself. On the host tier it could change it in
            # place, and the postcondition would then compare the output with that.
            inputs = copy.deepcopy(inputs)

        # A node whose name resolves to a graph *is* that graph; it needs no
        # registered implementation. Resolution is checked first so composition is
        # decided by the graph, not by whatever happens to be in the registry.
        child = resolve(node_name)
        if child is not None and any(x.calls is not None for x in node.ensures):
            raise ExecutionError(
                f"node {node_name!r} is a sub-graph and states `sent` in its ensures; its "
                f"calls are its child's, so the line would speak of none"
            )
        if child is not None and node.budget:
            raise ExecutionError(
                f"node {node_name!r} is a sub-graph and declares a budget; a store budget "
                f"bounds one confined body, and the validator refuses it here"
            )
        if node.each:
            # A per-item node is a sub-graph by definition. Refusing a leaf here is
            # what keeps `each` from becoming a way to hand one body a whole list
            # while the graph claims per-element isolation.
            if child is None:
                raise ExecutionError(
                    f"per-item node {node_name!r} names no graph; `each` applies a "
                    f"sub-graph to each element and has no meaning on a leaf"
                )
            entry.tier = result.tiers[node_name] = TIER_GRAPH
            begun: list[ExecutionResult] = []
            try:
                output, runs = _run_each(
                    graph, node, child, value, resolve, sandbox, _stack, collector, acting_as,
                    bodies, begun,
                )  # fmt: skip
            except Exception:
                entry.elements = [run.trace for run in begun]
                raise
            result.elements[node_name] = runs
            entry.elements = [run.trace for run in runs]
            # The child runs moved the collector's cursor; nothing else this node
            # does crosses a capability, so there is nothing to restore it for.
        elif child is not None:
            entry.tier = result.tiers[node_name] = TIER_GRAPH
            begun = []
            try:
                output, sub = _run_subgraph(
                    graph, node, child, value, resolve, sandbox, _stack, collector, acting_as,
                    bodies, begun,
                )  # fmt: skip
            except Exception:
                if begun:
                    entry.subgraph = begun[0].trace
                raise
            result.subgraphs[node_name] = sub
            entry.subgraph = sub.trace
        else:
            plan = graph.plans.get(node_name)
            registry = _CONFINED if node.tier == TIER_SANDBOX else REGISTRY
            # A shipped body returns its whole output, so under a plan it does not serve.
            shipped = registry.get(node_name) if plan is None else None
            impl = (impls or {}).get(node_name) or shipped
            if impl is None and not (plan and plan.nothing):
                raise ExecutionError(
                    f"no {node.tier}-tier implementation registered for node {node_name!r}"
                )
            no_code = plan is not None and plan.nothing
            entry.tier = result.tiers[node_name] = TIER_CONTRACT if no_code else node.tier
            data = value if is_join else (value,)
            handles = _capability_handles(graph, node, collector, data)  # type: ignore[arg-type]
            refused: list[contracts.ContractViolation] = []
            if any(x.calls for x in node.ensures):
                entry.guard = _call_guard(node, entry, inputs, refused)
            granted = handles
            if node.given is not None:
                data = node.given(data)
            if plan is not None:
                handles = _left_handles(graph, node, plan, handles, collector)
            try:
                if no_code:
                    output = Left()
                elif node.budget:
                    output = _run_budgeted(node, impl, data, handles)
                else:
                    output = impl(*data, *handles)  # type: ignore[misc]
            except Exception as error:
                if refused:
                    # However the body or the engine dressed it, what stopped the node is the
                    # promise it broke.
                    raise _blamed(graph, node, refused[0], (impls or {}).get(node_name)) from error
                default = graph.defaults.get(node_name)
                if default is None or not _spent(error):
                    raise
                # What the graph states goes on in the node's place, held to the node's contract
                # below, with the calls that the body had made (D7).
                entry.default = error.kind  # type: ignore[attr-defined]
                plan, output = default, Left()
            entry.guard = _closed(node)
            if refused:  # the body caught the refusal and went on
                raise _blamed(graph, node, refused[0], (impls or {}).get(node_name))
            if plan is not None:
                output = _completed(node, plan, inputs, output, granted, entry)

        speaks = any(x.calls for x in node.ensures)
        sent, asked = (_sent(entry), _asked(entry)) if speaks else ((), ())
        # Postconditions see the value the node actually emitted. A Variant is
        # checked on its payload, so a contract talks about the value that flows
        # rather than about the routing wrapper around it.
        try:
            contracts.check(
                node.ensures,
                contracts.Sides(
                    inputs,
                    out=output.value if isinstance(output, Variant) else output,
                    sent=sent,
                    variant=output.role if isinstance(output, Variant) else None,
                    asked=asked,
                ),
                node=node_name,
                kind="ensures",
            )
        except contracts.ContractViolation as violation:
            blamed = _blamed(graph, node, violation, (impls or {}).get(node_name))
            if blamed is violation:
                raise
            raise blamed from violation

        if speaks and (sent, asked) != (_sent(entry), _asked(entry)):
            # On the host tier an output may be an object that acts when it is read.
            raise ExecutionError(f"node {node_name!r} made a call after it had returned")
        if node.held is not None and node_name not in result.subgraphs:
            output = node.held(output)

        entry.output_trust = trust_label(output)
        if record_timing:
            entry.timing_us = (time.perf_counter() - started) * 1_000_000.0

        edges = out_edges[node_name]
        if not edges:
            result.terminals[node_name] = output
            continue

        # Route. For a Variant output, follow only the matching-port edge(s);
        # for a plain output, follow the unported edge(s).
        # A binder is a delegate for everything downstream of it: it acts on the
        # principal's behalf, and says so in the graph rather than in its body.
        downstream = (*acting_as, node_name) if node.binds_principal else acting_as
        routed = False
        for e in edges:
            if isinstance(output, Variant):
                if e.src_port == output.role:
                    pending.append((e.dst_node, e.dst_input, output.value, downstream))
                    routed = True
            else:
                if e.src_port is None:
                    pending.append((e.dst_node, e.dst_input, output, downstream))
                    routed = True
        # A node with out-edges is not a terminal, so a value no edge carries would
        # vanish with no error. Validation should make this unreachable; refusing it
        # here means a gap in validation fails loudly instead of silently.
        if not routed:
            role = output.role if isinstance(output, Variant) else None
            raise ExecutionError(
                f"node {node_name!r} emitted {'variant ' + repr(role) if role else 'a value'} "
                f"that no edge carries"
            )

    # A join still holding a value has an input that never came: one of its
    # positions sits on a branch this run did not take. The value it holds would
    # be dropped without a word, so the run is refused instead. (Validation
    # rejects the join that can *never* fire; this catches the one that did not.)
    if waiting:
        stuck = ", ".join(
            f"{name!r} (holding position(s) {sorted(held)})"
            for name, held in sorted(waiting.items())
        )
        raise ExecutionError(f"the run ended with a join still waiting: {stuck}")

    return result
