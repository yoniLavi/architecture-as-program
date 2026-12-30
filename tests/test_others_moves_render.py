"""Notebook entry 11's figures, held to the committed records (shorten-lists-by-two-statements)."""

from __future__ import annotations

from poc.others import moves_render


def test_the_headline_figures():
    got = moves_render.rendered()
    shares = {k: (v["to read for one destination"], v["workflows with a shorter list"])
              for k, v in got["ways"]}  # fmt: skip
    assert shares == {
        "nothing new": ("73%", 0),
        "entry 10's promises": ("72%", 16),
        "what a step uses, without the promises": ("72%", 3),
        "what a step uses, with the promises": ("69%", 25),
        "what was answered, with the promises": ("69%", 40),
        "both, with the promises": ("68%", 43),
        "both, as our language can say it": ("69%", 37),
        "both, but for what a model answered": ("69%", 33),
    }
    assert got["said"]["together"] == 972
    assert got["said"]["by a model"] == 100
    assert got["entries"] == {"fewer than with the promises": 218, "statements for each": 4.5,
                              "from one workflow": 83, "its steps": 114}  # fmt: skip
    assert [k["differs"] for _, k in got["made-up bodies"]] == [0, 8, 60]


def test_our_own_lists():
    lists = {r[0]: (r[2], r[5], r[6]) for r in moves_render.rendered()["ours"]}
    assert lists["the customer"] == (7, 6, "FetchContext")
    assert lists["the audit log"] == (13, 12, "FetchContext")
    assert lists["the web"] == (3, 2, "StartRun")
    assert sum(before != after for before, after, _ in lists.values()) == 3
