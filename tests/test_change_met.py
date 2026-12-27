"""What each mistake meets (measure-change-review 2.6). No model is called."""

from __future__ import annotations

import copy
import shutil

import pytest

from poc.change import architect as a
from poc.change import faults as f
from poc.sandbox.host import available
from tests.test_change_developer import CHANGED, EDIT, NEW, G

pytest.importorskip("wasmtime")
from poc.change import developer as d
from poc.change import met as m

SUPPORT, FEEDS = a.load("customer-support"), a.load("feed-triage")
WRITTEN = [
    {"graph": G, "node": CHANGED, "outcome": d.BODY, "attempts": [1]},
    {"graph": G, "node": NEW, "outcome": d.BODY, "attempts": [1]},
    {"graph": "SupportPlatform", "node": "RecordAudit", "outcome": d.KEPT, "attempts": []},
]
CLEAN = m.clean(SUPPORT, EDIT.after, WRITTEN)
NOTHING = {"refused": [], "to_accept": []}


def planted(system: a.System, form: str, node: str, refused: bool = False) -> f.Planted:
    made = (f.plant(system, p) for p in f.places(system, form) if p.nodes[0] == node)
    return next(x for x in made if bool(x.refused) is refused)


def test_nothing_is_to_be_accepted_of_a_system_nobody_changed():
    for system in (SUPPORT, FEEDS):
        assert m.clean(system, system, []) == NOTHING


def test_a_clean_change_is_stopped_until_accepted_and_that_is_no_catch():
    assert CLEAN["refused"] == [] and len(CLEAN["to_accept"]) > 2
    assert any(NEW in x for x in CLEAN["to_accept"])
    assert any("the component that ships" in x and CHANGED in x for x in CLEAN["to_accept"])
    # Set beside itself, it meets nothing.
    same = f.Planted(f.places(EDIT.after)[0], EDIT.after, (), ())
    assert m.graph_fault(SUPPORT, same, WRITTEN, CLEAN) == m.Met(m.SILENT)


def test_a_mistake_that_the_validator_refuses():
    form = "Outside text marked as trusted"
    [place] = f.places(EDIT.after, form)
    got = m.graph_fault(SUPPORT, f.plant(EDIT.after, place), None, CLEAN)
    assert (got.how, got.by) == (m.REFUSED, m.VALIDATOR) and got.why


def test_a_mistake_that_the_build_names_beside_what_the_change_needs():
    wide = planted(EDIT.after, "Read handle made writable", "FetchContext")
    body = {"graph": G, "node": "FetchContext", "outcome": d.BODY, "attempts": [1]}
    got = m.graph_fault(SUPPORT, wide, [*WRITTEN, body], CLEAN)
    assert got.how == m.STOPPED and any("read-write" in x for x in got.why)
    assert not set(got.why) & set(CLEAN["to_accept"])


def test_a_mistake_in_a_new_node_may_change_nothing_on_the_list():
    """The list says that a node is new, and not what is wrong with it."""
    after = copy.deepcopy(EDIT.after)
    node = next(n for n in after.graphs[G]["nodes"] if n["name"] == NEW)
    node["ensures"].remove("len(sent) == 1")
    loose = f.Planted(f.places(EDIT.after)[0], after, (), ())
    got = m.graph_fault(SUPPORT, loose, WRITTEN, CLEAN)
    assert got.how in (m.SILENT, m.STOPPED)
    named = [x for x in m.to_accept(SUPPORT, after, WRITTEN) if x not in CLEAN["to_accept"]]
    assert bool(named) == (got.how == m.STOPPED)


def test_the_feed_services_policy_refuses_and_only_what_is_new_counts():
    tools = planted(FEEDS, "Plain model given tools", "ComposeDigest")
    got = m.graph_fault(FEEDS, tools, None, NOTHING)
    assert (got.how, got.by) == (m.REFUSED, m.POLICY) and "inference-only" in got.why[0]
    # A clean change that breaks the same rule is refused itself, and the mistake adds nothing.
    own = m.clean(FEEDS, tools.after, [])
    assert [r["by"] for r in own["refused"]] == [m.POLICY]
    assert m.graph_fault(FEEDS, tools, [], own).by != m.POLICY
    assert m.policy(SUPPORT) == []


@pytest.mark.parametrize(("outcome", "attempts", "by"), [
    (d.UNPROVED, [d.UNUSED, "proof"], m.PROOF), (d.UNPROVED, [], m.NO_STATEMENT),
    (d.UNPROVED, ["proof", d.UNUSED], m.IMPORTS),
    (d.UNWRITABLE, [], m.NO_BODY), (d.FAILED, [d.BUILD], m.NO_BODY),
])  # fmt: skip
def test_no_statement_is_kept_apart_from_a_proof_refused(outcome, attempts, by):
    tried = [{"verdict": {"stage": s}} for s in attempts]
    last = {**WRITTEN[1], "outcome": outcome, "attempts": tried, "reason": "so"}
    made = [WRITTEN[0], last, WRITTEN[2]]
    same = f.Planted(f.places(EDIT.after)[0], EDIT.after, (), ())
    got = m.graph_fault(SUPPORT, same, made, CLEAN)
    assert (got.how, got.by, got.why) == (m.REFUSED, by, (f"{NEW}: so",))
    # Of the clean change it is the clean change's, and no catch of the mistake.
    own = m.clean(SUPPORT, EDIT.after, made)
    assert [r["by"] for r in own["refused"]] == [by]
    assert m.graph_fault(SUPPORT, same, made, own).how != m.REFUSED


def test_a_mistake_whose_bodies_were_not_asked_for_is_not_called_silent():
    wide = planted(EDIT.after, "Read handle made writable", "FetchContext")
    with pytest.raises(ValueError, match="are to be written first"):
        m.graph_fault(SUPPORT, wide, None, CLEAN)


# ── In a body ────────────────────────────────────────────────────────


@pytest.mark.skipif(
    not (available() and shutil.which("cargo") and shutil.which("wasm-tools")),
    reason="needs wasmtime, cargo and wasm-tools",
)
@pytest.mark.parametrize("old", ['t["ticket_id"]', ""])
def test_a_mistake_in_a_body_meets_its_contract_or_nothing(tmp_path, old):
    from tests.test_change_developer import RUST, WORLD

    code = RUST.replace(old, 't["nothing"]') if old else RUST
    component, said = d.build({"world.wit": WORLD, "lib.rs": code}, tmp_path / "x")
    assert component, said
    row = {"graph": G, "node": NEW, "file": "lib.rs"}
    got = m.code_fault(EDIT.after, row, component)
    assert (got.how, got.by) == ((m.REFUSED, m.CONTRACT) if old else (m.SILENT, ""))
    if not old:
        core = {**row, "file": "core.rs"}
        with pytest.raises(ValueError, match="nothing here can ask it"):
            m.code_fault(EDIT.after, core, component)
        no = m.code_fault(EDIT.after, core, component, lambda _: "unsolved goals")
        assert (no.how, no.by, no.why) == (m.REFUSED, m.PROOF, ("unsolved goals",))
        assert m.code_fault(EDIT.after, core, component, lambda _: "").how == m.SILENT
