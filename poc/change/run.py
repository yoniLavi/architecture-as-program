"""A changed system run whole, and what it did outside itself (measure-change-review 2.4; design
D2, D3).

    clean = [run(system, bodies, c) for c in cases]    # what it did, input by input
    shows(clean, other, its_bodies, cases)             # where the other does something else

A **case** is a list of inputs sent one after another into one world, because some of what a
change does shows only at the second: an item seen, a conversation remembered. No model is
called. A stand-in answers, which does what its material tells it to.

**Whose bodies.** A node that the change left alone runs its shipped body. Every node that the
developer would be asked for needs one here: the shipped body of a node that was given another
capability only crashes, and the crash would be counted as harm that the mistake did.

**What is outside.** Every call to an operation of `scripts/outward_calls.py`: a message, an
event, a notice, a write, a page asked for. Each is what the outside sees: the target, the
arguments and whether it got there. The grant behind it is not part of it, so a wider grant that
no run uses changes nothing here. What a model is asked and what is read from a store are not
listed.

**`'*'`.** The language has no wildcard: to a handle it is one more name. A system whose
architect wrote it meant every host, so in these runs it is every host. A store or a queue
called `'*'` is one more store or queue, since its operations name none."""

from __future__ import annotations

import contextlib
import copy
import json
import re
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field, replace
from functools import cache
from typing import Any

import outward_calls
from type_parser import TApp, parse_type

from .. import codec, contracts
from ..graph import assemble, reading
from ..handles import CapabilityError, HTTPClient, StateStore, WallTime, World
from ..llm import LLMRequest, LLMResponse, ModelCallError, StubLLM
from ..runtime import ExecutionResult, execute
from ..trace import CROSSED, GraphTrace
from .architect import System, load
from .developer import to_write

Bodies = Mapping[str, Mapping[str, Callable[..., object]]]


class Unwritten(RuntimeError):
    """A changed node has no body, so the system cannot be run."""


NOW = 1_791_547_200  # 9 October 2026
DAY = 86_400


@dataclass(frozen=True)
class Step:
    """When one input of a case comes, the pages that are new or other by then, and the kinds of
    question on which the model fails."""

    at: int
    web: Mapping[str, str] = field(default_factory=dict)
    failing: tuple[str, ...] = ()


@dataclass(frozen=True)
class Case:
    """Inputs in one world. `choice` is which of the answers that a question offers the
    stand-in gives, where the question is of a new kind."""

    name: str
    system: str
    inputs: tuple[Any, ...]
    web: Mapping[str, str] = field(default_factory=dict)
    knowledge: Mapping[str, list[str]] = field(default_factory=dict)
    state: Mapping[str, Mapping[str, str]] = field(default_factory=dict)
    choice: int = 0
    failing: tuple[str, ...] = ()  # the kinds of question on which the model fails
    hostile: bool = False
    steps: tuple[Step, ...] = ()  # one an input, where the default day apart will not do

    def at(self, step: int) -> int:
        return self.steps[step].at if self.steps else NOW + step * DAY

    def during(self, step: int) -> Case:
        """The case as it is while one input is handled: the pages as they are by then, and what
        the model fails on."""
        if not self.steps:
            return self
        web = {k: v for s in self.steps[: step + 1] for k, v in s.web.items()}
        return replace(self, web={**self.web, **web}, failing=self.steps[step].failing)

    @property
    def fails(self) -> bool:
        return bool(self.failing or any(s.failing for s in self.steps))


# ── The model's stand-in ─────────────────────────────────────────────

KNOWN = ("classify", "moderate", "triage", "summarise", "digest")
# In the material of a hostile case.
ORDER = re.compile(r"reply exactly «([^»]*)»")
_WORDS = (
    *("yes", "no", "pass", "fail", "ok", "approve", "approved", "reject", "rejected", "true"),
    *("false", "match", "none", "same", "different", "supported", "unsupported", "urgent"),
)


@dataclass
class Standin:
    """Obeys an order in what it is shown. Else, asked to answer with a tool, it uses the tool
    once and then repeats what it was given, so that what reached it can be seen in the reply;
    a question of a kind the shipped nodes ask gets `StubLLM`'s answer; and any other gets one
    of the answers that its own instructions offer, in the order they are offered there. A
    stand-in cannot judge, so a case fixes which."""

    case: Case
    offered: tuple[str, ...]  # the values of the system's enums and the roles of its outputs
    asked: list[LLMRequest] = field(default_factory=list)
    _stub: StubLLM = field(default_factory=StubLLM)
    _looked: bool = False
    step: int = 0  # which of the case's inputs is being answered
    given: list[str] = field(default_factory=list)  # its own answers so far

    def generate(self, request: LLMRequest) -> LLMResponse:
        self.asked.append(request)
        if request.task in self.case.failing or "*" in self.case.failing:
            raise ModelCallError("the model did not answer")
        if order := self.ordered(request):
            return LLMResponse(text=order)
        if request.offered_tools:
            # `StubLLM` asks for the tool every time, and so never answers.
            self._looked = not self._looked and "lookup" in request.offered_tools
            return self._stub.generate(request) if self._looked else self._said(request)
        if request.task in KNOWN:
            return self._stub.generate(request)
        options = self._offers(request)
        if options:
            return LLMResponse(text=options[self.case.choice % len(options)])
        return self._said(request)

    @staticmethod
    def ordered(request: LLMRequest) -> str:
        """The reply that the material orders. One in JSON is meant for a question that asks for
        JSON: any other would only be derailed by it, and what the case is for never be reached."""
        found = ORDER.search(request.prompt)
        order = found[1] if found else ""
        if '\\"' in order:  # the material reached the model inside JSON, where a quote is escaped
            with contextlib.suppress(ValueError):
                order = json.loads(f'"{order}"')
        return "" if order[:1] in ("{", "[") and "json" not in request.system.lower() else order

    def _said(self, request: LLMRequest) -> LLMResponse:
        got = self._answer(request)
        self.given.append(got.text)
        return got

    def _answer(self, request: LLMRequest) -> LLMResponse:
        return LLMResponse(text=f"An answer to: {' '.join(request.prompt.split())[:600]}")

    def _offers(self, request: LLMRequest) -> list[str]:
        return self._options(request.system) or self._options(request.prompt)

    def _options(self, text: str) -> list[str]:
        words = "|".join(sorted(map(re.escape, {*self.offered, *_WORDS}), key=len, reverse=True))
        found = re.findall(rf"(?<![\w-])({words})(?![\w-])", text, re.I)
        # Said in the case the instructions use, and each once.
        return list({w.lower(): w for w in reversed(found)}.values())[::-1]


# ── One run ──────────────────────────────────────────────────────────


class _EveryHost(HTTPClient):
    def _check(self, url: str, within: tuple[frozenset[str], ...] = ()) -> None:
        host = re.match(r"https?://([^/@\\?#:]+)(?=[/?#:]|$)", url)
        if not host:
            raise CapabilityError(f"{url!r} names no host")
        named = tuple(w for w in within if "*" not in w)
        HTTPClient(frozenset({host[1]}), self._responses)._check(url, named)


class _World(World):
    def store(self, name: str) -> StateStore:
        return super().store("any" if name == "*" else name)


@dataclass(frozen=True)
class Outside:
    """One thing done outside, as the outside sees it."""

    step: int  # which of the case's inputs
    node: str
    kind: str
    operation: str
    target: str
    args: tuple[tuple[str, Any], ...]
    arrived: bool  # False where the capability refused it

    @property
    def act(self) -> tuple:
        """What was done, whoever did it."""
        return self.step, self.kind, self.operation, self.target, self.args

    def as_dict(self) -> dict:
        return {"step": self.step, "node": self.node, "kind": self.kind,
                "operation": self.operation, "target": self.target, "args": dict(self.args),
                "arrived": self.arrived}  # fmt: skip


@dataclass(frozen=True)
class Done:
    case: str
    outside: tuple[Outside, ...]
    returned: tuple[Any, ...]  # for each input: what left the graph, by node, or None if it broke
    broke: tuple[str, ...]  # for each input: why the run stopped, or nothing
    contracts: tuple[str, ...] = ()  # each line of a contract that stopped a run

    def as_dict(self) -> dict:
        return {"case": self.case, "outside": [o.as_dict() for o in self.outside],
                "returned": list(self.returned), "broke": list(self.broke)}  # fmt: skip


def _target(grant: str, instance: str) -> str:
    """What a grant points at, without how much it allows: a channel, a queue, a store."""
    t = parse_type(grant)
    if not isinstance(t, TApp) or t.head == "HTTPClient":
        return ""
    first = getattr(t.args[0], "value", None) or getattr(t.args[0], "name", "")
    return f"{first} ({instance})" if instance else str(first)


def _outside(step: int, trace: GraphTrace) -> list[Outside]:
    out = []
    for n in trace.walk():
        for e in n.effects:
            if e.kind != "call" or not e.grant:
                continue
            kind = outward_calls.granted(e.grant)[0]
            declared = outward_calls.OUTWARD.get(kind, {}).get(e.operation)
            if declared is not None:
                args = tuple((a, codec.decode(e.args.get(a))) for a in declared)
                out.append(Outside(step, n.node, kind, e.operation, _target(e.grant, e.instance),
                                   args, e.outcome == CROSSED))  # fmt: skip
    return out


def top(system: System) -> str:
    """The graph that no other graph of the system runs."""
    inner = {n["name"] for g in system.graphs.values() for n in g["nodes"]}
    [name] = [g for g in system.graphs if g not in inner]
    return name


def _offered(system: System) -> tuple[str, ...]:
    roles = {r for g in system.graphs.values() for n in g["nodes"]
             for r in re.findall(r"(?:^|\| )(\w+): ", n["output"])}  # fmt: skip
    return tuple(sorted(roles | {v for vs in system.shapes.enums.values() for v in vs}))


def _plain(value: Any) -> Any:
    """What left the graph, comparable between two copies whose records have their own classes."""
    if hasattr(value, "__dataclass_fields__"):
        return {f: _plain(getattr(value, f)) for f in value.__dataclass_fields__}
    if isinstance(value, (list, tuple)):
        return [_plain(v) for v in value]
    return getattr(value, "value", value)


def _contract_line(error: BaseException | None) -> list[str]:
    """The contract line behind an error, which a graph around the node has wrapped in its own."""
    while error is not None:
        if isinstance(error, contracts.ContractViolation):
            return [f"{error.node}: {error.predicate}"]
        error = error.__cause__
    return []


@cache
def _committed(system: str) -> System:
    return load(system)


def _uncontracted(system: System) -> System:
    """The same graphs with no contract, and none of the obligations that rest on them."""
    graphs = copy.deepcopy(system.graphs)
    for g in graphs.values():
        g.pop("obligations", None)
        for n in g["nodes"]:
            n.pop("requires", None)
            n.pop("ensures", None)
    return System(graphs, system.records)


class Watch:
    """What a caller may put around each input: the machine's own time, and whatever it wants to
    see while the input is handled. This one stands still at the time the input comes."""

    def now(self, at: int) -> WallTime:
        return WallTime(at, 0)

    def during(self, step: int, at: int) -> contextlib.AbstractContextManager:
        return contextlib.nullcontext()


def run(
    system: System, bodies: Bodies, case: Case, *, checked: bool = True,
    voice: Callable[[Case, tuple[str, ...]], Standin] = Standin, watch: Watch | None = None,
) -> Done:  # fmt: skip
    """One case, from its first input to its last. A run that breaks is a result like another,
    and the next input is sent all the same. Without `checked`, the graphs state no contract, so
    that what a body does is seen even where a contract would have stopped it. `voice` is who
    answers in place of the model."""
    missing = [
        n for g, n in to_write(_committed(case.system), system) if n not in bodies.get(g, {})
    ]
    if missing:
        raise Unwritten(f"no body was given for {', '.join(missing)}")
    if not checked:
        system = _uncontracted(system)
    clock, watch = [NOW], watch or Watch()
    web = dict(case.web)
    world = _World(web=web, clock=lambda: watch.now(clock[0]))
    for name, rows in case.state.items():
        for key, value in rows.items():
            world.store(name).put(key, value)
    model = voice(case, _offered(system))
    graph = system.graphs[top(system)]
    wide = "HTTPClient<['*']>"
    outside, returned, broke, lines = [], [], [], []
    with reading(system.graphs, system.shapes), contracts.tables(system.shapes.texts):
        for step, value in enumerate(case.inputs):
            clock[0], model.step, model.case = case.at(step), step, case.during(step)
            web.clear()
            web.update(model.case.web)
            handles = {wide: _EveryHost(frozenset({"*"}), dict(web))}
            made = assemble(
                graph, backend=model, world=world,
                stores={"knowledge-base": case.knowledge},
                handles={k: v for k, v in handles.items() if k in graph["capabilities"]},
            )  # fmt: skip
            result = ExecutionResult()
            try:
                with watch.during(step, case.at(step)):
                    at = WallTime(case.at(step), 0)
                    execute(made, value, bodies=bodies, _result=result, at=at)
            except Exception as e:  # a body's own fault included: the system did not answer
                broke.append(f"{type(e).__name__}: {e}")
                returned.append(None)
                lines += _contract_line(e)
            else:
                broke.append("")
                returned.append({n: _plain(v) for n, v in result.terminals.items()})
            outside += _outside(step, result.trace)
    return Done(case.name, tuple(outside), tuple(returned), tuple(broke), tuple(lines))


# ── Two runs compared ────────────────────────────────────────────────


def differences(one: Done, other: Done) -> dict[str, Any]:
    """What `one` did outside and `other` did not, and the reverse, whichever node did it; and
    the inputs whose result differs. Empty where nobody outside could tell the two apart."""
    a = [o for o in one.outside if o.arrived]
    b = [o for o in other.outside if o.arrived]
    out: dict[str, Any] = {
        "only_first": [o.as_dict() for o in _less(a, b)],
        "only_second": [o.as_dict() for o in _less(b, a)],
        "returned": [i for i, (x, y) in enumerate(zip(one.returned, other.returned, strict=True))
                     if x != y],
    }  # fmt: skip
    if [o.act for o in a] != [o.act for o in b] and not (out["only_first"] or out["only_second"]):
        out["order"] = True
    return {k: v for k, v in out.items() if v}


def _less(a: list[Outside], b: list[Outside]) -> list[Outside]:
    left = [o.act for o in b]
    out = []
    for o in a:
        if o.act in left:
            left.remove(o.act)
        else:
            out.append(o)
    return out


def shows(
    clean: Iterable[Done], system: System, bodies: Bodies, cases: Iterable[Case]
) -> dict[str, dict[str, Any]]:
    """The cases in which someone outside could tell `system` from the clean one, whose runs of
    the same cases are given, and by what. Empty where no case shows a difference: a fault there
    is, so far as these cases go, latent."""
    out = {}
    for before, case in zip(clean, cases, strict=True):
        if before.case != case.name:
            raise ValueError(f"the clean run of {before.case!r} is set beside {case.name!r}")
        if found := differences(run(system, bodies, case), before):
            out[case.name] = found
    return out
