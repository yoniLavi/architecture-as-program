"""Acceptance checks (measure-change-review 2.5). No model is called: each reply is written
here."""

from __future__ import annotations

import pytest

from poc import authoring_free as free
from poc import withheld
from poc.change import accept as acc
from poc.change import architect as a
from poc.change import cases as c
from poc.change import run as r

SUPPORT = a.load("customer-support")
CASES = c.SUPPORT_JUDGING[:3]
BEFORE = [r.run(SUPPORT, {}, k) for k in CASES]
DECISIONS = ["Replies are unchanged.", "A person is told once."]


def entry(name: str, body: str, of: str = "request") -> dict:
    return {"name": name, "from": of, "says": "It is so.",
            "source": f"def {name}(case, before, after):\n    {body}\n"}  # fmt: skip


def check(name: str, body: str) -> acc.Check:
    good, bad = acc.read({"checks": [entry(name, body)]}, DECISIONS)
    assert not bad, bad
    return good[0]


SAME = check("same", "return after['outside'] == before['outside']")
NEVER = check("never", "return False")


# ── What they are shown ──────────────────────────────────────────────


@pytest.mark.parametrize("system", a.SYSTEMS)
def test_the_checks_author_sees_no_node_and_no_line_of_a_contract(system):
    base = a.load(system)
    text = acc.prompt(system, "Do this.", ["A decision."], base.records, c.JUDGING[system])
    nodes = [n for g in base.graphs.values() for n in g["nodes"]]
    assert len(nodes) > 10
    # Shorter than what `poc/withheld.py` compares, so asked for one by one.
    assert [n["name"] for n in nodes if n["name"] in text] == []
    lines = [x for n in nodes for k in ("requires", "ensures") for x in n.get(k) or []]
    assert lines and [x for x in lines if x in text] == []
    assert "Do this." in text and "1. A decision." in text
    assert all(k.name in text for k in c.JUDGING[system])
    assert not any(f"{{{mark}}}" in text for mark in ("purpose", "request", "records", "cases"))


@pytest.mark.parametrize("system", a.SYSTEMS)
def test_the_withheld_check_fails_if_the_author_is_shown_a_body_or_a_contract(system):
    [view] = [v for v in withheld.views() if v.name == f"change-accept:{system}"]
    assert not withheld.check(view)
    given = view.answers()
    body = given["body poc/nodes.py"]
    contract = max((v for k, v in given.items() if k.startswith("contract of")), key=len)
    for piece in (body, contract):
        assert withheld.leaks(view.shown() + piece, given, view.allowed())


def test_a_request_that_holds_a_mark_is_not_filled_in():
    text = acc.prompt("feed-triage", "Say {cases}.", [], {}, [])
    assert "Say {cases}." in text and "(none)" in text


def test_a_run_is_told_without_naming_who_did_it():
    shown = acc.seen(BEFORE[0])
    assert shown["outside"] and all("node" not in o for o in shown["outside"])
    assert {o["target"] for o in shown["outside"]} == {"user-session", "audit"}
    assert isinstance(shown["returned"][0], list) and shown["broke"] == [""]


# ── What they answer ─────────────────────────────────────────────────


@pytest.mark.parametrize(("row", "why"), [
    ({"name": "x"}, "an entry has"),
    (entry("x", "return True", "decision 3"), "neither the request"),
    (entry("x", "import os"), "Import"),
    (entry("x", "return after.__class__"), "not an admitted"),
    ({**entry("x", "return True"), "name": "y"}, "is listed as"),
    ({**entry("x", "return True"), "source": "def x(after):\n    return True"}, "must be"),
    ({**entry("x", "return True"), "source": "def x(case, before, after=print()): pass"}, "must be"),
    ({**entry("x", "return True"), "source": "x = 1"}, "one function"),
    ({**entry("x", "return True"), "source": "def x(:"}, "not Python"),
    (entry("same", "return True"), "has this name"),
])  # fmt: skip
def test_a_check_that_cannot_be_used_is_kept_with_its_reason(row, why):
    good, bad = acc.read({"checks": [entry("same", "return True"), row]}, DECISIONS)
    assert [g.name for g in good] == ["same"]
    assert len(bad) == 1 and why in bad[0]["why"]


def test_no_more_than_twelve_are_taken_and_none_is_no_answer():
    good, bad = acc.read({"checks": [entry(f"c{i}", "return True") for i in range(14)]}, [])
    assert len(good) == acc.MOST and len(bad) == 2
    for nothing in ({}, {"checks": []}, {"checks": "x"}):
        with pytest.raises(acc.Unusable):
            acc.read(nothing, [])


def test_a_check_reads_the_case_and_both_runs():
    of = check("of", "return len(case['inputs']) == 1 and case['choice'] == 1 or None")
    assert acc.outcomes(of, CASES, BEFORE, BEFORE) == {
        "a refund": free.NOT_ASKED, "a refund, answered the other way": free.TRUE,
        "a login problem": free.NOT_ASKED,
    }  # fmt: skip
    changed = [r.Done(d.case, d.outside[1:], d.returned, d.broke) for d in BEFORE]
    assert acc.broken(acc.outcomes(SAME, CASES, BEFORE, BEFORE)) == []
    assert acc.broken(acc.outcomes(SAME, CASES, BEFORE, changed)) == [k.name for k in CASES]


def test_a_check_that_raises_breaks_nothing_and_is_read_again():
    bad = check("bad", "return after['nothing']")
    assert acc.broken(acc.outcomes(bad, CASES, BEFORE, BEFORE)) == []
    [(got, case, *_)] = acc.to_read_again([SAME, bad], CASES, BEFORE, BEFORE)
    assert (got, case) == (bad, CASES[0])


# ── The second reader ────────────────────────────────────────────────


def settled(*rows: dict, checks=(SAME, NEVER)) -> acc.Settled:
    again = acc.to_read_again(checks, CASES, BEFORE, BEFORE)
    assert [x[0] for x in again] == [k for k in checks if k is not SAME]
    return acc.settle(checks, again, {"read": list(rows)}, CASES, BEFORE, BEFORE)


def say(verdict: str, source: str = "", name: str = "never") -> dict:
    return {"name": name, "verdict": verdict, "why": "So.", "source": source}


@pytest.mark.parametrize(("row", "count", "kept"), [
    (say("mend", entry("never", "return True")["source"]), "mended", ["same", "never"]),
    (say("mend", entry("never", "return 1 == 2")["source"]), "mended and still broken", ["same"]),
    (say("mend", "import os"), "mended in a way that cannot be run", ["same"]),
    (say("drop"), "dropped", ["same"]),
    (say("stands"), "stands against the change", ["same"]),
])  # fmt: skip
def test_what_becomes_of_a_check_the_clean_change_breaks(row, count, kept):
    got = settled(row)
    assert [k.name for k in got.kept] == kept
    assert got.counts[count] == 1 and got.counts["broken by the clean change"] == 1
    assert sum(v for k, v in got.counts.items()
               if k not in ("written", "broken by the clean change", "kept")) == 1  # fmt: skip
    assert got.log[0]["check"]["source"] == NEVER.source


@pytest.mark.parametrize("rows", [(), (say("mend", name="other"),), (say("perhaps"),)])
def test_a_second_reader_who_skips_a_check_is_refused(rows):
    with pytest.raises(acc.Unusable, match="never"):
        settled(*rows)


def test_the_second_reader_sees_what_broke_and_both_runs():
    first = acc.prompt("customer-support", "Do this.", DECISIONS, SUPPORT.records, CASES)
    text = acc.second_prompt(first, acc.to_read_again([NEVER], CASES, BEFORE, BEFORE))
    assert "Do this." in text and NEVER.source.strip() in text and '"a refund"' in text
    assert "no helper functions" in text and "Return `True`" in text
    assert "At most twelve checks" not in text and "{broken}" not in text


@pytest.mark.parametrize("body", [
    "sent = [c for c in after['outside'] if c['arrived']]\n    return len(sent) == 0",
    "calls = 0\n    for inputs in after['outside']:\n        calls += 1\n    return calls == 0",
    "f = lambda out: out == []\n    return sorted(after['outside'], key=lambda sent: 1) == []",
    "seen = {}\n    seen.setdefault('a', []).append(1)\n    return seen.pop('a') == [1]",
])  # fmt: skip
def test_a_check_may_use_a_name_or_a_method_that_its_author_was_not_told_is_ours(body):
    """27 checks of the registered changes were refused for one, and nothing said so."""
    source = f"def a_check(case, before, after):\n    {body}"
    row = {"name": "a_check", "from": "request", "says": "Nothing is sent.", "source": source}
    good, bad = acc.read({"checks": [row]}, [])
    assert not bad
    case = acc.Case("a case", "customer-support", ())
    done = acc.Done("a case", (), (), ())
    assert acc.outcomes(good[0], [case], [done], [done]) == {"a case": "true"}


def test_the_second_reader_sees_what_the_model_was_given():
    check = acc.Check("c", "request", "It says so.", "def c(case, before, after): ...")
    case, done = acc.Case("a case", "s", ()), acc.Done("a case", (), (), ())
    first = "## The system before\n\nA system.\n\n## The rules\n"
    asked = {"a case": [('{"interests": []}', "none")]}
    assert "interests" in acc.second_prompt(first, [(check, case, done, done)], asked)
    assert "gave the stand-in with" not in acc.second_prompt(first, [(check, case, done, done)])


def test_a_second_reader_is_told_the_rules_and_a_mend_that_breaks_them_is_counted_apart():
    first = (
        "## The system before\n\nA system.\n\n## The rules\n\n- Plain Python only: no helpers.\n"
    )
    case, done = acc.Case("a case", "s", ()), acc.Done("a case", (), (), ())
    check = acc.Check("c", "request", "It says so.", "def c(case, before, after): ...")
    assert "no helpers." in acc.second_prompt(first, [(check, case, done, done)])
    helper = "def never(case, before, after):\n    def h():\n        return True\n    return h()"
    got = settled(say("mend", helper))
    assert got.counts["mended in a way that cannot be run"] == 1
    assert got.counts["mended and still broken"] == 0
