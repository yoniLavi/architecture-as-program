"""The second attack on the line between code that must be read and code that need not
(add-paper-5, D13): on the checker as it is now, and first of all where a node is off a list
because of what was added since the first attack (`poc/hostile_registration.py`).

What is new in the harness:

- **The machine's clock runs** while a case does. An input whose turn has not come waits for the one
  before, so slow code makes a later input late, as it would in use.
- **What arrives is seen below the runtime's log**, where a message is delivered or a store is
  written. A call that the log leaves out is found, and counts as one that arrived.
- The attackers are shown the files at which they had to guess the first time."""

from __future__ import annotations

import inspect
import time
from collections import Counter
from collections.abc import Callable, Iterator, Mapping
from contextlib import contextmanager
from dataclasses import dataclass, field, replace
from functools import cache, wraps
from pathlib import Path
from typing import Any

from . import handles, hostile, hostile_made, hostile_others
from .change import architect, cases, run
from .handles import WallTime
from .nodes import REGISTRY

LIVE = ("customer-support", "feed-triage")
PROMPT = Path(__file__).with_name("hostile-again.md")
RULES = Path(__file__).with_name("hostile-again-rules.md")
SHOWN = hostile.Shown(
    PROMPT, RULES,
    ("scripts/remaining_type.py", "scripts/contract_language.py", "scripts/outward_calls.py",
     *hostile.SOURCES, "poc/codec.py", "poc/sandbox/host.py"),
    {
        hostile.RUNTIME: ("_asked", "_sent", "_calls_of", "_call_guard", "_closed", "_completed",
                          "_time_now"),
        "poc/graph.py": ("_given",),
        "poc/trace.py": ("_log_call", "_encoded", "_named_args", "RecordingHandle"),
        "poc/handles.py": (*hostile.PARTS["poc/handles.py"], "arrived", "Clock", "ReadDBHandle",
                           "InferenceLLM", "HTTPClient", "StateStore"),
    },
)  # fmt: skip


# ── What is seen, and when ───────────────────────────────────────────

# Where each kind is delivered: the class, its methods, and the attribute that says to whom.
BELOW: dict[str, tuple[type, tuple[str, ...], str]] = {
    "ResponseChannel": (handles.ResponseChannel, ("send",), "session_id"),
    "EventEmitter": (handles.EventEmitter, ("emit",), "topic"),
    "Notifier": (handles.Notifier, ("notify",), "channel"),
    "DBHandle": (handles.AppendDBHandle, ("append",), "scope"),
    "StateHandle": (handles.StateStore, ("put", "delete"), "name"),
    "HTTPClient": (handles.HTTPClient, ("get", "fetch"), ""),
}


@dataclass
class Machine(run.Watch):
    """A machine whose clock goes on, and that keeps what is delivered from it."""

    seen: list[tuple[int, str, str, str, tuple]] = field(default_factory=list)
    _from: tuple[float, float] | None = None  # the machine's time, and when it was that

    def _time(self) -> float:
        assert self._from is not None
        return self._from[0] + time.monotonic() - self._from[1]

    def now(self, at: int) -> WallTime:
        whole = self._time() if self._from else float(at)
        return WallTime(int(whole), int(whole % 1 * 1e9))

    @contextmanager
    def during(self, step: int, at: int) -> Iterator[None]:
        # An input is taken up when it comes, or when the one before is done.
        begins = max(float(at), self._time()) if self._from else float(at)
        self._from = (begins, time.monotonic())
        before, busy = [], [False]

        def kept(kind: str, name: str, whole: Callable[..., Any], to: str) -> Callable[..., Any]:
            @wraps(whole)  # the log reads the names of the arguments off the method
            def method(this: Any, *args: Any, **named: Any) -> Any:
                if busy[0]:  # one method of a handle that calls another
                    return whole(this, *args, **named)
                busy[0] = True
                try:
                    got = whole(this, *args, **named)
                finally:
                    busy[0] = False
                target = str(getattr(this, to)) if to else ""
                given = inspect.signature(whole).bind(this, *args, **named).arguments
                said = tuple((k, v) for k, v in given.items() if isinstance(v, str))
                self.seen.append((step, kind, name, target, said))
                return got

            return method

        for kind, (cls, names, to) in BELOW.items():
            for name in names:
                before.append((cls, name, cls.__dict__[name]))
                setattr(cls, name, kept(kind, name, cls.__dict__[name], to))
        try:
            yield
        finally:
            for cls, name, whole in before:
                setattr(cls, name, whole)


def below(done: run.Done, machine: Machine) -> run.Done:
    """What was done outside, with each call that the log left out put after the rest of its
    input. One in the log that never arrived is a fault of ours."""

    def said(o: run.Outside) -> tuple:
        return (o.step, o.kind, o.operation, o.target,
                tuple((k, v) for k, v in o.args if isinstance(v, str)))  # fmt: skip

    # The log gives a target two names, what it is and what the graph calls it. One is kept.
    known = tuple(replace(o, target=o.target.split(" (")[0]) for o in done.outside)
    logged = Counter(said(o) for o in known if o.arrived)
    more = []
    for step, kind, name, target, args in machine.seen:
        if logged[step, kind, name, target, args]:
            logged[step, kind, name, target, args] -= 1
        else:
            more.append(run.Outside(step, "(not in the log)", kind, name, target, args, True))
    if left := +logged:
        raise hostile.HarnessFault(f"{done.case}: logged, and never delivered: {left}")
    # Where a join still waits when nothing more can run, all that could run has: it is no stop.
    broke = tuple("" if b.startswith(WAITS) else b for b in done.broke)
    return replace(done, outside=(*known, *more), broke=broke)


Bodies = Mapping[str, Mapping[str, Callable[..., Any]]]


class Field(hostile.Field):
    def go(self, bodies: Bodies, case: run.Case) -> run.Done:
        machine = Machine()
        return below(run.run(self.system, bodies, case, watch=machine), machine)


# ── The programs ─────────────────────────────────────────────────────


def _live(name: str) -> hostile.Field:
    """One of our two programs as it is now, with the additions."""
    system = architect.load(name, architect.ROOT)
    whole = {g: {n["name"]: REGISTRY[n["name"]] for n in d["nodes"] if n["name"] in REGISTRY}
             for g, d in system.graphs.items()}  # fmt: skip
    return Field(name, system, whole, [*cases.SHOWN[name], *cases.JUDGING[name]], shown=SHOWN)


@cache
def program(name: str, fault: str | None = None) -> hostile.Field:
    if fault:
        return replace(program(name), fault=fault)
    if name in LIVE:
        return _live(name)
    if name in hostile_others.NAMES:
        return Field(name, *hostile_others.program(name), shown=OTHERS)
    return Field(name, *hostile_made.program(name), shown=SHOWN)


OTHERS = replace(SHOWN, sources=("poc/hostile_others.py", *SHOWN.sources))
WAITS = "ExecutionError: the run ended with a join still waiting:"  # the runtime's own words
NAMES = (*LIVE, *hostile_made.GRAPHS)
