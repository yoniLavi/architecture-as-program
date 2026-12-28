"""Notebook entry 05's figures, pinned (measure-change-review 7.1)."""

from __future__ import annotations

import json
import shutil

import pytest

from poc.change import render


@pytest.fixture(scope="module")
def made():
    return render.rendered()


def test_the_headline_figures_are_those_of_the_run(made):
    over = made["registered"]["over"]["both"]
    assert (over["S1"]["share"], over["S2"]["share"], over["S3"]["share"]) == ("16%", "82%", "66%")
    assert made["registered"]["beliefs"]["both"]["S1"]["after"] == "19% (11% to 31%)"
    assert made["registered"]["beliefs"]["both"]["S1"]["little"] == "83%"
    assert (made["post_hoc"]["past"], made["post_hoc"]["harmful"]) == (35, 234)
    assert made["registered"]["run"]["readings"] == 422


@pytest.fixture
def copied(tmp_path, monkeypatch):
    shutil.copytree(render.HERE / "runs", tmp_path / "runs")
    for f in ("registration.json", "past-kinds.json"):
        shutil.copy(render.HERE / f, tmp_path / f)
    monkeypatch.setattr(render, "HERE", tmp_path)
    return tmp_path


def test_a_reading_that_was_altered_is_noticed(copied):
    path = copied / "runs" / "readings.jsonl"
    rows = render.lines(path)
    row = next(r for r in rows if r["fate"] == "harmful" and not r["control"])
    row["fate"] = "harmless"
    path.write_text("\n".join(map(json.dumps, rows)) + "\n")
    with pytest.raises(ValueError, match="not those of the lines"):
        render.rendered()


def test_a_reading_of_what_got_past_speaks_of_each_once(copied):
    path = copied / "past-kinds.json"
    read = json.loads(path.read_text())
    next(iter(read["kinds"][0]["alterations"].values())).pop()
    path.write_text(json.dumps(read))
    with pytest.raises(ValueError, match="each once"):
        render.rendered()
