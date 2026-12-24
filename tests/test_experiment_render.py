"""Notebook entry 02's evidence: the registered report unchanged, and counts beside it."""

from __future__ import annotations

import json

import pytest

from poc import experiment_render as r
from poc.records import RecordRefused, Store


def test_the_registered_report_passes_through_unchanged():
    made, kept = r.render()["report"], json.loads((r.RUNS / "report.json").read_text())
    assert made == {k: v for k, v in kept.items() if k not in r.ORIGIN}


def test_the_counts_beside_it_agree_with_the_report():
    made = r.render()
    cost = made["report"]["cost"].values()
    dev = made["described"]["development"]
    assert (dev["trials"], dev["accepted"], dev["attempts"]) == tuple(
        sum(c[k] for c in cost) for k in ("trials", "accepted", "attempts")
    )
    for domain, said in made["report"]["readers"].items():
        counted = made["described"]["reader_defects"].get(domain, {}).values()
        assert sum(sum(c.values()) for c in counted) == said["distinct_defects"]


def test_nothing_is_pooled_with_the_runs_that_ended():
    made = r.render()
    assert set(made["ended"]) == {"third", "fourth"}
    commits = {json.loads(p.read_text())["registration_commit"][:7]
               for p in (r.RUNS / "develop").glob("*.json")}  # fmt: skip
    assert len(commits) == 1 and not commits & set(r.STOPPED.values())


def test_a_record_edited_since_is_refused(tmp_path):
    store = Store(tmp_path, {})
    path = store.put("develop/x", {"n": 1})
    path.write_text(path.read_text().replace("1", "2", 1))
    with pytest.raises(RecordRefused):
        r._all(Store(tmp_path), "develop")
