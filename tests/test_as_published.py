"""The stored copy of the canonical graphs that published papers and closed entries read
(close-missing-obligations, D9)."""

from __future__ import annotations

import copy
import json
import re
from pathlib import Path

import pygit2
import pytest

from poc.graph import GRAPHS_DIR, PUBLISHED_GRAPHS_DIR, load_graph_dict, load_published

ROOT = Path(__file__).resolve().parent.parent
STEMS = ("customer-support", "feed-triage", "triage-item", "support-platform")
PAPER_3 = json.loads((ROOT / "papers/03-generation/RECORD.json").read_text())["describes_commit"]
PAPER_2 = json.loads((ROOT / "papers/02-demonstrator/RECORD.json").read_text())["describes_commit"]


def wiring(graph: dict) -> dict:
    """The graph without what it states of itself: no contracts, obligations or lists,
    and not which fields its code is given."""
    graph = copy.deepcopy(graph)
    graph.pop("obligations", None)
    graph.pop("decided_by", None)
    for node in graph["nodes"]:
        node.pop("requires", None)
        node.pop("ensures", None)
        node.pop("given", None)
    return graph


def differs(live: dict, published: dict) -> bool:
    return wiring(live) != wiring(published)


def _at(commit: str, rel: str) -> bytes:
    repo = pygit2.Repository(str(ROOT))
    return (repo.revparse_single(commit).peel(pygit2.Commit).tree / rel).data


def test_the_copy_holds_every_canonical_graph():
    assert {p.stem for p in PUBLISHED_GRAPHS_DIR.glob("*.json")} == set(STEMS)


@pytest.mark.parametrize("stem", STEMS)
def test_the_copy_is_the_graph_paper_3_describes(stem):
    assert (PUBLISHED_GRAPHS_DIR / f"{stem}.json").read_bytes() == _at(
        PAPER_3, f"graphs/{stem}.json"
    )


@pytest.mark.parametrize("stem", ["customer-support", "support-platform"])
def test_paper_2_was_published_with_the_same_graphs(stem):
    assert (PUBLISHED_GRAPHS_DIR / f"{stem}.json").read_bytes() == _at(
        PAPER_2, f"graphs/{stem}.json"
    )


# The commit whose `poc/contracts.py` closed work was judged by (state-what-is-sent, 1.1).
EVALUATOR_AT = "8c91f684"
CLOSED_TOOLS = {
    "poc/adjudicate.py",
    "poc/agentdojo/library.py",
    "poc/architect/valueflow.py",
    "poc/authoring_judge.py",
    "poc/generation/check.py",
    "poc/generation/subjects.py",
    "poc/vocabulary.py",
}


def test_the_stored_evaluator_is_the_one_closed_work_used():
    assert (PUBLISHED_GRAPHS_DIR / "contracts.py").read_bytes() == _at(
        EVALUATOR_AT, "poc/contracts.py"
    )


def test_only_closed_tools_judge_by_the_stored_evaluator():
    users = {
        str(p.relative_to(ROOT))
        for top in ("poc", "scripts")
        for p in (ROOT / top).rglob("*.py")
        if re.search(
            r"^\s*(?:from|import)\s.*as_published.*\bcontracts\b", p.read_text(), re.MULTILINE
        )
    }
    assert users == CLOSED_TOOLS


@pytest.mark.parametrize("stem", STEMS)
def test_the_live_graph_differs_in_what_it_states_only(stem):
    assert not differs(load_graph_dict(stem), load_published(stem)), (
        f"the wiring, types or grants of graphs/{stem}.json are no longer what the papers "
        f"describe. If that is meant, change this test on purpose and say so in the commit."
    )


def test_a_changed_edge_type_or_grant_is_seen():
    published = load_published("feed-triage")
    for change in (
        lambda g: g["data_edges"].pop(),
        lambda g: g["nodes"][0].update(output="Other"),
        lambda g: g["nodes"][1]["inputs"].pop(),
        lambda g: g["capabilities"].pop(),
        lambda g: g["nodes"][4].update(discharges_trust=True),
    ):
        live = load_published("feed-triage")
        change(live)
        assert differs(live, published)


def test_a_contract_or_an_obligation_is_not_a_change_of_wiring():
    live = load_published("feed-triage")
    live["nodes"][5]["ensures"] = ["present(x)"]
    live["obligations"] = {"properties": []}
    assert not differs(live, load_published("feed-triage"))


def test_the_copy_is_not_where_the_live_graphs_are_loaded_from():
    assert GRAPHS_DIR != PUBLISHED_GRAPHS_DIR
