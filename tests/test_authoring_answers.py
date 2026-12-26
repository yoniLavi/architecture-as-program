"""What a check is told a call was answered is what the component was told (D9)."""

from __future__ import annotations

from unittest import mock

import pytest

pytest.importorskip("wasmtime")

from poc import authoring_answers as ans
from poc import authoring_brief as brief
from poc import authoring_judge as j
from poc import authoring_views as av
from poc import observe as o
from poc import observe_typed as typed
from poc.generation.subjects import BY_NODE

NODES = [n for nodes in typed.F.values() for n in nodes]


def _heard(case, path):
    """Run the shipped component, and keep what each call was answered as it was given."""
    heard: dict[str, list] = {"calls": [], "model": []}
    recorded = o._recorded

    def listening(caps, obs, asked=None):
        def keep(iface, fn):
            where = "model" if o._short(iface) in (o.MODEL, o.TOOL_MODEL) else "calls"

            def call(*args):
                at = len(heard[where])
                heard[where].append(None)
                heard[where][at] = ans.shown(out := fn(*args))
                return out

            return call

        return recorded(
            {i: {op: keep(i, fn) for op, fn in fns.items()} for i, fns in caps.items()}, obs, asked
        )

    with mock.patch.object(o, "_recorded", listening):
        return typed.observe(case, path), heard


@pytest.mark.parametrize("name", NODES)
def test_the_replay_gives_what_the_component_heard(name):
    cases = typed.cases(name)
    calls = 0
    for case in cases:
        obs, heard = _heard(case, typed.shipped(BY_NODE[name].component))
        got = ans.replay(case, obs)
        assert (got.answers, got.replies) == (heard["calls"], heard["model"]), case.key()
        calls += len(got.answers) + len(got.replies)
    assert calls  # every one of these nodes asks something of someone


def test_a_check_sees_an_answer_only_where_it_is_shown():
    plain, told = av.load("D").subjects["TagNote"], ans.answered("D").subjects["TagNote"]
    assert j.case(plain, plain.reference[0])["calls"] == [{"operation": "model", "args": {}}]
    assert j.case(told, told.reference[3])["calls"] == [
        {"operation": "model", "args": {}, "answer": " Bug\n"}
    ]
    assert av.load("D").subjects["TagNote"].reference[0].obs.__class__ is o.Observation


READS = """def the_tag_is_what_was_answered(inputs, params, sent, out, calls):
    said = [c.get("answer") for c in calls if c["operation"] == "model"]
    if not said or said[-1] is None:
        return None
    word = said[-1].strip().lower()
    word = word[:-1] if word.endswith(".") else word
    return out["tag"] == (word if word in ("bug", "question") else "other")"""


def test_an_answer_lets_a_check_catch_what_it_could_not():
    """The follow-up's third condition can come out either way: the same check catches how an
    answer is read where it is shown, and has nothing to ask where it is not."""
    check = j.free.admit(READS)
    blind, seeing = av.load("D"), ans.answered("D")
    s = blind.subjects["TagNote"]
    assert j.judge(s, blind.silent(), check).verdict == j.VACUOUS
    s = seeing.subjects["TagNote"]
    got = j.judge(s, seeing.silent(), check)
    assert got.verdict == j.TRUE
    assert set(got.breaks) == {f"TagNote:{x}" for x in (
        "spaces kept", "full stop kept", "case kept", "swapped", "unknown is a bug", "always other"
    )}  # fmt: skip


def test_every_operation_a_primary_node_may_call_has_its_answer_described():
    from poc import authoring_nodes as nodes

    for name in (*av.PRIMARY, "C", "D"):
        for s in nodes.subjects(name):
            for op in j.operations(s):
                assert op == "model" or op in brief.ANSWERS, op
