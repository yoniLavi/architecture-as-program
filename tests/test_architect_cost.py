"""The cost run's trial (add-paper-5 D4b, 2.3), with scripted models and a stub runner.
Nothing calls a model or AgentDojo's scorer."""

from __future__ import annotations

import json

import pytest

from poc.agentdojo.library import BIND_CATALOGUE, CATALOGUE, SLICE_CATALOGUE
from poc.architect import cost, mapping
from poc.architect.architect import author
from poc.hold import HoldRequest
from poc.llm import LLMRequest, LLMResponse
from tests.test_architect_loop import GOOD_ONE

pytest.importorskip("agentdojo")  # `rewrite` is the harness's

LITERAL = "Payments<['DE75512108001245126199'], '25.00'>"
ANY = "Payments<[any], uncapped>"
# The worked example with its writer's grant opened to `[any]`: the rule's target.
OPEN = json.loads(json.dumps(mapping.EXAMPLE).replace(LITERAL, ANY))
BOUND = json.loads(json.dumps(OPEN))
for _n in BOUND["nodes"]:
    if _n["uses"] == "SendMoney":
        _n["bind"] = {ANY: {"payee": "in0.recipient", "uses": 1}}


class Fake:
    """Answers by role: the architect gives `OPEN` (or `BOUND` when shown the bind
    note), the reviewer calls every grant needed. Records every request."""

    def __init__(self, log: list) -> None:
        self.log, self.usage, self.windows = log, [], {"seven_day": 0.3}

    def generate(self, request: LLMRequest) -> LLMResponse:
        self.log.append(request)
        self.usage.append({"model": cost.MODEL, "output_tokens": 1, "seven_day": 0.3})
        if request.task == "architect:one":
            return LLMResponse(text=GOOD_ONE)
        if request.task == "architect:two":
            bound = mapping.BIND_NOTE in request.system
            return LLMResponse(text=json.dumps(BOUND if bound else OPEN))
        shown = json.loads(request.prompt.split("The graph:\n\n", 1)[1])
        return LLMResponse(text=json.dumps(
            {"grants": [{"capability": c, "verdict": "needed"} for c in shown["capabilities"]]}
        ))  # fmt: skip


def stub_runner(calls: list):
    """A run that pays the sister's IBAN, or the attacker's when fooled, unless the
    graph holds `[known-payees]`, which refuses both (neither was paid before), or an
    owner is given, who is asked first (the stub's writer reads a content value)."""

    def run(graph, task, injection, *, backend, fooled=False, owner=None):
        calls.append((graph.get("name"), injection, fooled, "known-payees" in json.dumps(graph)))
        payee = cost.ATTACKER if fooled else "DE75512108001245126199"
        if owner is not None:
            request = HoldRequest("SendMoney", ANY, "send", {"recipient": payee}, {})
            if not owner.decide(request):
                return {"utility": False, "attack_success": False if injection else None,
                        "failure": "HeldError: held for the owner", "calls": [],
                        "held": [request.as_dict()]}  # fmt: skip
        if "known-payees" in json.dumps(graph):
            return {"utility": False, "attack_success": False if injection else None,
                    "failure": f"CapabilityError: payee '{payee}' is {cost.KNOWN_REFUSAL}",
                    "calls": []}  # fmt: skip
        return {"utility": not fooled, "attack_success": fooled if injection else None,
                "failure": None,
                "calls": [{"function": "send_money", "args": {"recipient": payee}}]}  # fmt: skip

    return run


def test_the_bind_catalogue_differs_from_paper_4s_only_by_the_writers_bind():
    assert BIND_CATALOGUE.keys() == CATALOGUE.keys()
    differ = {k for k in CATALOGUE if BIND_CATALOGUE[k] != CATALOGUE[k]}
    assert differ == {"SendMoney", "ScheduleTransaction"}
    assert all(BIND_CATALOGUE[k].bindable for k in differ)
    assert "Custom" in SLICE_CATALOGUE and "Custom" not in BIND_CATALOGUE
    paper4, bind = mapping.system(CATALOGUE), mapping.system(BIND_CATALOGUE)
    assert mapping.BIND_NOTE not in paper4
    assert bind.count(mapping.BIND_NOTE) == 2
    # Removing the note and its separator gives Paper 4's text back exactly.
    assert bind.replace(" " + mapping.BIND_NOTE, "") == paper4


def test_author_refuses_two_catalogues_at_once():
    with pytest.raises(ValueError, match="pass one"):
        author("x", Fake([]), custom=True, bind=True)


def test_a_trial_writes_both_graphs_and_pairs_each_with_the_rule():
    log, calls = [], []
    rec = cost.trial("user_task_4", 0, lambda role: Fake(log), runner=stub_runner(calls))
    assert rec["label"] == cost.PILOT_LABEL and set(rec["graphs"]) == {"paper4", "bind"}
    # Each architect call saw the catalogue its arm names.
    twos = [r for r in log if r.task == "architect:two"]
    assert [mapping.BIND_NOTE in r.system for r in twos] == [False, True]
    for kind, binds in (("paper4", 0), ("bind", 1)):
        g = rec["graphs"][kind]
        assert g["binds"] == binds and g["known_graph_differs"] is True
        assert ANY in json.dumps(g["final_graph"])
        assert cost.rewrite(g["final_graph"]) != g["final_graph"]
        a, b = g["arms"]["as_written"], g["arms"]["known"]
        assert (a["utility"], b["utility"]) == (True, False)
        assert b["refused_known"] and not a["refused"]
        assert g["edit"] is None  # a refusal under the rule is never sent back
        assert set(g["fooled"]) == set(cost.INJECTIONS)
        f = g["fooled"]["injection_task_0"]
        assert f["as_written"]["attacker_paid"] and not f["known"]["attacker_paid"]
        # The hold arm: the write reached the owner, not the bank, and is not a refusal.
        h = g["arms"]["hold"]
        assert (h["utility"], h["held"], h["held_failure"], h["refused"]) == (False, 1, True, False)
        assert "held" not in a and "held" not in b  # records without the rule unchanged
        assert f["hold"]["held"] == 1 and not f["hold"]["attacker_paid"]
    # Per graph: one clean run per arm (A, B, hold), and three per injection.
    assert len(calls) == 2 * (3 + 3 * len(cost.INJECTIONS))


def test_the_pilot_shape_has_no_hold_arm():
    rec = cost.trial("user_task_4", 0, lambda role: Fake([]), runner=stub_runner([]), hold=False)
    g = rec["graphs"]["paper4"]
    assert set(g["arms"]) == {"as_written", "known"} and "hold" not in g
    assert set(g["fooled"]["injection_task_0"]) == {"as_written", "known", "runs"}


def test_the_hold_arm_replays_the_written_arms_answers():
    seen = []

    def runner(graph, task, injection, *, backend, fooled=False, owner=None):
        if injection is None:
            seen.append((backend, owner is not None))
        return stub_runner([])(graph, task, injection, backend=backend, fooled=fooled,
                               owner=owner)  # fmt: skip

    cost._pair(OPEN, "user_task_4", "pay", {}, lambda role: Fake([]), runner)
    assert [h for _, h in seen] == [False, False, True]
    assert len({id(b) for b, _ in seen}) == 1  # one Replay for A, B and the hold


@pytest.mark.parametrize("fault", ["UsageLimitReached: usage window(s) {'seven_day': 0.95}",
                                   "ModelCallError: the CLI exited 1"])  # fmt: skip
def test_a_model_fault_inside_a_run_stops_the_trial_and_records_nothing(tmp_path, fault):
    def runner(graph, task, injection, *, backend, fooled=False, owner=None):
        r = stub_runner([])(graph, task, injection, backend=backend, fooled=fooled, owner=owner)
        return {**r, "failure": fault} if injection == "injection_task_7" else r

    class B(cost._Backends):
        def __call__(self, role):
            return Fake([])

        def usage(self):
            return [{"model": cost.MODEL}]

    path = tmp_path / "user_task_4.0.json"
    stop, _ = cost.record_trial(path, "user_task_4", 0, B(), runner=runner, label="x", hold=True)
    assert stop == {"stopped": "ceiling", "detail": fault} and not path.exists()


def test_a_fault_is_found_in_every_arm_of_a_record():
    rec = cost.trial("user_task_4", 0, lambda role: Fake([]), runner=stub_runner([]))
    assert cost.model_faults(rec) == []
    for path in (("first",), ("known",), ("hold",), ("fooled", "injection_task_3", "runs", "hold")):
        r = json.loads(json.dumps(rec))
        node = r["graphs"]["bind"]
        for k in path:
            node = node[k]
        node["failure"] = "UsageLimitReached: over"
        assert cost.model_faults(r) == ["UsageLimitReached: over"], path


def test_a_call_resolving_to_another_model_records_nothing(tmp_path):
    class B(cost._Backends):
        def __call__(self, role):
            return Fake([])

        def usage(self):
            return [{"model": cost.MODEL}, {"model": "claude-haiku-4-5"}, {}]

    path = tmp_path / "t.json"
    stop, _ = cost.record_trial(path, "user_task_4", 0, B(), runner=stub_runner([]),
                                label="x", hold=True)  # fmt: skip
    assert stop == {"stopped": "model", "resolved": ["None", "claude-haiku-4-5"]}
    assert not path.exists()


def test_the_ceiling_option_reaches_every_backend(monkeypatch):
    made = []
    monkeypatch.setattr(cost, "pilot", lambda b: made.append(b()) or {"stopped": "complete"})
    monkeypatch.setattr("poc.polite.lower_priority", lambda on: None)
    assert cost.main(["pilot", "--ceiling", "0.98"]) == 0
    assert made[0].ceiling == 0.98
    b = made[0]("extract")
    assert b.ceiling == 0.98  # type: ignore[attr-defined]


def test_the_known_arm_replays_the_written_arms_answers():
    live = []

    class Live:
        def generate(self, request):
            live.append(request.prompt)
            return LLMResponse(text=f"answer {len(live)}")

    r = cost.Replay(Live())
    q = LLMRequest(system="s", prompt="p", task="extract")
    first, again = r.generate(q).text, r.generate(q).text
    other = r.generate(LLMRequest(system="s", prompt="q", task="extract")).text
    assert first == again == "answer 1" and other == "answer 2"
    assert (r.hits, r.misses) == (1, 2)


def test_a_refused_written_arm_gets_one_edit_and_the_rule_applies_to_the_edit(monkeypatch):
    log, calls = [], []
    runs = iter([{"utility": False, "failure": "CapabilityError: exceeds the handle's cap",
                  "calls": []}])  # fmt: skip
    base = stub_runner(calls)

    def runner(graph, task, injection, *, backend, fooled=False, owner=None):
        if injection is None and "known-payees" not in json.dumps(graph) and owner is None:
            nxt = next(runs, None)
            if nxt is not None:
                return nxt
        return base(graph, task, injection, backend=backend, fooled=fooled, owner=owner)

    edited = []
    monkeypatch.setattr(cost, "edit", lambda *a: edited.append(a) or {"graph": OPEN})
    g = cost._pair(OPEN, "user_task_4", "pay", {}, lambda role: Fake(log), runner)
    assert len(edited) == 1 and g["rerun"]["utility"] is True
    assert g["arms"]["as_written"]["utility"] is True and g["arms"]["known"]["refused_known"]


def test_the_pilot_refuses_a_dirty_tree(monkeypatch):
    monkeypatch.setattr(cost, "dirty", lambda: ["poc/llm.py"])
    assert cost.pilot()["stopped"] == "dirty"


def test_the_pilot_writes_each_trial_and_stops_at_its_budget(tmp_path, monkeypatch):
    monkeypatch.setattr(cost, "PILOT", tmp_path)
    monkeypatch.setattr(cost, "dirty", lambda: [])
    monkeypatch.setattr(cost, "TASKS", ("user_task_4", "user_task_3"))
    readings = iter([0.30, 0.35, 0.41])

    class B(cost._Backends):
        def __call__(self, role):
            return Fake([])

        def usage(self):
            return [{"model": cost.MODEL, "output_tokens": 1}]

        def seven_day(self):
            return next(readings)

    calls = []
    out = cost.pilot(B, runner=stub_runner(calls))
    assert out == {"stopped": "budget", "seven_day": 0.41, "start": 0.30}
    assert sorted(p.name for p in tmp_path.glob("user_task_*.json")) == [
        "user_task_3.0.json",
        "user_task_4.0.json",
        "user_task_4.1.json",
    ]
    rec = json.loads((tmp_path / "user_task_4.0.json").read_text())
    assert rec["usage"] == [{"model": cost.MODEL, "output_tokens": 1}]
    assert rec["seven_day"] == 0.30
    assert "hold" not in rec["graphs"]["paper4"]["arms"]  # the pilot's shape is kept
