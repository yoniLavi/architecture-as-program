"""Cases written for one request, with times and pages that change (measure-change-review 5.1). No
model is called."""

from __future__ import annotations

import json

import pytest

from poc.change import accept, judge, registered, scenarios, trial
from poc.change import architect as a
from poc.change import cases as c
from poc.change import run as r
from poc.change.voice import Speaker

HAD = c.SUPPORT_JUDGING
FEED = "https://lobste.rs/t/plt.rss"


def said(at, body="Hello, is my refund there?", **more):
    return {"at": at, "session_id": "k-1", "body": body, **more}


def support(**more):
    row = {"name": "twice in one hour", "inputs": [said("2026-10-11T08:00:00Z"),
                                                    said("2026-10-11T08:20:00Z", "And now?")]}  # fmt: skip
    return {**row, **more}


def ticks(*inputs, **more):
    return {"name": "a paper that comes back", "inputs": list(inputs), **more}


def item(title):
    return {"title": title, "link": f"https://example.com/{title}", "text": "We present wasm."}


def test_a_case_is_read_with_its_times_and_failures():
    row = support(knowledge={"billing_question": ["Refunds take 5 working days."]}, choice=1)
    row["inputs"][1]["fails"] = ["respond"]
    k = scenarios.case(row, "customer-support", set())
    assert k.at(1) - k.at(0) == 1200 and accept.iso(k.at(0)).startswith("Sunday 2026-10-11T08")
    assert (k.during(0).failing, k.during(1).failing) == ((), ("respond",)) and k.fails
    assert k.choice == 1 and k.inputs[1].body == "And now?"


@pytest.mark.parametrize(("row", "why"), [
    (support(name="a refund"), "no other has"), (support(inputs=[]), "from one to"),
    (support(inputs=[said("2026-10-11T08:00:00Z")] * 26), "from one to"),
    (support(inputs=[said("2026-10-11T08:00:00Z"), said("2026-10-10T08:00:00Z")]), "before"),
    (support(inputs=[said("tomorrow")]), "Invalid isoformat"),
    (support(inputs=[{"at": "2026-10-11T08:00:00Z"}]), "a session and a body"),
    (support(inputs=[said("2026-10-11T08:00:00Z", fails=["sing"])]), "no such kind"),
    (support(state={"x": {"k": 1}}), "store x"), (support(knowledge={"k": "a"}), "lists of texts"),
    (support(choice=7), "0, 1 or 2"), (support(pages=["x"]), "pages"), ("text", "attribute"),
])  # fmt: skip
def test_a_case_that_cannot_be_used_is_kept_with_its_reason(row, why):
    good, bad = scenarios.read(
        {"cases": [support(name="the good one"), row]}, "customer-support", HAD
    )
    assert len(good) == 1 and why in bad[0]["why"]


def test_a_reply_with_no_usable_case_is_no_answer():
    for reply in ({}, None, {"cases": []}, {"cases": [support(inputs=[])]}):
        with pytest.raises(accept.Unusable):
            scenarios.read(reply, "customer-support", HAD)


def test_a_feed_can_change_between_runs_and_the_clock_is_the_cases():
    """The system as it is, run on two days on which the feed differs."""
    row = ticks({"at": "2026-10-10T06:00:00Z", "feeds": {FEED: [item("one")]}},
                {"at": "2026-10-13T06:00:00Z", "feeds": {FEED: [item("one"), item("two")]}})  # fmt: skip
    [k], bad = scenarios.read({"cases": [row]}, "feed-triage", c.FEEDS_JUDGING)
    assert not bad and k.state["subscriptions"]["feeds"] == f"{FEED}\n"
    done = r.run(a.load("feed-triage"), {}, k, voice=Speaker)
    assert done.broke == ("", "")
    sent = [dict(o.args)["message"] for o in done.outside if o.operation == "notify"]
    assert "2026-10-10" in sent[0] and "one" in sent[0] and "two" not in sent[0]
    assert "2026-10-13" in sent[1] and "[two]" in sent[1] and "[one]" not in sent[1]


def test_the_model_can_fail_at_one_input_and_answer_at_the_next():
    row = support(inputs=[said("2026-10-11T08:00:00Z", "Login is broken.", fails="respond"),
                          said("2026-10-11T08:01:00Z", "Login is still broken.")])  # fmt: skip
    k = scenarios.case(row, "customer-support", set())
    first, second = ([o for o in r.run(a.load("customer-support"), {}, k, voice=Speaker).outside
                      if o.step == i and o.operation == "send"] for i in (0, 1))  # fmt: skip
    assert "Login is" not in str(first) and "Login is still broken." in str(second)


def test_the_cases_that_were_there_run_as_they_did():
    k = HAD[7]
    assert not k.steps and k.during(2) is k and k.at(2) - k.at(1) == r.DAY
    assert "steps" not in accept.case_as_dict(k)


def test_a_judge_is_shown_when_each_input_came_and_what_changed():
    row = ticks({"at": "2026-10-10T06:00:00Z", "feeds": {FEED: [item("one")]}},
                {"at": "2026-10-11T06:00:00Z", "pages": {"https://example.com/p": "hello"}})  # fmt: skip
    k = scenarios.case(row, "feed-triage", set())
    nothing = {"outside": [], "returned": [[], []], "broke": ["", ""]}
    shown = judge._case(k, nothing, nothing)
    assert "Input 1, Saturday 2026-10-10T06:00:00Z" in shown and "Input 2, Sunday" in shown
    assert shown.index("https://example.com/one") < shown.index("Input 2")
    assert shown.index("https://example.com/p") > shown.index("Input 2")


# ── The twelve ───────────────────────────────────────────────────────


def test_twelve_requests_none_of_them_the_trials():
    got = registered.taken(registered.checked(None))
    assert [s for s, _ in got.values()] == ["customer-support"] * 6 + ["feed-triage"] * 6
    old = {r["request"] for n in a.SYSTEMS for r in registered.used(n)}
    assert len(old) == 8 and not old & {r["request"] for _, r in got.values()}
    assert not set(got) & set(trial.requests())


def test_the_writer_is_shown_the_old_ones_and_told_not_to_repeat():
    for name in a.SYSTEMS:
        text = registered.requests_prompt(name)
        assert all(r["request"] in text for r in registered.used(name))
        assert text.index("## Asked before") < text.index("## Your answer")
        kept = json.loads((registered.HERE / "chosen" / f"requests-{name}.json").read_text())
        assert kept["prompt_sha256"] == trial.sha256(f"{registered.blind.SYSTEM}\0{text}")


def test_a_request_of_the_trial_is_refused():
    rows = registered.checked(None)
    rows["feed-triage"][0]["title"] = "Tell me when feeds break"
    with pytest.raises(ValueError, match="used before"):
        registered.taken(rows)


def test_what_became_of_a_request_is_read_from_its_files(tmp_path):
    def put(name, value):
        (tmp_path / name).write_text(json.dumps(value))

    assert registered.outcome(tmp_path) == "not made"
    put("edit.json", {"outcome": "failed"})
    assert registered.outcome(tmp_path) == "no edit: failed"
    put("edit.json", {"outcome": a.EDITED})
    put("met-clean.json", {"refused": [{"by": "the validator"}]})
    assert registered.outcome(tmp_path) == "refused by the validator"
    put("met-clean.json", {"refused": []})
    put("clean.json", {"wrong": [{"by": "a run"}]})
    assert registered.outcome(tmp_path) == "wrong by a run"
    put("clean.json", {"wrong": []})
    assert registered.outcome(tmp_path) == "stands"


def test_an_input_with_no_time_comes_a_day_after_the_last():
    """As the author is told of the cases there are. A reply of eight such cases was once lost."""
    row = support(inputs=[{"session_id": "k", "body": "one"},
                          {"session_id": "k", "body": "two", "at": "2026-10-20T08:00:00Z"},
                          {"session_id": "k", "body": "three"}])  # fmt: skip
    (case,), bad = scenarios.read({"cases": [row]}, "customer-support", HAD)
    assert not bad
    assert [accept.iso(s.at).split()[-1] for s in case.steps] == [
        "2026-10-09T12:00:00Z", "2026-10-20T08:00:00Z", "2026-10-21T08:00:00Z",
    ]  # fmt: skip
