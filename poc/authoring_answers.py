"""What each call a node made was answered (measure-stated-contracts, design D9).

The observations keep what a node asked and not what came back. Nothing need be run again to
know it: every answer comes from the case's fixed script. So the recorded calls are put, in
their order, to the same handles over the same script (`observe_typed._handles`), through the
same functions a component links. `tests/test_authoring_answers.py` holds what comes of that to
what the shipped components are in fact told, on every case of every primary node. The pilot's
nodes have their answers from their own script, so this replay is held by that test and not by
the pilot.

A node's calls to a model and its other calls share no state, so each kind is replayed in its
own order. A call the handle refused has no answer, and a node that made one returned nothing.
"""

from __future__ import annotations

import dataclasses
import functools
from typing import Any
from unittest import mock

from . import authoring_judge as j
from . import observe as o
from . import observe_typed as typed
from . import vocabulary as v
from .authoring_views import Shown, Subject, Views, load, settled


class _Captured(BaseException):
    """Raised in place of making a component, once its imports are known."""


def shown(value: Any) -> Any:
    """An answer as a check is given it."""
    if hasattr(value, "tag") and hasattr(value, "payload"):
        if value.tag in ("ok", "err"):
            return {value.tag: shown(value.payload)}
        return shown(value.payload)  # a model's reply: a text, or the tool it asks for
    if type(value).__name__ == "Record":
        return {k: shown(x) for k, x in vars(value).items()}
    if isinstance(value, list | tuple):
        return [shown(x) for x in value]
    if value is None or isinstance(value, bool | int | float | str):
        return value
    raise o.HarnessFault(f"no plain form for an answer of {type(value).__name__}")


def links(case: typed.TypedCase) -> dict[str, dict[str, Any]]:
    """The functions the node's component would link on this case, by short interface name."""
    from .generation.check import ADAPTERS
    from .generation.subjects import BY_NODE
    from .sandbox import feed_nodes, nodes

    held: dict[str, Any] = {}

    def capture(name: str, caps: Any = None) -> None:
        held.update(caps or {})
        raise _Captured

    subject = BY_NODE[case.node]
    with mock.patch.object(nodes, "Sandbox", capture), \
            mock.patch.object(feed_nodes, "Sandbox", capture):  # fmt: skip
        try:
            ADAPTERS[case.node](*case.args, *typed._handles(case, subject))
        except _Captured:
            return {o._short(k): x for k, x in held.items()}
    raise o.HarnessFault(f"{case.node} links no component")


def replay(case: typed.TypedCase, obs: o.Observation) -> j.Answered:
    """The observation with its answers."""
    known = links(case)
    answers = []
    for c in obs.crossings:
        iface, op = c["operation"].split(".", 1)
        answers.append(None if c["outcome"] == "refused"
                       else shown(known[iface][op](*c["args"].values())))  # fmt: skip
    ask = [known[k][op] for k, op in ((o.MODEL, "infer"), (o.TOOL_MODEL, "generate"))
           if k in known]  # fmt: skip
    blank = ("", "", "") if o.MODEL in known else ("", "")
    replies = [shown(ask[0](*blank)) for _ in range(obs.model_calls)]
    held = {f.name: getattr(obs, f.name) for f in dataclasses.fields(o.Observation)}
    return j.Answered(**held, answers=answers, replies=replies)


def _of_pilot(i: int, obs: o.Observation) -> j.Answered:
    from .authoring_pilot import replies

    held = {f.name: getattr(obs, f.name) for f in dataclasses.fields(o.Observation)}
    return j.Answered(**held, answers=[True] * len(obs.crossings),
                      replies=[replies()[i]] * obs.model_calls)  # fmt: skip


@functools.cache
def answered(name: str) -> Views:
    """A set's behaviour with its answers. The set as loaded is left as it is."""
    views = load(name)
    scripts: dict[str, list[typed.TypedCase]] = {}
    if name not in ("C", "D"):
        for key, s in views.subjects.items():
            scripts[key] = typed.cases(s.node.name)
            made = [settled(c.args) for c in scripts[key]]
            if made != [x.inputs for x in s.reference]:
                raise o.HarnessFault(f"{key}: the cases are not the ones observed")

    def one(key: str, i: int, x: v.View) -> v.View:
        obs = replay(scripts[key][i], x.obs) if scripts else _of_pilot(i, x.obs)
        return v.View(x.inputs, obs)

    subjects: dict[str, Subject] = {
        k: dataclasses.replace(s, reference=[one(k, i, x) for i, x in enumerate(s.reference)])
        for k, s in views.subjects.items()
    }
    defects = [
        dataclasses.replace(d, shown=[
            Shown(x.key, *({i: one(x.key, i, y) for i, y in side.items()}
                           for side in (x.silent, x.loud))) for x in d.shown
        ])
        for d in views.defects
    ]  # fmt: skip
    return Views(name, subjects, defects)
