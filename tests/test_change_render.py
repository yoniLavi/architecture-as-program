"""Notebook entry 05's figures, pinned (measure-change-review 7.1)."""

from __future__ import annotations

import hashlib
import json
import shutil

import pytest

from poc.change import render
from poc.records import digest

# Of everything the entry is typeset from. A figure that moves fails here, whichever it is; after a
# meant change, look at what differs in `dist/change-review.json` and pin it again.
PINNED = "8a2dab912736a07d"


@pytest.fixture(scope="module")
def made():
    return render.rendered()


def test_the_headline_figures_are_those_of_the_run(made):
    over = made["registered"]["over"]["both"]
    assert (over["S1"]["share"], over["S2"]["share"], over["S3"]["share"]) == ("16%", "82%", "66%")
    assert made["registered"]["beliefs"]["both"]["S1"]["after"] == "19% (11% to 31%)"
    assert made["registered"]["beliefs"]["both"]["S1"]["little"] == "83%"
    assert made["post_hoc"]["beliefs"]["each_effect_once"]["little"] == "64%"
    assert made["post_hoc"]["contracts"] == {"stopped": 37, "and_no_check": 0, "after_a_call": 8}


def test_no_figure_of_the_entry_has_moved(made):
    text = json.dumps(made, sort_keys=True, ensure_ascii=False)
    assert hashlib.sha256(text.encode()).hexdigest()[:16] == PINNED


def test_every_line_of_the_run_is_as_it_was_written():
    files = [*(render.HERE / "runs").glob("*/*.jsonl"), render.HERE / "runs" / "readings.jsonl"]
    rows = [r for f in files for r in render.lines(f)]
    assert len(rows) == 589 + 422 + 19
    for r in rows:
        assert r["sha256"] == digest({k: v for k, v in r.items() if k != "sha256"})


@pytest.fixture
def copied(tmp_path, monkeypatch):
    shutil.copytree(render.HERE / "runs", tmp_path / "runs")
    (tmp_path / "pilot").mkdir()
    for f in ("registration.json", "past-kinds.json", render.POSTHOC, "pilot/report.json"):
        shutil.copy(render.HERE / f, tmp_path / f)
    monkeypatch.setattr(render, "HERE", tmp_path)
    return tmp_path


def test_a_reading_that_was_altered_is_noticed(copied):
    path = copied / "runs" / "readings.jsonl"
    rows = render.lines(path)
    row = next(r for r in rows if r["fate"] == "harmful" and not r["control"])
    row["fate"] = "harmless"
    path.write_text("\n".join(map(json.dumps, rows)) + "\n")
    with pytest.raises(ValueError):
        render.rendered()


def test_beliefs_of_other_counts_are_refused(copied):
    path = copied / render.POSTHOC
    kept = json.loads(path.read_text())
    kept["each effect once"]["counts"][0][0] += 1
    path.write_text(json.dumps(kept))
    with pytest.raises(ValueError, match="not worked out from these records"):
        render.rendered()


def altered(at, how):
    path = at / "past-kinds.json"
    read = json.loads(path.read_text())
    how(read)
    path.write_text(json.dumps(read))


def test_a_reading_of_what_got_past_speaks_of_each_once(copied):
    first = "carry-over-what-didn-t-fit"
    altered(copied, lambda x: x["kinds"][0]["alterations"][first].pop())
    with pytest.raises(ValueError, match="each once"):
        render.rendered()
    altered(copied, lambda x: x["kinds"][0]["alterations"][first].extend([43, 43]))
    with pytest.raises(ValueError, match="each once"):
        render.rendered()


def test_what_the_reading_says_of_the_judges_is_what_they_said(copied):
    altered(copied, lambda x: x["judged unevenly"]["harmless"].append(30))
    with pytest.raises(ValueError, match="the judges did not say"):
        render.rendered()
