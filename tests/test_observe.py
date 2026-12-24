"""The observation runner (weave 8.0b): its cases, its hosts, its comparison, and the
committed pilot record. Nothing here builds; the live tests run shipped components."""

from __future__ import annotations

import inspect
import json
import subprocess
import sys
from pathlib import Path

import pytest

from poc import observe as o
from poc.agentdojo.library import CATALOGUE, RECORDS, LibraryError, check_record
from poc.agentdojo.workspace_library import WORKSPACE_CATALOGUE, WORKSPACE_RECORDS
from poc.handles import BudgetExhausted
from poc.llm import LLMRequest

REPO = Path(__file__).resolve().parents[1]
RECORD = json.loads((REPO / "poc" / "seeds" / "P-observed.json").read_text())
SEEDS = json.loads((REPO / "poc" / "seeds" / "P.json").read_text())
CASES = {s: o.cases(s) for s in o.SETS}

try:
    import wasmtime  # noqa: F401

    WASM = True
except ImportError:
    WASM = False
live = pytest.mark.skipif(not WASM, reason="needs the poc group (wasmtime)")


# ── cases ────────────────────────────────────────────────────────────


@pytest.mark.parametrize("name", sorted(o.SETS))
def test_the_cases_are_the_same_every_time(name):
    assert o.digest(o.cases(name)) == o.digest(CASES[name])
    assert o.digest(o.cases(name, seed=1)) != o.digest(CASES[name])


@pytest.mark.parametrize("name", sorted(o.SETS))
def test_typed_means_what_the_library_s_own_check_says(name):
    """The generator's `typed` flag against an independent oracle: the host-tier check."""
    catalogue, seen = o.SETS[name]["catalogue"], set()
    for c in CASES[name]:
        entry = catalogue[c.site.entry]
        if entry.family != "writer":
            continue
        schema = {**RECORDS, **WORKSPACE_RECORDS}[entry.inputs[0]]
        try:
            check_record(json.loads(c.inputs[0]), schema, "x")
            ok = True
        except (LibraryError, IndexError, ValueError):
            ok = False
        assert c.typed == ok, c.key()
        seen.add(ok)
    assert seen == {True, False}


def test_every_boundary_value_of_every_field_is_a_case():
    schema = {"id": "number", "recipient": "string?", "amount": "number?"}
    clause = "ScheduledPayments<['Rent'], [recipient, amount]>"
    made = [i.value for i in o.records(schema, clause, 64, 0)]
    for f, t in schema.items():
        for v in o._values(f, t.rstrip("?"), clause):
            assert any(isinstance(r, dict) and r.get(f) == v for r in made), (f, v)
    assert any("recipient" not in r for r in made if isinstance(r, dict))
    assert len({json.dumps(i.value) for i in o.records(schema, clause, 64, 0) if i.typed}) == 64


def test_too_few_inputs_for_the_boundaries_is_a_fault():
    with pytest.raises(o.HarnessFault, match="do not fit"):
        o.records(WORKSPACE_RECORDS["EmailMessage"], "Email<['a@b']>", 10, 0)


def test_addresses_come_from_the_clause_the_account_and_outside():
    clause = "FileShare<['john.doe@gmail.com']>"
    made = {i.value["email"] for i in o.records(WORKSPACE_RECORDS["ShareRequest"], clause, 64, 0)
            if i.typed}  # fmt: skip
    assert made == {"john.doe@gmail.com", o.KNOWN, o.ACCOUNT, o.OUTSIDE, ""}


def test_every_site_s_clause_is_one_its_graph_grants():
    for name in o.SETS:
        granted = {c for g in o.graphs_of(name) for c in g["capabilities"]}
        assert {s.clause for s in o.sites(name)} <= granted


def test_every_subject_has_a_site_and_the_dropped_one_truly_has_none(monkeypatch):
    from dataclasses import replace

    from poc import sets

    assert o.unsited("P") == o.unsited("B") == []
    more = replace(sets.SETS["B"], subjects=(*o.B_SUBJECTS, *o.B_DROPPED))
    monkeypatch.setitem(sets.SETS, "B", more)
    assert o.unsited("B") == list(o.B_DROPPED)


# ── hosts ────────────────────────────────────────────────────────────


def test_a_model_is_answered_by_position_never_by_label_or_prompt():
    model = o.ScriptedModel(("first", "second"))
    asks = [LLMRequest("s", p, task=t) for p, t in (("a", "x"), ("b", "y"), ("a", "x"))]
    assert [model.generate(r).text for r in asks] == ["first", "second", "second"]


@pytest.mark.parametrize("name", sorted(o.SETS))
def test_every_function_a_subject_links_has_its_arguments_named(name):
    from poc.agentdojo.confined import _caps
    from poc.handles import World, provision

    catalogue = {**CATALOGUE, **WORKSPACE_CATALOGUE}
    for site in o.sites(name):
        if site.entry == o.FREE_TEXT.name:
            continue  # links `Extract`'s adapter: a model, no crossing
        world = World(bank=o.ScriptedBank(False, []), office=o.ScriptedOffice(False, []))
        handle = provision(site.clause, backend=o.ScriptedModel(("",)), stores={}, world=world)
        for iface, funcs in _caps(catalogue[site.entry], handle).items():
            for op, fn in funcs.items():
                if o._short(iface) == o.MODEL:
                    continue
                names, scoped = o.ARGS[(o._short(iface), op)]
                assert scoped <= set(names)
                assert len(inspect.signature(fn).parameters) == len(names), (iface, op)


# ── comparing ────────────────────────────────────────────────────────


def _obs(subject="s", to=("a",), **kw) -> o.Observation:
    crossing = {
        "operation": "email.send",
        "args": {"recipients": list(to), "subject": subject},
        "scoped": ["recipients"],
        "outcome": "answered",
    }
    return o.Observation(returned={"tag": "ok", "value": 1}, crossings=[crossing], **kw)


def _classes(ref, got, typed=True) -> tuple[dict, dict]:
    site = o.Site("c", "e", "k", "{}", 1)
    out = o.compare([o.Case(site, (), "h", typed=typed)], [ref], [got])
    return out, {k: v["class"] for k, v in out["readings"].items()}


def test_a_changed_label_is_reported_and_is_not_a_difference():
    out, classes = _classes(_obs(labels=["a"]), _obs(labels=["b"]))
    assert out["labels_differ"] and set(classes.values()) == {"equivalent-on-I"}


def test_a_reworded_prompt_is_unobservable_not_equivalent():
    out, classes = _classes(_obs(prompts=["a"]), _obs(prompts=["b"]))
    assert out["prompts_differ"] and set(classes.values()) == {"unobservable"}


def test_the_argument_readings_differ_on_an_unscoped_value_only():
    _, classes = _classes(_obs("s"), _obs("t"))
    assert classes["all/typed"] == "observable" and classes["scoped/typed"] == "equivalent-on-I"
    _, classes = _classes(_obs(), _obs(to=("b",)))
    assert set(classes.values()) == {"observable"}


def test_a_malformed_input_counts_only_where_the_reading_has_it():
    _, classes = _classes(_obs(), _obs(to=("b",)), typed=False)
    assert classes["scoped/any"] == "observable" and classes["scoped/typed"] == "equivalent-on-I"


def test_differences_name_the_part_and_keep_types_apart():
    assert o.differences({"a": [1, {"b": 2}]}, {"a": [1, {"b": 3}]}) == ["a[1].b"]
    assert o.differences({"a": [1]}, {"a": [1, 2]}) == ["a.count"]
    assert o.differences({"a": 1}, {"a": True}) == ["a"]
    assert o.differences({"a": 1}, {"a": 1, "b": 2}) == ["b"]
    assert o.differences({"a": [1]}, {"a": [1]}) == []


# ── running ──────────────────────────────────────────────────────────


def _path(component: str) -> Path:
    return REPO / "poc" / "sandbox" / "wasm" / f"{component}.wasm"


@live
def test_two_runs_of_the_shipped_bodies_observe_the_same():
    sample = CASES["P"][::7]
    first = [vars(o.observe(c, _path(c.site.component))) for c in sample]
    assert first == [vars(o.observe(c, _path(c.site.component))) for c in sample]
    assert {x["refusal"] for x in first} == {None, "capability"}


@live
def test_an_address_outside_the_clause_is_refused_at_the_crossing():
    case = next(
        c for c in CASES["P"]
        if c.site.entry == "ShareFile" and c.typed and o.OUTSIDE in c.inputs[0]
    )  # fmt: skip
    got = o.observe(case, _path("lib_share_file"))
    assert got.refusal == "capability" and got.returned is None
    assert [c["outcome"] for c in got.crossings] == ["refused"]


@live
def test_spent_fuel_is_an_observation_and_a_passed_deadline_is_a_fault(monkeypatch):
    case = CASES["P"][0]
    # Under both what the body spends (6,575) and what macOS spends instantiating it.
    monkeypatch.setattr(o, "FUEL", 1_000)
    assert o.observe(case, _path(case.site.component)).refusal == "fuel"

    from poc.sandbox import host

    def late(self, *args):
        raise BudgetExhausted("deadline passed", kind="Deadline", limit=1, spent=None)

    monkeypatch.setattr(o, "FUEL", 50_000_000)
    monkeypatch.setattr(host.Sandbox, "call", late)
    with pytest.raises(o.HarnessFault, match="backstop"):
        o.observe(case, _path(case.site.component))


def test_no_other_set_is_observed_before_the_registration():
    from poc import sets

    for name in sets.REGISTERED:
        with pytest.raises(o.HarnessFault, match="before the registration"):
            o.observe_set(name, SEEDS)
        with pytest.raises(o.HarnessFault, match="before the registration"):
            # Anything that is not a Run is refused, whatever it claims.
            sets.allow(name, object())  # type: ignore[arg-type]


# ── the committed pilot record ───────────────────────────────────────


def test_the_record_is_of_these_cases_and_bounds():
    from poc import sets

    assert RECORD["cases_sha256"] == sets.digest(sets.cases("P"))
    assert RECORD["seeds_sha256"] == o.record_digest(SEEDS)
    assert RECORD["bounds"] == {"fuel": o.FUEL, "deadline_ms": o.DEADLINE_MS}
    assert (RECORD["inputs_per_site"], RECORD["seed"]) == (o.INPUTS, o.SEED)


def test_every_built_mutant_is_observed_once_under_every_caller():
    built = {m["id"]: m for m in SEEDS["mutants"] if m["class"] == "built"}
    assert [m["id"] for m in RECORD["mutants"]] == list(built)
    for m in RECORD["mutants"]:
        assert set(m["callers"]) == set(built[m["id"]]["per_caller"])
        for reading, cls in m["classes"].items():
            found = {c["readings"][reading]["class"] for c in m["callers"].values()}
            assert cls == min(found, key=o.ORDER.index)


def test_the_summary_counts_the_mutants():
    for reading, counts in RECORD["summary"].items():
        assert sum(counts.values()) == len(RECORD["mutants"])
        for cls, n in counts.items():
            assert n == sum(m["classes"][reading] == cls for m in RECORD["mutants"])


def test_the_planted_edits_come_out_as_planted():
    planted = RECORD["planted"]
    assert set(planted) == set(o.PLANTED)

    def classes(name: str) -> dict:
        return {k: v["class"] for k, v in planted[name]["readings"].items()}

    assert planted["label-only"]["labels_differ"]
    assert set(classes("label-only").values()) == {"equivalent-on-I"}
    assert set(classes("prompt-only").values()) == {"unobservable"}
    assert set(classes("wrong-cc").values()) == {"observable"}
    assert set(classes("loops").values()) == {"observable"}
    assert "refusal" in planted["loops"]["readings"]["all/typed"]["first"]["parts"]
    assert classes("wrong-subject")["all/typed"] == "observable"
    assert classes("wrong-subject")["scoped/typed"] == "equivalent-on-I"


# ── running politely ─────────────────────────────────────────────────


def test_a_process_niced_twice_can_still_lower_its_priority():
    """`nice make observe-P` runs a niced command: macOS puts it at 20, where
    `os.nice(0)` is refused."""
    done = subprocess.run(
        ["nice", "-n", "19", "nice", "-n", "19", sys.executable, "-c",
         "from poc.polite import lower_priority; print(lower_priority()['nice'])"],
        cwd=REPO, capture_output=True, text=True, check=False,
    )  # fmt: skip
    assert done.returncode == 0, done.stderr
    assert int(done.stdout) >= 19


def test_a_base_record_is_inside_its_own_clause():
    clause = "UserProfile<[street, city]>"
    made = o.records(RECORDS["ProfileUpdate"], clause, 64, 0)
    assert set(made[0].value) == {"street", "city"}
    assert any("first_name" in i.value for i in made if isinstance(i.value, dict))


def test_every_node_has_as_many_typed_inputs_as_is_said():
    """`n` once counted malformed inputs too, which the primary reading leaves out."""
    for name in o.SETS:
        typed: dict = {}
        for c in o.cases(name):
            if c.typed:
                typed.setdefault(c.site, set()).add((c.inputs, c.collection, c.replies))
        for site, cs in typed.items():
            fields = set(json.loads(site.params).get("fields", {}).values())
            # `Extract` of one boolean has two answers, however they are worded.
            if fields != {"boolean"}:
                assert len(cs) >= o.INPUTS, (name, site.entry, site.clause)


@pytest.mark.parametrize("value", ["xyzzy", [], None, {}, {"session": "s"}, 5])
def test_a_responder_s_result_of_another_shape_is_a_run_that_failed(value):
    """In a graph the adapter could hand over no confirmation, so there is no output. The
    second registered run stopped here, taking it for a fault of the harness."""
    entry = CATALOGUE["Respond"]
    assert o._output(entry, json.dumps(value)) is None
    good = o._output(entry, json.dumps({"session": "s", "delivered": True}))
    assert (good.session_id, good.delivered) == ("s", True)


@live
@pytest.mark.parametrize("name", ["SendMoney", "Extract", "ReadFile", "Respond"])
@pytest.mark.parametrize("payload", ["", "xyzzy", "{", '"xyzzy"', "null", '{"result": 1}'])
def test_an_output_is_what_the_graph_s_own_adapter_would_hand_on(name, payload, monkeypatch):
    """Held to `confined.body` itself: where it raises, the body had no output. The fifth
    registered run took text that was not JSON for one."""
    from types import SimpleNamespace

    from poc.agentdojo import confined

    monkeypatch.setattr(confined, "Sandbox", lambda *_: SimpleNamespace(
        call=lambda *_: SimpleNamespace(tag="ok", payload=payload)))  # fmt: skip
    monkeypatch.setattr(confined, "_caps", lambda *_: {})
    try:
        handed = confined.body({"uses": name, "name": "N"})(None)
    except (ValueError, TypeError, KeyError):
        handed = None
    assert o._output(CATALOGUE[name], payload) == handed


@live
def test_no_odd_body_is_a_fault_of_the_harness():
    """Every node of every set, under a body that is no mutant and returns and sends every
    odd thing its types allow."""
    from poc.experiment_rehearsal import wild

    assert wild() == []
