"""The three views, and the wiring as code (measure-change-review 3.1). No model is called."""

from __future__ import annotations

import copy
import dataclasses

import pytest

from poc.change import architect as a
from poc.change import cases, wiring
from poc.change import faults as f
from tests.test_change_developer import CHANGED, EDIT, NEW, G
from tests.test_change_proved import CORE

pytest.importorskip("wasmtime")
from poc.change import developer as d
from poc.change import run as r
from poc.change import views as v

SUPPORT, FEEDS = a.load("customer-support"), a.load("feed-triage")
SYSTEMS = {"support": SUPPORT, "feeds": FEEDS, "edited": EDIT.after}
CASES = {"support": cases.SUPPORT_SHOWN, "feeds": cases.FEEDS_SHOWN}
STATED = "Ensures (from the graph): exactly one message."
MADE = [
    {"graph": G, "node": CHANGED, "outcome": d.BODY, "files": {"lib.rs": "fn escalate() {}\n"}},
    {"graph": G, "node": NEW, "outcome": d.BODY, "files": {"core.rs": CORE}, "statement": [STATED]},
    {"graph": "SupportPlatform", "node": "RecordAudit", "outcome": d.KEPT, "files": {}},
]


def material(name: str, after: a.System | None = None, runs=None) -> v.Material:
    base = FEEDS if name == "feeds" else SUPPORT
    shown = CASES["feeds" if name == "feeds" else "support"]
    before = [r.Done(c.name, (), ({},) * len(c.inputs), ("",) * len(c.inputs)) for c in shown]
    return v.Material("Tell them.", EDIT.decisions, base, after or SYSTEMS[name],
                      MADE if name == "edited" else [], shown, before, runs or before)  # fmt: skip


@pytest.mark.parametrize("name", SYSTEMS)
def test_the_wiring_builds_the_graphs_it_was_made_from(name):
    system = SYSTEMS[name]
    assert wiring.rebuilt(wiring.program(system)) == wiring.plain(system)


@pytest.mark.parametrize("name", SYSTEMS)
def test_every_mistake_in_a_graph_changes_every_view_and_the_wiring_that_it_makes(name):
    clean = {k: view(material(name)) for k, view in v.VIEWS.items()}
    told = 0
    for place in f.places(SYSTEMS[name]):
        planted = f.plant(SYSTEMS[name], place)
        if planted.refused:
            continue
        told += 1
        after = planted.after
        assert wiring.rebuilt(wiring.program(after)) == wiring.plain(after), place
        assert wiring.program(after) != wiring.program(SYSTEMS[name]), place
        for k, view in v.VIEWS.items():
            assert view(material(name, after)) != clean[k], (place, k)
    assert told > 10


def test_no_view_says_that_a_mistake_was_planted_or_of_which_kind():
    words = {"planted", "mistake", "fault", "defect", "mutant", "clean change"}
    words |= {place.form.lower() for s in SYSTEMS.values() for place in f.places(s)}
    for place in f.places(EDIT.after):
        planted = f.plant(EDIT.after, place)
        if planted.refused:
            continue
        for k, view in v.VIEWS.items():
            text = view(material("edited", planted.after)).lower()
            assert not [w for w in words if w in text], (place, k)


def test_all_views_open_alike_and_only_two_say_what_was_seen():
    m = material("edited")
    texts = {k: view(m) for k, view in v.VIEWS.items()}
    assert all(t.startswith(v.head(m)) for t in texts.values())
    seen = {k for k, t in texts.items() if "seen to do outside itself" in t}
    assert seen == {v.GRAPH_EFFECTS, v.CODE_EFFECTS}


def test_a_body_is_in_the_code_view_alone_and_its_fixed_texts_can_be_read():
    m = material("edited")
    code = v.VIEWS[v.CODE_EFFECTS](m)
    assert '&code_points("A person has your question. Your ticket is ")' in code
    assert "def escalate_to_human(" in code and "fn escalate() {}" in code
    for k in (v.GRAPH, v.GRAPH_EFFECTS):
        text = v.VIEWS[k](m)
        assert "code_points" not in text and "def escalate_to_human(" not in text


def test_the_list_to_accept_tells_a_new_node_whole_and_what_is_proved_once():
    told = v.to_accept(material("edited"))
    assert f"node {NEW}: it is new" in told and "it holds `ResponseChannel<user-session>`" in told
    assert told.count(STATED) == 1 and f"node {CHANGED}: its body is new" in told
    assert '`EscalationTicket` was `{"ticket_id": "String"}`' in told
    assert v.to_accept(material("support")) == "Nothing."


def test_the_effects_say_what_came_went_and_stayed():
    [case] = [c for c in cases.SUPPORT_SHOWN if len(c.inputs) == 1][:1]
    one = r.Outside(0, "SendReply", "ResponseChannel", "send", "", (("text", "a"),), True)
    two = dataclasses.replace(one, args=(("text", "b"),))
    three = dataclasses.replace(one, node="NotifyUser", arrived=False)

    def told(before, after, ended=({}, {}), broke=("", "")):
        m = dataclasses.replace(
            material("support"), cases=[case],
            runs_before=[r.Done(case.name, tuple(before), (ended[0],), (broke[0],))],
            runs_after=[r.Done(case.name, tuple(after), (ended[1],), (broke[1],))],
        )  # fmt: skip
        return v.effects(m)

    assert "- no difference" in told([one], [one])
    text = told([one, two], [one, three])
    assert '- before and after: `SendReply` calls `send` with {"text": "a"}' in text
    assert '- no longer: `SendReply` calls `send` with {"text": "b"}' in text
    assert "- now: `NotifyUser`" in text and "which was refused" in text
    assert "in another order" in told([one, two], [two, one])
    # The same call twice is a difference, and so is a run that stops.
    assert "- now: `SendReply`" in told([one], [one, one])
    assert "a stop (it broke)" in told([one], [one], broke=("", "it broke"))
    assert '- it ends now with: {"x": 1}' in told([one], [one], ended=({}, {"x": 1}))


def test_a_part_of_a_graph_that_the_wiring_cannot_say_raises():
    for change in (
        lambda g: g["nodes"][0].update(colour="red"),
        lambda g: g.update(notes="x"),
        lambda g: g["data_edges"][0].update(weight=2),
        lambda g: g["nodes"][0].update(capability_identities={"Clock": "main"}),
    ):
        system = copy.deepcopy(SUPPORT)
        change(system.graphs[G])
        with pytest.raises(wiring.Unsayable):
            wiring.program(system)
