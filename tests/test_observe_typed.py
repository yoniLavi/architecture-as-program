"""The typed half of the observation runner (weave 8.0b): F's cases, the recording, and
the committed record of the references. No body of F or B is compared here or there."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

pytest.importorskip("wasmtime")

from poc import observe as o
from poc import observe_typed as t
from poc.generation.subjects import BY_NODE

REPO = Path(__file__).resolve().parents[1]
RECORD = json.loads((REPO / "poc" / "seeds" / "references.json").read_text())
NODES = [n for nodes in t.F.values() for n in nodes]
CASES = {n: t.cases(n) for n in [*NODES, t.PILOT]}


def test_f_is_the_two_graphs_capability_holding_ported_nodes():
    toy = {n for n, s in BY_NODE.items() if s.group == "toy"}
    pilot = {n for n, s in BY_NODE.items() if s.group == "pilot"}
    assert set(t.F["feed-triage"]) == toy
    assert set(t.F["customer-support"]) == pilot - {t.PILOT}
    assert len(NODES) == 14


@pytest.mark.parametrize("node", NODES)
def test_the_cases_are_steady_and_enough(node):
    assert o.digest(t.cases(node)) == o.digest(CASES[node])
    assert len(CASES[node]) >= o.INPUTS
    assert len({json.dumps(c.key()) for c in CASES[node]}) == len(CASES[node])


def test_a_stated_requires_filters_the_inputs():
    made = CASES["ComposeDigest"]
    assert made and all(len(c.args[1].date) == 10 for c in made)


def test_the_clock_is_what_start_run_varies():
    days = {c.host.clock % t.DAY for c in CASES["StartRun"]}
    assert {0, t.DAY - 1} <= days
    path = t.shipped("node_start_run")
    leap = next(c for c in CASES["StartRun"] if c.host.clock == 1_709_164_800)
    assert t.observe(leap, path).returned["value"]["date"] == "2024-02-29"


def test_the_tool_scripts_reach_every_branch_of_the_loop():
    path = t.shipped("node_generate_response")
    seen = {c.host.replies: t.observe(c, path) for c in CASES["GenerateResponse"]}
    forever = seen[(("call", "lookup", "hit"),)]
    assert forever.model_calls == 3 and len(forever.crossings) == 3
    refused = seen[(("call", "send_email", "x"), "after")]
    assert refused.returned["value"]["tag"] == "error" and not refused.crossings


def test_what_is_recorded_is_what_crossed_not_what_the_adapter_lifted():
    case = CASES["RecordSeen"][0]
    got = t.observe(case, t.shipped("node_record_seen"))
    assert got.crossings == [
        {
            "operation": "state-rw.put",
            "args": {"key": "a", "value": "2026-10-09"},
            "scoped": ["key", "value"],
            "outcome": "answered",
        }
    ]
    assert got.returned["value"] == {"date": "2026-10-09", "recorded": 1}


def test_the_adapters_are_restored_after_a_run():
    from poc.sandbox import feed_nodes, host, nodes

    t.observe(CASES["SendReply"][0], t.shipped("node_send_reply"))
    assert nodes.Sandbox is feed_nodes.Sandbox is host.Sandbox


# ── the committed record ─────────────────────────────────────────────


def _references() -> dict[str, dict]:
    return {n: r for graph in RECORD["F"].values() for n, r in graph.items()} | RECORD["B"]


def test_the_record_covers_every_subject_on_these_cases():
    refs = _references()
    assert set(refs) == {*NODES, *o.B_SUBJECTS}
    for n in NODES:
        assert refs[n]["cases_sha256"] == o.digest(CASES[n]), n
    b = o.cases("B")
    for s in o.B_SUBJECTS:
        assert refs[s]["cases_sha256"] == o.digest(c for c in b if c.site.component == s), s


def test_every_reference_is_answered_on_enough_of_its_cases():
    """Found on the first run: a base record outside its own clause had every update
    refused, so the accepted path was never observed."""
    for name, r in _references().items():
        assert r["answered"] >= 0.15 * r["cases"], name


@pytest.mark.parametrize("node", ["DropSeen", "GenerateResponse", "StartRun"])
def test_a_fresh_run_reproduces_the_record_on_any_platform(node):
    """The digest covers every observation, fuel included. CI runs this on Linux, and
    the record is made on macOS: instantiation fuel differed between the two."""
    path = t.shipped(BY_NODE[node].component)
    got = o._canonical([t.observe(c, path) for c in CASES[node]])
    assert got == _references()[node]["observations_sha256"]


def test_the_record_holds_no_comparison_of_f_or_b():
    assert "readings" not in json.dumps({k: RECORD[k] for k in ("F", "B")})


def test_the_typed_pilot_comes_out_as_planted():
    planted = RECORD["pilot"]["planted"]
    got = {k: v["readings"][o.PRIMARY]["class"] for k, v in planted.items()}
    assert got == {
        "unedited": "equivalent-on-I",
        "wrong-message": "observable",
        "fetches-twice": "observable",
        "wrong-count": "observable",
    }
