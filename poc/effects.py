"""The effect log's two uses: comparing tiers, and replaying a run (weave strand 1).

`poc/trace.py` records the log (design D19): per node, every call through the
node's recording proxy with its values, and every model request and reply. This
module reads it.

**The projection** is the log's tier-comparable view. The two tiers run the same
node differently: the host tier's `ToolLLM.respond` is one call that loops inside
the handle, while a confined component loops itself and calls `step` once a round.
So calls on a model handle are left out, and what the model was asked and answered
is compared through the model entries: task, offered tools and reply, never prompt
text. Every other call is compared by interface, instance, operation, arguments,
response and outcome. Depth is left out, because a tool's lookup is nested inside
`respond` on the host tier and is not on the confined tier.

**A replay** runs a graph again with every response served from a log:
- a non-model handle becomes a `ReplayTarget`, which answers each call with the
  logged response, or raises the logged refusal;
- a model handle is rebuilt over a `ReplayBackend`, which answers each request
  with the logged reply, so the handle's own scope checks run again.
Anything the log does not hold, in the order it holds it, is a `Divergence` naming
the node, interface, instance and operation. A call that reaches a replay target
without going through a recording proxy has no effect to match, and diverges too:
that is how a crossing the log missed is found, by replay rather than by review
(design D19).

Calls are matched per node, and per (interface, instance) within it, in order. The
node is found by its position in execution order, which is the order of
`GraphTrace.walk()` (`tests/test_poc_effects.py` holds the two equal), so a replay
on the other tier finds each logged node again even though the calls inside it
interleave differently.
"""

from __future__ import annotations

import contextlib
import dataclasses
import inspect
from collections import deque
from collections.abc import Callable, Mapping
from typing import Any

from . import codec, contracts
from .graph import AssembledGraph
from .handles import InferenceLLM, ToolLLM
from .llm import LLMRequest, LLMResponse
from .runtime import ExecutionResult, execute
from .trace import _ACTIVE, _REPLAY, Effect, GraphTrace, NodeTrace, kind_of

MODEL_KIND = "LLMClient"

# Kinds whose update treats a `None` change as no change (`poc/bank.py` drops them
# before any scope check). A confined body passes every optional WIT field, `None`
# included, where a host body passes only the fields it sets; the projection drops
# `None` changes for these kinds so that the two compare. `tests/test_poc_effects.py`
# holds each handle to dropping them.
NONE_IS_UNCHANGED = frozenset({"UserProfile", "ScheduledPayments"})


class Divergence(RuntimeError):
    """A replay asked for something its log does not hold, in the order it holds it."""


# ── The log as a document ───────────────────────────────────────────


def log_document(result: ExecutionResult, boundary_value: object) -> dict:
    """A run's effect log, standing alone: its input, its terminal outputs, and its
    trace with every node's effects. Everything a replay needs besides the graph and
    the node bodies."""
    document = {
        "graph": result.trace.graph,
        "input": codec.encode(boundary_value),
        "terminals": codec.encode(result.terminals),
        "trace": result.trace.to_dict(include_timing=False, include_effects=True),
    }
    document["unencodable"] = unencodable(document)
    return document


def unencodable(document: dict) -> list[str]:
    """Every value the log could not encode, by where it is (a value with no codec
    entry is kept as a marker rather than failing the run; a replay refuses such a
    log, and a harness reports it)."""
    found: list[str] = []

    def walk(x: Any, where: str) -> None:
        if isinstance(x, dict):
            if x.get("$t") == "unencodable":
                found.append(f"{where}: {x.get('type')}")
                return
            for k, v in x.items():
                walk(v, f"{where}.{k}")
        elif isinstance(x, list):
            for i, v in enumerate(x):
                walk(v, f"{where}[{i}]")

    walk(document["trace"], "trace")
    return found


def _trusted_base_fault(error: BaseException | None) -> contracts.TrustedBaseFault | None:
    seen = set()
    while error is not None and id(error) not in seen:
        if isinstance(error, contracts.TrustedBaseFault):
            return error
        seen.add(id(error))
        error = error.__cause__ or error.__context__
    return None


def run_logged(graph: AssembledGraph, boundary_value: object, *,
               impls: Mapping[str, Callable[..., object]] | None = None,
               graphs: Any = None, sandbox: Any = None) -> dict:  # fmt: skip
    """Run `graph` and return its log document, whether the run completed or raised.
    A run that raised keeps the trace it had made, no terminals, and its error as
    `failure` (class and message), so the runs that matter most to the security
    outcomes (held, refused) are logged and replayable too."""
    result = ExecutionResult()
    failure = None
    try:
        execute(graph, boundary_value, impls=impls, graphs=graphs, sandbox=sandbox,
                _result=result)  # fmt: skip
    except Exception as error:
        failure = {"type": type(error).__name__, "message": str(error)}
        if (fault := _trusted_base_fault(error)) is not None:
            # Classed apart (weave 5.3): the proof says the body cannot fail so. A
            # sub-graph's fault arrives wrapped by its parent, so the cause chain is read.
            failure.update(fault="trusted-base", node=fault.node, proof=fault.proof)
        result.terminals = {}
    document = log_document(result, boundary_value)
    document["failure"] = failure
    return document


def _walk_nodes(trace: dict) -> list[dict]:
    out: list[dict] = []
    for node in trace["nodes"]:
        out.append(node)
        if "subgraph" in node:
            out.extend(_walk_nodes(node["subgraph"]))
        for run in node.get("elements", ()):
            out.extend(_walk_nodes(run))
    return out


def node_effects(document: dict) -> list[tuple[str, list[Effect]]]:
    """(node name, its effects) for every node of a log document, in walk order."""
    return [
        (n["node"], [Effect.from_dict(e) for e in n.get("effects", ())])
        for n in _walk_nodes(document["trace"])
    ]


def trace_effects(trace: GraphTrace) -> list[tuple[str, list[Effect]]]:
    """The same, read from a live trace."""
    return [(n.node, list(n.effects)) for n in trace.walk()]


# ── The projection ──────────────────────────────────────────────────


def _is_model_call(effect: Effect) -> bool:
    return effect.kind == "call" and kind_of(effect.grant) == MODEL_KIND


def _numbers(value: Any) -> Any:
    """Encoded `value` with every number a float: a confined body passes a number
    across WIT as an `f64` where the host tier may pass an `int`."""
    if isinstance(value, bool):
        return value
    if isinstance(value, int | float):
        return float(value)
    if isinstance(value, list):
        return [_numbers(v) for v in value]
    if isinstance(value, dict):
        return {k: _numbers(v) for k, v in value.items()}
    return value


def _comparable_args(effect: Effect) -> dict:
    """A call's arguments as the tiers can agree on them: without `within`, numbers as
    floats, and no `None` change for a kind that treats one as no change."""
    args = {k: v for k, v in effect.args.items() if k != "within"}
    if kind_of(effect.grant) in NONE_IS_UNCHANGED:
        args = {k: v for k, v in args.items() if v is not None}
    return _numbers(args)


def _projected(effect: Effect) -> tuple:
    if effect.kind == "model":
        args = effect.args
        return (
            "model",
            args.get("task"),
            repr(args.get("offered_tools")),
            repr(_numbers(effect.response)),
        )
    return (
        "call",
        effect.interface,
        effect.instance,
        effect.operation,
        repr(sorted(_comparable_args(effect).items())),
        repr(_numbers(effect.response)),
        effect.outcome,
    )


def projection(nodes: list[tuple[str, list[Effect]]]) -> list[tuple[str, list[tuple]]]:
    """The tier-comparable view of a log (see the module docstring)."""
    return [
        (name, [_projected(e) for e in effects if not _is_model_call(e)]) for name, effects in nodes
    ]


# ── Replay ──────────────────────────────────────────────────────────


class ReplayLog:
    """A log's effects as queues: per node, its non-model calls per (interface,
    instance), and its model entries. Consumed in order by a replay."""

    def __init__(self, nodes: list[tuple[str, list[Effect]]]):
        self.names = [name for name, _ in nodes]
        self.served: dict[int, Effect] = {}
        self.calls: list[dict[tuple[str, str], deque[Effect]]] = []
        self.models: list[deque[Effect]] = []
        for _name, effects in nodes:
            calls: dict[tuple[str, str], deque[Effect]] = {}
            models: deque[Effect] = deque()
            for e in effects:
                if e.kind == "model":
                    models.append(e)
                elif not _is_model_call(e):
                    calls.setdefault((e.interface, e.instance), deque()).append(e)
            self.calls.append(calls)
            self.models.append(models)

    @classmethod
    def of(cls, document: dict) -> ReplayLog:
        return cls(node_effects(document))

    def _ordinal(self, node: NodeTrace, collector: Any) -> int:
        i = collector.ordinal()
        if i >= len(self.names) or self.names[i] != node.node:
            logged = self.names[i] if i < len(self.names) else "nothing"
            raise Divergence(f"node {i} is {node.node!r}, but the log has {logged!r} there")
        return i

    def on_call(self, node: NodeTrace, collector: Any, effect: Effect) -> None:
        """Told by the recording proxy of each call it logs in the replay, before the
        call goes anywhere: the next logged call of that (interface, instance) is
        consumed and compared here, so a facade that refuses before reaching its
        inner handle still consumes the entry it logged."""
        if _is_model_call(effect):
            return
        i = self._ordinal(node, collector)
        queue = self.calls[i].get((effect.interface, effect.instance))
        where = f"node {node.node!r}: {effect.interface} ({effect.instance}) {effect.operation!r}"
        if not queue:
            raise Divergence(f"{where}: the log holds no further call here")
        logged = queue.popleft()
        if logged.operation != effect.operation or (
            _comparable_args(logged) != _comparable_args(effect)
        ):
            raise Divergence(
                f"{where}: the log has {logged.operation!r} with {_comparable_args(logged)}, "
                f"the replay made {effect.operation!r} with {_comparable_args(effect)}"
            )
        self.served[id(effect)] = logged

    def next_call(self, op: str) -> Effect:
        """The logged entry for the call now reaching a replayed handle: the one the
        proxy consumed for it (`on_call`)."""
        active = _ACTIVE.get()
        logged = None if active is None else self.served.pop(id(active[2]), None)
        if active is None or logged is None or active[2].operation != op:
            raise Divergence(
                f"a call to {op!r} reached a replayed handle without going through a "
                "recording proxy: the effect log does not see this crossing"
            )
        return logged

    def next_model(self, request: LLMRequest) -> Effect:
        active = _ACTIVE.get()
        if active is None:
            raise Divergence("a model request was made outside any logged call")
        collector, node, effect, _depth = active
        i = self._ordinal(node, collector)
        where = f"node {node.node!r}: model request inside {effect.operation!r}"
        if not self.models[i]:
            raise Divergence(f"{where}: the log holds no further model entry here")
        logged = self.models[i].popleft()
        asked = (request.task, codec.encode(tuple(request.offered_tools)))
        had = (logged.args.get("task"), logged.args.get("offered_tools"))
        if asked != had:
            raise Divergence(f"{where}: the log has task and tools {had}, the replay {asked}")
        return logged

    def leftover(self) -> list[str]:
        """Every logged entry a replay did not consume, named."""
        out: list[str] = []
        for name, calls, models in zip(self.names, self.calls, self.models, strict=True):
            for (interface, instance), queue in calls.items():
                out += [f"{name}: {interface} ({instance}) {e.operation!r}" for e in queue]
            out += [f"{name}: model {e.args.get('task')!r}" for e in models]
        return out


def _served(logged: Effect) -> Any:
    value = codec.decode(logged.response)
    if logged.outcome != "crossed":
        if isinstance(value, BaseException):
            raise value
        raise Divergence(f"logged outcome {logged.outcome!r} without an error to raise")
    return value


class ReplayTarget:
    """A non-model handle in a replay: every operation is served from the log. It
    keeps the handle it stands in for only for its methods' signatures, so a call's
    arguments are named as they were when logged; that handle is never called."""

    def __init__(self, log: ReplayLog, original: object):
        self._log = log
        self._original = original

    def __getattr__(self, name: str) -> Callable[..., Any]:
        if name.startswith("__"):
            raise AttributeError(name)
        log = self._log

        def served(*_args: Any, **_kwargs: Any) -> Any:
            return _served(log.next_call(name))

        with contextlib.suppress(AttributeError, TypeError, ValueError):
            signature = inspect.signature(getattr(self._original, name))
            served.__signature__ = signature  # type: ignore[attr-defined]
        return served


class ReplayBackend:
    """A model backend in a replay: every reply is served from the log."""

    def __init__(self, log: ReplayLog):
        self._log = log

    def generate(self, request: LLMRequest) -> LLMResponse:
        reply = _served(self._log.next_model(request))
        if not isinstance(reply, LLMResponse):
            raise Divergence(f"a logged model reply is a {type(reply).__name__}")
        return reply


def _replayed(handle: object, cap_type: str, log: ReplayLog) -> object:
    if kind_of(cap_type) == MODEL_KIND:
        if isinstance(handle, InferenceLLM | ToolLLM):
            return dataclasses.replace(handle, backend=ReplayBackend(log))
        raise Divergence(f"cannot rebuild a {type(handle).__name__} for {cap_type!r} in a replay")
    return ReplayTarget(log, handle)


def replayed_graph(graph: AssembledGraph, log: ReplayLog) -> AssembledGraph:
    """`graph` with every handle replaced for a replay from `log`."""
    return dataclasses.replace(
        graph,
        handles={t: _replayed(h, t, log) for t, h in graph.handles.items()},
        instances={k: _replayed(h, k[1], log) for k, h in graph.instances.items()},
        revokers={},
        rotators={},
    )


def replay(
    graph: AssembledGraph,
    document: dict,
    *,
    impls: Mapping[str, Callable[..., object]] | None = None,
    graphs: Any = None,
    same_tier: bool = True,
) -> tuple[ExecutionResult, ReplayLog]:
    """Run `graph` again from `document` (`log_document`'s output) with every handle
    response and model reply served from it. Raises `Divergence` at the first call
    the log does not hold, and if any logged entry is left unconsumed. The graph is
    assembled by the caller on whichever tier the replay is to run on: `same_tier`
    says whether that is the tier the log was made on, which decides how much of the
    run must be reproduced (`_compare`)."""
    missing = unencodable(document)
    if missing:
        raise Divergence(f"the log holds values it could not encode, so cannot serve: {missing}")
    log = ReplayLog.of(document)
    token = _REPLAY.set(log)
    result = ExecutionResult()
    failure = None
    try:
        execute(
            replayed_graph(graph, log),
            codec.decode(document["input"]),
            impls=impls,
            graphs=graphs,
            _result=result,
        )
    except Divergence:
        raise
    except Exception as error:
        failure = {"type": type(error).__name__, "message": str(error)}
        result.terminals = {}
    finally:
        _REPLAY.reset(token)
    logged_failure = document.get("failure")
    if not same_tier:  # the tiers word the same refusal differently; its class agrees
        failure = failure and {"type": failure["type"]}
        logged_failure = logged_failure and {"type": logged_failure["type"]}
    if failure != logged_failure:
        raise Divergence(f"the log's run ended with {logged_failure}, the replay with {failure}")
    left = log.leftover()
    if left:
        raise Divergence("the replay did not consume every logged entry: " + "; ".join(left))
    _compare(document, result, same_tier=same_tier)
    return result, log


def _first_difference(had: list, made: list) -> str:
    for k, (a, b) in enumerate(zip(had, made, strict=False)):
        if a != b:
            return f"entry {k}: the log has {a!r}, the replay made {b!r}"
    return f"the log has {len(had)} entries, the replay made {len(made)}"


def _compare(document: dict, result: ExecutionResult, *, same_tier: bool) -> None:
    """The replay reproduced the run: on the same tier, every effect exactly (order
    across handles, the model's prompt and system text, a model handle's arguments);
    across tiers, the projection. The outputs, in both."""
    logged, made = node_effects(document), trace_effects(result.trace)
    if same_tier:
        a = [(n, [e.to_dict() for e in es]) for n, es in logged]
        b = [(n, [e.to_dict() for e in es]) for n, es in made]
    else:
        a, b = projection(logged), projection(made)
    if a != b:
        for (na, ea), (nb, eb) in zip(a, b, strict=False):
            if (na, ea) != (nb, eb):
                raise Divergence(f"node {na!r}: {_first_difference(ea, eb)}")
        raise Divergence(f"the log has {len(a)} nodes, the replay ran {len(b)}")
    terminals = codec.encode(result.terminals)
    if terminals != document["terminals"]:
        raise Divergence(
            f"the replay's outputs differ: the log has {document['terminals']!r}, "
            f"the replay {terminals!r}"
        )
