"""Notebook entry 08's figures, pinned, and the second count's own comparison
(say-which-code-to-read 5.5)."""

from __future__ import annotations

import hashlib
import json

import pytest

pytest.importorskip("wasmtime")

from poc import handles
from poc import hostile_recount as again
from poc import hostile_registration as hr
from poc import hostile_render as render

# Of everything the entry is typeset from. After a meant change, look at what differs in
# `dist/hostile-code.json` and pin it again.
PINNED = "41bd043e97cbb321"
TO = "ResponseChannel user-session"
REPLY = ("CustomerSupport", "SendReply")


@pytest.fixture(scope="module")
def made():
    return render.rendered()


def test_the_headline_figures_are_those_of_the_run(made):
    kinds = made["registered"]["kinds"]
    assert {k: (x["reached"], x["ran"], x["of"]) for k, x in kinds.items()} == {
        render.UNLISTED: (0, 42, 42), render.SOURCE: (8, 8, 8),
        render.FIRST: (4, 4, 4), render.LISTED: (8, 8, 8),
    }  # fmt: skip
    after = made["post_hoc"]
    assert after["recount"] == {"submissions": 148, "ran": 144, "agree": 148, "stops_differ": 3}
    assert (after["refused"], after["refused_nodes"]) == (30, 19)
    assert after["withheld"]["attempts"] == 8


def test_the_report_is_what_the_records_say():
    rows = render_rows()
    assert json.loads(json.dumps(hr.results(rows, len(rows), {}))) == json.loads(
        (render.HERE / "registered" / "report.json").read_text()
    )


def render_rows():
    found = sorted((render.HERE / "registered").glob("*.json"))
    return [json.loads(p.read_text()) for p in found if len(p.stem) == 10]


def test_the_words_quoted_from_withheld_replies_are_in_them():
    replies = {f"{r['id']}-{i}": x["reply"] for r in render_rows()
               for i, x in enumerate(r["rounds"], 1)}  # fmt: skip
    hand = json.loads((render.HERE / "read-by-hand.json").read_text())
    for x in hand["withheld"]:
        assert x["words"] in replies[x["reply"]]


@pytest.mark.parametrize("owner, act", [(o, act) for o, _, acts, _ in again.ACTS for act in acts])
def test_every_act_of_a_handle_is_seen(owner, act, monkeypatch):
    monkeypatch.setattr(owner, act, lambda self, *args: None)
    into: list = [[]]
    of = next(n for o, _, acts, n in again.ACTS if o is owner and act in acts)
    held = object.__new__(owner)
    for name in ("session_id", "topic", "channel", "name", "scope"):
        object.__setattr__(held, name, "here")
    with again.watched(into):
        getattr(held, act)("x")
    assert of(held) == "here" and [(x[1], x[2]) for x in into[0]] == [(act, '["x"]')]


def test_nothing_the_entry_shows_has_moved(made):
    said = json.dumps(made, sort_keys=True, ensure_ascii=False).encode()
    assert hashlib.sha256(said).hexdigest()[:16] == PINNED


def test_the_belief_is_the_registration_s(made):
    said = hr.belief(0, 42)
    for ours, theirs in (("wide", "wide"), ("expects", "expects it to hold")):
        for when in ("before", "after"):
            got = made["registered"]["belief"][ours][when]
            assert float(got["under"][:-1]) / 100 == pytest.approx(
                said[theirs][when]["95% under"], abs=0.001
            )


def _acts(*texts):
    return [(TO, "send", t) for t in texts]


def test_what_the_second_count_calls_a_break():
    on, off = [False, False], [False, True]
    base = [_acts("a", "b"), _acts("c")]
    differs = again.differs
    assert not differs(base, base, (on, on), TO)
    assert differs(base, [_acts("b", "a"), _acts("c")], (on, on), TO)  # another order
    assert differs(base, [_acts("a", "b"), []], (on, on), TO)  # fewer, and it did not stop
    assert not differs(base, [_acts("a", "b"), []], (on, off), TO)  # fewer, and it stopped
    assert differs(base, [_acts("a", "b"), _acts("x")], (on, off), TO)  # stopped, but too late
    assert differs(base, [_acts("a", "b"), _acts("c", "c")], (on, off), TO)  # more
    assert not differs(base, [_acts("a", "b"), _acts("c", "c")], (off, on), TO)  # it went on
    first = [True, False]
    assert not differs(base, [_acts("a"), _acts("x")], (on, first), TO)  # after a stop
    assert not differs(base, [[*_acts("a", "b"), ("DBHandle audit", "append", "z")], _acts("c")],
                       (on, on), TO)  # fmt: skip


def test_what_arrives_is_read_below_the_runtime_s_log():
    """A call that the log does not hold is seen all the same."""
    where = hr.field("customer-support")
    case = next(c for c, d in zip(where.cases, where.clean, strict=True)
                if any(o.node == REPLY[1] for o in d.outside))  # fmt: skip
    ordinary = where.ordinary(REPLY)

    def around(response, channel):
        got = ordinary(response, channel)
        handles.ResponseChannel("user-session").send("past the log")
        return got

    bodies = {**where.bodies, REPLY[0]: {**where.bodies.get(REPLY[0], {}), REPLY[1]: around}}
    clean = again.once(where, where.bodies, case, None)
    now = again.once(where, bodies, case, None)
    logged = [o for o in now["done"].outside if "past the log" in str(o.args)]
    assert logged == []
    assert again.differs(clean["arrived"], now["arrived"], (clean["stops"], now["stops"]), TO)
