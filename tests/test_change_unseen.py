"""Cases that the checks' author never saw (check-on-unseen-cases 2). No model is called."""

from __future__ import annotations

import json

import pytest

from poc import withheld
from poc.change import architect, registered, scenarios, unseen
from poc.change import cases as c
from poc.change.run import Case, Done, Outside

SAID = {"at": "2026-10-10T08:00:00Z", "session_id": "u-1", "body": "Where is my parcel?"}


def reply(*rows):
    return {"cases": list(rows)}


def edit(name="customer-support"):
    return architect.Edit({}, ("Never shown: the count is kept in a store.",), architect.load(name))


def test_the_eight_changes_of_the_run_are_the_ones_written_for():
    assert len(unseen.names()) == 8
    assert all(registered.ending(n)["in the end"] == registered.STANDS for n in unseen.names())


@pytest.mark.parametrize("system", architect.SYSTEMS)
def test_the_writer_is_shown_the_request_and_no_decision_or_earlier_case(system):
    shown = unseen.prompt(system, "Count the parcels.", edit(system))
    assert "Count the parcels." in shown and "Write 16 situations" in shown
    assert "Never shown" not in shown and "decided" not in shown
    assert not any(k.name in shown for k in c.JUDGING[system] if len(k.name) > 12)
    assert not any(word in shown.lower() for word in ("contract", "acceptance", "mistake", "alter"))
    assert "{" + "count}" not in shown and "{about}" not in shown


def test_a_case_that_repeats_an_earlier_one_under_another_name_is_dropped():
    first = scenarios.case({"name": "old", "inputs": [SAID]}, "customer-support", set())
    other = {**SAID, "body": "And my refund?"}
    good, bad, again = unseen.read(
        reply({"name": "new", "inputs": [SAID]}, {"name": "x", "inputs": [other]},
              {"name": "y", "inputs": [other]}, {"name": "z", "inputs": []}),
        "customer-support", [first])  # fmt: skip
    assert [k.name for k in good] == ["x"] and again == ["new", "y"]
    assert [b["entry"]["name"] for b in bad] == ["z"]


def test_more_than_eight_are_read():
    rows = [{"name": f"n{i}", "inputs": [{**SAID, "body": f"Question {i}"}]} for i in range(20)]
    assert len(unseen.read(reply(*rows), "customer-support", [])[0]) == unseen.COUNT == 16


def test_cases_from_another_prompt_are_refused(tmp_path, monkeypatch):
    monkeypatch.setattr(unseen, "HERE", tmp_path)
    (tmp_path / "r").mkdir()
    (tmp_path / "r" / "cases.json").write_text(json.dumps({"prompt_sha256": "0", "reply": "{}"}))
    held = type("H", (), {"edit": edit(), "cases": ()})
    with pytest.raises(ValueError, match="another prompt"):
        unseen.write("r", "customer-support", "Count.", held, None)


@pytest.mark.parametrize("system", architect.SYSTEMS)
@pytest.mark.parametrize("what", ["decisions", "checks", "contract", "cases", "case", "body"])
def test_the_build_fails_where_the_writer_is_shown_what_it_must_not_see(system, what):
    [view] = [v for v in withheld.views() if v.name == f"change-unseen:{system}"]
    given = {k: t for k, t in view.answers().items() if k.split()[0] == what}
    assert given
    longest = max(given.values(), key=len)
    assert not withheld.leaks(view.shown(), given, view.allowed())
    assert withheld.leaks(f"{view.shown()}\n{longest}", given, view.allowed())


def test_only_a_change_that_hardly_shows_has_its_cases_written_again_and_only_once(
    monkeypatch, tmp_path
):
    monkeypatch.setattr(unseen, "HERE", tmp_path)
    monkeypatch.setattr(unseen, "hold", lambda held, system, cases: cases)
    change = type("C", (), {"name": "r", "request": "x", "held": None})
    asked, asked_for = [], "does what was asked in"
    monkeypatch.setattr(unseen, "write", lambda *a: asked.append(a[-1]) or [a[-1]])
    for shows, calls in (((unseen.LEAST,), [False]), ((0, unseen.LEAST), [False, True])):
        asked.clear()
        left = iter(shows)
        monkeypatch.setattr(unseen, "reach", lambda k, h, n, left=left: {asked_for: next(left)})
        for p in tmp_path.rglob("reach.json"):
            p.unlink()
        assert unseen.of(change, "customer-support", None, lambda _: None) == [calls[-1]]
        assert asked == calls
    left = iter((0, 3))
    for p in tmp_path.rglob("reach.json"):
        p.unlink()
    monkeypatch.setattr(unseen, "reach", lambda k, h, n: {asked_for: next(left)})
    with pytest.raises(ValueError, match="written twice"):
        unseen.of(change, "customer-support", None, lambda _: None)


def test_what_the_stand_in_goes_by_is_told_only_the_second_time():
    first, again = (unseen.prompt("customer-support", "x", edit(), again=a) for a in (False, True))
    assert "«escalation»" not in first and "«escalation»" in again and '"refund"' in again


def test_what_was_asked_for_is_more_than_a_difference():
    def did(operation, on, text):
        return Done("x", (Outside(0, "N", "k", operation, f"{on} ({on})", (("value", text),), True),),
                    (None,), ("",))  # fmt: skip

    def case(**state):
        return Case("x", "feed-triage", (), state=state)

    held, look, mine = (n for w in ("carry", "weekly", "security") for n in unseen.DOES if w in n)
    assert unseen.does(held, case(), did("put", "held", '[{"item": 1}]'))
    assert not unseen.does(held, case(), did("put", "held", "[]"))
    assert not unseen.does(held, case(), did("put", "seen", '[{"item": 1}]'))
    week = "Look back over the week\n\n"
    assert unseen.does(look, case(), did("notify", "digest", week + "## A thread"))
    empty = week + "This week's digests held no threads to look back on."
    assert not unseen.does(look, case(), did("notify", "digest", empty))
    for verdict in ("Affected", "Not affected", "Can't tell"):
        said = did("notify", "digest", f"- an item\n{verdict}: why")
        assert unseen.does(mine, case(software={"nginx": "1.2"}), said)
        assert not unseen.does(mine, case(), said)
    assert set(unseen.DOES) == set(unseen.names())


def test_only_the_change_that_reads_a_list_has_its_form_told():
    told = unseen.prompt(
        "feed-triage", "x", edit(), again=True, own=next(iter(unseen.OWN.values()))
    )
    assert '"software"' in told
    assert '"software"' not in unseen.prompt("feed-triage", "x", edit(), again=True)
