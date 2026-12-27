"""The driver that asks the judges and reports (measure-change-review 4a.4). No model is called."""

from __future__ import annotations

import json
from types import SimpleNamespace

import pytest

from poc.change import defects, judge, measured, mistakes
from poc.llm import LLMResponse, UsageLimitReached
from tests.test_change_judge import CHECKS, H, pair, reply, row


class Judge:
    """Objects to whatever its rule says of a page."""

    def __init__(self, objects=lambda side, text: False, fails_after=None):
        self.objects, self.left, self.usage = objects, fails_after, []

    def generate(self, request):
        if self.left is not None:
            if self.left == 0:
                raise UsageLimitReached("the ceiling")
            self.left -= 1
        a, b = (self.objects(s, request.prompt) for s in judge.SIDES)
        return LLMResponse(text=reply(a, b))


def todo(n=3, control=False):
    ps = [pair(f"text {i}", () if control else (i,)) for i in range(n)]
    return [(p, f"page of {p.key}, altered is {p.side}") for p in ps]


def asked(pairs, out, backend, most=99):
    return measured.ask(pairs, out, most, lambda m: backend, check_model=False, log=lambda s: None)


def test_every_pair_goes_to_every_judge_once_and_a_stop_is_gone_on_from(tmp_path):
    out, finds = tmp_path / "r.jsonl", Judge(lambda side, text: text.endswith(side))
    assert asked(todo(), out, Judge(lambda s, t: t.endswith(s), fails_after=2)) == 4
    assert asked(todo(), out, finds) == 0
    rows = measured._lines(out)
    assert len({(r["key"], r["model"]) for r in rows}) == len(rows) == 6
    assert {r["fate"] for r in rows} == {H}
    before = out.read_text()
    assert asked(todo(), out, Judge(fails_after=0)) == 0 and out.read_text() == before


def test_more_readings_than_approved_are_not_begun(tmp_path):
    with pytest.raises(ValueError, match="6 readings are more than the 5"):
        asked(todo(), tmp_path / "r.jsonl", Judge(fails_after=0), most=5)
    assert not (tmp_path / "r.jsonl").exists()


def test_controls_are_in_the_judges_rate_and_in_no_share(tmp_path):
    out = tmp_path / "r.jsonl"
    asked(todo(2), out, Judge(lambda side, text: text.endswith(side)))
    asked(todo(2, control=True), out, Judge(lambda side, text: text.endswith(side)))
    got = measured.agreement(measured._lines(out))
    assert (got["pairs"], got["agree"]) == (2, 2)
    for m in measured.JUDGES:
        assert (got[m]["controls"], got[m]["objected to one"]) == (2, 2)


def test_the_cap_holds_for_what_is_judged_though_more_was_run(tmp_path, monkeypatch):
    monkeypatch.setattr(defects, "ordered", lambda made, name: made)
    rows = [row(0), row(1, why=defects.LOUD), row(2), row(3)]
    (tmp_path / "r").mkdir()
    (tmp_path / "r" / "alterations.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    change = measured.Change("r", "", SimpleNamespace(checks=CHECKS, made=[None] * 4))  # type: ignore[arg-type]
    assert [r["index"] for r in measured.kept_rows(change, tmp_path, 2)] == [0, 1, 2]
    out = tmp_path / "readings.jsonl"
    asked([(pair("a", (0,)), "x A"), (pair("b", (2,)), "x B")], out, Judge())
    got = measured.results([change], tmp_path, out, 2)
    assert got["by request"]["r"]["judged"] == {mistakes.HARMLESS: 2}
    assert "none" in measured.as_text(got, "x")
    with pytest.raises(ValueError, match=r"alterations \[3\]"):
        measured.results([change], tmp_path, out, 3)


def test_one_judge_alone_is_no_result(tmp_path, monkeypatch):
    monkeypatch.setattr(defects, "ordered", lambda made, name: made)
    out = tmp_path / "readings.jsonl"
    asked(todo(1), out, Judge())
    out.write_text(out.read_text().splitlines(keepends=True)[0])
    (tmp_path / "r").mkdir()
    (tmp_path / "r" / "alterations.jsonl").write_text(
        "".join(
            json.dumps(row(i, why=defects.LOUD if i else defects.UNASKED)) + "\n" for i in range(4)
        )
    )
    change = measured.Change("r", "", SimpleNamespace(checks=CHECKS, made=[None] * 4))  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="not every judge"):
        measured.results([change], tmp_path, out, 2)
