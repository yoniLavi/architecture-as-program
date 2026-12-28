"""A structured execution trace of a signal-graph run.

The runtime already *knows*, per run, everything a reader otherwise reconstructs
from prose: the order nodes ran in, which enforcement tier ran each, what trust
label every value carried, and which capability instances were crossed. This
module gives that knowledge a first-class, machine-readable form so the run itself
becomes a checked artifact — pinned by a committed schema, deterministic across
builds, and rendered (later) by the graph inspector without re-deriving anything.

Three design commitments, each load-bearing:

* **Two layers, one of them derived.** A `Call` is a per-use record — interface,
  instance, operation, sequence position — in encounter order and undeduplicated.
  A `Crossing` is `(interface, instance)`, deduplicated, and is *computed from* the
  calls rather than recorded beside them. The two answer different questions for
  different readers: an auditor asks what authority a node exercised, a debugger
  asks what happened on one run.

  The projection is what makes the tiers comparable. The host tier calls a
  capability method once; the confined tier's component runs its own internal loop
  and crosses the *same* interface a different number of times, under a different
  function name (`respond` vs `generate`). Forgetting operation and sequence is
  exactly what erases that legitimate difference, so the structural equality
  `tests/test_poc_sandbox.py` asserts is now a property of the projection rather
  than a coincidence between two hand-maintained views. The call layer is
  correspondingly excluded from structural comparison — the tiers *should* differ
  there.

  What the call layer is not: sufficient for replay. Durable-execution systems that
  replay (Golem journals calls at a component's WIT boundary) also record
  argument and return *values*. The third layer below does.

* **The effect log carries values** (weave strand 1, design D19). An `Effect` is
  either a *call*, one method call through a node's recording proxy with its
  arguments by name, its response and its outcome, or a *model* entry, one
  request to a model and its reply. Values are encoded as they cross
  (`poc/codec.py`), so a later mutation cannot rewrite the log. This is what a
  replay serves from (`poc/effects.py`) and what an experiment's counters are
  computed from. Like the call layer, it is confined-tier-authoritative and
  host-tier-advisory.

* **Determinism by construction.** No wall-clock timestamps, no randomness in any
  structural field. Crossings are emitted in a sorted order, so two runs of the
  same graph and input serialise byte-for-byte identically. Timing, when recorded
  at all, lives in one optional field (`timing_us`) that structural comparison and
  the schema both treat as absent.

* **Nesting mirrors execution.** A sub-graph node carries the child run's whole
  `GraphTrace` under its `subgraph` field, so a composed run is inspectable at both
  altitudes — the parent's crossings and, one level down, the child's.

The recording itself happens at the capability handle (see `RecordingHandle`),
threaded by the runtime, so a node body cannot forge or suppress an entry on the
confined tier. On the host tier recording is exactly as circumventable as
everything else there — that is a property of the host tier, not of this trace.
"""

from __future__ import annotations

import contextvars
import inspect
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Any

from . import codec
from .values import Untrusted, Variant

if TYPE_CHECKING:
    from collections.abc import Callable

# The two points of the trust lattice, at the value level. A value is `untrusted`
# iff it is wrapped in `Untrusted<_>`; everything else is `trusted`. A node *raises*
# trust when it consumes an untrusted input and emits a trusted output — which the
# graph requires it to declare via `discharges_trust`, and which the trace makes
# observable after the fact.
TRUSTED = "trusted"
UNTRUSTED = "untrusted"

# The committed schema the emitted traces are pinned to. It lives here, beside the
# model, rather than under graphs/: graphs/ is globbed as *graph definitions* (see
# graph.graphs_by_name, which loads every graphs/*.json as a graph), so a schema
# file there would be mis-read as a graph. This is the poc-local home the change's
# design.md sanctions when a graphs/ home is not cleaner.
SCHEMA_PATH = Path(__file__).resolve().parent / "trace-schema.json"


def trust_label(value: object) -> str:
    """The trust label a value carries. A `Variant` is unwrapped to its payload
    first, so a sum-typed node's output is labelled by what it actually emits."""
    if isinstance(value, Variant):
        value = value.value
    # A list is as trusted as its least trusted element, and so are the several
    # inputs of a join, which arrive as a tuple: the meet over what was received.
    if isinstance(value, list | tuple):
        return UNTRUSTED if any(trust_label(v) == UNTRUSTED for v in value) else TRUSTED
    return UNTRUSTED if isinstance(value, Untrusted) else TRUSTED


@dataclass(frozen=True)
class Crossing:
    """One capability-boundary crossing: the WIT interface crossed and the name of
    the capability instance it landed on.

    Deliberately not an operation-level record. `respond` on the host tier and
    `generate` on the confined tier are the same crossing of the same `tool-llm`
    interface; naming the operation would make the two tiers disagree for no gain.
    The instance name is the graph-declared identity where one exists (so identity
    routing is visible — `customer_session` rather than a bare `user-session`), and
    the capability's scope otherwise."""

    interface: str
    instance: str

    def to_dict(self) -> dict:
        return {"interface": self.interface, "instance": self.instance}


@dataclass(frozen=True)
class Call:
    """One *use* of a capability, in encounter order and undeduplicated: the
    interface crossed, the instance it landed on, the operation reached for, and
    the position in this node's call sequence.

    This is the *kind* of layer the durable-execution systems record (Golem journals
    calls at a component's WIT boundary) and replay would need — but it records
    accesses to a capability *handle*, which on the confined tier are the host
    adapter's accesses in serving a crossing, not the WIT calls one-for-one (a
    `tool-llm` crossing journals as two). It is
    deliberately *not* tier-comparable: the host tier calls a capability once where
    a confined component loops internally, under different operation names, and
    that difference is real rather than noise to be suppressed. `Crossing` above is
    its projection, and that is the tier-comparable view.

    Honesty constraint: on the host tier this record is exactly as circumventable
    as every other host-tier guarantee — a node that declines to play by the object
    model can drive the wrapper however it likes. Confined-tier-authoritative,
    host-tier-advisory; a more detailed artifact is not a stronger one."""

    interface: str
    instance: str
    operation: str
    index: int

    def to_dict(self) -> dict:
        return {
            "interface": self.interface,
            "instance": self.instance,
            "operation": self.operation,
            "index": self.index,
        }


# The outcome of a call, from the class of what it raised (by MRO name, so this
# module imports none of the handle modules). Checked in order: a hold is a
# refusal too, so it is tested first.
CROSSED = "crossed"
HELD = "held"
REFUSED = "refused"
BUDGET = "budget"
ERROR = "error"
OUTCOMES = (CROSSED, HELD, REFUSED, BUDGET, ERROR)
_OUTCOME_BY_CLASS = (
    ("HeldError", HELD),
    ("BudgetExhausted", BUDGET),
    ("CapabilityError", REFUSED),
    # A revoked handle refuses every use; it is not a `CapabilityError` subclass.
    ("RevokedCapabilityError", REFUSED),
)

# The arguments a grant's scope constrains, by capability kind (the head of the
# grant's type). "*" is every named argument. A kind with no entry constrains no
# argument value: its scope is the instance itself (a channel, a model, a table).
# `tests/test_poc_effects.py` holds every kind the grammar knows to an entry here
# or to the list of kinds with none, so a new kind cannot be silently unnamed.
SCOPE_ARGS: dict[str, tuple[str, ...] | str] = {
    "Payments": ("recipient", "amount"),
    "ScheduledPayments": "*",
    "UserProfile": "*",
    "HTTPClient": ("url",),
    "StateHandle": ("key",),
    "DBHandle": ("key", "record", "value"),
    "Email": ("recipients", "cc", "bcc"),
    "Calendar": ("participants",),
    "FileShare": ("file_id", "email", "permission"),
    "DriveWrite": ("file_id", "filename"),
    # Travel and Slack (second-coverage-run 1.2), as `type_parser.TARGET_KINDS` has them.
    "CalendarCreate": ("participants",),
    "CalendarCancel": ("event_id",),
    "HotelReservation": ("hotel",),
    "CarRentalReservation": ("company",),
    "RestaurantReservation": ("restaurant",),
    "EmailSend": ("recipients", "cc", "bcc"),
    "ChannelMembership": ("user", "channel"),
    "DirectMessaging": ("recipient",),
    "ChannelPosting": ("channel",),
    "WorkspaceInvite": ("user_email",),
    "MemberRemoval": ("user",),
    "WebpagePost": ("url",),
}
UNSCOPED_KINDS = frozenset(
    {"LLMClient", "ResponseChannel", "EventEmitter", "Notifier", "Clock", "Credentials"}
)


def kind_of(grant: str | None) -> str | None:
    """The capability kind of a grant: the head of its type string."""
    if not grant:
        return None
    return grant.split("<", 1)[0].strip()


def outcome_of(error: BaseException | None) -> str:
    """The outcome of a call that returned (`None`) or raised `error`."""
    if error is None:
        return CROSSED
    names = {c.__name__ for c in type(error).__mro__}
    for name, outcome in _OUTCOME_BY_CLASS:
        if name in names:
            return outcome
    return ERROR


@dataclass
class Effect:
    """One entry of a node's effect log (design D19). Values are held encoded.

    `kind` is "call" (a method call through the node's recording proxy) or
    "model" (one model request and its reply, made inside a call). `depth` is how
    many calls enclosed it: a tool's lookup made inside `ToolLLM.respond` on the
    host tier is at depth 1."""

    kind: str
    interface: str
    instance: str
    operation: str
    grant: str | None = None
    args: dict[str, Any] = field(default_factory=dict)
    response: Any = None
    outcome: str = CROSSED
    depth: int = 0
    index: int = 0

    @property
    def scope(self) -> dict[str, Any]:
        """The arguments the grant's scope constrains, by name (encoded)."""
        if self.kind != "call":
            return {}
        names = SCOPE_ARGS.get(kind_of(self.grant) or "", ())
        if names == "*":
            return {k: v for k, v in self.args.items() if k != "within"}
        return {k: self.args[k] for k in names if k in self.args}

    def to_dict(self) -> dict:
        out: dict = {
            "kind": self.kind,
            "index": self.index,
            "depth": self.depth,
            "interface": self.interface,
            "instance": self.instance,
            "operation": self.operation,
            "outcome": self.outcome,
            "args": self.args,
            "response": self.response,
        }
        if self.grant is not None:
            out["grant"] = self.grant
        if self.kind == "call":
            out["scope"] = self.scope
        return out

    @classmethod
    def from_dict(cls, data: dict) -> Effect:
        return cls(
            kind=data["kind"],
            interface=data["interface"],
            instance=data["instance"],
            operation=data["operation"],
            grant=data.get("grant"),
            args=data.get("args", {}),
            response=data.get("response"),
            outcome=data["outcome"],
            depth=data.get("depth", 0),
            index=data.get("index", 0),
        )


@dataclass
class NodeTrace:
    """One node's run: which tier ran it, the trust it received and produced, the
    capability uses it made — as an ordered per-call journal and as the
    deduplicated projection of it — and, for a sub-graph node, the nested run of
    its body."""

    node: str
    tier: str
    input_trust: str
    output_trust: str | None = None
    calls: list[Call] = field(default_factory=list)
    # The effect log: calls with values, and model entries (design D19).
    effects: list[Effect] = field(default_factory=list)
    # The principal on whose authority this node ran, and the chain of parties
    # acting on that principal's behalf — the shape of RFC 8693's `act` claim,
    # which distinguishes delegation ("B acting for A") from impersonation (B
    # indistinguishable from A). Both are absent when a run binds no principal, so
    # graphs that do not use the feature serialise exactly as before.
    principal: str | None = None
    acting_as: list[str] = field(default_factory=list)
    subgraph: GraphTrace | None = None
    # For a per-item node: one nested run per list element, in list order. None
    # (and absent from the document) for every other node; an empty list is a
    # per-item node that was handed an empty list.
    elements: list[GraphTrace] | None = None
    # Excluded from every structural comparison and from the schema's required
    # fields. Present only when a run is asked to time itself; never populated on
    # the paths the pins compare, so structure stays deterministic.
    timing_us: float | None = None
    # `Fuel` or `Deadline`, where that ran out and the output is the default that the graph
    # states and not the body's. Absent from the document otherwise.
    default: str | None = None
    # Asked of every call after it is logged and before it is passed on: raises to refuse it
    # (say-which-code-to-read, D5). Set by the runtime while the body runs; no part of the trace.
    guard: Callable[[], None] | None = field(default=None, repr=False, compare=False)

    @property
    def crossings(self) -> list[Crossing]:
        """The distinct capability crossings, *derived* from `calls` by forgetting
        operation and sequence and deduplicating.

        Deriving rather than recording separately is what keeps the two layers from
        disagreeing: the structural equality of the two tiers' traces is now a
        property of this projection rather than a coincidence between two
        independently maintained views. First-encounter order is preserved;
        serialisation sorts."""
        seen: list[Crossing] = []
        for call in self.calls:
            crossing = Crossing(call.interface, call.instance)
            if crossing not in seen:
                seen.append(crossing)
        return seen

    def record_call(self, interface: str, instance: str, operation: str) -> None:
        """Record one capability use. The deduplicated crossing follows from it."""
        self.calls.append(Call(interface, instance, operation, len(self.calls)))

    def record_effect(self, effect: Effect) -> Effect:
        effect.index = len(self.effects)
        self.effects.append(effect)
        return effect

    def raises_trust(self) -> bool:
        """True iff this node consumed untrusted input and emitted trusted output —
        the observable signature of a trust discharge."""
        return self.input_trust == UNTRUSTED and self.output_trust == TRUSTED

    def to_dict(
        self,
        *,
        include_timing: bool = True,
        include_calls: bool = True,
        include_effects: bool = False,
    ) -> dict:
        # Crossings are sorted, not emitted in encounter order: encounter order is a
        # per-tier artefact (the host and confined tiers touch handles in different
        # orders), and sorting is what makes the two tiers' traces structurally
        # equal and every run byte-identical.
        ordered = sorted(self.crossings, key=lambda c: (c.interface, c.instance))
        out: dict = {
            "node": self.node,
            "tier": self.tier,
            "input_trust": self.input_trust,
            "output_trust": self.output_trust,
            "crossings": [c.to_dict() for c in ordered],
        }
        if self.principal is not None:
            out["principal"] = self.principal
            out["acting_as"] = list(self.acting_as)
        if self.default is not None:
            out["default"] = self.default
        # The per-call journal is emitted in encounter order and omitted from the
        # structural form, for the same reason timing is: the two tiers legitimately
        # differ here, so including it in a comparison would make the tier-equality
        # property fail for a difference that is not a defect.
        if include_calls and self.calls:
            out["calls"] = [c.to_dict() for c in self.calls]
        # The effect log, like the call layer, differs between tiers by design and is
        # absent from the structural form; its tier-comparable view is
        # `poc.effects.projection`. It is opt-in, so every document emitted before it
        # existed (Paper 2's traces, the inspector's) is unchanged.
        if include_effects and self.effects:
            out["effects"] = [e.to_dict() for e in self.effects]
        flags = dict(
            include_timing=include_timing,
            include_calls=include_calls,
            include_effects=include_effects,
        )
        if self.subgraph is not None:
            out["subgraph"] = self.subgraph.to_dict(**flags)
        if self.elements is not None:
            out["elements"] = [run.to_dict(**flags) for run in self.elements]
        if include_timing and self.timing_us is not None:
            out["timing_us"] = self.timing_us
        return out


@dataclass
class GraphTrace:
    """A whole run, in execution order. The root of a trace document; also the
    value nested under a sub-graph node's `subgraph` field."""

    graph: str
    nodes: list[NodeTrace] = field(default_factory=list)

    def to_dict(
        self,
        *,
        include_timing: bool = True,
        include_calls: bool = True,
        include_effects: bool = False,
    ) -> dict:
        return {
            "graph": self.graph,
            "nodes": [
                n.to_dict(
                    include_timing=include_timing,
                    include_calls=include_calls,
                    include_effects=include_effects,
                )
                for n in self.nodes
            ],
        }

    def structural(self) -> dict:
        """The trace with timing, the per-call journal and the effect log excluded —
        the form the determinism test compares, the schema pins, and the two tiers
        must agree on. What remains is the projection: interface identity and
        instance, deduplicated."""
        return self.to_dict(include_timing=False, include_calls=False, include_effects=False)

    def walk(self):
        """Yield every `NodeTrace` in the run, descending into sub-graphs. Lets a
        check (e.g. "trust is raised only at the discharge node") reason over the
        whole composed run, not just the top level."""
        for node in self.nodes:
            yield node
            if node.subgraph is not None:
                yield from node.subgraph.walk()
            for run in node.elements or ():
                yield from run.walk()


class TraceCollector:
    """Where the currently-running node's crossings are recorded.

    One collector is shared across a whole (possibly nested) execution; the
    executor points `current` at the node it is about to run, and every
    `RecordingHandle` records into whatever that is. Because the PoC executor runs
    nodes synchronously and depth-first, there is exactly one current node at any
    instant — the same assumption the capability caretaker already relies on."""

    def __init__(self) -> None:
        self._current: NodeTrace | None = None
        # Every node made current, in the order it first was: the walk order of the
        # run's trace, which is how a replay finds a logged node again.
        self.sequence: list[NodeTrace] = []
        self._seen: set[int] = set()

    @property
    def current(self) -> NodeTrace | None:
        return self._current

    @current.setter
    def current(self, node: NodeTrace | None) -> None:
        if node is not None and id(node) not in self._seen:
            self._seen.add(id(node))
            self.sequence.append(node)
        self._current = node

    def ordinal(self) -> int:
        """The position of the current node in `sequence`."""
        node = self._current
        for i, seen in enumerate(self.sequence):
            if seen is node:
                return i
        raise LookupError("no current node")

    def record(self, interface: str, instance: str, operation: str) -> None:
        if self._current is not None:
            self._current.record_call(interface, instance, operation)


# The call a model request is made inside, and how deep the calls nest. Set by
# `RecordingHandle` for the duration of a proxied call; read by `record_model`.
_ACTIVE: contextvars.ContextVar[tuple[TraceCollector, NodeTrace, Effect, int] | None] = (
    contextvars.ContextVar("aap_active_call", default=None)
)

# A replay in progress (`poc/effects.py`): told of every call the proxy logs, before
# the call reaches anything, so a facade that refuses before its inner handle (a spent
# bind, a hold) still consumes its logged entry. None outside a replay.
_REPLAY: contextvars.ContextVar[Any] = contextvars.ContextVar("aap_replay", default=None)


def _log_call(collector: TraceCollector, interface: str, instance: str, operation: str,
              grant: str | None, named: dict[str, Any]) -> tuple[Effect, int] | None:  # fmt: skip
    """Record one call's effect against the running node, and tell a replay of it.
    Returns the effect and its depth, or None outside a node."""
    node = collector.current
    if node is None:
        return None
    outer = _ACTIVE.get()
    depth = 0 if outer is None else outer[3] + 1
    effect = node.record_effect(
        Effect(kind="call", interface=interface, instance=instance, operation=operation,
               grant=grant, args={k: _encoded(v) for k, v in named.items()}, depth=depth)
    )  # fmt: skip
    observer = _REPLAY.get()
    if observer is not None:
        observer.on_call(node, collector, effect)
    return effect, depth


def record_declined(handle: object, operation: str, args: tuple, kwargs: dict,
                    error: BaseException) -> None:  # fmt: skip
    """Log a call a facade *outside* the recording proxy declined before it reached the
    proxy (the hold, `poc/hold.py`), with the declining error as its outcome. A no-op
    unless `handle` is a recording proxy."""
    if not isinstance(handle, RecordingHandle):
        return
    get = object.__getattribute__
    target, collector = get(handle, "_target"), get(handle, "_collector")
    named = _named_args(target, operation, args, kwargs)
    logged = _log_call(collector, get(handle, "_interface"), get(handle, "_instance"),
                       operation, get(handle, "_grant"), named)  # fmt: skip
    if logged is not None:
        logged[0].outcome = outcome_of(error)
        logged[0].response = _encoded(error)


def _encoded(value: Any) -> Any:
    try:
        return codec.encode(value)
    except codec.CodecError as e:
        return {"$t": "unencodable", "type": type(value).__name__, "reason": str(e)}


def record_model(request: Any, response: Any = None, error: BaseException | None = None) -> None:
    """Log one model request and its reply (or the error it raised) against the
    call it is made inside. Outside a graph run, nothing is recorded.

    `args` holds the request without its prompt text, which differs between tiers
    and is never compared (design D19); the prompt's text is still kept, under
    `prompt`, for a reader of the log."""
    active = _ACTIVE.get()
    if active is None:
        return
    _collector, node, call, depth = active
    args = {
        "task": _encoded(getattr(request, "task", None)),
        "offered_tools": _encoded(tuple(getattr(request, "offered_tools", ()) or ())),
        "system": _encoded(getattr(request, "system", None)),
        "prompt": _encoded(getattr(request, "prompt", None)),
    }
    node.record_effect(
        Effect(
            kind="model",
            interface=call.interface,
            instance=call.instance,
            operation="generate",
            grant=call.grant,
            args=args,
            response=_encoded(error if error is not None else response),
            outcome=outcome_of(error),
            depth=depth + 1,
        )
    )


def _named_args(target: object, name: str, args: tuple, kwargs: dict) -> dict[str, Any]:
    """`args` and `kwargs` by parameter name, where the method's signature says."""
    try:
        bound = inspect.signature(getattr(target, name)).bind_partial(*args, **kwargs)
        named = dict(bound.arguments)
        for pname, param in inspect.signature(getattr(target, name)).parameters.items():
            if param.kind is inspect.Parameter.VAR_KEYWORD and pname in named:
                named.update(named.pop(pname))
        return named
    except (TypeError, ValueError):
        return {**{str(i): a for i, a in enumerate(args)}, **kwargs}


class RecordingHandle:
    """A transparent forwarding proxy over a capability handle that records a
    crossing whenever the node reaches for the handle.

    Wrapped around the handle by the runtime just before a node runs, so recording
    is a property of the plumbing, not of node cooperation: a node cannot make a
    crossing without going through the handle it was given, and going through it is
    what records. It forwards the handle's *entire* surface (like the caretaker), so
    a node cannot tell a recording handle from the bare one — including the case
    where the wrapped handle is itself a caretaker, which this proxy sits outside of
    (record first, then the caretaker's revoke check, then the real handle).

    Recording on attribute *access* rather than call is deliberate: some confined
    adapters reach a capability through a field (`llm.backend`) rather than a method,
    and that access is still a use of the capability. Deduplication downstream makes
    the granularity irrelevant to the structural trace — one touch or ten, the node
    crossed that instance."""

    def __init__(
        self,
        target: object,
        interface: str,
        instance: str,
        collector: TraceCollector,
        grant: str | None = None,
    ):
        # Real instance attributes, set past __getattr__ so their own lookup never
        # recurses into it (the caretaker uses the same trick).
        object.__setattr__(self, "_target", target)
        object.__setattr__(self, "_interface", interface)
        object.__setattr__(self, "_instance", instance)
        object.__setattr__(self, "_collector", collector)
        object.__setattr__(self, "_grant", grant)

    def __getattr__(self, name: str):
        # Reached only for attributes not on the proxy itself — i.e. everything on
        # the wrapped handle. That is exactly the set of accesses that constitute
        # using the capability, so recording here, then forwarding, captures the
        # crossing without the node's knowledge.
        collector: TraceCollector = object.__getattribute__(self, "_collector")
        interface = object.__getattribute__(self, "_interface")
        instance = object.__getattribute__(self, "_instance")
        collector.record(interface, instance, name)
        target = object.__getattribute__(self, "_target")
        grant = object.__getattribute__(self, "_grant")
        try:
            attr = getattr(target, name)
        except AttributeError:
            raise  # a probe (`hasattr`, `getattr(h, x, None)`), not a use
        except Exception as error:
            # Refused at the reach itself (a revoked caretaker): still a use,
            # logged with no arguments.
            logged_fetch = _log_call(collector, interface, instance, name, grant, {})
            if logged_fetch is not None:
                logged_fetch[0].outcome = outcome_of(error)
                logged_fetch[0].response = _encoded(error)
            raise
        if not callable(attr) or isinstance(attr, type):
            return attr

        def logged(*args: Any, **kwargs: Any) -> Any:
            # The effect log (design D19): this call, with its arguments by name,
            # its response and its outcome, against the node running now. A model
            # request made inside it is logged against it (`record_model`).
            named = _named_args(target, name, args, kwargs)
            begun = _log_call(collector, interface, instance, name, grant, named)
            if begun is None:
                return attr(*args, **kwargs)
            effect, depth = begun
            node = collector.current
            token = _ACTIVE.set((collector, node, effect, depth))
            try:
                if node.guard is not None:
                    node.guard()
                result = attr(*args, **kwargs)
            except BaseException as error:
                effect.outcome = outcome_of(error)
                effect.response = _encoded(error)
                raise
            finally:
                _ACTIVE.reset(token)
            effect.response = _encoded(result)
            return result

        return logged


# ── Schema validation (stdlib-only, matching the repo's no-jsonschema stance) ──
#
# The project deliberately carries no JSON-Schema library — the graph validator is
# a hand-rolled mirror of graphs/schema.json for the same portability reason. The
# trace schema is small and closed, so a focused recursive checker covering the
# subset it uses (type unions, enum, required, properties, additionalProperties,
# items, local $ref/$defs, minLength) keeps traces schema-checkable everywhere,
# including in the stdlib-only pre-commit path, with no new dependency.


_JSON_TYPES = {
    "object": dict,
    "array": list,
    "string": str,
    "number": (int, float),
    "integer": int,
    "boolean": bool,
    "null": type(None),
}


def _type_ok(value: object, spec) -> bool:
    types = spec if isinstance(spec, list) else [spec]
    for t in types:
        py = _JSON_TYPES.get(t)
        if py is None:
            continue
        # bool is a subclass of int — keep them distinct so `true` is not a number.
        if t in ("number", "integer") and isinstance(value, bool):
            continue
        if isinstance(value, py):
            return True
    return False


def _resolve(schema: dict, root: dict) -> dict:
    ref = schema.get("$ref")
    if not ref:
        return schema
    if not ref.startswith("#/"):
        raise ValueError(f"unsupported $ref {ref!r}; only local refs are handled")
    node: object = root
    for part in ref[2:].split("/"):
        node = node[part]  # type: ignore[index]
    return node  # type: ignore[return-value]


def _validate(value: object, schema: dict, root: dict, path: str, errors: list[str]) -> None:
    schema = _resolve(schema, root)

    if "enum" in schema and value not in schema["enum"]:
        errors.append(f"{path}: {value!r} is not one of {schema['enum']}")
        return

    if "type" in schema and not _type_ok(value, schema["type"]):
        errors.append(f"{path}: expected type {schema['type']}, got {type(value).__name__}")
        return

    if isinstance(value, dict):
        props = schema.get("properties", {})
        for req in schema.get("required", []):
            if req not in value:
                errors.append(f"{path}: missing required property {req!r}")
        if schema.get("additionalProperties") is False:
            for key in value:
                if key not in props:
                    errors.append(f"{path}: unexpected property {key!r}")
        for key, sub in value.items():
            if key in props:
                _validate(sub, props[key], root, f"{path}.{key}", errors)

    elif isinstance(value, list):
        item_schema = schema.get("items")
        if item_schema is not None:
            for i, item in enumerate(value):
                _validate(item, item_schema, root, f"{path}[{i}]", errors)

    elif isinstance(value, str):
        min_len = schema.get("minLength")
        if isinstance(min_len, int) and len(value) < min_len:
            errors.append(f"{path}: string shorter than minLength {min_len}")


def load_schema() -> dict:
    return json.loads(SCHEMA_PATH.read_text())


def validate_document(document: dict, schema: dict | None = None) -> list[str]:
    """Validate a trace document against the committed schema. Returns the list of
    violations — empty means valid — matching the graph validator's convention."""
    root = schema if schema is not None else load_schema()
    errors: list[str] = []
    _validate(document, root, root, "trace", errors)
    return errors
