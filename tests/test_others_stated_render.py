"""Notebook entry 10's figures, held to the committed records (state-more-of-the-steps)."""

from __future__ import annotations

from poc.others import stated_render
from poc.others.sample import ROOT


def test_the_headline_figures():
    got = stated_render.rendered()
    shares = {k: (v["to read for one destination"], v["on some list"]) for k, v in got["ways"]}
    assert shares == {
        "as entry 09 had it": ("69%", "84%"),
        "the same, with a workflow's own errors": ("71%", "88%"),
        "faults mended": ("73%", "88%"),
        "promises": ("72%", "88%"),
        "one result alone": ("72%", "88%"),
        "handing on alone": ("73%", "88%"),
        "promises that n8n's code forces": ("72%", "88%"),
        "promises, but for steps with a model": ("72%", "88%"),
        "faults mended, conditions held": ("68%", "83%"),
        "promises, conditions held": ("68%", "82%"),
        "a word for an answer, and no promise of one result": ("73%", "88%"),
        "a word for an answer, and the promises": ("58%", "73%"),
        "the same, asking who wrote to the service": ("62%", "73%"),
        "the same as the last but one, but for steps with a model": ("62%", "78%"),
        "supposed of every step but models and code": ("38%", "57%"),
        "supposed of every step": ("18%", "33%"),
    }
    assert (got["workflows"], got["steps"], got["lists"]) == (118, 1952, 372)
    assert got["after"]["workflows with a shorter list"] == 16
    assert got["lists that a promise makes longer"] == 0
    assert got["lists that the other older faults change"] == 0
    assert got["places on lists"] == {"before": 4541, "after": 4489, "fewer": "1.1%"}
    assert got["made-up bodies"]["differs"] == 0


def test_the_figures_in_entry_09s_addendum():
    """It reads entry 09's data alone, so its few figures of entry 10 are typed, and held here."""
    got = stated_render.rendered()
    entry = (ROOT / "notebook" / "09-others-systems" / "entry.typ").read_text()
    added = entry[entry.index("= Addenda") :]
    fault = got["the fault with sheets"]
    one, some = "to read for one destination", "on some list"
    for said in (
        f"in {fault['steps']} steps of {fault['workflows with one']} workflows",
        f"{fault['lists changed']} of the #r.destinations lists, in "
        f"{fault['workflows with a list changed']} workflows",
        f"from {got['with errors'][one]} to {got['before'][one]}",
        f"the share on some list stays at {got['before'][some]}",
        f"from {got['with errors']['mean']} to {got['before']['mean']}",
    ):
        assert said in added, said
