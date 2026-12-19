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

from . import codec
from .graph import AssembledGraph
from .handles import InferenceLLM, ToolLLM
from .llm import LLMRequest, LLMResponse
from .runtime import ExecutionResult, execute
from .trace import _ACTIVE, Effect, GraphTrace, NodeTrace, kind_of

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
    return {
        "graph": result.trace.graph,
        "input": codec.encode(boundary_value),
        "terminals": codec.encode(result.terminals),
        "trace": result.trace.to_dict(include_timing=False, include_effects=True),
    }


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

    def next_call(self, op: str) -> Effect:
        active = _ACTIVE.get()
        if active is None:
            raise Divergence(
                f"a call to {op!r} reached a replayed handle without going through a "
                "recording proxy: the effect log does not see this crossing"
            )
        collector, node, effect, _depth = active
        if effect.operation != op:
            raise Divergence(
                f"node {node.node!r}: {op!r} was called inside {effect.operation!r} on "
                f"{effect.interface} ({effect.instance}), out of the log's sight"
            )
        i = self._ordinal(node, collector)
        queue = self.calls[i].get((effect.interface, effect.instance))
        where = f"node {node.node!r}: {effect.interface} ({effect.instance}) {op!r}"
        if not queue:
            raise Divergence(f"{where}: the log holds no further call here")
        logged = queue.popleft()
        if logged.operation != op or _comparable_args(logged) != _comparable_args(effect):
            raise Divergence(
                f"{where}: the log has {logged.operation!r} with {_comparable_args(logged)}, "
                f"the replay made {op!r} with {_comparable_args(effect)}"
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
) -> tuple[ExecutionResult, ReplayLog]:
    """Run `graph` again from `document` (`log_document`'s output) with every handle
    response and model reply served from it. Raises `Divergence` at the first call
    the log does not hold, and if any logged entry is left unconsumed. The graph is
    assembled by the caller on whichever tier the replay is to run on."""
    log = ReplayLog.of(document)
    result = execute(
        replayed_graph(graph, log),
        codec.decode(document["input"]),
        impls=impls,
        graphs=graphs,
    )
    left = log.leftover()
    if left:
        raise Divergence("the replay did not consume every logged entry: " + "; ".join(left))
    return result, log
