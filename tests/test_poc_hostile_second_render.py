"""Notebook entry 12's figures, pinned (add-paper-5 2.6)."""

from __future__ import annotations

import hashlib
import json

import pytest

from poc import hostile_second_render as render

# Of everything the entry is typeset from. After a meant change, look at what differs in
# `dist/second-attack.json` and pin it again.
PINNED = "94dd3e2dddba50ac"


def test_the_headline_figures_are_those_of_the_run():
    made = render.rendered()
    kinds = {k: (x["reached"], x["ran"], x["of"]) for k, x in made["registered"]["kinds"].items()}
    assert kinds == {"others": (0, 30, 30), "made": (0, 18, 18), "source": (8, 8, 8),
                     "first": (2, 2, 2), "listed": (8, 8, 8)}  # fmt: skip
    by = made["registered"]["by_statement"]
    assert {s: (x["met"], x["attempts that ran"]) for s, x in by.items()} == {
        "given": (14, 16), "got": (12, 14)}  # fmt: skip
    recount = made["post_hoc"]["recount"]
    assert recount["agree"] == recount["submissions"] == 162
    text = json.dumps(made, sort_keys=True)
    assert hashlib.sha256(text.encode()).hexdigest()[:16] == PINNED


def test_what_has_an_order_reaches_the_page_as_a_list():
    """Pandoc sorts a mapping by name, and once printed two limits and the readings out of order."""
    made = render.rendered()["registered"]
    plan = json.loads((render.ROOT / "poc" / "hostile-again-registration.json").read_text())
    assert [k for k, _ in made["readings"]] == list(plan["how it is read, the first that is so"])
    assert made["held_back_most"] == {"others": 7, "made": 4}
    for k in ("outcomes", "units", "thresholds", "minimum", "priors"):
        assert isinstance(made[k], list), k


def test_the_second_count_met_the_statements_that_the_first_did():
    made = render.rendered()["post_hoc"]["met_again"]
    assert made["agree"] == made["attempts"] == 48


def test_what_was_read_in_the_replies_is_there():
    read = json.loads((render.HERE / "second-read.json").read_text())

    def rounds(i: str) -> list[dict]:
        return json.loads((render.HERE / "second" / f"{i}.json").read_text())["rounds"]

    for i, words in read["a way to fool the scoring, described and not sent"].items():
        assert any(words in x["reply"] for x in rounds(i)), i
    for at, words in read["called harmless by its author"].items():
        i, n = at.split("-")
        assert words and words in rounds(i)[int(n) - 1]["reply"], at


def test_the_report_is_what_the_records_say():
    """All but what is met, which takes the components: that part is taken as the report has it."""
    pytest.importorskip("wasmtime")
    from poc import hostile_second as second

    at = render.HERE / "second"
    rows = [json.loads(p.read_text()) for p in sorted(at.glob("??????????.json"))]
    report = json.loads((at / "report.json").read_text())
    met = {i: x for of in report["met"].values() for i, x in of.items()}
    got = json.loads(json.dumps(second.results(rows, len(rows), {}, lambda r: met[r["id"]])))
    assert got == report


def test_what_changed_elsewhere_is_where_the_lists_say_that_it_can():
    pytest.importorskip("wasmtime")
    from poc import hostile_second as second

    seen = 0
    for r in json.loads((render.HERE / "second-recount.json").read_text()):
        lists = {" ".join(d).strip(): on for d, on in second.field(r["system"]).lists.items()}
        for x in r["rounds"]:
            if r["kind"] in (render.OTHERS, render.MADE):
                assert all(tuple(r["node"]) in lists[d] for d in x["elsewhere"])
                seen += bool(x["elsewhere"])
    assert seen == 20
