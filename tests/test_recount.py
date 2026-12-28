"""The lists of nodes to read, counted again by separate code (say-which-code-to-read, 4.1)."""

from __future__ import annotations

import json

import deciding
import pytest

from tests.fixtures.recount import recount
from tests.test_deciding_systems import BASES, NAMES, _held

COUNTED = json.loads((recount.HERE / "recount.json").read_text())


def _both(name):
    system = _held(name).system
    counted, _ = recount.main([{"name": name, "graphs": system.graphs, "records": system.records}])
    checker = deciding.Checker(system.graphs, system.shapes)
    lists = {
        f"{name}|{' '.join(to)}": sorted("/".join(at) for at in checker.ask(to).nodes)
        for to in checker.destinations()
    }
    return counted, lists


@pytest.mark.parametrize("name", NAMES)
def test_the_two_counts_agree_node_for_node(name):
    counted, lists = _both(name)
    assert counted == lists
    assert lists == {k: v for k, v in COUNTED.items() if k.startswith(f"{name}|")}


def test_all_ten_systems_were_counted():
    assert {k.split("|")[0] for k in COUNTED} == set(NAMES) and len(COUNTED) == 50
    assert sum(map(len, COUNTED.values())) == 454


def test_the_two_counts_can_differ(monkeypatch):
    """A checker that follows no store gives other lists, and the comparison says so."""
    monkeypatch.setattr(deciding._Asking, "_store", lambda self, to: None)
    counted, lists = _both(BASES[1])
    assert counted != lists
