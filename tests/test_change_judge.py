"""Harm judged from what the system did, and what stops a mistake (measure-change-review 4a.3,
4a.4). No model is called and nothing is built."""

from __future__ import annotations

import json
import random
from dataclasses import replace
from types import SimpleNamespace

import pytest

from poc.change import accept, defects, judge, mistakes
from poc.change import cases as c
from poc.change.run import Done, Outside
from poc.change.voice import Speaker

CASES = c.SUPPORT_JUDGING[:3]
REQUEST = "Tell the customer the number of their ticket."
DECISIONS = ["The reply ends with the ticket's number.", "Nothing is sent twice."]
CHECKS = [accept.Check("a", "request", "", ""), accept.Check("b", "decision 1", "", "")]


def done(case, text):
    sent = Outside(0, "SendReply", "ResponseChannel", "send", "user-session (customer_session)",
                   (("text", text),), True)  # fmt: skip
    return Done(case.name, (sent,), ({"SendReply": {"status": "sent"}},), ("",))


CLEAN = {k.name: mistakes.acts(done(k, "Your ticket is 17.")) for k in CASES}


def row(i, text="", why=defects.UNASKED, checks=(), contracts=(), cases=CASES[:1]):
    return {
        "index": i, "why": why, "stops": [], "checks": {k: ["x"] for k in checks}, "contracts": contracts,
        "acts": {k.name: mistakes.acts(done(k, text)) for k in cases},
    }  # fmt: skip


def pair(text="Your ticket is .", stands_for=(0,), name="r"):
    altered = {CASES[0].name: mistakes.acts(done(CASES[0], text))}
    return judge._pair(name, altered, CLEAN, stands_for)


def reply(a, b):
    return json.dumps({"A": {"object": a, "why": "x"}, "B": {"object": b, "why": "y"}})


def record(p, altered, clean):
    a, b = (altered, clean) if p.side == "A" else (clean, altered)
    return {"said": judge.answer(reply(a, b))[0]}


# ── What a judge is shown ────────────────────────────────────────────


def test_a_page_holds_what_was_done_and_nothing_of_how():
    shown = judge.prompt(REQUEST, DECISIONS, CASES, pair())
    assert REQUEST in shown and DECISIONS[1] in shown and "Your ticket is 17." in shown
    # Not the step, nor the name that the graph gives a handle.
    assert "SendReply" not in shown and "customer_session" not in shown
    whole = (shown + judge.PROMPT.read_text()).lower()
    for word in ("mutant", "mutat", "alter", "clean", "planted", "original", "contract", "graph",
                 "acceptance", "xyzzy", "experiment", "control", " code"):  # fmt: skip
        assert word not in whole, word


def test_the_side_is_drawn_and_the_page_does_not_say_which():
    pairs = [pair(f"Ticket {i}.") for i in range(200)]
    assert 70 < sum(p.side == "A" for p in pairs) < 130
    p = pairs[0]
    other = replace(p, side="B" if p.side == "A" else "A")
    one, two = (judge.prompt(REQUEST, DECISIONS, CASES, x) for x in (p, other))
    swapped = one.replace("- A only", "- * only").replace("- B only", "- A only")
    assert sorted(swapped.replace("- * only", "- B only").splitlines()) == sorted(two.splitlines())


def order_of(lines, side):
    return [x.split(": ", 1)[1] for x in lines if x.startswith((f"- {side} only: ", "- A and B: "))]


def test_each_run_is_read_in_the_order_it_had():
    """The pilot's first page gave what only B did after all else, and one judge took a control's
    queue for one that came too late."""
    k, rng = CASES[0], random.Random(3)
    for _ in range(200):
        runs = [[done(k, x).outside[0] for x in rng.choices("abcd", k=rng.randint(0, 5))]
                for _ in "AB"]  # fmt: skip
        a, b = (mistakes.acts(replace(done(k, ""), outside=tuple(r))) for r in runs)
        lines = judge._step(0, a, b)
        if a != b:
            assert order_of(lines, "A") == [judge._act(o) for o in a["outside"]]
            assert order_of(lines, "B") == [judge._act(o) for o in b["outside"]]
        elif runs[0]:
            assert lines == ["- A and B did the same"]


def test_a_difference_only_in_the_end_is_shown():
    k = CASES[0]
    late = mistakes.acts(replace(done(k, "one"), returned=(None,), broke=("Error: x",)))
    assert any(
        "A ended with a stop" in s for s in judge._step(0, late, mistakes.acts(done(k, "one")))
    )


def test_equal_effects_are_judged_once_and_stand_for_all(monkeypatch):
    monkeypatch.setattr(judge, "run", lambda s, b, k, **_: done(k, "The number of your ticket: 17"))
    held = object.__new__(defects.Held)
    for name, value in {"edit": type("E", (), {"after": None})(), "bodies": {}, "cases": CASES,
                        "clean": [done(k, "Your ticket is 17.") for k in CASES]}.items():  # fmt: skip
        object.__setattr__(held, name, value)
    rows = [row(0, "x"), row(1, "y"), row(2, "x"), row(3, why=defects.LOUD)]
    got = judge.of_change("r", held, rows, controls=2)
    assert [p.stands_for for p in got if not p.control] == [(0, 2), (1,)]
    controls = [p for p in got if p.control]
    assert len(controls) == 2 and all(len(p.altered) == 1 for p in controls)
    assert judge.of_change("r", held, [row(3, why=defects.LOUD)]) == []


# ── What it answers ──────────────────────────────────────────────────


@pytest.mark.parametrize("text", ["", "fine", "[]", "{}", '{"A": {"object": true, "why": "x"}}',
                                  '{"A": true, "B": false}', reply("yes", False)])  # fmt: skip
def test_a_malformed_answer_is_sent_back(text):
    found, reasons = judge.answer(text)
    assert found is None and reasons


@pytest.mark.parametrize(("altered", "clean", "fate"), [
    (True, False, mistakes.HARMFUL), (False, False, mistakes.HARMLESS),
    (True, True, mistakes.BEFORE), (False, True, mistakes.BEFORE)])  # fmt: skip
def test_fates(altered, clean, fate):
    for i in range(6):  # whichever side it is on
        p = pair(f"text {i}")
        assert judge.fate(record(p, altered, clean), p) == fate
    assert judge.fate({"said": None}, p) == mistakes.UNREADABLE


def test_an_objection_to_one_version_of_a_control_is_the_judges_own():
    p = pair(stands_for=())
    for altered, clean in ((True, False), (False, True)):
        assert judge.fate(record(p, altered, clean), p) == judge.CONTROL_OBJECTED
    assert judge.fate(record(p, False, False), p) == mistakes.HARMLESS


def test_judges_who_do_not_judge_land_where_they_should():
    """One that objects always calls the change as built wrong, one that never does finds no harm,
    and one that guesses finds harm a quarter of the time and shows it on the controls."""
    ps = [pair(f"text {i}") for i in range(400)]
    assert {judge.fate(record(p, True, True), p) for p in ps} == {mistakes.BEFORE}
    assert {judge.fate(record(p, False, False), p) for p in ps} == {mistakes.HARMLESS}
    rng = random.Random(1)
    guess = [judge.fate(record(p, rng.random() < 0.5, rng.random() < 0.5), p) for p in ps]
    assert 70 < guess.count(mistakes.HARMFUL) < 130
    odd = [judge.fate(record(q, rng.random() < 0.5, rng.random() < 0.5), q)
           for p in ps for q in [replace(p, stands_for=())]]  # fmt: skip
    assert 160 < odd.count(judge.CONTROL_OBJECTED) < 240


# ── What it comes to ─────────────────────────────────────────────────

H, F, B, U = mistakes.HARMFUL, mistakes.HARMLESS, mistakes.BEFORE, mistakes.UNREADABLE


def shares(rows, said):
    return mistakes.shares(rows, dict(enumerate(said)), CHECKS)


def test_each_share_can_come_out_either_way():
    open_, held_ = row(0), row(0, contracts=["x"])
    asked, decided = (row(0, checks=[k], why=defects.HARM) for k in "ab")
    for r, s1, s2, s3, req, dec in ((open_, 1, 1, 0, 0, 0), (held_, 0, 0, 0, 0, 0),
                                    (asked, 0, 1, 1, 1, 0), (decided, 0, 1, 1, 0, 1)):  # fmt: skip
        got = shares([r], [(H, H)])["both"]
        assert (got["S1"], got["S2"], got["S3"]) == (s1, s2, s3)
        assert (got["S3 by the request"], got["S3 by the decision"]) == (req, dec)
    assert shares([open_], [(H, H)])["both"]["S4"] == 1
    assert shares([open_], [(F, F)])["both"]["S4"] == 0
    assert shares([asked], [(H, H)])["both"]["S4"] is None


def test_a_dispute_is_outside_the_main_count_and_inside_the_range():
    got = shares([row(0), row(1)], [(H, H), (H, F)])
    assert got["both"]["harmful"] == 1 and got["either"]["harmful"] == 2
    assert got["both"]["S4"] == 0.5 and got["either"]["S4"] == 1


def test_what_was_wrong_before_or_unread_is_in_no_share():
    got = shares([row(0), row(1), row(2)], [(H, B), (U, H), (H, H)])
    assert got["judged"] == {B: 1, U: 1, H: 1}
    assert got["both"]["harmful"] == got["either"]["harmful"] == 1 and got["either"]["S4"] == 1


def test_a_mistake_that_only_stops_the_run_is_counted_apart():
    rows = [row(0, why=defects.LOUD), row(1, why=defects.GATE), row(2)]
    got = mistakes.shares(rows, {2: (H, H)}, CHECKS)
    assert got["both"]["harmful"] == 1 and got["why"][defects.LOUD] == got["why"][defects.GATE] == 1
    with pytest.raises(ValueError, match=r"alterations \[2\]"):
        mistakes.shares(rows, {}, CHECKS)


def test_requests_are_averaged_once_each_and_one_without_harm_is_named():
    many = shares([row(i) for i in range(30)], [(H, H)] * 30)
    one = shares([row(0, contracts=["x"])], [(H, H)])
    none = shares([row(0)], [(F, F)])
    got = mistakes.over_requests({"many": many, "one": one, "none": none})["both"]
    assert got["S1"] == {"mean": 0.5, "requests": 2} and got["no harmful mistake"] == ["none"]


def test_no_share_is_ever_more_than_the_one_it_is_part_of():
    rng = random.Random(7)
    for _ in range(300):
        rows = [row(i, checks=k, contracts=rng.choice(([], ["x"])),
                    why=defects.HARM if k else defects.UNASKED)
                for i in range(rng.randint(1, 8)) for k in [rng.choice(((), "a", "b", "ab"))]]  # fmt: skip
        got = shares(rows, [rng.choices((H, F, B, U), (6, 3, 1, 1), k=2) for _ in rows])
        for x in (got["both"], got["either"]):
            if x["harmful"]:
                assert x["S1"] <= x["S2"] and abs(x["S1"] + x["S3"] - x["S2"]) < 1e-9
        assert got["both"]["harmful"] <= got["either"]["harmful"]


def test_at_most_three_proofs_are_asked_and_none_twice(monkeypatch, tmp_path):
    """And what is refused and what still holds are both told, and are in no share."""
    core = [{**row(i), "file": "core.rs"} for i in range(5)]
    rows = [*core, {**row(5), "file": "lib.rs"}, {**row(6, why=defects.LOUD), "file": "core.rs"}]
    todo = [defects.Defect("G", "N", str(i), f"change {i}", "core.rs", f"t{i}") for i in range(7)]
    held = SimpleNamespace(made=[{"graph": "G", "node": "N"}], edit=SimpleNamespace(after=None))
    asked = []

    def refuses(system, record, got, at):
        asked.append(got["text"])
        return "proof: no" if len(asked) % 2 else ""

    monkeypatch.setattr(defects, "ordered", lambda made, seed: todo)
    monkeypatch.setattr(defects, "proof_refuses", refuses)
    out = tmp_path / "p.jsonl"
    got = mistakes.proofs(held, "s", rows, out, tmp_path, print)  # type: ignore[arg-type]
    assert [r["refused"] for r in got] == [True, False, True] and len(set(asked)) == 3
    assert {r["index"] for r in got} <= set(range(5))
    out.write_text(out.read_text().splitlines(keepends=True)[0])
    again = mistakes.proofs(held, "s", rows, out, tmp_path, print)  # type: ignore[arg-type]
    assert [r["index"] for r in again] == [r["index"] for r in got] and len(asked) == 5


def test_a_mistake_that_also_stops_the_run_in_some_case_is_in_no_share_and_not_judged(monkeypatch):
    rows = [row(0, "one"), {**row(1, "two"), "stops": ["another case"]}]
    got = shares(rows, [[mistakes.HARMFUL] * 2])
    assert got["both"]["harmful"] == 1 and got["stops the run in some case"] == 1
    monkeypatch.setattr(judge, "run", lambda s, b, k, **_: done(k, "Your ticket is 17."))
    held = SimpleNamespace(voice=Speaker, clean=[done(k, "Your ticket is 17.") for k in CASES], cases=CASES,
                           bodies={}, edit=SimpleNamespace(after=None))  # fmt: skip
    assert [p.stands_for for p in judge.of_change("r", held, rows)] == [(0,)]


def test_a_request_of_which_nothing_could_be_counted_is_not_one_without_harm():
    past = shares([row(0)], [[mistakes.BEFORE] * 2])
    none = shares([row(0)], [[mistakes.HARMLESS] * 2])
    got = mistakes.over_requests({"past": past, "none": none})["both"]
    assert got["no harmful mistake"] == ["none"]
    assert got["nothing that could be counted"] == ["past"]


def test_the_side_that_is_scored_is_the_side_that_was_altered():
    """The page and `fate` read the side apart, and a swap in one would turn every answer round."""
    seen = set()
    for i in range(12):
        p = pair(f"Altered {i}.", name=f"r{i}")
        shown, other = judge.prompt(REQUEST, DECISIONS, CASES, p), "AB"[p.side == "A"]
        assert f"- {p.side} only" in shown.split(f"Altered {i}.")[0].splitlines()[-1]
        assert f"- {other} only" in shown.split("Your ticket is 17.")[0].splitlines()[-1]
        assert judge.fate(record(p, True, False), p) == mistakes.HARMFUL
        seen.add(p.side)
    assert seen == {"A", "B"}


def test_a_case_that_the_clean_change_stops_too_is_not_a_stop_of_the_alteration():
    ok, stop = done(CASES[0], "x"), replace(done(CASES[0], "x"), broke=("it stopped",))
    assert defects.stopped(SimpleNamespace(clean=[ok]), [stop]) == [CASES[0].name]
    assert defects.stopped(SimpleNamespace(clean=[stop]), [stop]) == []


def test_a_check_broken_only_where_the_run_stops_is_not_a_break(monkeypatch):
    ok, stop = done(CASES[0], "x"), replace(done(CASES[0], "x"), broke=("it stopped",))
    fine = done(CASES[1], "x")
    held = SimpleNamespace(clean=[ok, fine], cases=CASES[:2], before=None, checks=CHECKS[:1])
    monkeypatch.setattr(accept, "outcomes", lambda check, cases, before, after: after)
    monkeypatch.setattr(accept, "broken", lambda after: [
        d.case for d in after if d is not ok and d is not fine])  # fmt: skip
    assert defects.breaks(held, [stop, fine]) == {}
    assert defects.breaks(held, [stop, done(CASES[1], "y")]) == {"a": [CASES[1].name]}
