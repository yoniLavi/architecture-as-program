"""Judging a contract by running it (measure-stated-contracts, group 2).

The pilot nodes that compute (`poc/authoring_pilot.py`) need no build, so everything here runs
anywhere. The measured sets' own figures are held by `poc/authoring/baselines.json`, which is
made where the builds are.
"""

from __future__ import annotations

import json

import pytest

pytest.importorskip("wasmtime")

from poc import authoring_free as free
from poc import authoring_judge as j
from poc import authoring_nodes as nodes
from poc import authoring_pilot as pilot
from poc import authoring_views as av
from poc import observe as o
from poc import vocabulary as v

VIEWS = pilot.views()
ROUTE, OVERDUE = (VIEWS.subjects[n] for n in ("RouteTicket", "OverdueInvoices"))
SILENT = VIEWS.silent()
CAR = next(s for s in nodes.subjects("TS") if s.key.startswith("ReserveCarRental"))
CHECK = "def c(inputs, params, sent, out, calls):\n    return "


def say(s, text) -> j.Judged:
    return j.judge(s, SILENT, j.statement(s.node, text, j.operations(s)))


def check(s, body) -> j.Judged:
    return j.judge(s, SILENT, free.admit(CHECK + body))


def names(judged) -> set[str]:
    return {d.split(":")[1] for d in judged.breaks}


# ── the four verdicts ────────────────────────────────────────────────


def test_a_true_statement_catches_what_breaks_it():
    got = say(ROUTE, "calls(notifier.notify) <= 1")
    assert (got.verdict, names(got)) == (j.TRUE, {"tells twice"})
    got = check(OVERDUE, "all(not x['paid'] for x in out['invoices'])")
    assert (got.verdict, names(got)) == (j.TRUE, {"paid too"})


def test_a_false_statement_catches_nothing_whatever_breaks_it():
    # of the correct body, false: an urgent ticket need not be a VIP's
    got = say(ROUTE, "when out is urgent: ticket.vip == true")
    assert got.verdict == j.FALSE and got.broken_on and not got.breaks
    got = check(OVERDUE, "out['total'] > 0")
    assert got.verdict == j.FALSE and not got.breaks


def test_a_statement_no_case_asks_anything_of_is_vacuous():
    quiet = av.Subject("C", "RouteTicket", "RouteTicket", ROUTE.node,
                       [x for x in ROUTE.reference if x.obs.variant == "normal"])  # fmt: skip
    assert say(quiet, "when out is urgent: reason == 'vip'").verdict == j.VACUOUS
    assert say(quiet, "sent.message == in0.id").verdict == j.VACUOUS
    assert check(quiet, "None").verdict == j.VACUOUS


def test_a_check_that_fails_on_the_reference_is_unusable_and_catches_nothing():
    got = check(OVERDUE, "out['invoices'][0]['paid'] is False")  # some reports are empty
    assert got.verdict == j.UNUSABLE and not got.breaks


def test_a_check_that_raises_on_a_defect_has_not_caught_it():
    # true of every correct run, and it divides by zero where the mutant sends no message
    got = check(ROUTE, "None if out['variant'] == 'normal' else 1 // len(sent) >= 0")
    assert got.verdict == j.TRUE and "tells nobody" not in names(got)


def test_only_a_case_with_an_output_is_read():
    failed = v.View(ROUTE.reference[0].inputs, o.Observation(refusal="trap"))
    s = av.Subject("C", "RouteTicket", "RouteTicket", ROUTE.node, [failed])
    assert say(s, "calls(notifier.notify) <= 0").verdict == j.VACUOUS
    assert check(s, "False").verdict == j.VACUOUS


# ── false only where an input is absent ──────────────────────────────


def _car(order: dict, sent: dict) -> v.View:
    args = {"company": "x", "start_time": "s", "end_time": None, **sent}
    return v.View((order,), o.Observation(output={"result": 1}, crossings=[
        {"operation": "car-rental-reservation.reserve", "args": args, "scoped": [],
         "outcome": "answered"}]))  # fmt: skip


FULL = _car({"company": "x", "start_time": "s", "end_time": "e"}, {"end_time": "e"})


def test_false_only_where_an_input_is_absent_is_told_from_false():
    def got(*views):
        s = av.Subject("TS", CAR.key, CAR.component, CAR.node, list(views), CAR.site)
        return j.judge(s, [], j.statement(s.node, "sent.end_time == in0.end_time", ()))

    left_out = {"company": "x", "start_time": "s"}
    assert got(FULL).verdict == j.TRUE
    nothing = got(FULL, _car(left_out, {}))
    assert (nothing.verdict, nothing.absent_only) == (j.FALSE, True)
    empty = got(FULL, _car(left_out, {"end_time": []}))  # an empty list for an absent one
    assert (empty.verdict, empty.absent_only) == (j.FALSE, True)
    wrong = got(FULL, _car(left_out, {}), _car(FULL.inputs[0], {"end_time": "z"}))
    assert (wrong.verdict, wrong.absent_only) == (j.FALSE, False)


# ── what the language admits of a node ───────────────────────────────


@pytest.mark.parametrize(("s", "text"), [
    (ROUTE, "calls(email.send) <= 1"),
    (ROUTE, "when out is lost: id == 'x'"),
    (ROUTE, "when out is urgent: colour == 'x'"),
    (ROUTE, "sent.text == in0.id"),
    (ROUTE, "sent.message == in1.id"),
    (ROUTE, "sent.message depends on in0.message alone"),
    (OVERDUE, "each out.rows: len(it.id) > 0"),
    (OVERDUE, "each out.invoices: len(it.colour) > 0"),
    (OVERDUE, "sent.message == in0.id"),
    (OVERDUE, "total == 1 + 2"),
    (OVERDUE, "nothing at all"),
])  # fmt: skip
def test_a_statement_not_of_this_node_is_refused(s, text):
    with pytest.raises(j.Refused):
        j.statement(s.node, text, j.operations(s))


def test_every_form_entry_03_enumerates_is_admitted():
    for name in nodes.SETS:
        for s in nodes.subjects(name):
            known = j.operations(s)
            for atom in v.candidates(s.node):
                assert j.statement(s.node, atom.source, known).source == atom.source


# ── the rules and the ceiling ────────────────────────────────────────


def test_the_rule_skips_optional_fields_and_the_free_rule_does_not():
    assert [a.source for a in j.rule(CAR)] == [
        "sent.company == in0.company", "sent.start_time == in0.start_time"]  # fmt: skip
    assert len(j.rule(CAR, required_only=False)) == len(j.free_rule(CAR)) == 3


def test_the_free_rule_takes_absent_and_empty_as_one():
    end = next(c for c in j.free_rule(CAR) if c.name == "same_end_time")
    left_out = {"company": "x", "start_time": "s"}
    s = av.Subject("TS", CAR.key, CAR.component, CAR.node,
                   [FULL, _car(left_out, {}), _car(left_out, {"end_time": ""})], CAR.site)  # fmt: skip
    assert j.judge(s, [], end).verdict == j.TRUE
    s.reference.append(_car(FULL.inputs[0], {}))  # given, and not sent
    assert j.judge(s, [], end).verdict == j.FALSE


def test_the_strongest_specification_catches_exactly_what_is_covered():
    judged = [x for k in j.all_judged(VIEWS, j.ceiling).values() for x in k]
    got = j.caught(SILENT, judged)
    assert {d.id for d in SILENT if got[d.id]["caught"]} == {d.id for d in SILENT if d.covered}


def test_the_measured_sets_give_the_proposals_table():
    held = json.loads((av.RECORDS / "baselines.json").read_text())
    want = {  # statements and false ones with optional fields let in, silent defects, caught
        "TS": (25, 7, 35, 19, 23), "B": (9, 9, 30, 5, 8), "F1": (0, 0, 87, 0, 43),
        "F2": (1, 0, 19, 0, 3),
    }  # fmt: skip
    for name, (true, false, silent, caught, reach) in want.items():
        x = held[name]
        assert (x["rule"]["verdicts"], x["silent"]) == ({"true": true} if true else {}, silent)
        assert x["rule, optional fields too"]["verdicts"].get("false", 0) == false
        assert x["rule, optional fields too"]["absent_only"] == false
        assert (x["rule"]["caught"], x["ceiling"]["caught"]) == (caught, reach)
        assert x["ceiling"]["is_what_entry_03_covers"] is True
        if av._path(name).exists():  # made again, where the builds were observed
            assert j.baselines(av.load(name)) == x
    # what taking absent and empty as one is worth, before any model is asked
    assert [held[n]["free rule"]["caught"] for n in ("TS", "B", "F1", "F2")] == [29, 6, 0, 0]


# ── properties ───────────────────────────────────────────────────────


def test_adding_a_true_statement_never_lowers_a_catch_and_a_false_one_never_raises_it():
    # every statement of the strongest specification of both nodes, and so of every form
    kept = [x for s in (ROUTE, OVERDUE) for x in (j.judge(s, SILENT, a) for a in j.ceiling(s))]
    assert {x.kind for x in kept} >= {"output", "budget", "guarded", "element"}
    false = check(OVERDUE, "out['total'] > 0")
    before: dict = {}
    for k in range(len(kept) + 1):
        now = j.caught(SILENT, kept[:k])
        assert all(now[d][x] >= was[x] for d, was in before.items() for x in was)
        assert j.caught(SILENT, [*kept[:k], false]) == now
        before = now


def test_both_arms_see_a_record_passed_on_as_equal():
    """`CustomerQuery` carries a constant, filled at random in the cases and not in outputs."""
    from poc.values import CustomerQuery, EscalationRequest, Intent, ModeratedQuery

    given = CustomerQuery(Intent.UNKNOWN, ("a",), "q", 1791547200)
    back = CustomerQuery(Intent.UNKNOWN, ("a",), "q")
    ran = [v.View((given,), o.Observation(variant="ok", output=ModeratedQuery(back))),
           v.View((given,), o.Observation(variant="escalation",
                                          output=EscalationRequest(back, "r")))]  # fmt: skip
    base = next(s for s in nodes.subjects("F2") if s.key == "ModerateContent")
    s = av.Subject("F2", base.key, base.component, base.node, [av._settled_view(x) for x in ran])
    for role in ("ok", "escalation"):
        got = j.judge(s, [], j.statement(s.node, f"when out is {role}: out.query == in0", ()))
        assert got.verdict == j.TRUE
    same = free.admit(CHECK + "None if out['variant'] == 'violation' "
                      "else out['value']['query'] == inputs[0]")  # fmt: skip
    assert j.judge(s, [], same).verdict == j.TRUE


@pytest.mark.parametrize(("s", "text", "body"), [
    (ROUTE, "calls(notifier.notify) <= 1", "len(sent) <= 1"),
    (ROUTE, "calls(notifier.notify) <= 1", "len(calls) <= 1"),
    (ROUTE, "when out is normal: out.body == in0.body",
     "None if out['variant'] == 'urgent' else out['value']['body'] == inputs[0]['body']"),
    (ROUTE, "when out is urgent: out.ticket == in0",
     "None if out['variant'] == 'normal' else out['value']['ticket'] == inputs[0]"),
    (OVERDUE, "each out.invoices: it.paid == false",
     "all(not x['paid'] for x in out['invoices']) if out['invoices'] else None"),
    (OVERDUE, "each out.invoices: it in in0", "all(x in inputs[0] for x in out['invoices'])"),
    (OVERDUE, "total > 0", "out['total'] > 0"),
])  # fmt: skip
def test_both_arms_are_judged_on_the_same_cases(s, text, body):
    """The same thing said in each form is as true, and breaks on the same cases."""
    a, b = say(s, text), check(s, body)
    assert (a.verdict, a.broken_on, a.breaks) == (b.verdict, b.broken_on, b.breaks)


def test_behaviour_that_is_missing_or_not_as_recorded_is_refused(monkeypatch, tmp_path):
    monkeypatch.setattr(av, "_path", lambda name: tmp_path / f"{name}.pickle")
    with pytest.raises(o.HarnessFault, match="not observed"):
        av.load.__wrapped__("F2")
    (tmp_path / "F2.pickle").write_bytes(b"something else")
    with pytest.raises(o.HarnessFault, match="not the one recorded"):
        av.load.__wrapped__("F2")


def test_the_pilot_that_computes_leaves_the_rules_nothing():
    assert len(SILENT) == 18
    for rule in (j.rule, j.free_rule):
        judged = [x for k in j.all_judged(VIEWS, rule).values() for x in k]
        assert not any(x["caught"] for x in j.caught(SILENT, judged).values())
