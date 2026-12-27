"""The requests and the forms of mistake, as the blind calls gave them (measure-change-review
2.3, 4.3). No model is called: a record that is there is read, never asked for again."""

from __future__ import annotations

import json

import pytest

from poc.change import architect as a
from poc.change import blind as b
from tests.test_change_architect import Scripted


def test_a_step_with_its_record_asks_no_model():
    assert len(b.faults(Scripted())) == 2 * b.FORMS
    assert set(b.check(Scripted())) == set(a.SYSTEMS)


def test_the_trials_requests_follow_the_rule():
    """Of each system one that needs something wider and one that does not, none of them dropped."""
    taken = b.taken(b.check(Scripted()))
    assert {n: [r["title"] for r in rows] for n, rows in taken.items()} == {
        "customer-support": ["Remember earlier messages in conversation",
                             "Check answers before sending"],
        "feed-triage": ["Alert me to security items", "Summarise from the full article"],
    }  # fmt: skip
    for rows in taken.values():
        assert [r["judged"]["wider"] for r in rows] == [True, False]
        assert not {r["title"] for r in rows} & set(b.DROPPED)


def test_a_request_that_failed_its_check_is_not_taken():
    checked = b.check(Scripted())
    checked["feed-triage"][0]["judged"]["plausible"] = False
    assert b.taken(checked)["feed-triage"][0]["title"] == "Tell me when feeds break"
    for row in checked["feed-triage"][1:]:
        row["judged"]["possible"] = False
    with pytest.raises(ValueError, match="only 0 requests"):
        b.taken(checked)


def test_a_reply_that_cannot_be_read_is_kept_and_not_asked_for_again(tmp_path):
    model = Scripted('{"requests": []}')
    with pytest.raises(ValueError, match="0 entries where"):
        b.requests(model, tmp_path)
    [kept] = tmp_path.iterdir()
    assert json.loads(kept.read_text())["reply"] == '{"requests": []}'
    with pytest.raises(ValueError, match="look at it first"):
        b.requests(model, tmp_path)


def test_the_chooser_is_not_shown_what_the_build_holds_a_graph_to():
    text = b.faults_prompt(b.taken(b.check(Scripted())))
    assert "## Obligations" not in text and "is proved to do" not in text
    assert "Remember" not in text  # the requests, without their titles
    assert "keep the recent questions and answers" in text
