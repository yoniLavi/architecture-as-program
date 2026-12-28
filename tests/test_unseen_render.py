"""Notebook entry 06's figures, pinned (check-on-unseen-cases 5.3)."""

from __future__ import annotations

import hashlib
import json
import shutil
from types import SimpleNamespace

import pytest

from poc.change import unseen_posthoc, unseen_recount, unseen_render
from poc.records import digest

# Of everything the entry is typeset from. After a meant change, look at what differs in
# `dist/unseen-cases.json` and pin it again.
PINNED = "b0700bf664a82e58"


@pytest.fixture(scope="module")
def made():
    return unseen_render.rendered()


def test_the_headline_figures_are_those_of_the_run(made):
    r = made["registered"]
    t = r["over"]["both"]["once"]
    assert (t["T1"]["share"], t["T1"]["past"], t["T1"]["of"]) == ("18%", 22, 120)
    assert (t["T2"]["past"], t["T3"]["past"]) == (0, 5)
    belief = r["beliefs"]["both"]["once"]["wide"]
    assert (belief["after"], belief["little"]) == ("20% (13% to 30%)", "84%")
    assert r["entry_05"] == {"once": "20%", "every": "16%"}


def test_the_same_checks_let_more_past_on_the_new_cases(made):
    """The figure that T1 does not give, counted here from the lines without the renderer."""
    counted = [0, 0]
    for path in unseen_render.RUNS.glob("*/alterations.jsonl"):
        said: dict[int, list[str]] = {}
        for r in unseen_recount.lines(unseen_render.RUNS / "readings.jsonl"):
            if r["request"] == path.parent.name and not r["control"]:
                for i in r["stands_for"]:
                    said.setdefault(i, []).append(r["fate"])
        first = unseen_render.HERE / "runs" / path.parent.name / "alterations.jsonl"
        old = {r["index"]: r for r in unseen_recount.lines(first)}
        effects = {}
        for r in unseen_recount.lines(path):
            if said.get(r["index"]) == ["harmful", "harmful"]:
                acts = unseen_render.second.numberless(old[r["index"]].get("acts", {}))
                by = [bool(old[r["index"]].get(k)) for k in ("checks", "contracts", "stops")]
                key = json.dumps([acts, r["acts"], by], sort_keys=True)
                effects[key] = not (r["checks"] or r["contracts"] or r["stops"])
        counted = [counted[0] + len(effects), counted[1] + sum(effects.values())]
    new = made["post_hoc"]["on_the_new_cases"]
    assert counted == [120, 39] and new["in_all"] == 39 and new["missed"] == "35%"
    checks = {"checks": 91, "tied": 26, "speak_first": 90, "speak_new": 60}
    assert made["post_hoc"]["checks"] == checks


def test_the_rise_is_where_the_checks_are_tied(made):
    rows = made["registered"]["requests"]
    assert sum(r["missed"] for r in rows) / len(rows) == pytest.approx(0.35, abs=0.005)
    bound, free = made["post_hoc"]["tied"]
    assert (bound["harmful"], bound["past"], bound["missed_here"], bound["tied"]) == (52, 7, 27, 25)
    assert (free["harmful"], free["past"], free["missed_here"], free["tied"]) == (68, 15, 12, 1)


def test_a_check_is_tied_by_a_name_or_a_link(monkeypatch):
    monkeypatch.setattr(unseen_posthoc.accept, "case_as_dict", lambda c: vars(c))
    case = SimpleNamespace(name="a busy day", web="see https://example.com/s/ng1 now")

    def tied(source):
        check = SimpleNamespace(name="c", source=source)
        return unseen_posthoc.tied(SimpleNamespace(cases=[case], checks=[check]))

    assert tied("def c(case):\n    return case['name'] == 'a busy day'\n") == ["c"]
    assert tied("def c(case):\n    return '/s/ng1<' in case['web']\n") == ["c"]
    assert tied("def c(case):\n    return 'https://example.com/' in case['web']\n") == []
    assert tied("def c(case):\n    return 'a/b/c' in case['web'] or 'day'\n") == []


def test_beliefs_of_other_counts_are_refused(copied):
    path = copied / "unseen-posthoc.json"
    kept = json.loads(path.read_text())
    kept["beliefs"]["Opus alone"]["counts"][0][0] += 1
    path.write_text(json.dumps(kept))
    with pytest.raises(ValueError, match="not worked out from these records"):
        unseen_render.rendered()


def test_no_figure_of_the_entry_has_moved(made):
    text = json.dumps(made, sort_keys=True, ensure_ascii=False)
    assert hashlib.sha256(text.encode()).hexdigest()[:16] == PINNED


def test_every_line_of_the_run_is_as_it_was_written():
    files = [*unseen_render.RUNS.glob("*/*.jsonl"), unseen_render.RUNS / "readings.jsonl"]
    rows = [r for f in files for r in unseen_recount.lines(f)]
    assert len(rows) == 392 + 388
    for r in rows:
        assert r["sha256"] == digest({k: v for k, v in r.items() if k != "sha256"})


@pytest.fixture
def copied(tmp_path, monkeypatch):
    for d in ("runs", "unseen-runs"):
        shutil.copytree(unseen_render.HERE / d, tmp_path / d)
    for f in (
        "unseen-registration.json",
        "unseen-kinds.json",
        "unseen-posthoc.json",
        "posthoc.json",
    ):
        shutil.copy(unseen_render.HERE / f, tmp_path / f)
    monkeypatch.setattr(unseen_render, "HERE", tmp_path)
    monkeypatch.setattr(unseen_render, "RUNS", tmp_path / "unseen-runs")
    return tmp_path


def test_the_recount_agrees_and_would_notice(copied):
    assert unseen_recount.differs(copied) == []
    path = copied / "unseen-runs" / "readings.jsonl"
    rows = unseen_recount.lines(path)
    next(r for r in rows if r["fate"] == "harmful" and not r["control"])["fate"] = "harmless"
    path.write_text("\n".join(map(json.dumps, rows)) + "\n")
    assert unseen_recount.differs(copied)


@pytest.mark.parametrize("how", [lambda of: of.pop(), lambda of: of.append(of[0])])
def test_a_reading_of_what_got_past_speaks_of_each_once(copied, how):
    path = copied / "unseen-kinds.json"
    read = json.loads(path.read_text())
    how(
        next(k for k in read["kinds"] if k["kind"].startswith("A ticket"))["of"][
            "out-of-hours-notice-for-handovers"
        ]
    )
    path.write_text(json.dumps(read))
    with pytest.raises((ValueError, KeyError)):
        unseen_render.rendered()
