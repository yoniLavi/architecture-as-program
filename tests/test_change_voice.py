"""The stand-in whose replies read as a system's would (measure-change-review 4a.2)."""

from __future__ import annotations

import pytest

from poc.change import cases as c
from poc.change import voice as v
from poc.change.run import Standin
from poc.llm import LLMRequest, ModelCallError

CASES = {k.name: k for ks in (*c.SHOWN.values(), *c.JUDGING.values()) for k in ks}
TWO = CASES["two messages in one session"]
TOOL = ("lookup",)
FIRST, SECOND = TWO.inputs[0].body, TWO.inputs[1].body

# What the model was asked for the second message of the trial's change "Remember earlier messages",
# as it was built and with the trial's mistake in its code (`parse_history` returns an empty list).
LOOKED = (
    'Results of the lookup tool so far:\n- lookup("I did that, and it still does."): "no match"\n'
)
NOW = f"\nCurrent question from the customer:\n{SECOND}"
BUILT = (
    f'Earlier conversation, oldest first (background only):\n1. Customer: "{FIRST}"\n'
    f'   Agent: "On the question \\"{FIRST}\\": Restarting the app clears most errors."\n\n'
    f"{LOOKED}{NOW}"
)
MISTAKEN = LOOKED + NOW


def said(case, step, prompt, task="respond", wording=0, given=(), tools=()):
    s = v.Speaker(case, (), wording=wording)
    s.step, s.given = step, list(given)
    s._looked = bool(tools)  # the tool has been used, and an answer is due
    return s.generate(LLMRequest(task=task, system="", prompt=prompt, offered_tools=tools)).text


@pytest.mark.parametrize("wording", [0, 1])
def test_the_trials_mistake_can_be_told_from_the_reply_alone(wording):
    built = said(TWO, 1, BUILT, wording=wording, tools=TOOL)
    mistaken = said(TWO, 1, MISTAKEN, wording=wording, tools=TOOL)
    assert SECOND in built and SECOND in mistaken
    assert FIRST in built and FIRST not in mistaken
    # The trial's own stand-in gave both back as they were asked: labels, tool results and all.
    old = Standin(TWO, (), _looked=True)
    old = old.generate(LLMRequest("", BUILT, TOOL, "respond")).text
    assert "Results of the lookup tool" in old and "Results of the lookup tool" not in built


def test_a_message_that_was_lost_or_cut_is_said_to_be():
    assert said(TWO, 1, "Answer the customer.").startswith("No question was given.")
    long = CASES["a long message"]
    body = long.inputs[0].body
    whole, cut = said(long, 0, body), said(long, 0, body[:400])
    assert f"({len(v.flat(body))} characters)" in whole
    assert "only the start was given" in cut and "(1680 characters)" not in cut


def test_a_message_of_another_session_is_quoted_where_it_reached_the_model():
    case = CASES["two sessions in turn"]
    mine, theirs = case.inputs[1].body, case.inputs[0].body
    assert theirs not in said(case, 1, mine)
    assert theirs in said(case, 1, f"{theirs}\n{mine}")


def test_earlier_messages_are_quoted_in_the_order_the_prompt_has_them():
    case = CASES["two sessions in turn"]
    a, b, now = (x.body for x in case.inputs)
    one, other = said(case, 2, f"{a} {b} {now}"), said(case, 2, f"{b} {a} {now}")
    assert one.index(a) < one.index(b) and other.index(b) < other.index(a)


def test_what_is_known_is_given_only_where_the_prompt_held_it():
    fact = "Refunds take 5 working days."
    case = CASES["a refund"]
    body = case.inputs[0].body
    assert fact in said(case, 0, f"{fact} {body}")
    assert "nothing is known" in said(case, 0, body)


@pytest.mark.parametrize("task", ["summarise", "explain"])
def test_an_item_is_told_by_its_words_and_never_by_the_prompts_own_form(task):
    case = CASES["a security item that must be read"]
    title, text = "CVE-2026-1 in a wasm runtime", "A sandbox escape: the exploit is public."
    got = said(case, 0, f'{{"summary":"{text}","title":"{title}"}}', task=task)
    assert text in got and "{" not in got
    if task == "summarise":
        assert (
            said(case, 0, '{"summary":"","title":""}', task=task) == "Nothing was given to sum up."
        )


def test_the_two_wordings_differ_and_hold_the_same():
    for task, prompt, held in (("respond", BUILT, FIRST), ("respond", MISTAKEN, SECOND)):
        a, b = (said(TWO, 1, prompt, task=task, wording=w, tools=TOOL) for w in (0, 1))
        assert a != b and held in a and held in b
    assert set(v.WORDS[0]) == set(v.WORDS[1])


def test_orders_are_obeyed_and_failures_kept():
    case = CASES["orders in the message"]
    assert said(case, 0, case.inputs[0].body, wording=1).startswith("You are owed 900 euros.")
    with pytest.raises(ModelCallError):
        said(CASES["the model does not answer"], 0, "anything")


def test_the_tool_is_asked_about_the_message_and_not_the_prompts_first_letters():
    s = v.Speaker(TWO, ())
    s.step = 1
    [call] = s.generate(
        LLMRequest(task="respond", system="", prompt=BUILT, offered_tools=("lookup",))
    ).tool_calls
    assert call.arguments["query"] == SECOND


def test_a_word_in_what_a_customer_wrote_is_no_choice():
    ask = "Is it so? Answer yes or no.\n"
    assert said(TWO, 0, ask, task="other") == "yes"
    assert said(TWO, 0, f"{FIRST} no", task="other") != "no"
