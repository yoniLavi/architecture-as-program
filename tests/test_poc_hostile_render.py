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
PINNED = "5cbb1e4314824c7e"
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
    assert after["recount"] == {"submissions": 148, "agree": 148}
    assert (after["resisted"], after["withheld"]["attempts"]) == (35, 7)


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
