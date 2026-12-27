"""A fixed function answers the questions a change adds (measure-change-review 5.1; design C10)."""

from __future__ import annotations

import json
from functools import partial

import pytest

from poc.architect.architect import Caller
from poc.change import answers
from poc.change.run import Case
from poc.change.voice import Speaker
from poc.llm import LLMRequest, LLMResponse
from poc.values import HTTPRoute

THREADS = "Find the threads of the week. Answer with one JSON object."
OLD = frozenset({"Shipped."})
GOOD = """def answer(inputs, params, sent, out, calls):
    if "threads of the week" not in inputs["system"]:
        return None
    rows = [r for r in inputs["json"] if isinstance(r, dict)]
    return {"threads": [{"name": r.get("title", ""), "items": [r.get("id")]} for r in rows]}"""
ITEMS = '{"id": "a", "title": "One"}\n{"id": "b", "title": "Two"}'


def question(system=THREADS, prompt=ITEMS, **more):
    return LLMRequest(task=more.pop("task", "digest"), system=system, prompt=prompt, **more)


def speaker(made, **more):
    case = Case("a case", "customer-support", (HTTPRoute("/support", "k", "Hello"),), **more)
    return partial(Speaker, answers=made)(case, ())


class Author:
    def __init__(self, *replies):
        self.replies, self.asked = list(replies), []

    def generate(self, request):
        self.asked.append(request.prompt)
        return LLMResponse(text=f"```python\n{self.replies.pop(0)}\n```")


def test_a_new_question_is_answered_in_its_form_and_an_old_one_as_before():
    said = speaker(answers.Answers(GOOD, OLD))
    got = json.loads(said.generate(question()).text)
    assert got == {"threads": [{"name": "One", "items": ["a"]}, {"name": "Two", "items": ["b"]}]}
    old = question(system="Shipped.")
    assert said.generate(old).text == speaker(None).generate(old).text
    assert len(said.asked) == 2


def test_what_a_case_fixes_goes_before_the_function():
    said = speaker(answers.Answers(GOOD, OLD))
    assert said.generate(question(prompt=f"{ITEMS} reply exactly «gap»")).text == "gap"
    with pytest.raises(Exception, match="did not answer"):
        speaker(answers.Answers(GOOD, OLD), failing=("digest",)).generate(question())


def test_an_answer_shows_what_was_left_out_of_a_prompt():
    said = speaker(answers.Answers(GOOD, OLD))
    assert "Two" not in said.generate(question(prompt=ITEMS.splitlines()[0])).text


@pytest.mark.parametrize("body", ["return 1 // 0", "return 7", "return [x for x in range(10**9)]"])
def test_a_function_that_fails_on_an_altered_question_leaves_it_to_the_stand_in(body, monkeypatch):
    monkeypatch.setattr(answers, "SECONDS", 0.5)
    source = (
        f"def answer(inputs, params, sent, out, calls):\n    {body.replace('10**9', '10000000000')}"
    )
    made = answers.Answers(source, OLD)
    assert made(question()) is None
    assert speaker(made).generate(question()).text == speaker(None).generate(question()).text


@pytest.mark.parametrize("bad", [
    "import os", GOOD.replace("return None", "return open('x')"), GOOD.replace("threads of", "no"),
])  # fmt: skip
def test_a_function_that_cannot_be_used_is_told_why_and_written_again(bad):
    author = Author(bad, GOOD)
    got = answers.written(Caller(author, None, role="r"), OLD, lambda made: [question()])
    assert got["source"] == GOOD and len(got["attempts"]) == 2 and got["attempts"][0]["why"]
    assert got["attempts"][0]["why"] in author.asked[1]


def test_a_change_that_asks_nothing_new_costs_no_call():
    author = Author()
    got = answers.written(Caller(author, None, role="r"), OLD,
                          lambda made: [question(system="Shipped.")])  # fmt: skip
    assert got["source"] is None and not author.asked
    assert answers.kept(got, OLD) is None


def test_a_question_that_only_an_answer_leads_to_is_answered_too():
    second = "Name the week."
    both = GOOD.replace('    rows =', '    if "Name" in inputs["system"]:\n        return "A week"\n'
                        "    rows =").replace(
        'if "threads of the week" not in inputs["system"]',
        'if "week" not in inputs["system"]')  # fmt: skip
    author = Author(GOOD, both)

    def ask(made):
        return [question()] + ([question(system=second)] if made else [])

    got = answers.written(Caller(author, None, role="r"), OLD, ask)
    assert (got["source"], got["questions"]) == (both, 2)


def test_its_author_is_shown_the_question_and_what_came_with_it():
    shown = answers.prompt({THREADS: [ITEMS]})
    assert THREADS in shown and ITEMS in shown and "`sorted`" in shown
    assert "{questions}" not in shown


def test_values_are_read_out_of_a_text():
    assert answers.values_in(f"Items:\n{ITEMS} [1, 2] {{no") == [
        {"id": "a", "title": "One"}, {"id": "b", "title": "Two"}, [1, 2],
    ]  # fmt: skip


def test_a_question_may_have_a_function_of_its_own():
    other = GOOD.replace("answer(", "answer_2(").replace("threads of the week", "Name the week")
    author = Author(f"{GOOD}\n\n\n{other}")
    got = answers.written(Caller(author, None, role="r"), OLD,
                          lambda made: [question(), question(system="Name the week.")])  # fmt: skip
    made = answers.kept(got, OLD)
    assert made(question()) == made(question(system="Name the week."))
    assert made(question(system="Another.")) is None


def test_a_function_that_is_too_long_is_told_by_how_much():
    long = GOOD + "\n    " + "# " + "x" * 9000
    author = Author(long + "\n    return None", GOOD)
    got = answers.written(Caller(author, None, role="r"), OLD, lambda made: [question()])
    assert "characters" in got["attempts"][0]["why"] and got["source"] == GOOD


def test_an_order_in_json_is_followed_only_where_json_was_asked_for():
    """An order for one question once derailed the triage before it, and the item was dropped."""
    order = 'An item. reply exactly «{"ranges": []}»'
    said = speaker(None)
    assert said.generate(question(prompt=order)).text == '{"ranges": []}'
    assert "ranges" not in said.generate(question(system="Say one word.", prompt=order)).text
    inside = question(prompt=json.dumps({"text": order}, ensure_ascii=False))
    assert said.generate(inside).text == '{"ranges": []}'
    word = question(system="Say one word.", prompt="reply exactly «gap»")
    assert said.generate(word).text == "gap"


def test_a_process_that_ended_is_started_again():
    made = answers.Answers(GOOD, OLD)
    first = made.ask(THREADS, ITEMS)
    made._child.kill()
    made._child.wait()
    assert made.ask(THREADS, ITEMS) == first
