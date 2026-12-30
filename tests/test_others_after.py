"""What was worked out after the run (`poc/others/after.py`), on workflows of ours: that each other
reading of the rules takes effect, and is undone (try-lists-on-others-systems 5.1)."""

from __future__ import annotations

import pytest

from poc.others import after, measure
from poc.others.translate import _Translation, translate
from poc.others.workflow import read
from tests.others_table import our_table  # noqa: F401
from tests.test_others_translate import HOOK, MADE, SEND, _flow, _lc, _set


def _listed(flow) -> dict[str, set[str]]:
    return {to: set(on) for to, on in measure._lists(translate(read(flow))).items()}


@pytest.mark.parametrize(
    "name, flow, plain, other",
    [
        (
            "an expression that is only a constant is fixed",
            _flow(HOOK, _set(a="={{ false }}"), SEND, edges=["Hook Set", "Set Send"]),
            {"slack": {"Set"}},
            {"slack": set()},
        ),
        (
            "loading a module is no request",
            _flow(HOOK, ("Code", "code", {"jsCode": "require('crypto')"}), edges=["Hook Code"]),
            {"web": {"Code"}},
            {},
        ),
        (
            "a worked-out address is a service of its own",
            _flow(HOOK, ("A", "httpRequest", {"url": "={{ $json.a }}"}),
                  ("B", "httpRequest", {"url": "https://one.example/"}), edges=["Hook A", "Hook B"]),
            {"web": {"A"}, "web-one-example": {"A"}},
            {"web": set(), "web-one-example": set()},
        ),
        (
            "a step that writes to a service reads nothing from it",
            _flow(HOOK, ("Tick", "scheduleTrigger", {}),
                  ("Ask", "notion", {"operation": "update", "text": "={{ $json.a }}"}),
                  ("Put", "notion", {"operation": "update", "text": "={{ $json.b.trim() }}"}), SEND,
                  edges=["Hook Ask", "Ask Send", "Tick Put"]),
            {"slack": {"Ask", "Put"}, "notion": {"Put"}},
            {"slack": {"Ask"}, "notion": {"Put"}},
        ),
    ],
)  # fmt: skip
def test_each_other_reading_takes_effect_and_is_undone(name, flow, plain, other):
    assert _listed(flow) == plain
    with after.READINGS[name]():
        assert _listed(flow) == other
    assert _listed(flow) == plain


def _rows(monkeypatch, **flows):
    monkeypatch.setattr(after, "_data", flows.__getitem__)
    return [{"number": k, **measure.measure(f)} for k, f in flows.items()]


def test_a_step_is_listed_for_two_reasons_and_taking_one_away_leaves_the_other(monkeypatch):
    flow = _lc(_flow(HOOK, MADE, SEND, edges=["Hook Made", "Made Send"]), "Made")
    got = after.why_listed(_rows(monkeypatch, a=flow))
    assert {k: v["listed"] for k, v in got.items()} == {
        "nothing more": 0.5,
        "give one thing": 0.5,
        "hand on what came in": 0.5,
        "both": 0,
        "both, but joins of several streams hand on nothing known": 0,
        "both, but for models and hand-written code": 0.5,
    }
    assert _Translation.count_is_open.__qualname__ == "_Translation.count_is_open"
    assert _listed(flow) == {"slack": {"Made"}}


def test_an_error_that_starts_a_way_of_its_own_is_decided_by_the_others():
    def lists(kind):
        w = read(_flow(HOOK, _set("Work", a="x"), ("Broke", kind, {}), SEND,
                       edges=["Hook Work", "Broke Send"]))  # fmt: skip
        return after._after_an_error(w, translate(w))

    assert lists("errorTrigger") == {"slack": {"Work"}}
    assert lists("scheduleTrigger") == {"slack": set()}


def test_the_way_after_an_error_counts_where_it_is_only_listed():
    def lists(kind):
        w = read(_flow(HOOK, ("Read", "airtable", {}), SEND, _set("Work", a="x"),
                       ("Broke", kind, {}), ("Note", "airtable", {"operation": "update"}),
                       edges=["Hook Read", "Read Send", "Hook Work", "Broke Note"]))  # fmt: skip
        return after._after_an_error(w, translate(w))["slack"]

    # Note writes what Read reads. What it writes is fixed, and whether it does is not.
    assert lists("scheduleTrigger") == {"Read"}
    assert lists("errorTrigger") == {"Read", "Work", "Send"}  # any of them may fail


def test_a_host_that_is_only_asked_for_a_page():
    def only(version=4, **params):
        url = {"url": "https://one.example/", **params}
        w = read(_flow(HOOK, ("Get", "httpRequest", url), SEND, edges=["Hook Get", "Get Send"],
                       Get={"typeVersion": version}))  # fmt: skip
        return after._only_fetches(w, "web-one-example"), after._only_fetches(w, "slack")

    assert only() == only(method="GET") == (True, False)
    assert only(method="POST") == only(2, requestMethod="POST") == (False, False)
    assert only(2, requestMethod="GET") == (True, False)
    assert only(sendBody=True) == (False, False)


def test_a_graph_that_is_refused_under_another_reading_does_not_keep_its_figure(monkeypatch):
    rows = _rows(monkeypatch, a=_flow(HOOK, SEND, edges=["Hook Send"]))
    monkeypatch.setattr(measure, "translate", lambda *_, **__: 1 / 0)
    with pytest.raises((ValueError, ZeroDivisionError, IndexError)):  # none is left to count
        after.other_readings(rows)
