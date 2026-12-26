"""The outcomes, each shown coming out both ways, and the whole harness on stand-in writers
(measure-stated-contracts 2.4, 3.1, 4.3 to 4.5). No model is called."""

from __future__ import annotations

import dataclasses
import json

import pytest

pytest.importorskip("wasmtime")

from poc import authoring_brief as brief
from poc import authoring_judge as j
from poc import authoring_pilot as pilot
from poc import authoring_report as rep
from poc import authoring_run as run
from poc import observe as o
from poc import vocabulary as v
from poc.authoring_free import split
from poc.authoring_views import Defect, Shown, Subject, Views
from poc.llm import UsageLimitReached
from poc.records import Store

VIEWS = {"C": pilot.views()}
GROUPS = {"primary": ("C",)}
MODEL = "a-model"

TRUE_L = {"RouteTicket": "calls(notifier.notify) <= 1", "OverdueInvoices": "present(total)"}
CATCHES_L = {
    "RouteTicket": "calls(notifier.notify) <= 1",
    "OverdueInvoices": "each out.invoices: it.paid == false",
}
FALSE_L = {"RouteTicket": "when out is urgent: ticket.vip == true", "OverdueInvoices": "total > 0"}
HEAD = "def c(inputs, params, sent, out, calls):\n    return "
TRUE_F = dict.fromkeys(TRUE_L, HEAD + "True")
CATCHES_F = {
    "RouteTicket": HEAD + "len(sent) == (1 if out['variant'] == 'urgent' else 0)",
    "OverdueInvoices": HEAD + "out['total'] == sum(x['amount'] for x in out['invoices'])",
}


class Says:
    """A stand-in for a model: the same reply to everything."""

    def __init__(self, reply: str) -> None:
        self.reply, self.prompts = reply, []

    def generate(self, request):
        self.prompts.append(request.prompt)
        return type("R", (), {"text": self.reply})()


def fenced(arm: str, text: str) -> str:
    return f"```{'contract' if arm == j.LANGUAGE else 'python'}\n{text}\n```"


def row(key: str, arm: str, text: str, repetition: int = 1) -> dict:
    record = run.ask(run.Job("C", key, arm, MODEL, repetition), backend=Says(fenced(arm, text)))
    return {**record, **run.judge_record(json.loads(json.dumps(record)))}


def made(language: dict, free: dict, repetition: int = 1) -> list[dict]:
    return [row(k, arm, says[k], repetition)
            for arm, says in ((j.LANGUAGE, language), (j.FREE, free)) for k in says]  # fmt: skip


def outcomes(rows) -> dict:
    return rep.report(VIEWS, rows, groups=GROUPS)["primary"]["models"][MODEL]


# ── S1 to S4, both ways ──────────────────────────────────────────────


def test_s1_and_s3_come_out_none_and_all():
    good = outcomes(made(TRUE_L, TRUE_F))
    bad = outcomes(made(FALSE_L, dict.fromkeys(FALSE_L, HEAD + "False")))
    for arm in j.ARMS:
        assert (good[arm]["false"], good[arm]["any_false"]) == (0, 0)
        assert (bad[arm]["false"], bad[arm]["any_false"]) == (1, 1)
        assert bad[arm]["caught"]["defects"] == 0


def test_s2_comes_out_nothing_and_something_beside_an_equal_s1():
    idle = {**TRUE_L, "RouteTicket": "calls(notifier.notify) <= 9"}
    empty, full = outcomes(made(idle, TRUE_F)), outcomes(made(CATCHES_L, CATCHES_F))
    for arm in j.ARMS:
        assert empty[arm]["false"] == full[arm]["false"] == 0
        assert empty[arm]["caught"]["defects"] == 0 < full[arm]["caught"]["defects"]
        assert full[arm]["strictly"]["defects"] <= full[arm]["caught"]["defects"]


def test_s4_comes_out_either_way():
    assert outcomes(made(TRUE_L, CATCHES_F))["free_less_language"] > 0
    assert outcomes(made(CATCHES_L, TRUE_F))["free_less_language"] < 0


def test_one_false_statement_costs_the_unforgiving_figure_its_node():
    both = {k: f"{CATCHES_L[k]}\n{FALSE_L[k]}" for k in FALSE_L}
    got = outcomes(made(both, TRUE_F))[j.LANGUAGE]
    assert got["caught"]["defects"] > 0 == got["unforgiving"]["defects"]
    assert got["false"] == 0.5 and got["any_false"] == 1


def test_vacuous_statements_are_left_out_of_the_share_and_counted():
    rows = made(TRUE_L, {"RouteTicket": HEAD + "None", "OverdueInvoices": HEAD + "True"})
    got = outcomes(rows)[j.FREE]
    assert got["statements"] == {j.VACUOUS: 1, j.TRUE: 1}
    assert got["nodes_with_none_true_or_false"] == 1 and got["false"] == 0


# ── repetitions, functions, and the rule ─────────────────────────────


def test_a_repetition_is_averaged_and_adds_no_defect():
    once = outcomes(made(CATCHES_L, TRUE_F))[j.LANGUAGE]
    half = outcomes(made(CATCHES_L, TRUE_F) + made(FALSE_L, TRUE_F, 2))[j.LANGUAGE]
    assert half["defects"] == once["defects"]
    assert half["caught"]["defects"] == once["caught"]["defects"] / 2
    assert half["false"] == 0.5
    # beliefs weigh a node by one contract's statements, however many were asked for
    assert sum(n for n, _ in rep.counts_false(half)) == 2


def test_a_repetition_weighs_one_however_much_it_says():
    def said(r, true, false):
        x = [{"verdict": j.TRUE}] * true + [{"verdict": j.FALSE}] * false
        return {"set_name": "C", "key": "k", "repetition": r, "judged": x}

    got = rep.false_shares([said(1, 0, 1), said(2, 9, 0), said(3, 9, 0), said(4, 0, 0)])
    n, f, share = got["C:k"]
    assert (n, f) == (19 / 4, 1 / 4) and share == pytest.approx(1 / 3)


def test_a_mean_over_functions_does_not_let_one_with_many_defects_lead():
    silent = [Defect(f"{f}{i}", f, f, "", "", "silent", False, []) for f, n in (("a", 9), ("b", 1))
              for i in range(n)]  # fmt: skip
    share = {d.id: float(d.unit == "a") for d in silent}
    assert rep._over_functions(silent, share) == 0.5


def _writer() -> dict[str, Views]:
    """One writer that passes a name on, and a defect that loses it."""

    def ran(name, sent):
        return v.View(({"name": name},), o.Observation(output={"result": 1}, crossings=[
            {"operation": "email.send", "args": {"name": sent}, "scoped": [],
             "outcome": "answered"}]))  # fmt: skip

    node = v.Node("W", (("result", "any"),), ((("name", "string"),),), members={}, version=v.V1,
                  sent_ops=frozenset({"email.send"}), writes=(("name", "string"),))  # fmt: skip
    s = Subject("X", "W", "w", node, [ran("a", "a"), ran("b", "b")])
    lost = Shown("W", {0: ran("a", "")}, {})
    return {"X": Views("X", {"W": s}, [Defect("d", "w", "w", "", "tool", "silent", True, [lost])])}


@pytest.mark.parametrize("arm", j.ARMS)
def test_a_contract_that_only_matches_names_catches_nothing_beyond_its_rule(arm):
    sets = _writer()
    s, silent = sets["X"].subjects["W"], sets["X"].silent()
    make = j.rule if arm == j.LANGUAGE else j.free_rule
    judged = [j.judge(s, silent, x) for x in make(s)]
    ruled = {d: x["caught"] for d, x in j.caught(silent, judged).items()}
    assert ruled == {"d": True}
    record = {"set_name": "X", "key": "W", "repetition": 1, "refused": [], "malformed": None,
              "replies": [""], "judged": [
                  {**dataclasses.asdict(x), "breaks": {d: [i for _, i in at]
                                                       for d, at in x.breaks.items()}}
                  for x in judged]}  # fmt: skip
    got = rep.one(sets, [record], ruled)
    assert got["caught"]["defects"] == 1 and got["beyond"]["defects"] == 0
    assert got["tool"] == {"defects": 1, "caught": 1, "beyond": 0}


# ── one report, worked out by hand ───────────────────────────────────


def _case(name, sent, result=1):
    """A run of a writer that passes a name on. No `result`: the service failed."""
    out = None if result is None else {"result": result}
    return v.View(({"name": name},), o.Observation(output=out, crossings=[
        {"operation": "email.send", "args": {"name": sent}, "scoped": [], "outcome": "answered"}
    ]))  # fmt: skip


def _hand_made(name: str, reference: list) -> Views:
    node = v.Node("W", (("result", "any"),), ((("name", "string"),),), members={}, version=v.V1,
                  sent_ops=frozenset({"email.send"}), writes=(("name", "string"),))  # fmt: skip

    def defect(id_, function, genre, covered, silent):
        return Defect(f"{name}.{id_}", "w", function, "", genre, "silent", covered,
                      [Shown("W", silent, {})])  # fmt: skip

    return Views(name, {"W": Subject(name, "W", "w", node, reference)}, [
        defect("lost", "f", "tool", True, {0: _case("a", ""), 1: _case("a", "", None)}),
        defect("half", "f", "argument", True, {0: _case("a", ""), 1: _case("b", "b", 2)}),
        defect("result", "g", "tool", False, {0: _case("a", "a", 7)}),
    ])  # fmt: skip


@pytest.fixture
def hand(monkeypatch):
    plain = [_case("a", "a"), _case("b", "b")]
    # In Y a name may be absent, and is sent as empty: only the free rule knows that.
    sets = {"X": _hand_made("X", plain), "Y": _hand_made("Y", [*plain, _case(None, "")])}
    monkeypatch.setattr(run, "load", sets.get)

    def made(set_name, model, arm, *texts):
        s = sets[set_name].subjects["W"]
        judged = [j.judge(s, sets[set_name].silent(), x) for x in (
            [j.statement(s.node, x, ("email.send",)) for x in texts] if arm == j.LANGUAGE
            else [split(HEAD + x)[0] for x in texts])]  # fmt: skip
        breaks = [{d: [i for _, i in at] for d, at in x.breaks.items()} for x in judged]
        return {"set_name": set_name, "key": "W", "model": model, "arm": arm, "repetition": 1,
                "refused": [["x", "y"]], "malformed": None, "replies": ["", ""],
                "judged": [{**dataclasses.asdict(x), "breaks": b}
                           for x, b in zip(judged, breaks, strict=True)]}  # fmt: skip

    rows = []
    for n in sets:
        rows += [
            made(n, "A", j.LANGUAGE, "sent.name == in0.name", "result != 7"),
            made(n, "A", j.FREE, "sent[0]['name'] == (inputs[0]['name'] or '')"),
            made(n, "B", j.LANGUAGE, "result == 5"),
            made(n, "B", j.FREE, "out['result'] == 1", "out['result'] == 5"),
        ]
    return sets, rows


def test_a_report_worked_out_by_hand(hand):
    got = rep.report(*hand, groups={"primary": ("X",), "secondary": ("Y",)})
    x, y = got["primary"], got["secondary"]
    # each arm has its own rule, and each group its own sets
    assert [x["rule"][a]["defects"] for a in j.ARMS] == [2, 2]
    assert [y["rule"][a]["defects"] for a in j.ARMS] == [0, 2]
    assert (x["ceiling"], y["ceiling"]) == (2, 2)
    a, b = x["models"]["A"], x["models"]["B"]
    one = a[j.LANGUAGE]
    assert (one["defects"], one["functions"], one["contracts"]) == (3, 2, 1)
    assert one["caught"] == {"mean_over_functions": 1, "defects": 3}
    assert one["beyond"] == {"mean_over_functions": 0.5, "defects": 1}
    # `half` shows in a case that nothing breaks on; `lost` in one that returned nothing
    assert one["strictly"] == {"mean_over_functions": 0.75, "defects": 2}
    assert one["tool"] == {"defects": 2, "caught": 2, "beyond": 1}
    assert (one["refused"], one["repaired"]) == (1, 1)
    assert a["past_the_ceiling"] == ["X.result"] and b["past_the_ceiling"] == []
    # the free arm of A catches two in f and none in g
    assert a[j.FREE]["caught"]["mean_over_functions"] == 0.5
    assert a["free_less_language"] == -0.5
    # of B's two free checks one is false: half, and nothing unforgiven
    assert b[j.FREE]["false"] == 0.5 and b[j.FREE]["any_false"] == 1
    assert b[j.FREE]["caught"]["defects"] == 2 and b[j.FREE]["unforgiving"]["defects"] == 0
    assert (b[j.LANGUAGE]["false"], b[j.LANGUAGE]["caught"]["defects"]) == (1, 0)
    # in Y the language's statement of the name is false, and only where the name is absent
    late = y["models"]["A"][j.LANGUAGE]
    assert (late["false"], late["absent_only"], late["caught"]["defects"]) == (0.5, 1, 1)


def test_the_measured_groups_are_the_registered_ones():
    assert rep.GROUPS == {"primary": ("F1", "F2"), "secondary": ("TS", "B")}


def test_a_node_left_out_takes_what_only_it_shows(hand):
    sets, _ = hand
    views = sets["X"]
    views.subjects["W"].site = type("S", (), {"entry": "SendEmail"})()
    left = rep.without({"X": views}, rep.PILOT_LIKE)["X"]
    assert not left.subjects and not left.defects
    assert len(rep.without({"X": views}, ("Other",))["X"].defects) == 3


def test_a_missing_contract_stops_the_report():
    with pytest.raises(o.HarnessFault):
        outcomes(made(TRUE_L, TRUE_F)[1:])


def test_a_belief_moves_towards_what_was_seen_and_keeps_what_it_was():
    prior = {"mu": ("normal", 0.0, 1.0), "tau": ("halfnormal", 1.0)}
    low = rep.believed([(5.0, 0.0)] * 14, prior)["stated"]
    high = rep.believed([(5.0, 5.0)] * 14, prior)["stated"]
    assert low["before"] == high["before"]
    assert low["after"]["median"] < low["before"]["median"] < high["after"]["median"]


def test_two_priors_far_apart_on_little_data_are_said_to_be():
    far = {"mu": ("normal", 4.0, 0.3), "tau": ("halfnormal", 0.3)}
    assert not rep.believed([(1.0, 0.0)], far)["the_priors_agree"]
    near = {"mu": ("normal", -3.0, 1.0), "tau": ("halfnormal", 1.0)}
    assert rep.believed([(20.0, 0.0)] * 14, near)["the_priors_agree"]


# ── the forms of a free check ────────────────────────────────────────


@pytest.mark.parametrize(("body", "want"), [
    ("sorted(out) == out", "order"),
    ("sum(x['a'] for x in out) == 3", "arithmetic"),
    ("params['template'] in sent[0]['text']", "template or parameter"),
    ("len(calls) <= 1", "calls or their number"),
    ("inputs[0]['a'] in out['b']", "text inside text or list"),
    ("len(out['b']) <= 400", "a length"),
    ("out['variant'] < 'ok'", "a variant"),
    ("out['a'] == inputs[0]['a']", "equality"),
    ("bool(out['a'])", "other"),
])  # fmt: skip
def test_a_check_is_named_by_the_first_form_it_uses(body, want):
    assert rep.form(HEAD + body) == want


# ── the whole harness on stand-in writers ────────────────────────────

ODD = ("", "no", "```contract", "```python\n```", "```contract\n```", "\x00", "```python\nx\n```",
       "```contract\n" + "when out is urgent: " * 50 + "\n```", "```python\n" + HEAD + "1/0\n```",
       "```contract\ntotal == 99999999999999999999999999\n```",
       "```python\n" + HEAD + "sorted([1, 'a'])\n```",
       "```python\n" + HEAD + "[x for x in range(10**7)] and None\n```",
       "```python\n" + (HEAD + "True\n") * 2 + "```")  # fmt: skip


@pytest.mark.parametrize("arm", j.ARMS)
@pytest.mark.parametrize("reply", ODD)
def test_an_odd_reply_goes_through_the_whole_harness(tmp_path, arm, reply):
    asked, judged = Store(tmp_path / "a"), Store(tmp_path / "j")
    rows = []
    for key in pilot.NODES:
        job = run.Job("C", key, arm, MODEL, 1)
        asked.put(job.name, run.ask(job, backend=Says(reply)))
        run.judge_all(asked, judged, [job.name])
        rows.append({**asked.get(job.name), **judged.get(job.name)})
    got = rep.one(VIEWS, rows, dict.fromkeys((d.id for d in VIEWS["C"].silent()), False))
    assert got["caught"]["defects"] == 0


@pytest.mark.parametrize("name", [n for n in run.nodes.SETS if n != "C"])
def test_odd_replies_about_every_node_raise_nothing(name):
    """Every pilot and measured node, on its own behaviour where that is on this machine."""
    from poc import authoring_views as av

    seen = av.load(name).subjects if av._path(name).exists() else {}
    for s in run.nodes.subjects(name):
        s = seen.get(s.key, s)
        for arm in j.ARMS:
            for reply in ODD:
                if "10**7" in reply:
                    continue  # slow, and asked of the pilot nodes above
                for x in brief.write(s, arm, lambda _, r=reply: r).final.kept:
                    assert j.judge(s, [], x).verdict in (j.TRUE, j.FALSE, j.VACUOUS, j.UNUSABLE)


def test_the_ceiling_given_as_a_contract_reaches_the_ceiling():
    says = {k: "\n".join(a.source for a in j.ceiling(s)[: brief.MOST])
            for k, s in VIEWS["C"].subjects.items()}  # fmt: skip
    got = outcomes(made(says, TRUE_F))
    assert got[j.LANGUAGE]["false"] == 0 and not got["past_the_ceiling"]
    assert 0 < got[j.LANGUAGE]["caught"]["defects"] <= sum(d.covered for d in VIEWS["C"].silent())


def test_a_measured_node_is_not_asked_about_without_a_registered_run():
    key = run.nodes.subjects("F1")[0].key
    model = Says("")
    with pytest.raises(o.HarnessFault):
        run.ask(run.Job("F1", key, j.FREE, MODEL, 1), backend=model)
    assert not model.prompts
    assert all(x.set_name not in run.MEASURED for x in run.pilot_jobs())


def test_the_usage_ceiling_holds_from_one_contract_to_the_next(monkeypatch, tmp_path):
    made = []

    class CLI(Says):
        def __init__(self, model, windows):
            super().__init__("")
            self.windows, self.usage = windows, []
            made.append(windows)

        def generate(self, request):
            if self.windows.get("seven_day", 0) >= 0.9:
                raise UsageLimitReached("over")
            self.windows["seven_day"] = 0.95
            return type("R", (), {"text": "```contract\n```"})()

    monkeypatch.setattr(run, "ClaudeCLIBackend", CLI)
    monkeypatch.setattr(run, "AT_ONCE", 1)
    jobs = [run.Job("C", "RouteTicket", j.LANGUAGE, MODEL, r) for r in range(1, 5)]
    assert run.ask_all(jobs, Store(tmp_path)) == 3  # one written, and the rest left
    assert all(w is made[0] for w in made)


def test_another_model_answering_stops_the_run(monkeypatch, tmp_path):
    asked = []

    class CLI(Says):
        def __init__(self, model, windows):
            super().__init__("```contract\n```")
            self.usage = [{"model": "another"}]
            asked.append(model)

    monkeypatch.setattr(run, "ClaudeCLIBackend", CLI)
    monkeypatch.setattr(run, "AT_ONCE", 1)
    jobs = [run.Job("C", "RouteTicket", j.LANGUAGE, MODEL, r) for r in range(1, 40)]
    with pytest.raises(o.HarnessFault, match="another"):
        run.ask_all(jobs, Store(tmp_path))
    assert len(asked) < 39  # the calls not yet made are called off


def test_a_run_that_refuses_calls_no_model():
    class Moved:
        def before_trial(self):
            raise o.HarnessFault("the tree differs")

    key = run.nodes.subjects("F1")[0].key
    model = Says("")
    with pytest.raises(o.HarnessFault, match="differs"):
        run.ask(run.Job("F1", key, j.FREE, MODEL, 1), Moved(), backend=model)
    assert not model.prompts


def test_the_examples_in_the_prompt_are_split_as_two_checks():
    assert len(split(HEAD + "True\n\n" + HEAD.replace("def c", "def d") + "True")) == 2
