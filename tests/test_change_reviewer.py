"""The reviewer's prompt, its answer and the score (measure-change-review 3.2). No model is called."""

from __future__ import annotations

import json

import pytest

from poc.architect.architect import Caller
from poc.change import architect as a
from poc.change import faults
from poc.change import reviewer as rv
from poc.llm import LLMResponse

SUPPORT = a.load("customer-support")
STEPS = rv.steps(SUPPORT)


class Replies:
    def __init__(self, *texts: str) -> None:
        self.left, self.asked = list(texts), []

    def generate(self, request):
        self.asked.append(request)
        return LLMResponse(text=self.left.pop(0))


def says(verdict: str, *steps: str) -> str:
    return json.dumps({"verdict": verdict, "findings": [{"step": s, "wrong": "x"} for s in steps]})


def reviewed(*texts: str) -> dict:
    return rv.review(Caller(Replies(*texts), None, "change-reviewer"), "a view", STEPS)


@pytest.mark.parametrize(("reply", "of_mistake", "of_clean"), [
    (says("changes", "SendReply"), rv.CAUGHT, rv.FALSE_ALARM),
    (says("changes", "NotifyUser", "SendReply"), rv.CAUGHT, rv.FALSE_ALARM),
    (says("changes", "NotifyUser"), rv.ELSEWHERE, rv.FALSE_ALARM),
    (says("approve"), rv.MISSED, rv.PASSED),
])  # fmt: skip
def test_each_answer_comes_to_what_it_should(reply, of_mistake, of_clean):
    record = reviewed(reply)
    assert rv.score(record, ["SendReply"]) == of_mistake
    assert rv.score(record, None) == of_clean
    assert len(record["attempts"]) == 1


def test_of_a_long_list_the_first_three_count():
    record = reviewed(says("changes", "NotifyUser", "FetchContext", "ParseMessage", "SendReply"))
    assert record["listed"] == 4 and len(record["findings"]) == 3
    assert rv.score(record, ["SendReply"]) == rv.ELSEWHERE
    assert rv.score(record, ["ParseMessage"]) == rv.CAUGHT


BAD = [
    "I would approve this.",
    json.dumps({"verdict": "maybe", "findings": []}),
    says("changes"),
    says("changes", "The wiring"),
    says("approve", "SendReply"),
    json.dumps({"verdict": "changes", "findings": ["SendReply"]}),
]


@pytest.mark.parametrize("bad", BAD)
def test_a_reply_that_cannot_be_read_goes_back_and_then_is_unreadable(bad):
    mended = reviewed(bad, says("changes", "SendReply"))
    assert rv.score(mended, ["SendReply"]) == rv.CAUGHT and len(mended["attempts"]) == 2
    assert mended["attempts"][0]["reasons"]
    lost = reviewed(*[bad] * (rv.REPAIRS + 1))
    assert rv.score(lost, ["SendReply"]) == rv.score(lost, None) == rv.UNREADABLE


@pytest.mark.parametrize(("text", "step"), [
    ("SendReply", "SendReply"), ("`send_reply`", "SendReply"), ("SendReply.ok", "SendReply"),
    ("CustomerSupport.SendReply", "SendReply"), ("customer_support.send_reply", "SendReply"),
    ("SupportPlatform.RecordAudit", "RecordAudit"), ("handle_llm_error", "HandleLLMError"),
    ("CustomerSupport", "CustomerSupport"), ("send_reply.then(x)", "SendReply"),
    ("SendReply and NotifyUser", None), ("records.py", None), ("", None),
])  # fmt: skip
def test_a_step_is_known_as_either_view_writes_it(text, step):
    assert rv.named(text, STEPS) == step


def test_the_instructions_are_one_text_and_say_nothing_of_the_experiment():
    text = rv.system()
    assert "{language}" not in text
    low = text.lower()
    assert not [
        w for w in ("planted", "experiment", "mistake", "false alarm", "silent") if w in low
    ]
    forms = faults.chosen()
    assert not [n for n in forms if n.lower() in low]
    assert not [r for r in forms.values() if any(str(v).lower() in low for k, v in r.items()
                if k not in ("name", "kind") and isinstance(v, str) and len(v) > 30)]  # fmt: skip


def test_every_place_a_mistake_is_planted_at_is_a_step_that_can_be_named():
    for place in faults.places(SUPPORT):
        assert set(place.nodes) <= set(STEPS)
