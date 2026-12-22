"""The differential runner over pairs of proved bodies (weave 8.0f)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

pytest.importorskip("wasmtime")

from poc import observe as o
from poc import slack

RECORD = json.loads(slack.RECORD.read_text())


def _seen(monkeypatch, table: dict[str, list[o.Observation]]) -> dict[str, Path]:
    monkeypatch.setattr(slack, "observe", lambda case, path: table[path.name][case])
    return {name: Path(name) for name in table}


def _out(value: str, **kw) -> o.Observation:
    return o.Observation(returned={"tag": "ok", "value": value}, **kw)


def test_every_pair_is_compared_once_and_the_share_is_of_pairs(monkeypatch):
    bodies = _seen(
        monkeypatch,
        {"a": [_out("x"), _out("y")], "b": [_out("x"), _out("y")], "c": [_out("x"), _out("z")]},
    )
    got = slack.pairs(bodies, [0, 1])
    assert [r["pair"] for r in got["pairs"]] == [["a", "b"], ["a", "c"], ["b", "c"]]
    assert (got["differ"], got["slack"]) == (2, 0.667)
    assert got["pairs"][1]["first"] == {"case": 1, "parts": ["returned.value"]}


def test_a_pair_that_differs_in_prompts_alone_is_counted_apart(monkeypatch):
    bodies = _seen(monkeypatch, {"a": [_out("x", prompts=["p"])], "b": [_out("x", prompts=["q"])]})
    got = slack.pairs(bodies, [0])
    assert (got["differ"], got["only_prompts_or_labels"]) == (0, 1)


def test_one_accepted_body_gives_no_slack_rather_than_none_found(monkeypatch):
    assert slack.pairs(_seen(monkeypatch, {"a": [_out("x")]}), [0])["slack"] is None


def test_the_statement_is_s3_s():
    assert slack.one_line_spec("") and slack.one_line_spec("x" * 400)
    assert not slack.one_line_spec("x" * 401) and not slack.one_line_spec("a\u2028b")


def test_a_node_b_does_not_hold_has_no_cases():
    assert slack.cases_of("DropSeen") and slack.cases_of("SendMoney")
    with pytest.raises(o.HarnessFault, match="B does not hold it"):
        slack.cases_of("ScheduleTransaction")


def test_the_loose_pair_differs_and_the_exact_pair_does_not():
    assert RECORD["loose"]["statement_holds"] == {"one-line": True, "empty": True}
    assert RECORD["loose"]["slack"] == 1.0
    assert RECORD["exact"]["slack"] == 0.0
    assert RECORD["exact"]["cases"] >= o.INPUTS


def test_no_control_body_is_a_registered_mutant():
    """`one_line -> String::new()` is a mutant of SummariseItem, an F subject: the loose
    pair is built on the pilot's fixture, and the exact one by an edit no operator makes."""
    assert {c for c, _, _ in slack.PLANTED.values()} == {"lib_free_text", "node_drop_seen"}
