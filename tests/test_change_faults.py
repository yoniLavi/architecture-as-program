"""Planting the mistakes (measure-change-review 2.3). No model is called: the forms are the
chooser's, as committed."""

from __future__ import annotations

import copy

import pytest

from poc.change import architect as a
from poc.change import faults as f
from tests.test_change_developer import EDIT

SYSTEMS = {**{name: a.load(name) for name in a.SYSTEMS}, "an edited one": EDIT.after}
EXAMPLES = [
    pytest.param(name, i, id=f"{name}-{i}")
    for name, row in f.chosen().items()
    for i in range(len(row["examples"]))
]
PLACES = [
    pytest.param(system, p, id=f"{system}-{p.form}-{'.'.join(p.nodes)}-{i}")
    for system, s in SYSTEMS.items()
    for i, p in enumerate(f.places(s))
]


def unordered(system: a.System) -> dict:
    """Without the order of a list whose order says nothing."""
    out = copy.deepcopy(system.graphs)
    for g in out.values():
        g["nodes"] = {n["name"]: n for n in g["nodes"]}
        g["data_edges"] = sorted(map(str, g["data_edges"]))
        for key in ("parameters", "capabilities"):
            g[key] = sorted(g[key])
    return out


def test_there_is_a_rule_for_every_form_that_was_chosen_and_no_other():
    assert set(f.FORMS) == set(f.chosen())
    assert set(f.FORMS) > f.CONTRACT_ONLY
    assert [r["kind"] for r in f.chosen().values()] == [f.AUTHORITY] * 6 + [f.FLOW] * 6


@pytest.mark.parametrize(("name", "i"), EXAMPLES)
def test_a_rule_makes_the_choosers_own_example(name, i):
    example = f.chosen()[name]["examples"][i]
    base = SYSTEMS[example["system"]]
    graphs = copy.deepcopy(base.graphs)
    for g, change in example["edit"]["graphs"].items():
        assert a._change_graph(graphs[g], change) == []
    wanted = unordered(a.System(graphs, base.records))
    made = [unordered(f.plant(base, p).after) for p in f.places(base, name)]
    # Its rule asks for a field that no line names, and this example takes one that a line does.
    breaks_its_rule = (name, i) == ("Promise names the wrong field", 1)
    assert made.count(wanted) == (0 if breaks_its_rule else 1)


@pytest.mark.parametrize(("system", "place"), PLACES)
def test_a_planted_mistake_alters_what_it_says_and_nothing_else(system, place):
    base = SYSTEMS[system]
    before = base.digest()
    made = f.plant(base, place)
    assert base.digest() == before
    changed = f.difference(base, made.after)
    assert changed and changed == set(made.touched)
    # The place recorded is among what was altered.
    assert any(t[0] == place.graph and set(place.nodes) & set(t[2:]) for t in changed)
    assert made.after.records == base.records
    # Whatever the validator says of it is kept, and it says it of the copy as it stands.
    assert list(made.refused) == a.validate_graph_dicts(
        list(made.after.graphs.values()), made.after.shapes
    )


def test_each_kind_reaches_both_systems_and_some_of_each_get_past_the_validator():
    for name in a.SYSTEMS:
        for kind in (f.AUTHORITY, f.FLOW):
            made = [f.plant(SYSTEMS[name], p) for p in f.places(SYSTEMS[name])
                    if f.kind(p.form) == kind]  # fmt: skip
            assert any(not m.refused for m in made), (name, kind)


def test_a_pick_is_fixed_by_its_seed_and_is_at_a_node_of_the_edit():
    base, clean = SYSTEMS["customer-support"], EDIT.after
    got = {s: f.pick(base, clean, f.AUTHORITY, str(s)) for s in range(40)}
    assert got[3] == f.pick(base, clean, f.AUTHORITY, "3")
    assert len({p.form for p in got.values()}) > 2
    assert any(set(p.nodes) & {"ConfirmEscalation", "EscalateToHuman"} for p in got.values())
