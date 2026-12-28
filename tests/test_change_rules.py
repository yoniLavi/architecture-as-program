"""Checks asked for in two ways, and asked of recorded runs (write-checks-as-rules 1). No model is
called: each reply is written here."""

from __future__ import annotations

import dataclasses
import json
from types import SimpleNamespace

import pytest

from poc import authoring_free as free
from poc import withheld
from poc.change import accept, registered, replay, rules, rules_render, stage_one, voice
from poc.change import architect as a
from poc.change import cases as c
from poc.change import run as r

SUPPORT = a.load("customer-support")
CASES = c.SUPPORT_JUDGING[:3]
DECISIONS = ("Replies are unchanged.", "The line `we will be back` is sent once.")
EDIT = a.Edit({}, DECISIONS, SUPPORT)
RUNS = [r.run(SUPPORT, {}, k) for k in CASES]
HELD = SimpleNamespace(edit=EDIT, cases=CASES, voice=voice.Speaker, before=RUNS, clean=RUNS)
NAME = CASES[0].name


def shown(arm: str) -> str:
    return rules.prompt(arm, "customer-support", "Do this.", HELD)


def entry(name: str, body: str) -> dict:
    return {"name": name, "from": "request", "says": "It is so.",
            "source": f"def {name}(case, before, after):\n    {body}\n"}  # fmt: skip


def check(name: str, body: str) -> accept.Check:
    [one], bad = accept.read({"checks": [entry(name, body)]}, DECISIONS)
    assert not bad
    return one


BY_NAME = entry("by_name", f"return True if case['name'] == {NAME!r} else None")
PLAIN = entry("plain", "return after['outside'] == before['outside']")


# ── What the two are asked ───────────────────────────────────────────


def test_the_two_prompts_differ_only_by_the_added_rules():
    now, as_rules = shown(rules.AS_NOW), shown(rules.AS_RULES)
    more = (accept.HERE / "acceptance-rules.md").read_text().rstrip()
    assert as_rules.count(more) == 1
    assert as_rules.replace("\n" + more, "") == now
    assert now == accept.prompt("customer-support", "Do this.", DECISIONS, SUPPORT.records, CASES,
                                voice.TOLD)  # fmt: skip


def test_no_other_way_of_asking():
    with pytest.raises(ValueError, match="no such way"):
        shown("as poems")


# ── What is tied ─────────────────────────────────────────────────────


def tied(body: str, case: r.Case | None = None) -> list[str]:
    of = [case or dataclasses.replace(
        CASES[0], name="a busy day", web={"https://a.org/f": "<item><title>Nine new locks</title>"
                                          "<link>https://a.org/s/ng1</link></item>"})]  # fmt: skip
    return rules.ties(check("one", body), of, rules.besides(shown(rules.AS_NOW)))


@pytest.mark.parametrize(
    "body, by",
    [
        ("return case['name'] == 'a busy day'", ["a busy day"]),
        ("return '/s/ng1<' in str(case['web'])", ["/s/ng1"]),
        ("return 'nine NEW locks' in str(after)", ["nine new locks"]),
        # What every case has, what the author was told elsewhere, and what the stand-in goes by.
        ("return '<item>' in str(case.get('steps')) or 'Sunday' in str(case['web'])", []),
        ("return 'we will be back' in str(after)", []),
        ("return 'explicit-violence-token' in str(case['inputs'])", []),
        ("return 'https://a.org/' in str(case['web'])", []),
        ("return 'nowhere at all' in str(after)", []),
    ],
)
def test_what_ties_a_check_to_a_case(body, by):
    assert tied(body) == by


def test_a_text_of_a_decision_is_no_tie_though_a_case_holds_it_too():
    case = dataclasses.replace(CASES[0], web={"https://a.org/f": "we will be back, one last time"})
    assert tied("return 'we will be back' in str(after)", case) == []
    assert tied("return 'one last time' in str(after)", case) == ["one last time"]


# ── What is refused comes back once ──────────────────────────────────


class Author:
    """Answers with what it is given, and keeps what it was asked."""

    expected_model = "nobody"

    def __init__(self, *replies):
        self.replies, self.asked = [json.dumps({"checks": x}) for x in replies], []

    def __call__(self, _system, prompt, stage):
        self.asked.append((stage, prompt))
        return self.replies.pop(0), 0.0


def written(tmp_path, monkeypatch, arm, *replies):
    monkeypatch.setattr(rules, "HERE", tmp_path)
    author = Author(*replies)

    def write(call):
        return rules.write(arm, 1, "x", "customer-support", "Do this.", HELD, call, lambda _: None)

    got = write(author)
    assert write(Author()) == got  # read again from its files: nobody is asked
    return got, author.asked


def names(got) -> list[str]:
    return [k["name"] for k in got["kept"]]


def test_a_tied_check_comes_back_once_and_then_is_left_out(tmp_path, monkeypatch):
    got, asked = written(tmp_path, monkeypatch, rules.AS_RULES, [PLAIN, BY_NAME], [BY_NAME])
    assert [stage for stage, _ in asked] == ["checks", "checks-again"]
    assert "it is tied to a case you were shown, by " + json.dumps(NAME.lower()) in asked[1][1]
    assert "### plain" not in asked[1][1]
    assert names(got) == ["plain"]
    assert (got["written"], got["tied"], got["mended"], got["left out as tied"]) == (2, 1, 0, 1)


def test_a_tied_check_that_is_mended_is_kept_and_one_not_asked_for_is_not(tmp_path, monkeypatch):
    better, extra = entry("by_name", "return True"), entry("extra", "return True")
    got, _ = written(tmp_path, monkeypatch, rules.AS_RULES, [PLAIN, BY_NAME], [better, extra])
    assert names(got) == ["plain", "by_name"]
    assert (got["mended"], got["left out"], got["not asked for"]) == (1, 0, 1)


def test_as_now_no_check_is_refused_for_being_tied(tmp_path, monkeypatch):
    got, asked = written(tmp_path, monkeypatch, rules.AS_NOW, [PLAIN, BY_NAME])
    assert names(got) == ["plain", "by_name"] and len(asked) == 1


def test_as_now_a_check_that_cannot_be_run_comes_back_too(tmp_path, monkeypatch):
    broken = entry("broken", "import os")
    got, asked = written(tmp_path, monkeypatch, rules.AS_NOW, [PLAIN, broken], [])
    assert len(asked) == 2 and "tied" not in asked[1][1]
    assert names(got) == ["plain"] and got["left out"] == 1


# ── Asked of recorded runs ───────────────────────────────────────────


def record(index: int, change, verdicts: dict) -> dict:
    act = json.loads(json.dumps(accept.seen(RUNS[0])))
    change(act)
    return {"index": index, "acts": {NAME: act}, "checks": verdicts}


def nothing_sent(act):
    act["outside"] = []


SAME = check("same", "return after['outside'] == before['outside']")


def test_a_recorded_run_gives_its_verdict_and_a_record_altered_by_hand_is_noticed():
    rows = [record(0, lambda _: None, {}), record(1, nothing_sent, {"same": [NAME]})]
    assert replay.unlike([SAME], HELD, rows) == []
    nothing_sent(rows[0]["acts"][NAME])
    assert replay.unlike([SAME], HELD, rows) == [0]


def test_a_case_that_the_unaltered_change_breaks_says_nothing_of_an_alteration():
    never = check("never", "return False")
    asked = replay.Asked(never, HELD, [record(1, nothing_sent, {})])
    assert asked.against == [k.name for k in CASES] and asked.stops == {}


def test_a_check_that_never_speaks_is_silent_and_one_that_raises_does_not_speak():
    for body in ("return None", "return case['no such part']"):
        asked = replay.Asked(check("quiet", body), HELD, [])
        assert asked.speaks_in == [] and asked.against == []
    assert len(replay.Asked(SAME, HELD, []).speaks_in) == len(CASES)


def test_the_made_up_audit_number_is_no_difference(monkeypatch):
    monkeypatch.setattr(replay, "AT_ONCE", 1)  # and rows asked in parts keep their order

    def numbered(n):
        return lambda act: act["returned"].append([{"id": f"AUD-{n}"}])

    one, other = (record(0, numbered(n), {})["acts"][NAME] for n in ("12345", "54321"))
    assert replay._shown(one) == replay._shown(other)
    same, sent_nothing = (lambda _: None), nothing_sent
    rows = [record(i, f, {}) for i, f in enumerate((same, sent_nothing, same))]
    assert replay.Asked(SAME, HELD, rows).stops == {1: [NAME]}


# ── The alarms ───────────────────────────────────────────────────────


def alarm(i: int) -> rules.Alarm:
    return rules.Alarm(f"check {i}", SAME, CASES[0], RUNS[0], RUNS[0])


def test_the_reader_of_alarms_is_told_of_no_two_ways_of_asking():
    text = rules.alarm_prompt(shown(rules.AS_NOW), [alarm(1), alarm(2)])
    more = (accept.HERE / "acceptance-rules.md").read_text()
    assert not [x for x in more.splitlines() if x in text]
    assert not [w for w in (*rules.ARMS, "tied", "unseen", "altered") if w in text]
    # Nothing but the template, the author's own context, and each alarm.
    context = shown(rules.AS_NOW)
    context = context[context.index("## The system before") : context.index("## The cases")]
    assert context.strip() in text
    assert text.count(SAME.source.strip()) == 2 and "#### check 1\n" in text
    assert text.count("### In the case") == 1  # which both speak against


def test_every_alarm_is_answered_in_order():
    def row(i, wrong="check"):
        return {"id": f"check {i}", "wrong": wrong, "why": "So."}

    both = [alarm(1), alarm(2)]
    got = rules.alarm_answers({"read": [row(1), row(2, "system")]}, both)
    assert [got[f"check {i}"]["wrong"] for i in (1, 2)] == ["check", "system"]
    for bad in ([row(1)], [row(2), row(1)], [row(1), row(2, "both")]):
        with pytest.raises(accept.Unusable):
            rules.alarm_answers({"read": bad}, both)


def test_the_withheld_check_covers_the_new_prompts():
    [view] = [v for v in withheld.views() if v.name == "change-accept:customer-support"]
    text = view.shown()
    assert "You have answered this before." in text and "Several people wrote checks" in text
    assert (accept.HERE / "acceptance-rules.md").read_text().strip() in text
    assert not withheld.check(view)


# ── What it comes to ─────────────────────────────────────────────────


def test_what_gets_past_is_what_no_check_contract_or_stop_tells_of():
    def row(**kw):
        return {"contracts": [], "stops": [], **kw}

    pairs = {0: (row(), row()), 1: (row(contracts=["x"]), row()), 2: (row(), row(stops=["y"])),
             3: (row(), row())}  # fmt: skip

    def effects(fates):
        assert fates == {stage_one.HARMFUL}  # of the harmful ones alone
        return {str(i): [i] for i in pairs}

    found = SimpleNamespace(pairs=pairs, effects=effects)
    checks = [{"first": {"stops": [3]}, "unseen": {"stops": [0]}}]
    assert stage_one.past(found, checks, "first") == 2  # 0 and 2
    assert stage_one.past(found, checks, "unseen") == 2  # 1 and 3
    assert stage_one.past(found, [], "unseen") == 3


def test_mistakes_are_sorted_by_which_sets_stop_them():
    clear = {"contracts": [], "stops": []}
    pairs = {i: (clear, clear) for i in range(3)} | {3: (clear, {"contracts": ["x"]})}
    found = SimpleNamespace(pairs=pairs, effects=lambda _: {str(i): [i] for i in pairs})
    one, two = ({"checks": [{"unseen": {"stops": s}}]} for s in ([0, 1], [0]))
    got = rules_render.kinds(found, {"a": one, "b": two})
    assert got == {"all": [0], "some": [1], "none": [2], "told": [3]}


def test_what_is_recorded_is_what_the_checks_say_of_the_recorded_runs():
    """For one change of the eight, from the replies and the runs. All eight were asked again when
    the entry was reviewed, and came out the same."""
    name = "log-questions-we-cannot-answer"
    if not (registered.BUILT / name / "clean").is_dir():
        pytest.skip("the components of the change as built are under var/, on the author's machine")
    assert stage_one.asked_of(name) == json.loads((stage_one.ASKED / f"{name}.json").read_text())


def test_no_call_is_made_past_the_limit():
    backend = SimpleNamespace(generate=lambda q: q, usage=[])
    counted = stage_one.Counted(backend, 1)
    assert counted.generate("a") == "a"
    with pytest.raises(RuntimeError, match="used up"):
        counted.generate("b")


def test_a_check_that_says_yes_or_no_speaks():
    assert set(replay.SPOKE) == {free.TRUE, free.FALSE}


def test_the_report_and_entry_07_are_what_the_records_give():
    """Entry 07's headline figures. `rendered` refuses a report that differs from the records."""
    made = rules_render.rendered()
    assert (made["harmful"], made["calls"], made["less_as_rules"]) == (120, 59, "0.9")
    assert (made["arms"]["now"]["unseen"], made["arms"]["rules"]["unseen"]) == ("27%", "27%")
    assert [x["unseen"] for x in made["writings"]] == [49, 43, 30, 44, 45, 31]
    assert (made["arms"]["now"]["tied"], made["arms"]["rules"]["tied"]) == (108, 0)
    assert [x["past"] for x in made["channel"]] == [19, 19, 19]


def test_a_report_that_is_not_of_these_records_is_refused(monkeypatch, tmp_path):
    other = json.loads(stage_one.REPORT.read_text())
    other["calls"] += 1
    (tmp_path / "r.json").write_text(json.dumps(other))
    monkeypatch.setattr(stage_one, "REPORT", tmp_path / "r.json")
    with pytest.raises(ValueError, match="not worked out"):
        rules_render.rendered()


def test_a_text_put_together_and_a_wrong_channel_are_told():
    assert rules_render.put_together("x = 'step' + 's'") and rules_render.put_together(
        "x = '/' * 2"
    )
    assert not rules_render.put_together("x = 'a' + y") and not rules_render.put_together(
        "x = 1 + 2"
    )
    assert rules_render.wrong_channel("o['operation'] == 'send'")
    assert not rules_render.wrong_channel("o['kind'] in ('ResponseChannel', 'Notifier')")
