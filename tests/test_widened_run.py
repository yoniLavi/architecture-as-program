"""The second coverage run's measure (second-coverage-run, group 3): two versions of the
vocabulary, the count before the classes, hold-out, and every outcome's other direction."""

from __future__ import annotations

import dataclasses
import io
import json
import random

import pytest
import type_parser

pytest.importorskip("wasmtime")

from poc import coverage_fixtures as fixtures
from poc import observe as o
from poc import repo_git, sets, widened
from poc import vocabulary as v
from poc import widened_run as w
from tests.gitrepo import commit_all, scratch_repo


def NONE(rows):
    """No beliefs, where only the classes matter."""
    return {}


# ── the versions ────────────────────────────────────────────────────


def test_v0_gives_entry_02_s_banking_specifications_again():
    """Every node's candidates and strongest statable specification, as committed. The
    classes themselves need the run's builds: `python -m poc.widened_run replay B`."""
    committed = json.loads((o.REPO / "poc/experiment-corrected/B.classified.json").read_text())
    seen = {}
    for s, made in sets.cases("B").items():
        path = o.REPO / "poc" / "sandbox" / "wasm" / f"{s}.wasm"
        for g in sets.groups("B", made):
            views = [v.View(sets.inputs_of(made[i]), sets.observe(made[i], path)) for i in g.index]
            kept = v.strongest(g.node, views)
            seen[g.key] = {
                "candidates": len(v.candidates(g.node)) + len(v.budgets(views)),
                "svs": [a.source for a in kept],
                "kinds": sorted({a.kind for a in kept}),
            }
    assert seen == committed["nodes"]


def test_v1_gives_entry_03_s_specifications_again(monkeypatch):
    """The same for travel and Slack under both versions, from the committed components. The
    classes need the run's builds: `python -m poc.coverage_corrected`, its records removed."""
    monkeypatch.setattr(sets, "held", lambda *a: None)
    committed = json.loads((o.REPO / "poc/coverage-corrected/TS.classified.json").read_text())
    seen = {version: {} for version in v.VERSIONS}
    for s, made in sets.cases("TS").items():
        path = o.REPO / "poc" / "sandbox" / "wasm" / f"{s}.wasm"
        for g in sets.groups("TS", made):
            views = [v.View(sets.inputs_of(made[i]), sets.observe(made[i], path)) for i in g.index]
            wide = widened.widen(g.node, g.site, "TS")
            for version, node in ((v.V0, g.node), (v.V1, wide)):
                seen[version][g.key] = [a.source for a in v.strongest(node, views)]
    for version in v.VERSIONS:
        nodes = committed["versions"][version]["nodes"]
        assert seen[version] == {k: x["svs"] for k, x in nodes.items()}


@pytest.mark.parametrize("form", ["when out is V: text == 'a'", "each out.items: it.n >= 0",
                                  "sent.to == in0.to"])  # fmt: skip
def test_v0_refuses_a_form_of_v1(form):
    node = fixtures.WRITER
    with pytest.raises(v.NotInVocabulary):
        v.candidate(node, form)
    with pytest.raises(v.NotInVocabulary):  # nor as a contract the graph states
        v.candidates(dataclasses.replace(node, ensures=(form,)))


def _pilot_nodes():
    for name in ("P", "T"):
        for made in sets.cases(name).values():
            for g in sets.groups(name, made):
                yield g.node, widened.widen(g.node, g.site, name)


def _f_nodes():
    from poc.observe_typed import F

    for name in (n for nodes in F.values() for n in nodes):
        yield v.typed_node(name), widened.widen(v.typed_node(name))


def test_v1_offers_everything_v0_does_on_every_node_and_adds_each_form():
    """So what V0 covers V1 covers: the only other input, the reference, is the same."""
    kinds = set()
    for narrow, wide in [*_pilot_nodes(), *_f_nodes()]:
        v0, v1 = v.candidates(narrow), v.candidates(wide)
        assert [(a.source, a.kind) for a in v1][: len(v0)] == [(a.source, a.kind) for a in v0]
        assert len({a.source for a in v1}) == len(v1)
        kinds |= {a.kind for a in v1[len(v0) :]}
    assert kinds == set(widened.KINDS)


def _covered(made: dict, version: str) -> set[str]:
    return {r["id"] for r in made["versions"][version]["mutants"] if r["class"] != v.NOT}


@pytest.mark.parametrize("name", sorted(fixtures.FIXTURES))
def test_no_fixture_defect_is_covered_under_v0_and_not_under_v1(name):
    _, made = fixtures.FIXTURES[name]().through(NONE)
    assert _covered(made, v.V0) <= _covered(made, v.V1)


def test_the_pilot_s_defects_are_covered_under_v1_wherever_they_are_under_v0():
    for name in ("P", "PA", "T"):
        made = json.loads((o.RECORDS_DIR / f"{name}-widened.json").read_text())
        rows = {w: {r["id"]: r["class"] for r in made["versions"][w]["mutants"]
                    if r["class"] in v.PRECEDENCE} for w in v.VERSIONS}  # fmt: skip
        assert set(rows[v.V0]) == set(rows[v.V1]) and rows[v.V0]
        assert all(rows[v.V1][i] != v.NOT for i, c in rows[v.V0].items() if c != v.NOT)


def test_the_property_fails_for_a_v1_that_lost_a_form_of_v0(monkeypatch):
    """Its defect is covered by an output atom no graph states, under V0 alone now."""
    whole = v.candidates
    monkeypatch.setattr(v, "candidates", lambda n: [
        a for a in whole(n) if n.version == v.V0 or a.kind != "output"])  # fmt: skip
    _, made = fixtures.a_known_form().through(NONE)
    assert not _covered(made, v.V0) <= _covered(made, v.V1)


def test_a_v1_specification_that_dropped_a_form_of_v0_is_seen(monkeypatch):
    fix = fixtures.overfitted()  # its defect is covered by a V0 form on the fitted half
    for s in fix.subjects.values():
        assert {a.source for a in s.svs[v.V0]} <= {a.source for a in s.svs[v.V1]}
    whole = v.candidates
    monkeypatch.setattr(v, "candidates", lambda n: [
        a for a in whole(n) if n.version == v.V0 or a.kind != "output"])  # fmt: skip
    fix = fixtures.missed_by_the_gate()
    (s,) = fix.subjects.values()
    assert not {a.source for a in s.svs[v.V0]} <= {a.source for a in s.svs[v.V1]}


def test_no_defect_is_lost_to_v1_over_random_behaviour():
    """Monotonicity over defects no fixture was written for."""
    rng = random.Random(3)
    seen = set()
    for t in range(60):
        fix = fixtures.Fixture()
        node = v.Node("N", (("a", "string"), ("ok", "boolean")), (fixtures.INPUT,),
                      ensures=("a != 'z'",))  # fmt: skip
        pick = [rng.choice(["to", "note"]) for _ in range(2)]

        def body(k, x, pick=pick, wrong=None, t=t):
            out = {"a": x[pick[0]], "ok": True}
            sent = {"to": x["to"], "note": x[pick[1]]}
            if wrong is not None and (k + t) % wrong == 0:
                side = out if t % 2 else sent
                side[("a", "ok")[t % 3 == 0] if t % 2 else "note"] = False if t % 6 == 3 else "q"
            return fixtures.said(out, sent=sent)

        fix.node("n", body, node)
        every = rng.randint(1, 5)
        fix.mutant("n", "run", lambda k, x, body=body, wrong=every: body(
            k, x, wrong=wrong))  # fmt: skip
        _, made = fix.through(NONE)
        assert _covered(made, v.V0) <= _covered(made, v.V1)
        seen.add((bool(_covered(made, v.V0)), bool(_covered(made, v.V1))))
    assert {(False, True), (True, True)} <= seen  # V1 reaches more, and V0 something


def test_v1_s_writes_are_the_runtime_s():
    """The crossings the observation calls writes, against the table `sent` reads."""
    from poc.sandbox import interfaces as i

    kind_of = {**{x: k for k, x in i.TRAVEL_SLACK.items()},
               i.PAYMENTS: "Payments", i.PAYMENTS_RECURRING: "Payments",
               i.SCHEDULED_PAYMENTS: "ScheduledPayments", i.USER_PROFILE: "UserProfile",
               i.EMAIL: "Email", i.CALENDAR_INVITE: "Calendar", i.FILE_SHARE: "FileShare",
               i.DRIVE_WRITE: "DriveWrite", i.RESPONSE_CHANNEL: "ResponseChannel",
               i.NOTIFIER: "Notifier", i.STATE_RW: "StateHandle"}  # fmt: skip
    short = {o._short(x): k for x, k in kind_of.items()}
    writes = widened.write_ops()
    for iface, op in o.ARGS:
        kind = short.get(iface)
        declared = kind and op.replace("-", "_") in type_parser.WRITE_OPERATIONS[kind]
        assert bool(declared) == (f"{iface}.{op}" in writes), (iface, op)


# ── what an atom is about, in a family ──────────────────────────────


@pytest.mark.parametrize("source, part, about", [
    ("when out is V: len(text) <= 3", "returned.text", True),
    ("when out is V: len(text) <= 3", "returned.other", False),
    ("when out is V: sent.to == in0.to", "crossings.email.send.to", True),
    ("each out.items: it.score >= 0", "returned.items.score", True),
    ("each out.items: it.score >= 0", "returned.items.name", False),
    ("each out.items: it in in0.items", "returned.items", True),
    ("each out.items: it in in0.items", "returned.other", False),
    ("each sent.cc: it in in0.cc", "crossings.email.send.cc", True),
    ("each sent.cc: it in in0.cc", "crossings.email.send.to", False),
])  # fmt: skip
def test_a_wider_atom_is_about_what_it_reads(source, part, about):
    assert v.concerns("guarded", source, part) is about


@pytest.mark.parametrize("part, content, service, family", [
    ("crossings[0].args.to", False, True, v.STRUCTURED),
    ("crossings[0].args.body", False, True, v.FREE),
    ("returned.value.result", False, True, v.ANSWERED),  # a writer's receipt
    ("returned.value.price", True, True, v.ANSWERED),  # a reader's record
    ("returned.value.price", True, False, v.DERIVED),  # an extractor's
    ("returned.value.price", False, False, v.RETURNED),  # a typed node's own
    ("returned.value[0].body", True, True, v.ANSWERED),  # prose, and no body wrote it
    ("returned.value.body", True, False, v.FREE),
    ("returned.tag", False, True, v.CONTROL),
    ("crossings.count", False, True, v.CONTROL),
])  # fmt: skip
def test_the_families_of_the_second_run(part, content, service, family):
    assert v.sent_family(part, content, service) == family


def test_only_a_sent_argument_is_a_value_passed_through():
    from poc.experiment_corrected import sent_only

    for part in ("crossings[0].args.to", "returned.value.to", "returned.value.body", "refusal"):
        for content in (True, False):
            for service in (True, False):
                mine = v.sent_family(part, content, service)
                assert (mine == v.STRUCTURED) == (sent_only(part, content) == v.STRUCTURED)


# ── the count, before any class ─────────────────────────────────────


def _keys(x: object) -> set[str]:
    if isinstance(x, dict):
        return set(x) | {k for y in x.values() for k in _keys(y)}
    return {k for y in x for k in _keys(y)} if isinstance(x, list) else set()


@pytest.mark.parametrize("name", ["P", "PA", "T", None])
def test_the_count_says_nothing_of_coverage(name):
    """The committed records, and what `count` gives now: TS's will come from it."""
    if name is None:
        record, _ = fixtures.copies().through(NONE)
    else:
        record = json.loads((o.RECORDS_DIR / f"{name}-count.json").read_text())
    functions = {f for x in record["families"].values() for f in x["by_function"]}
    allowed = {"set", "reading", "holdout_seed", "observed_sha256", "silent", "loud", "families",
               "functions", "defects", "by_function", "tool_alone"}  # fmt: skip
    assert _keys(record) - functions - set(record["families"]) <= allowed
    assert not any(c in json.dumps(record) for c in v.PRECEDENCE)


def test_the_count_is_the_classes_count():
    for make in fixtures.FIXTURES.values():
        counted, made = make().through(NONE)
        for version in v.VERSIONS:
            rows = [r for r in made["versions"][version]["mutants"] if r["side"] == "silent"]
            assert counted["silent"]["defects"] == len(rows)
            assert {f: x["defects"] for f, x in counted["families"].items()} == {
                f: sum(f in r["families"] for r in rows) for f in {f for r in rows
                                                                  for f in r["families"]}
            }  # fmt: skip


@dataclasses.dataclass
class _Built:
    """What `classify_set` reads of a set, with a tripwire where the bodies are."""

    set_name: str = "X"
    observed: dict = dataclasses.field(default_factory=lambda: {"cases": 1})
    subjects: tuple = ()

    def mutants(self):
        raise AssertionError("a body was classified")

    def others(self) -> list:
        return []

    def origin(self) -> dict:
        return {}


def test_nothing_is_classified_before_the_count_is_committed(tmp_path):

    built, path = _Built(), tmp_path / "count.json"
    scratch_repo(tmp_path)
    (tmp_path / "other").write_text("x")
    commit_all(tmp_path, "first")

    def refused(why: str) -> None:
        with pytest.raises(w.NoCount, match=why):
            w.classify_set(built, path, tmp_path)

    refused("no committed count")
    good = {"observed_sha256": o.record_digest(built.observed), "silent": {}, "families": {}}
    path.write_text(json.dumps(good))
    refused("no committed count")  # there, and not committed
    commit_all(tmp_path, "count")
    with pytest.raises(AssertionError, match="a body was classified"):
        w.classify_set(built, path, tmp_path)
    path.write_text(json.dumps({**good, "more": 1}))
    refused("differs from its committed")
    path.write_text(json.dumps({"observed_sha256": "another"}))
    commit_all(tmp_path, "of other observations")
    refused("of other observations")
    path.write_text(json.dumps({"observed_sha256": good["observed_sha256"]}))
    commit_all(tmp_path, "a record that counts nothing")
    refused("holds no count")
    assert repo_git.at(tmp_path).tracked("count.json")


# ── hold-out ────────────────────────────────────────────────────────


def test_the_halves_are_fixed_by_the_seed_and_the_node():
    a, b = w.halves("N", 13)
    assert sorted((*a, *b)) == list(range(13)) and len(a) == 7
    assert w.halves("N", 13) == (a, b) != w.halves("M", 13) and w.halves("N", 13, 1) != (a, b)


def _held(fix) -> dict:
    _, made = fix.through(NONE)
    return made["holdout"][v.V1]


def test_an_atom_the_other_half_asks_nothing_of_has_not_passed():
    got = _held(fixtures.rarely_read())
    assert got["atoms"]["failed"] == 0 and got["by_kind"]["unread"]["guarded"] > 0
    assert got["covered"] == 1 and got["covered_only_by_atoms_that_fail"] == []
    assert got["covered_otherwise_only_by_atoms_not_read"] == ["0"]


def test_a_provenance_atom_is_checked_across_the_halves_and_not_within_each():
    fix = fixtures.Fixture()
    fit, _ = w.halves("payer", fixtures.CASES)
    node = v.Node("Payer", (("result", "any"),), (fixtures.INPUT,), pays=(("to", "string"),),
                  below_content=("to",))  # fmt: skip
    fix.node("payer", lambda k, x: fixtures.said(
        {"result": 1}, sent={"to": "A" if k in fit else "B"}, op="payments.send"), node)  # fmt: skip
    (s,) = fix.subjects.values()
    s.reference = [v.View(({**x.inputs[0], "to": "same"},), x.obs) for x in s.reference]
    assert "provenance" in {a.kind for a in s.failed[v.V0]}


# ── what a new form was asked of, and what it is credited with ───────


def test_an_atom_of_a_new_form_the_reference_never_exercises_is_not_kept():
    fix = fixtures.Fixture()
    fix.node("silent", lambda k, x: fixtures.said({"result": 1}), fixtures.WRITER)
    fix.node("sends", lambda k, x: fixtures.said({"result": 1}, sent={"to": x["to"]}),
             fixtures.WRITER)  # fmt: skip
    kept = {n: {a.source for a in s.svs[v.V1] if a.kind == "sent"}
            for n, s in fix.subjects.items()}  # fmt: skip
    assert kept == {"silent": set(), "sends": {"sent.to == in0.to"}}
    # In V0, as entry 02 ran it, such an atom is kept.
    pays = dataclasses.replace(fixtures.WRITER, pays=fixtures.INPUT)
    old = v.strongest(pays, fix.subjects["silent"].reference)
    assert "sent.to == in0.to" in {a.source for a in old}


def test_each_new_form_is_in_the_summary_whatever_order_the_nodes_come_in():
    for make, kind in ((fixtures.copies, "sent"), (fixtures.one_branch, "guarded"),
                       (fixtures.one_element, "element")):  # fmt: skip
        _, made = make().through(NONE)
        said = made["versions"][v.V1]["summary"]["silent"]
        assert said["atom_kinds"][kind] == said["coverage"]["covered"] > 0
    a, b = ({"class": v.STATABLE, "kinds": [k], "everywhere": True, "families": {}}
            for k in ("sent", "element"))  # fmt: skip
    for pair in ([a, b], [b, a]):
        assert w._over(pair, every_kind=True)["kinds"] == ["element", "sent"]


# ── the mutants with no defect, and the tool's alone ────────────────


def test_the_mutants_with_no_defect_are_counted_beside_the_classes():
    fix = fixtures.copies()
    fix.bodies = fix.bodies[:3]
    others = [{"id": c, "unit": "u", "function": "f", "name": c, "class": c}
              for c in ("gate-refused", "gate-refused", "unobservable", "does-not-build")]  # fmt: skip
    subjects = list(fix.subjects.values())
    made = w.classify(fix.mutants(), subjects, io.StringIO(), NONE, others)
    said = made["versions"][v.V1]["summary"]
    assert said["gate_refused"] == 2 and said["together_with_gate_refused"]["of"] == 5
    assert said["silent_with_unobservable"] == {"covered": 3, "of": 4, "share": 0.75}
    assert "silent_if_sent_reached_every_writer" not in said


def test_the_pilot_s_summary_agrees_with_entry_02_s_on_every_mutant():
    old = json.loads((o.RECORDS_DIR / "P-classified.json").read_text())
    new = json.loads((o.RECORDS_DIR / "P-widened.json").read_text())["versions"][v.V0]
    for key in ("gate_refused", "together", "together_with_gate_refused",
                "silent_with_unobservable"):  # fmt: skip
        assert new["summary"][key] == old["summary"][key], key


def test_the_tool_s_mutants_are_given_alone_beside_both():
    fix = fixtures.copies()
    genres = {str(i): "argument" if i < 4 else "FnValue" for i in range(len(fix.bodies))}

    def mutants():
        return [({**m, "genre": genres[m["id"]]}, c) for m, c in fix.mutants()]

    quiet = io.StringIO()
    counted = w.count(mutants(), quiet)
    made = w.classify(mutants(), list(fix.subjects.values()), quiet, NONE)["versions"][v.V1]
    assert counted["silent"]["defects"] == 20 and counted["tool_alone"]["silent"]["defects"] == 16
    assert made["summary"]["silent"]["coverage"]["of"] == 20
    assert made["tool_alone"]["summary"]["silent"]["coverage"]["of"] == 16


def test_the_tool_s_hold_out_is_its_own():
    """The fixture's one overfitted defect is an argument mutant, or the tool's."""
    fix = fixtures.overfitted()
    for genre, alone in (("argument", 0), ("FnValue", 1)):
        rows = [({**m, "genre": genre}, x) for m, x in fix.mutants()]
        made = w.classify(rows, list(fix.subjects.values()), io.StringIO(), NONE)
        assert len(made["holdout"][v.V1]["covered_only_by_atoms_that_fail"]) == 1
        assert len(made["holdout_tool_alone"][v.V1]["covered_only_by_atoms_that_fail"]) == alone


# ── every outcome's other direction ─────────────────────────────────


@pytest.fixture(scope="module")
def shown() -> dict:
    return fixtures.shown()


def _both(figures: dict) -> tuple[float, float]:
    before, after = figures["R1 both, before and after"]
    return before, after


def test_r1_goes_up_on_writers_that_copy_and_down_on_writers_that_transform(shown):
    before, after = _both(shown["copies"])
    assert after > 0.95 > before
    assert not any(shown["copies"]["R1 the answer is the prior's"].values())
    before, after = _both(shown["transforms"])
    assert after < 0.05 < before
    # Claim by claim: nothing is covered, so `twice` stays the prior's, and `both` does not.
    whose = shown["transforms"]["R1 the answer is the prior's"]
    assert whose == {"half": False, "twice": True, "both": False}


def test_r1_is_the_prior_s_where_nothing_passed_through_was_broken(shown):
    assert v.STRUCTURED not in shown["prose_only"]["families"]
    assert all(shown["prose_only"]["R1 the answer is the prior's"].values())


def test_r2_moves_on_a_branch_and_an_element_and_not_on_prose(shown):
    key = "R2 silent coverage, V0 and V1"
    assert shown["one_branch"][key] == [0.0, 1.0] == shown["one_element"][key]
    assert shown["prose_only"][key] == [0.0, 0.0]


def test_r3_is_covered_by_a_scope_and_not_by_a_trap(shown):
    assert shown["loud"]["R3 loud coverage"] == {"covered": 1, "of": 2, "share": 0.5}
    assert shown["loud"]["families"] == {}  # never among the silent ones


def test_r4_reports_the_atom_that_fails_and_what_rests_on_it(shown):
    got = shown["overfitted"]
    assert got["R4 atoms failing hold-out"]["failed"] > 0 and got["R4 defects only they cover"] == 1
    assert shown["copies"]["R4 atoms failing hold-out"]["failed"] == 0


def test_r5_is_not_zero_when_the_gate_is_gone(shown):
    assert shown["missed_by_the_gate"]["R5 stated-missed"] == 1
    assert all(x["R5 stated-missed"] == 0 for n, x in shown.items() if n != "missed_by_the_gate")


def test_a_defect_in_a_service_s_answer_is_in_its_own_family(shown):
    assert shown["answered"]["families"] == {v.ANSWERED: 1}
