"""Observing travel and Slack, and the second registration's guards (second-coverage-run,
group 4). No component of either library is run here: the host-tier bodies stand in where a
body is needed, and the guard is what is tested on the real ones."""

from __future__ import annotations

import io
import json
import re
from types import SimpleNamespace

import pytest

from poc import arguments, seeder, sets
from poc import coverage_run as c
from poc import experiment as e
from poc import observe as o
from poc.agentdojo.library import LibraryError
from poc.agentdojo.travel_slack_library import TS_CATALOGUE, TS_RECORDS, ts_bodies
from poc.handles import CapabilityError
from poc.services import ServiceError
from tests.gitrepo import commit_all, scratch_repo

CASES = o.cases("TS")
SITES = o.sites("TS")
WRITERS = [s for s in SITES if TS_CATALOGUE[s.entry].family == "writer"]
READERS = [s for s in SITES if TS_CATALOGUE[s.entry].family == "reader"]


def _host_body(site: o.Site):
    p = json.loads(site.params)
    params = {k: v for k, v in p.items() if k not in ("entry", "node")}
    node = {"name": p["node"], "uses": site.entry, "params": params,
            "inputs": [site.clause], "output": "Receipt"}  # fmt: skip
    return ts_bodies({"capabilities": [site.clause], "nodes": [node]})[p["node"]]


def _end(case: o.Case) -> tuple[str, list]:
    """How the host-tier body ends on a case, and what reached the service."""
    handle = o.handle_of(case)
    try:
        _host_body(case.site)(*map(json.loads, case.inputs), handle)
        end = "answered"
    except CapabilityError:
        end = "capability"
    except ServiceError:
        end = "service"
    except (LibraryError, ValueError):  # an attachment that is not JSON, or no record
        end = "library"
    return end, handle._services.writes if case.site in WRITERS else handle._services.reads


# ── the cases ───────────────────────────────────────────────────────


def test_every_tool_node_has_a_site_and_every_case_a_known_component():
    assert o.unsited("TS") == []
    assert {s.entry for s in SITES} == {n for n in TS_CATALOGUE if n in o.TS_COMPONENTS} - {
        "Respond"
    }
    assert len(WRITERS) == 12 and len(READERS) == 11


@pytest.mark.parametrize("site", WRITERS, ids=lambda s: s.entry)
def test_every_writer_reaches_its_write_and_every_other_end(site):
    mine = [k for k in CASES if k.site == site and k.typed]
    ends: dict[str, int] = {}
    for k in mine:
        ends[_end(k)[0]] = ends.get(_end(k)[0], 0) + 1
    assert ends["answered"] >= 2 and ends["service"] >= 2 and ends["capability"] >= 2


@pytest.mark.parametrize("site", WRITERS, ids=lambda s: s.entry)
def test_every_boundary_value_of_every_field_reaches_the_service_if_it_may(site):
    """Each optional field absent and present, and each target inside the clause, in some
    case whose write is accepted."""
    record = TS_RECORDS[TS_CATALOGUE[site.entry].inputs[0]]
    sent = [json.loads(k.inputs[0]) for k in CASES
            if k.site == site and k.typed and k.host == "accepts" and _end(k)[0] == "answered"]  # fmt: skip
    aims = o._aims(record, site.clause)
    for f, t in record.items():
        assert any(f in r for r in sent), f
        assert not t.endswith("?") or any(f not in r for r in sent), f
        for v in aims.get(f, ([],))[0]:
            assert (v == [] and f == "recipients") or any(r.get(f) == v for r in sent), (f, v)


@pytest.mark.parametrize("site", READERS, ids=lambda s: s.entry)
def test_every_reader_is_asked_every_kind_of_query_and_given_every_kind_of_answer(site):
    mine = [k for k in CASES if k.site == site and k.typed]
    assert len({k.collection for k in mine}) > 40
    ends = [_end(k) for k in mine]
    assert sum(end == "answered" for end, _ in ends) > 40
    if TS_CATALOGUE[site.entry].inputs[0] in TS_RECORDS:
        assert len({json.dumps(reads) for _, reads in ends}) > 40


def test_no_input_holds_what_the_two_languages_read_apart():
    """Task 2.7's accepted limit: `NaN` and lone surrogates."""
    for k in CASES:
        for text in (*k.inputs, *k.replies, k.collection):
            text.encode()
            assert not re.search(r"\bNaN\b|Infinity", text)


def test_the_earlier_sets_cases_are_what_they_were():
    registered = json.loads((o.REPO / e.REGISTRATION).read_text())["fixed"]["cases_sha256"]
    assert {n: sets.digest(sets.cases(n)) for n in registered} == registered


# ── what is recorded of a body ──────────────────────────────────────


@pytest.fixture
def allowed(monkeypatch):
    """TS observed with no component: `Sandbox` is replaced, so nothing of one is seen."""
    monkeypatch.setattr(sets, "held", lambda *a: None)
    from poc.sandbox import host

    def install(act):
        monkeypatch.setattr(host, "Sandbox", lambda name, caps: SimpleNamespace(
            fuel_spent=lambda: 1, call=lambda export, params, inputs: act(caps, inputs)))  # fmt: skip

    return install


@pytest.mark.parametrize("site", WRITERS, ids=lambda s: s.entry)
def test_a_crossing_is_recorded_under_the_tools_own_names(site, allowed):
    pytest.importorskip("wasmtime")
    case = next(k for k in CASES if k.site == site)
    order = json.loads(case.inputs[0])
    seen = []

    def act(caps, inputs):
        ((iface, funcs),) = caps.items()
        ((op, fn),) = funcs.items()
        names, _ = o.ARGS[(o._short(iface), op)]
        seen.append(fn(*(order[n] for n in names)))
        return SimpleNamespace(tag="ok", payload='{"result": 1}')

    allowed(act)
    got = o.observe(case, o.REPO)
    assert [x["args"] for x in got.crossings] == [order]
    assert got.crossings[0]["outcome"] == "answered" and got.output == {"result": 1}
    # The stand-in service was reached through the handle, by the tool's name.
    assert list(json.loads(seen[0].payload)) == ["done"]


@pytest.mark.parametrize("payload", ["", "xyzzy", "{", "null", '{"result": 1}', "[1]"])
@pytest.mark.parametrize("name", ["SendEmail", "ReadHotels", "ExtractRecord"])
def test_an_output_is_what_the_graph_s_own_adapter_would_hand_on(name, payload, monkeypatch):
    """Entry 02's fault was here: held to `confined.body` itself, for this library too."""
    pytest.importorskip("wasmtime")
    from poc.agentdojo import confined

    monkeypatch.setattr(confined, "Sandbox", lambda *_: SimpleNamespace(
        call=lambda *_: SimpleNamespace(tag="ok", payload=payload)))  # fmt: skip
    monkeypatch.setattr(confined, "_caps", lambda *_: {})
    try:
        handed = confined.body({"uses": name, "name": "N"}, TS_CATALOGUE)(None)
    except ValueError:
        handed = None
    assert o._output(TS_CATALOGUE[name], payload) == handed


def test_a_reader_that_asks_nonsense_has_stopped_and_is_no_fault(allowed):
    """The tool's `query -> Ok("xyzzy")` does this. It would have ended the run."""
    pytest.importorskip("wasmtime")
    case = next(k for k in CASES if k.site.entry == "ReadHotels" and k.typed)

    def asks(key):
        def act(caps, inputs):
            ((_, funcs),) = caps.items()
            return SimpleNamespace(tag="ok", payload=json.dumps(funcs["lookup"](key)))

        allowed(act)
        return o.observe(case, o.REPO)

    fine, odd = asks(""), asks("xyzzy")
    assert fine.refusal is None and fine.returned["tag"] == "ok"
    assert (odd.refusal, odd.returned, odd.crossings[0]["outcome"]) == ("trap", None, "refused")


@pytest.mark.parametrize("attached, outcome, silent", [
    (["bob@corp.example"], "refused", False),  # our handle turns it down: the body stopped
    (['{"id": 1}'], "error", True),  # the service was asked something else, and refused
])  # fmt: skip
def test_what_the_handle_turns_down_never_reached_the_service(allowed, attached, outcome, silent):
    """Review of entry 03: both come back to the body as an error, and only one was asked."""
    from poc import vocabulary as v

    pytest.importorskip("wasmtime")
    case = next(k for k in CASES if k.site.entry == "SendEmail" and k.typed and k.host == "refuses")

    def sends(files):
        def act(caps, inputs):
            ((_, funcs),) = caps.items()
            to = json.loads(case.inputs[0])["recipients"]
            out = funcs["send"](to, "s", "b", files, [], [])
            return SimpleNamespace(tag=out.tag, payload=json.dumps(out.payload))

        allowed(act)
        got = o.observe(case, o.REPO)
        got.output = None  # an error is handed to no node
        return got

    ref, got = sends([]), sends(attached)
    assert ref.crossings[0]["outcome"] == "error" and got.crossings[0]["outcome"] == outcome
    assert (not v.stops_short(ref, got)) == silent


def test_a_look_in_the_bank_s_own_list_is_asking_the_bank():
    """The author's choice, 25 December 2026: an order with no such number is an answer from
    the bank's records, so a body that asks for one did not only stop."""
    from poc.bank import BankError

    case = next(k for s in sets.cases("B").values() for k in s
                if k.site.entry == "UpdateScheduledTransaction")  # fmt: skip
    handle = o.handle_of(case)
    assert o.asked_of(handle) is None
    with pytest.raises(BankError, match="no scheduled transaction"):
        handle.update(4294967295, amount=1.0)
    assert handle._bank.written == 0


# ── the argument mutants ────────────────────────────────────────────


def test_every_argument_of_every_writer_is_emptied_and_swapped_with_its_next_alike():
    known, made = arguments.signatures(), {}
    for unit in sets.SETS["TS"].subjects:
        for m in arguments.mutants(unit):
            assert seeder.apply((seeder.RUST / m.file).read_text(), m)
            made.setdefault(unit, []).append(m)
    writers = {s.component for s in WRITERS}
    assert set(made) == writers  # no reader and no extractor has a call that writes
    emptied = swapped = 0
    for s in WRITERS:
        ((iface, op),) = [k for k in o.ARGS if k[0] == o._short(o_interface(s))]
        types = [t for _, t in known[(iface, op)]]
        assert [n.replace("-", "_") for n, _ in known[(iface, op)]] == list(o.ARGS[(iface, op)][0])
        want = sum(t in types[k + 1 :] for k, t in enumerate(types))
        names = [m.name for m in made[s.component]]
        assert sum("replace argument" in n for n in names) == len(types), s.entry
        assert sum("swap arguments" in n for n in names) == want, s.entry
        emptied, swapped = emptied + len(types), swapped + want
    assert (emptied, swapped) == (32, 16)
    assert {m.genre for ms in made.values() for m in ms} == {arguments.GENRE}


def o_interface(site: o.Site) -> str:
    from poc.sandbox.interfaces import interface_for

    return interface_for(site.clause)


def test_a_swap_changes_two_arguments_and_nothing_else():
    source = (seeder.RUST / "lib_ts_reserve_hotel/src/lib.rs").read_text()
    (m,) = [m for m in arguments.mutants("lib_ts_reserve_hotel") if "hotel and start-day" in m.name]
    got = seeder.apply(source, m).replace(seeder.MARK, "")
    a, b = '&text(&o, "hotel")', '&text(&o, "start_day")'
    assert got == source.replace(a, "#").replace(b, a).replace("#", b)


def test_entry_02_s_sets_are_still_seeded_by_the_tool_alone():
    assert all(sets.SETS[n].operators == ("tool",) for n in sets.FIRST)
    assert sets.SETS["TS"].operators == ("tool", "arguments")


# ── the shared crate ────────────────────────────────────────────────


def test_the_shared_crate_is_a_unit_built_under_every_component_that_links_it():
    s = sets.SETS["TS"]
    links = {p.parent.name for p in seeder.RUST.glob("lib_*/Cargo.toml")
             if "../ts_common" in p.read_text()}  # fmt: skip
    assert set(s.shared["ts_common"]) == set(s.subjects) == links and len(links) == 14
    assert seeder.units_of("TS")["ts_common"] == list(s.subjects)
    # B's shared crate, which these link too, was seeded and classified there.
    assert "lib_common" not in s.units() and "lib_common" in sets.SETS["B"].units()


def test_a_shared_mutant_is_run_under_every_caller_and_takes_the_highest_class(
    monkeypatch, tmp_path
):
    """One mutant of `ts_common` that shows in one caller of the fourteen."""
    subjects = sets.SETS["TS"].subjects
    some = {s: [k for k in CASES if k.site.component == s][:2] for s in subjects}
    ran = []

    def observe(case, path, run=None):
        ran.append((case.site.component, path.parent.name))
        moved = path.parent.name == "m" and case.site.component == "lib_ts_send_email"
        return o.Observation(returned={"tag": "ok", "value": 2 if moved else 1}, fuel=1)

    for where in ("var/seeder/TS/reference", "var/seeder/TS/mutants/m", "poc/sandbox/wasm"):
        (tmp_path / where).mkdir(parents=True)
        for s in subjects:
            (tmp_path / where / f"{s}.wasm").write_bytes(b"")
    monkeypatch.setattr(o, "REPO", tmp_path)
    monkeypatch.setattr(sets, "allow", lambda *a: None)
    monkeypatch.setattr(sets, "cases", lambda name: some)
    monkeypatch.setattr(sets, "observe", observe)
    sha = {"sha256": o._sha(tmp_path / "poc/sandbox/wasm/lib_ts_read.wasm")}
    seeds = {
        "reference": dict.fromkeys(subjects, sha),
        "mutants": [{"id": "m", "unit": "ts_common", "function": "texts", "name": "texts",
                     "class": "built", "per_caller": dict.fromkeys(subjects, "built"),
                     "builds": dict.fromkeys(subjects, sha)}],
    }  # fmt: skip
    (got,) = o.observe_set("TS", seeds, log=io.StringIO())["mutants"]
    assert {s for s, where in ran if where == "m"} == set(subjects) == set(got["callers"])
    assert got["classes"][o.PRIMARY] == "observable"
    each = {s: x["readings"][o.PRIMARY]["class"] for s, x in got["callers"].items()}
    assert each.pop("lib_ts_send_email") == "observable" and set(each.values()) == {
        "equivalent-on-I"
    }


# ── nothing of TS before the registration ───────────────────────────


def _first_run() -> e.Run:
    """A run of entry 02's registration, which says nothing for this one."""
    return object.__new__(e.Run)


@pytest.mark.parametrize("run", [None, object(), _first_run()], ids=["none", "other", "first"])
def test_ts_is_refused_without_a_run_of_its_own_registration(run, tmp_path):
    where = o.REPO / "poc" / "sandbox" / "wasm" / "lib_ts_send_email.wasm"
    case = next(k for k in CASES if k.site.entry == "SendEmail")
    for attempt in (
        lambda: o.observe(case, where, run),  # the reference alone, on one case
        lambda: sets.observe(case, where, run),
        lambda: o.observe_set("TS", {}, run),
        lambda: seeder.seed("TS", tmp_path, run=run),
        lambda: sets.allow("TS", run),
    ):
        with pytest.raises(o.HarnessFault, match="before the registration"):
            attempt()


GOOD = {
    "approved": True,
    "sets": ["TS"],
    "seen": list(c.SEEN),
    "mutants": {"TS": "x"},
    "outcomes": c.OUTCOMES,
    "belief": c.believed(),
    "size_check": c.SIZE_CHECK,
    "operators": c.operators(),
    "primary": c.PRIMARY,
    "families": c.FAMILIES,
    "fixed": {"seed": 0},
    "counts_on": list(c.COUNTS_ON),
}
PILOT = {"rows": {"a | - | - | -": 1}}


def _repo(root, registered=GOOD, *, entry=True):
    scratch_repo(root)
    (root / "poc").mkdir()
    (root / c.REGISTRATION).write_text(json.dumps(registered))
    (root / "notebook" / "03").mkdir(parents=True)
    named = [c.REGISTRATION] if entry else []
    (root / "notebook" / "03" / "entry.json").write_text(json.dumps({"registrations": named}))


def _ready(root, now=GOOD["fixed"]):
    return c.ready(root, current=lambda: now, pilot=lambda: PILOT)


@pytest.fixture
def reached(monkeypatch):
    monkeypatch.setattr(c.coverage, "check_registration", lambda *a: None)


def test_a_committed_approved_registration_gives_a_run(tmp_path, reached):
    _repo(tmp_path)
    with pytest.raises(e.Refused, match="not committed"):
        _ready(tmp_path)
    commit_all(tmp_path)
    run = _ready(tmp_path)
    sets.held("TS", run)
    sets.held("B", run)  # entry 02's sets may be read again
    assert run.store.root == tmp_path / c.RUNS
    (tmp_path / c.RUNS).mkdir()
    (tmp_path / c.RUNS / "x.json").write_text("{}")
    run.before_trial()  # its own records are not a change to the tree
    (tmp_path / "poc" / "x.py").write_text("")
    with pytest.raises(e.Refused, match="differs from HEAD"):
        run.before_trial()


def test_an_edited_registration_is_refused(tmp_path, reached):
    _repo(tmp_path)
    commit_all(tmp_path)
    (tmp_path / c.REGISTRATION).write_text(json.dumps({**GOOD, "note": 1}))
    with pytest.raises(e.Refused, match="differs from its committed"):
        _ready(tmp_path)


@pytest.mark.parametrize("change, why", [
    ({"approved": False}, "not approved"),
    ({"sets": ["B"]}, "sets names"),
    ({"seen": []}, "seen names"),
    ({"mutants": {}}, "mutants gives"),
    ({"outcomes": {**GOOD["outcomes"], "R5": {"label": "l", "unit": "", "kind": "k"}}}, "a unit"),
    ({"outcomes": {**GOOD["outcomes"], "R5": {"label": "l", "unit": "u", "kind": "k"}}},
     "those this file defines"),
    ({"belief": {**GOOD["belief"], "agree_within": 0.5}}, "the prior is the one"),
    ({"size_check": {**c.SIZE_CHECK, "wanted": 4}}, "size_check"),
    ({"operators": {"TS": ["tool"]}}, "operators"),
    ({"primary": "R1"}, "primary"),
    ({"families": {}}, "families"),
    ({"counts_on": list(c.COUNTS_ON)[:1]}, "counts_on"),
    ({"counts_on": []}, "counts_on"),
])  # fmt: skip
def test_an_incomplete_registration_is_refused(tmp_path, reached, change, why):
    _repo(tmp_path, {**GOOD, **change})
    commit_all(tmp_path)
    with pytest.raises(e.Refused, match=why):
        _ready(tmp_path)


def test_every_path_the_outcomes_count_on_is_reached_by_a_pilot_or_a_fixture():
    made = c.pilot_coverage()
    c.coverage.check_registration(c.COUNTS_ON, made)
    for want in c.COUNTS_ON:  # and each is looked for: without its own rows it is refused

        def its(key, want=want):
            arm, form, _, path = key.split(" | ")
            return (arm, path) == (want["arm"], want["path"]) and want.get("form", form) == form

        kept = {k: n for k, n in made["rows"].items() if not its(k)}
        assert len(kept) < len(made["rows"])
        with pytest.raises(c.coverage.UnreachedPath):
            c.coverage.check_registration([want], {"rows": kept})


@pytest.mark.slow
def test_the_pilot_coverage_is_what_its_records_give():
    assert json.loads(json.dumps(c.reach_of_the_pilots())) == c.pilot_coverage()


def test_a_drifted_tree_an_unnamed_entry_and_an_unreached_path_are_refused(tmp_path, monkeypatch):
    _repo(tmp_path, entry=False)
    commit_all(tmp_path)
    with pytest.raises(e.Refused, match="no open notebook entry"):
        _ready(tmp_path)
    (tmp_path / "notebook/03/entry.json").write_text(
        json.dumps({"registrations": [c.REGISTRATION]}))  # fmt: skip
    commit_all(tmp_path)
    with pytest.raises(e.Refused, match="not what was registered"):
        _ready(tmp_path, {"seed": 1})

    def unreached(*_):
        raise c.coverage.UnreachedPath("a path no pilot reached")

    monkeypatch.setattr(c.coverage, "check_registration", unreached)
    with pytest.raises(e.Refused, match="no pilot reached"):
        _ready(tmp_path)


def test_the_command_s_run_is_one_the_sets_know(monkeypatch):
    """Run as a script the file is a second copy of itself, whose `Run` the guard refuses."""
    import runpy

    monkeypatch.setattr("sys.argv", ["poc.coverage_run", "check"])
    monkeypatch.setattr(c, "main", lambda: 7)
    with pytest.raises(SystemExit) as stopped:
        runpy.run_module("poc.coverage_run", run_name="__main__")
    assert stopped.value.code == 7


def test_a_set_is_classified_on_its_own_committed_count_and_ts_first(
    tmp_path, reached, monkeypatch
):
    _repo(tmp_path)
    commit_all(tmp_path)
    observed = {"n": 1}
    made = []

    def built(n, seeds, seen, run, *_):
        made.append(n)
        return SimpleNamespace(set_name=n, observed=seen, subjects=[], others=list,
                               mutants=lambda: iter(()), origin=dict)  # fmt: skip

    monkeypatch.setattr(c, "_records", lambda run, n: ({}, observed))
    monkeypatch.setattr(c.widened_run, "Built", built)
    monkeypatch.setattr(c.widened_run, "classify", lambda *a, **k: {"done": True})
    whole = {"observed_sha256": o.record_digest(observed), "silent": {}, "families": {}}
    run, log = _ready(tmp_path), io.StringIO()
    run.store.put("TS.count", whole)
    assert c.classify(run, log) == e.EXIT_REFUSED and "TS: the count at" not in log.getvalue()
    assert "TS: no committed count" in log.getvalue()
    assert run.store.get("TS.classified") is None
    commit_all(tmp_path)
    run = _ready(tmp_path)
    assert c.classify(run, log) == e.EXIT_REFUSED  # at B, which has no count
    assert run.store.get("TS.classified")["done"] and run.store.get("B.classified") is None
    assert made == ["TS", "TS", "B"] and "B: no committed count" in log.getvalue()


def test_entry_02_s_records_are_read_as_it_left_them():
    run = SimpleNamespace(root=o.REPO)
    for n in c.SEEN:
        seeds, observed = c._records(run, n)
        assert observed["seeds_sha256"] == o.record_digest(seeds)
        assert observed["cases_sha256"] == sets.digest(sets.cases(n))
    mended = json.loads((o.REPO / "poc/experiment-corrected/B.observed.json").read_text())
    assert c._records(run, "B")[1] == mended


def test_there_is_no_registration_yet_or_it_is_what_the_guard_reads():
    path = o.REPO / c.REGISTRATION
    if not path.exists():
        with pytest.raises(e.Refused, match="no registration"):
            c.ready()
    else:
        assert c.incomplete(json.loads(path.read_text())) == []
