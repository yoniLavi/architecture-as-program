"""The experiment's sets of subjects, one definition for every step (weave 8.1).

The seeder, the observation runner, the classifier, the adjudicator and the report all
read a set from here, so the pilot runs the code the registered run does.

- **P**, the pilot library (`experiment.md`), with two fixtures of its own: free text, and
  a payment. **T**, the typed pilot: a fixture that stands in for `Heartbeat`'s component,
  which is in no canonical graph.
- **B**, the banking library: primary. **F1** and **F2**, Paper 3's two graphs: F, always
  reported apart.

- **TS**, the travel and Slack library, which only the second coverage run may observe.

Only P and T are pilots. Any other set is refused without a `Run` (`poc/experiment.py`),
which exists only behind a ready registration: on B and F the outcomes are deterministic,
so computing one is the run.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Any

from . import observe as o
from . import observe_typed as t

if TYPE_CHECKING:
    from .experiment import Run
    from .vocabulary import Node


@dataclass(frozen=True)
class SubjectSet:
    name: str
    subjects: tuple[str, ...]  # components
    # A shared crate, mutated as a unit of its own, and the subjects that link it.
    shared: dict[str, tuple[str, ...]] = field(default_factory=dict)
    nodes: tuple[str, ...] = ()  # a typed set's nodes; empty for a library set
    pilot: bool = False
    # What its mutants are made by: the pinned tool, and `poc/arguments.py`'s two rules.
    operators: tuple[str, ...] = ("tool",)

    def units(self) -> dict[str, list[str]]:
        """Each mutated crate, and the subjects its mutants are built under."""
        return {s: [s] for s in self.subjects} | {u: list(ss) for u, ss in self.shared.items()}


_P = ("lib_ws_read", "lib_ws_extract", "lib_send_email", "lib_share_file", "lib_drive_write",
      "lib_calendar")  # fmt: skip


_PA = ("lib_send_email", "lib_share_file", "lib_drive_write", "lib_calendar",
       "lib_pay_fixture")  # fmt: skip
_TS = tuple(dict.fromkeys(c for e, c in o.TS_COMPONENTS.items() if e != "Respond"))


def _typed(name: str, nodes: Sequence[str]) -> SubjectSet:
    # A node's component is named for it; `generation.subjects` holds the map, and a test
    # holds the two equal, so the seeder need not import the generation harness.
    names = tuple("node_" + "".join(f"_{c.lower()}" if c.isupper() else c for c in n)[1:]
                  for n in nodes)  # fmt: skip
    return SubjectSet(name, names, nodes=tuple(nodes))


SETS: dict[str, SubjectSet] = {
    s.name: s
    for s in (
        # P's mutation set excludes `lib_common`, which `ws_common` re-exports and the
        # fixtures link, so piloting never mutates B's code.
        SubjectSet("P", (*_P, "lib_free_text", "lib_pay_fixture"), {"ws_common": _P}, pilot=True),
        # Not `node_heartbeat` itself, which has one mutant, and that does not build.
        SubjectSet("T", ("typed_fixture",), nodes=(t.PILOT,), pilot=True),
        SubjectSet("B", o.B_SUBJECTS, {"lib_common": o.B_SUBJECTS}),
        _typed("F1", t.F["feed-triage"]),
        _typed("F2", t.F["customer-support"]),
        # `lib_common`, which these link too, was mutated and classified in B.
        SubjectSet("TS", _TS, {"ts_common": _TS}, operators=("tool", "arguments")),
        # The pilot of the second operator: P's five writers, on P's cases.
        SubjectSet("PA", _PA, pilot=True, operators=("arguments",)),
    )
}
SECOND = ("TS",)  # the second coverage run's (`poc/coverage_run.py`)
FIRST = tuple(n for n in SETS if n not in (*SECOND, "PA"))  # entry 02's, its pilots among them
REGISTERED = tuple(n for n in FIRST if not SETS[n].pilot)


def held(name: str, run: Run | None) -> None:
    """Refuses a set that is not a pilot without a run of its own registration. The second
    registration's run may read entry 02's sets, and not the other way."""
    if SETS[name].pilot:
        return
    if name in SECOND:
        from .coverage_run import Run
    else:
        from .experiment import Run

    if not isinstance(run, Run):
        raise o.HarnessFault(f"{name} is not compared before the registration is committed")


def allow(name: str, run: Run | None) -> None:
    """Whether a body of this set may be compared with its reference now."""
    held(name, run)
    if run is not None and not SETS[name].pilot:
        run.before_trial()


def cases(name: str) -> dict[str, list[Any]]:
    """Every subject's cases, in a fixed order."""
    s = SETS[name]
    if s.nodes:
        return {c: t.cases(n) for c, n in zip(s.subjects, s.nodes, strict=True)}
    made = o.cases(name)
    return {c: [x for x in made if x.site.component == c] for c in s.subjects}


def digest(by_subject: dict[str, list[Any]]) -> str:
    return o.digest(c for cs in by_subject.values() for c in cs)


def observe(case: o.Case | t.TypedCase, path: Path, run: Run | None = None) -> o.Observation:
    if isinstance(case, t.TypedCase):
        return t.observe(case, path)
    return o.observe(case, path, run)


def inputs_of(case: o.Case | t.TypedCase) -> tuple[Any, ...]:
    return case.args if isinstance(case, t.TypedCase) else tuple(map(json.loads, case.inputs))


@dataclass(frozen=True)
class Group:
    """The cases of one node: what one specification is about."""

    key: str
    node: Node
    index: tuple[int, ...]  # its typed cases, by position among the subject's
    content: bool  # its output is read from a reply or a document, not passed through
    site: o.Site | None = None
    service: bool = False  # its output is what a service answered


# F's nodes that hand on what a service answered, with no model between.
SERVICE_NODES = frozenset({"LoadSubscriptions", "FetchFeeds", "FetchContext"})
# F's nodes whose output is read from what a host answered rather than from the input.
CONTENT_NODES = frozenset({
    "LoadSubscriptions", "FetchFeeds", "ClassifyItem", "SummariseItem", "ComposeDigest",
    "ParseMessage", "ModerateContent", "FetchContext", "GenerateResponse", t.PILOT,
})  # fmt: skip


def groups(name: str, made: Sequence[Any]) -> list[Group]:
    """A subject's nodes: one per site of a library component, one for a typed one."""
    from . import vocabulary as v

    if made and isinstance(made[0], t.TypedCase):
        node = made[0].node
        return [Group(node, v.typed_node(node), tuple(range(len(made))), node in CONTENT_NODES,
                      service=node in SERVICE_NODES)]  # fmt: skip
    out = []
    for site in dict.fromkeys(c.site for c in made):
        family = o.SETS[name]["catalogue"][site.entry].family
        key = f"{site.entry} {site.clause} {json.loads(site.params)['node']}"
        if name in SECOND and family == "extract":  # one in each suite's graph, alike but for
            key += f" of {', '.join(json.loads(site.params)['fields'])}"  # what they extract
        out.append(Group(
            key,
            v.library_node(site, name),
            tuple(i for i, c in enumerate(made) if c.typed and c.site == site),
            family in ("extract", "reader", o.FREE_TEXT.family),
            site,
            service=family in ("reader", "writer", "respond"),
        ))  # fmt: skip
    if len({g.key for g in out}) != len(out):
        raise o.HarnessFault(f"{name}: two nodes under one key")
    return out


Say = Callable[[str], None]
