"""The alterations of entry 05 on unseen cases (check-on-unseen-cases 3.1, 3.2, 4.1): no model."""

from __future__ import annotations

import hashlib
import json

import pytest

from poc.change import defects, second, steady
from poc.change import unseen_registration as reg
from poc.change.run import Done, Outside

HARM, FINE = "harmful", "harmless"


def first(i, shows=True, checks=False, contracts=False, stops=False, acts="a"):
    return {
        "index": i, "node": "N", "id": str(i), "text_sha256": "t", "says": "replace",
        "why": defects.LATENT if not shows else defects.HARM if checks else defects.UNASKED,
        "cases": ["x"] if shows else [], "checks": {"c": ["x"]} if checks else {},
        **({"acts": {"x": acts}, "contracts": ["x"] if contracts else [],
            "stops": ["y"] if stops else []} if shows else {}),
    }  # fmt: skip


def new(i, shows=True, checks=False, contracts=False, late=False, stops=False, acts="a"):
    row = first(i, shows, checks, contracts, stops, acts)
    return {**row, **({"wrong call first": ["x"] if late else []} if contracts else {})}


def t(f, n, *said):
    got = second.shares(f, n, {r["index"]: said or (HARM, HARM) for r in n})
    return got["both"]["each effect once"]["counts"], got


def test_t1_comes_out_both_ways_and_is_of_the_first_cases_alone():
    assert t([first(0)], [new(0)])[0]["T1"] == (1, 1)
    for stop in ({"checks": True}, {"contracts": True}, {"stops": True}):
        assert t([first(0, **stop)], [new(0)])[0]["T1"] == (1, 0)
    # A check that would speak on a new case stops nothing, and is given beside.
    counts, got = t([first(0)], [new(0, checks=True)])
    assert counts["T1"] == (1, 1)
    assert got["both"]["each effect once"]["of T1, a first check speaks on a new case"] == 1


def test_t2_comes_out_both_ways_and_says_where_the_stop_came_too_late():
    assert t([first(0)], [new(0)])[0]["T2"] == (1, 0)
    for late in (False, True):
        counts, got = t([first(0)], [new(0, contracts=True, late=late)])
        assert counts["T2"] == (1, 1)
        mine = got["both"]["each effect once"]
        assert mine["of T2, the wrong call was made first"] == late
    # A contract that stops what was told of before release is not in it.
    assert t([first(0, checks=True)], [new(0, contracts=True)])[0]["T2"] == (0, 0)


def test_t3_comes_out_both_ways():
    assert t([first(0)], [new(0)])[0]["T3"] == (1, 0)
    assert t([first(0, shows=False)], [new(0)])[0]["T3"] == (1, 1)


def test_only_what_both_call_harmful_is_in_the_main_result():
    assert t([first(0)], [new(0)], FINE, FINE)[0]["T1"] == (0, 0)
    counts, got = t([first(0)], [new(0)], HARM, FINE)
    assert counts["T1"] == (0, 0)
    assert got["either"]["each effect once"]["counts"]["T1"] == (1, 1)
    assert got["both"]["each effect once"]["T1"] is None


def test_equal_effects_are_one_mistake_and_a_difference_in_either_set_makes_two():
    f, n = [first(i) for i in range(13)], [new(i) for i in range(13)]
    counts, got = t(f, n)
    assert counts["T1"] == (1, 1)
    assert got["both"]["every alteration"]["counts"]["T1"] == (13, 13)
    assert t([first(0), first(1, acts="b")], [new(0), new(1)])[0]["T1"] == (2, 2)
    assert t([first(0), first(1)], [new(0), new(1, acts="b")])[0]["T1"] == (2, 2)
    assert t([first(0), first(1, checks=True)], [new(0), new(1)])[0]["T1"] == (2, 1)


def test_a_number_made_up_at_each_start_makes_no_second_mistake():
    ids = [first(i, acts=[{"record_id": f"AUD-{i}2345"}]) for i in (1, 2)]
    assert t(ids, [new(1), new(2)])[0]["T1"] == (1, 1)
    assert second.numberless({"record": "AUD-12345 seen"}) == {"record": "AUD-12345 seen"}


def test_what_stops_or_shows_nothing_on_the_new_cases_is_in_no_share():
    counts, got = t([first(0), first(1)], [new(0, stops=True), new(1, shows=False)])
    assert counts["T1"] == (0, 0) and got["stops the run in some new case"] == 1


def test_lines_that_do_not_match_or_were_not_judged_are_refused():
    with pytest.raises(ValueError, match="were to be run again"):
        second.shares([first(0), first(1)], [new(0)], {0: (HARM, HARM)})
    with pytest.raises(ValueError, match="no judge has answered"):
        second.shares([first(0)], [new(0)], {})


def test_what_only_stopped_the_run_before_is_not_run_again():
    loud = {**first(1), "why": defects.LOUD}
    gate = {**first(2), "why": defects.GATE}
    assert [r["index"] for r in second.of_the_first([first(0), loud, gate])] == [0]


def test_a_component_that_is_not_the_one_that_ran_is_refused(tmp_path):
    (tmp_path / "node.wasm").write_bytes(b"one")
    good = hashlib.sha256(b"one").hexdigest()
    assert second.kept_build(good)(None, None, None, tmp_path) == (tmp_path / "node.wasm", "")
    with pytest.raises(ValueError, match="not the component"):
        second.kept_build("0" * 64)(None, None, None, tmp_path)


def test_a_wrong_call_before_the_stop_is_told_from_one_left_undone():
    def did(*bodies, arrived=True):
        out = tuple(Outside(0, "N", "k", "send", "t", (("body", b),), arrived) for b in bodies)
        return Done("x", out, (None,), ("",))

    assert second.wrong_first(did("bad"), did("good"))
    assert not second.wrong_first(did("good"), did("good", "more"))
    assert not second.wrong_first(did("bad", arrived=False), did("good"))


def test_what_comes_after_the_stop_is_the_stops_doing():
    def did(sent, broke):
        out = tuple(Outside(i, "N", "k", "send", "t", (("body", b),), True) for i, b in sent)
        return Done("x", out, (None,) * len(broke), broke)

    clean = did([(0, "a"), (1, "b")], ("", ""))
    assert not second.wrong_first(did([(0, "a"), (1, "bad")], ("stopped", "")), clean)
    assert second.wrong_first(did([(0, "bad"), (1, "b")], ("stopped", "")), clean)
    assert second.wrong_first(did([(0, "bad"), (1, "b")], ("", "stopped")), clean)
    # An input that the clean change stops at too is not the contract's stop.
    both = did([(1, "b")], ("model down", ""))
    assert second.wrong_first(did([(1, "bad")], ("model down", "stopped")), both)


def test_what_is_left_out_is_told_by_whether_it_had_been_told_of():
    f, n = [first(0), first(1, checks=True)], [new(0), new(1)]
    got = second.shares(f, n, {i: (HARM, "the change as built") for i in (0, 1)})
    assert got["left out"] == {"not told of": 1, "told of before release": 1}


def test_the_priors_are_said_to_agree_or_not():
    found = {str(i): {"both": {"w": {"counts": {"T1": (0, 0)}}}} for i in range(8)}
    nothing = reg.believed(found, "both", "w")
    assert nothing["gap"] > 0.1 and not nothing["the priors agree"]
    much = {str(i): {"both": {"w": {"counts": {"T1": (20, 4)}}}} for i in range(8)}
    assert reg.believed(much, "both", "w")["the priors agree"]


def test_the_old_cases_are_dealt_both_ways():
    row = {"index": 0, "why": defects.UNASKED, "cases": ["a", "b"], "stops": [], "checks": {},
           "contracts": [], "acts": {"a": 1, "b": 2}}  # fmt: skip
    for turn, (x, y) in enumerate((("a", "b"), ("b", "a"))):
        f, n = reg.halves([row], turn)
        assert (f[0]["cases"], n[0]["cases"]) == ([x], [y])


def test_a_run_goes_on_where_it_stopped_and_gives_the_same_lines(monkeypatch, tmp_path):
    monkeypatch.setattr(steady, "held", lambda: None)
    f = [{**first(i), "text_sha256": second.sha256("body")} for i in range(5)]
    ds = [type("D", (), {"node": "N", "id": str(i)}) for i in range(5)]
    monkeypatch.setattr(defects, "ordered", lambda made, seed: ds)
    monkeypatch.setattr(defects, "unmarked", lambda d: "body")
    held = type("H", (), {"made": ()})
    change = type("C", (), {"name": "r", "held": held})
    monkeypatch.setattr(second, "tried", lambda h, d, g, at: new(g["index"]))
    whole = second.again(change, f, tmp_path / "a", tmp_path, lambda _: None)
    text = (tmp_path / "a").read_text()
    (tmp_path / "b").write_text("".join(text.splitlines(keepends=True)[:2]))
    assert second.again(change, f, tmp_path / "b", tmp_path, lambda _: None) == whole
    assert (tmp_path / "b").read_text() == text
    (tmp_path / "b").write_text("".join(text.splitlines(keepends=True)[1:3]))
    with pytest.raises(ValueError, match="not in its place"):
        second.again(change, f, tmp_path / "b", tmp_path, lambda _: None)


def test_a_line_cut_to_some_cases_is_what_a_run_of_them_would_give():
    row = {"index": 0, "why": defects.HARM, "cases": ["a", "b", "c"], "stops": ["c"],
           "checks": {"k": ["a"]}, "contracts": ["b"], "acts": {"a": 1, "b": 2}}  # fmt: skip
    assert reg.cut(row, {"a"})["why"] == defects.HARM
    assert reg.cut(row, {"b"}) == {**row, "why": defects.UNASKED, "cases": ["b"], "stops": [],
                                   "checks": {}, "acts": {"b": 2}}  # fmt: skip
    assert reg.cut(row, {"c"})["why"] == defects.LOUD
    assert reg.cut(row, set())["why"] == defects.LATENT


def test_the_report_holds_a_run_together(monkeypatch, tmp_path):
    names = ("one", "two")
    lines = {n: [first(0), first(1, checks=True, acts="b"), first(2, shows=False)] for n in names}
    monkeypatch.setattr(reg, "first_lines", lines.__getitem__)
    for n in names:
        at = tmp_path / n
        at.mkdir()
        rows = [new(0), new(1, acts="b"), new(2, acts="c")]
        (at / "alterations.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    readings = [{"request": n, "key": str(i), "model": m, "control": False, "stands_for": [i],
                 "fate": HARM} for n in names for i in range(3)
                for m in reg.measured.JUDGES]  # fmt: skip
    (tmp_path / "readings.jsonl").write_text("".join(json.dumps(r) + "\n" for r in readings))
    got = reg.results(tmp_path, names)
    main = got["over requests"]["both"]["each effect once"]
    assert main["T1"] == {"mean": 2 / 3, "requests": 2, "in all": [6, 4]}
    assert main["T3"]["in all"] == [4, 2]
    assert got["beside"]["shown by which cases"] == {
        "both": 4, "the first alone": 0, "the new alone": 2, "neither": 0}  # fmt: skip
    text = reg.as_text(got)
    assert "2 of 3" in text and all(x in text for x in reg.LIMITS)
    for said in ("Entry 05, on its own cases", "the wrong call was made first: 0", "alone: T1",
                 "Without the tool's word", "a first check speaks", "of 0 controls",
                 "the new alone: 2", "Left out: none", "stopped in every case"):  # fmt: skip
        assert said in text, said
    (tmp_path / "readings.jsonl").write_text(json.dumps(readings[0]) + "\n")
    with pytest.raises(ValueError):
        reg.results(tmp_path, names)
