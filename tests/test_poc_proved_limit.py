"""The one proved limit (say-which-code-to-read, task 2.6): what its statement says, and what the
committed record says it took. The proof itself was checked by the gate when it was written, and
is not checked again here."""

from __future__ import annotations

import json

import pytest

from poc import proved_limit as pl
from poc.change import architect, proved

RECORD = json.loads((pl.HERE / "trial-1.json").read_text())


@pytest.fixture(scope="module")
def made(tmp_path_factory):
    system = architect.load(pl.SYSTEM)
    return proved.project(system, pl.GRAPH, pl.NODE, tmp_path_factory.mktemp("limit") / "project")


def test_the_statement_is_of_the_output_for_any_answer(made):
    assert "out.1.question.val.length ≤ 512" in made.lean
    assert "∀ {H : Type} (inst : Host H)" in made.lean
    assert "sent" not in made.lean and "logging" not in made.lean


def test_what_was_proved_is_the_statement_of_the_graph_today(made):
    assert RECORD["statement"] == list(made.prose)


def test_a_node_that_acts_and_says_nothing_of_it_still_has_no_statement():
    system = architect.load(pl.SYSTEM)
    node = next(n for n in system.graphs[pl.GRAPH]["nodes"] if n["name"] == "SendReply")
    node["ensures"] = [x for x in node["ensures"] if "sent" not in x]
    with pytest.raises(proved.NoStatement, match="does not speak of what is sent"):
        proved.plan(system, pl.GRAPH, "SendReply")


def test_what_it_took():
    stages = [a["verdict"]["stage"] for a in RECORD["attempts"]]
    assert RECORD["exploratory"] and stages == ["proof", "proof", ""]
    assert len(RECORD["usage"]) == 3 <= pl.MOST_CALLS
    # What `design.md` says of its length.
    assert len(RECORD["files"]["proof.lean"].splitlines()) == 401
    assert "sorry" not in RECORD["files"]["proof.lean"]
    compared = json.loads((pl.HERE / "compared.json").read_text())
    assert compared == {"trial": 1, "cases": 19, "apart": {}}
