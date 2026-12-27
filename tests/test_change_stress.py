"""A whole run of made-up changes and judges, some of whom answer with rubbish: nothing falls over,
the report is what a recount by other code finds, and what must always hold does
(measure-change-review 5.4). No model is called and nothing is built."""

from __future__ import annotations

import json
import random
import re
from types import SimpleNamespace

import pytest

pytest.importorskip("wasmtime")

from poc.change import accept, defects, judge, measured, mistakes, recount
from poc.change import registration as reg
from poc.change.voice import Speaker
from tests.test_change_judge import CASES, CHECKS, DECISIONS, REQUEST, done, row

RUBBISH = (
    "", "no", "{", "[]", '{"A": 1, "B": 2}', '{"A": {"object": "yes", "why": ""}}', "null",
    '{"A": {"object": true}, "B": {"object": true}}', "\ud800", "x" * 50_000,
)  # fmt: skip


NOTHING = SimpleNamespace(graphs={})


class Judge:
    """Objects at random, and one time in four answers with rubbish, for as long as it is asked."""

    def __init__(self, rng):
        self.rng = rng
        self.lost = rng.random() < 0.05

    def generate(self, request):
        text = self.rng.choice(RUBBISH)
        if not self.lost and self.rng.random() > 0.25:
            a, b = self.rng.choice([(True, False), (False, True), (False, False), (True, True)])
            text = json.dumps({"A": {"object": a, "why": "x"}, "B": {"object": b, "why": "y"}})
        return SimpleNamespace(text=text, tool_calls=[], model="a stand-in")


def made_up(rng, name, at):
    """A change whose alterations are of every kind, and its lines."""
    rows, n = [], rng.choice([0, 1, 7, 60])
    kinds = (defects.UNASKED, defects.HARM, defects.LATENT, defects.LOUD, defects.GATE)
    for i in range(n):
        why = rng.choice(kinds)
        r = row(i, f"Reply {rng.randrange(6)}.", why, cases=rng.sample(CASES, rng.randint(1, 3)),
                checks=rng.sample("ab", rng.randint(1, 2)) if why == defects.HARM else (),
                contracts=("x",) * (rng.random() < 0.3))  # fmt: skip
        r["stops"] = ["a case"] * (rng.random() < 0.1)
        if why not in mistakes.SILENT:
            r = {k: r[k] for k in ("index", "why", "checks")}
        rows.append(r)
    path = at / name / "alterations.jsonl"
    path.parent.mkdir(parents=True)
    path.write_text("".join(json.dumps(r) + "\n" for r in rows))
    held = SimpleNamespace(voice=Speaker, clean=[done(k, "Your ticket is 17.") for k in CASES], cases=CASES,
                           checks=CHECKS, bodies={},
                           made=[None] * n,
                           edit=SimpleNamespace(after=NOTHING, decisions=DECISIONS))  # fmt: skip
    return measured.Change(name, REQUEST, held)  # type: ignore[arg-type]


@pytest.mark.parametrize("seed", range(12))
def test_a_run_of_anything_ends_in_a_report_that_a_recount_agrees_with(monkeypatch, tmp_path, seed):
    rng = random.Random(seed)
    monkeypatch.setattr(defects, "ordered", lambda made, name: made)
    monkeypatch.setattr(judge, "run", lambda s, b, k, **_: done(k, "It is 17, your ticket."))
    changes = [made_up(rng, f"r{i}", tmp_path) for i in range(rng.randint(1, 5))]
    cap = rng.choice([1, 5, 40])
    todo = [x for c in changes for x in measured.pairs(c, tmp_path, cap)]
    out = tmp_path / "readings.jsonl"
    out.touch()
    left = measured.ask(todo, out, 10_000, lambda _: Judge(rng), check_model=False,
                        log=lambda _: None)  # fmt: skip
    assert left == 0
    got = measured.results(changes, tmp_path, out, cap)
    assert recount.differs(json.loads(json.dumps(got)), recount.recount(tmp_path, cap)) == []
    for f in got["by request"].values():
        assert sum(f["judged"].values()) <= cap
        assert f["both"]["harmful"] <= f["either"]["harmful"]
        for h in ("both", "either"):
            if f[h]["harmful"]:
                assert 0 <= f[h]["S1"] <= f[h]["S2"] <= 1
                assert f[h]["S3"] == pytest.approx(f[h]["S2"] - f[h]["S1"])
    got["beliefs"] = reg.beliefs(got["by request"])
    got["requests"] = {c.name: {"outcome": "stands", "at first": "stands", "checks": {"kept": 2}, "its own cases": 8,
                                "of them set aside": 1} for c in changes}  # fmt: skip
    got["requests"]["fell"] = {"outcome": "refused by the validator", "at first": "wrong by a run", "checks": {},
                               "its own cases": 0, "of them set aside": 0}  # fmt: skip
    text = reg.as_text(got)
    assert f"{len(changes)} of {len(changes) + 1} came to a change" in text
    assert "| fell | wrong by a run | refused by the validator |" in text
    assert all(x in text for x in (*reg.LIMITS, "Each request counted once", "Stops it in some"))
    for k in ("no harmful mistake", "nothing that could be counted"):
        for name in got["over requests"]["both"][k]:
            assert re.search(rf"With {k}, and in no mean: [^.]*\b{name}\b", text)


def test_a_file_cut_short_or_short_of_a_line_gives_no_report(monkeypatch, tmp_path):
    rng = random.Random(3)
    monkeypatch.setattr(defects, "ordered", lambda made, name: made)
    change = next(c for c in (made_up(rng, f"r{i}", tmp_path) for i in range(20))
                  if len(c.held.made) == 60)  # fmt: skip
    path = tmp_path / change.name / "alterations.jsonl"
    lines = path.read_text().splitlines(keepends=True)
    measured.whole([change], tmp_path, 40)
    for cut in (lines[:9], lines[:3] + lines[4:], lines[1:], []):
        path.write_text("".join(cut))
        with pytest.raises(ValueError, match=r"a line is missing|are run"):
            measured.whole([change], tmp_path, 40)
        with pytest.raises(ValueError, match=r"a line is missing|are run"):
            measured.results([change], tmp_path, tmp_path / "readings.jsonl", 40)


@pytest.mark.parametrize("said", [
    "B is the altered version.", "a mutant", "replace % with +", "xyzzy", "the contract",
    "len(sent) == 1",
])  # fmt: skip
def test_a_page_that_says_how_it_was_made_is_not_kept(tmp_path, said):
    change = made_up(random.Random(0), "r", tmp_path)
    graph = {"nodes": [{"name": "N", "ensures": ["len(sent) == 1"]}]}
    change.held.edit.after = SimpleNamespace(graphs={"G": graph})
    p = judge._pair("r", {CASES[0].name: accept.seen(done(CASES[0], "x"))},
                    {CASES[0].name: accept.seen(done(CASES[0], "y"))}, (0,))  # fmt: skip
    page = judge.prompt(REQUEST, DECISIONS, CASES, p)
    assert measured.tells(change, page) == []
    assert measured.tells(change, f"{page}\n{said}")


def test_how_far_two_judges_agree_can_come_out_either_way():
    def said(key, fates, control=False):
        return [{"request": "r", "key": key, "control": control, "model": m, "fate": f}
                for m, f in zip(measured.JUDGES, fates, strict=True)]  # fmt: skip

    bad, good, lost = mistakes.HARMFUL, mistakes.HARMLESS, judge.UNREADABLE
    got = measured.agreement([
        *said("1", (bad, bad)), *said("2", (bad, good)), *said("3", (lost, lost)),
        *said("4", (good, judge.CONTROL_OBJECTED), True), *said("5", (good, good), True),
    ])  # fmt: skip
    assert (got["pairs"], got["agree"]) == (2, 1)
    assert [got[m]["objected to one"] for m in measured.JUDGES] == [0, 1]


def test_the_recount_agrees_with_the_pilots_report():
    report = json.loads((measured.PILOT / "report.json").read_text())
    assert recount.differs(report, recount.recount(measured.PILOT, 20)) == []
    report["by request"]["alert-me-to-security-items"]["both"]["counts"]["S1"] = [4, 3]
    assert recount.differs(report, recount.recount(measured.PILOT, 20))


def test_the_answer_of_a_judge_does_not_depend_on_the_side_drawn():
    for objects in (True, False):
        for name in "abcdefgh":
            p = judge._pair(name, {CASES[0].name: accept.seen(done(CASES[0], "x"))},
                            {CASES[0].name: accept.seen(done(CASES[0], "y"))}, (0,))  # fmt: skip
            a = {"object": objects, "why": ""}
            b = {"object": False, "why": ""}
            said = {"A": a, "B": b} if p.side == "A" else {"A": b, "B": a}
            want = mistakes.HARMFUL if objects else mistakes.HARMLESS
            assert judge.fate({"said": said}, p) == want
