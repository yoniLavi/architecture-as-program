"""Notebook entry 06's figures, pinned (check-on-unseen-cases 5.3)."""

from __future__ import annotations

import hashlib
import json
import shutil

import pytest

from poc.change import unseen_recount, unseen_render
from poc.records import digest

# Of everything the entry is typeset from. After a meant change, look at what differs in
# `dist/unseen-cases.json` and pin it again.
PINNED = "6a8dba8b99d73153"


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
    for f in ("unseen-registration.json", "unseen-kinds.json"):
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
    how(read["kinds"][1]["of"]["out-of-hours-notice-for-handovers"])
    path.write_text(json.dumps(read))
    with pytest.raises((ValueError, KeyError)):
        unseen_render.rendered()
