"""A default that goes on when a node's fuel or time is spent (say-which-code-to-read, task 2.3;
design D7). Each scenario of the budget requirement, on `ModerateContent`: out of time, the
message goes to a person."""

from __future__ import annotations

import copy
import threading
import time

import pytest

from poc.contracts import ContractViolation
from poc.demo import BENIGN, STORES
from poc.graph import AssemblyError, assemble, load_graph_dict, validate_graph_dicts
from poc.handles import BudgetExhausted
from poc.llm import StubLLM
from poc.runtime import ExecutionError, execute
from poc.sandbox import available
from poc.values import CustomerRequest, DeliveryConfirmation
from tests.test_poc_store_budget import FOREVER, SPIN

pytestmark = pytest.mark.skipif(not available(), reason="needs wasmtime (`uv sync --group poc`)")

LATE = {"variant": "escalation", "output": ["out.reason == 'No decision in time.'"]}
FUEL, TIME = {"fuel": 1}, {"deadline_ms": 150}
SENT = {"output": ["out.session_id == 'none'", "out.delivered == false"]}


def burn(rounds: int = FOREVER) -> None:
    """Work in a store that has the running node's budget."""
    from poc.sandbox import host

    with host.substituted({"spin": SPIN}):
        host.Sandbox("spin").call("burn", rounds)


class _Silent(StubLLM):
    """A model that never answers a question of one kind."""

    def generate(self, request):
        if request.task == "moderate":
            threading.Event().wait(20)
        return super().generate(request)


class _Ran:
    def __init__(self, node="ModerateContent", budget=FUEL, default=LATE, *, model=None,
                 impl=None, tier="confined", **graph):  # fmt: skip
        g = {**load_graph_dict("customer-support"), **graph}
        n = next(n for n in g["nodes"] if n["name"] == node)
        n |= {k: v for k, v in (("budget", budget), ("default", default)) if v is not None}
        made = assemble(g, backend=model or StubLLM(), stores=STORES,
                        sandbox=[node] if tier == "confined" else [])  # fmt: skip
        self.handles, self.error, self.done = made.handles, None, None
        try:
            self.done = execute(made, CustomerRequest("user-session", BENIGN),
                                impls={node: impl} if impl else None)  # fmt: skip
        except Exception as e:
            self.error = e

    @property
    def events(self) -> list[str]:
        return self.handles["EventEmitter<'support-queue'>"].emitted

    @property
    def replies(self) -> list[str]:
        return self.handles["ResponseChannel<user-session>"].sent

    def entry(self, node="ModerateContent"):
        return next(n for n in self.done.trace.nodes if n.node == node)


def test_a_node_out_of_fuel_gives_its_default_and_the_trace_says_so():
    ran = _Ran()
    assert ran.error is None and list(ran.done.terminals) == ["EscalateToHuman"]
    [event] = ran.events
    assert event.endswith(": No decision in time.") and ran.replies == []
    assert ran.entry().default == "Fuel" and ran.entry().to_dict()["default"] == "Fuel"
    assert "default" not in ran.entry("EscalateToHuman").to_dict()


def test_a_node_in_time_does_not():
    ran = _Ran(budget={"fuel": 100_000_000, "deadline_ms": 60_000})
    assert ran.error is None and list(ran.done.terminals) == ["SendReply"]
    assert ran.entry().default is None


def test_a_model_that_never_answers_is_waited_for_no_longer_than_the_node_has():
    began = time.monotonic()
    ran = _Ran(budget=TIME, model=_Silent())
    assert ran.error is None and time.monotonic() - began < 10
    assert ran.entry().default == "Deadline" and len(ran.events) == 1


def test_with_no_default_the_run_stops():
    for budget, model in ((FUEL, None), (TIME, _Silent())):
        assert isinstance(_Ran(budget=budget, default=None, model=model).error, BudgetExhausted)


def test_a_default_that_leaves_a_promise_unkept_stops_the_run():
    """`SendReply` must send once. Out of fuel before it has, it cannot say it did."""
    ran = _Ran("SendReply", FUEL, SENT)
    assert isinstance(ran.error, ContractViolation) and ran.replies == []


def test_a_default_after_the_promise_was_kept_goes_on():
    def body(answer, channel):
        channel.send(answer.text)
        burn()

    ran = _Ran("SendReply", {"fuel": 200_000}, SENT, impl=body)
    assert ran.error is None and len(ran.replies) == 1
    assert ran.done.terminals["SendReply"] == DeliveryConfirmation("none", False)


@pytest.mark.parametrize("fault", ["crash", "memory", "promise"])
def test_a_fault_is_not_a_timeout(fault):
    def body(query, model):
        burn(1)
        if fault == "memory":
            raise BudgetExhausted("too much", kind="Memory")
        if fault == "promise":
            raise ContractViolation(node="N", kind="ensures", predicate="p", blame="b")
        raise RuntimeError("crashed")

    ran = _Ran(impl=body, budget={"fuel": 1_000_000})
    assert ran.error is not None and ran.events == []


def test_a_call_after_the_limit_does_not_leave(tmp_path):
    """The guest comes back late from one call and makes the next with no loop between, which is
    where the engine would have asked the time."""
    from poc.sandbox import host

    (tmp_path / "late.wasm").write_text("""(component
      (import "t:t/i" (instance $i (export "slow" (func)) (export "act" (func))))
      (core func $s (canon lower (func $i "slow")))
      (core func $a (canon lower (func $i "act")))
      (core module $m (import "i" "slow" (func $s)) (import "i" "act" (func $a))
        (func (export "run") call $s call $a))
      (core instance $c (instantiate $m (with "i" (instance
        (export "slow" (func $s)) (export "act" (func $a))))))
      (func (export "run") (canon lift (core func $c "run"))))""")

    def acts(slow: float) -> list[str]:
        acted: list[str] = []
        links = {"t:t/i": {"slow": lambda: time.sleep(slow), "act": lambda: acted.append("x")}}
        budget = host.StoreBudget(deadline_ms=200)
        with host.substituted({"late": tmp_path / "late.wasm"}), host.store_budget(budget):
            try:
                host.Sandbox("late", links).call("run")
            except BudgetExhausted as e:
                assert e.kind == "Deadline"
        return acted

    assert acts(0.0) == ["x"] and acts(0.4) == []


@pytest.mark.parametrize(
    "default, budget, says",
    [
        ({"variant": "escalation", "output": []}, FUEL, "does not say what out.reason is"),
        ({"variant": "gone", "output": []}, FUEL, "names the variant"),
        ({**LATE, "output": ["len(out.reason) <= 4"]}, FUEL, "does not say what a field is"),
        ({**LATE, "output": ["out.reason == 7"]}, FUEL, "out.reason"),
        (LATE, None, "no limit on fuel or time"),
        (LATE, {"memory_bytes": 10_000_000}, "no limit on fuel or time"),
    ],
)
def test_a_default_that_leaves_something_open_is_refused_before_the_run(default, budget, says):
    with pytest.raises(AssemblyError, match=says):
        _Ran(budget=budget, default=default)


def test_a_default_that_breaks_the_nodes_own_promise_whatever_the_input_is_refused():
    graph = copy.deepcopy(load_graph_dict("customer-support"))
    node = next(n for n in graph["nodes"] if n["name"] == "ModerateContent")
    node["ensures"].append("when out is escalation: len(out.reason) <= 5")
    with pytest.raises(AssemblyError, match="breaks the node's own promise"):
        _Ran(nodes=graph["nodes"])


def test_a_default_may_not_drop_the_mark_of_distrust():
    """`ParseMessage` is licensed to raise trust by its code, and not by handing the text on."""
    said = ["out.intent == 'unknown'", "len(out.entities) == 0"]
    assert _Ran("ParseMessage", default={"output": [*said, "out.question == ''"]}).error is None
    with pytest.raises(AssemblyError, match="mark of distrust"):
        _Ran("ParseMessage", default={"output": [*said, "out.question == in0.value.text"]})


def test_a_default_on_a_host_tier_node_is_refused():
    assert isinstance(_Ran(tier="host").error, ExecutionError)


def test_under_remaining_types_the_runtime_still_makes_the_call():
    """Its message to a person leaves, with the ticket that the default gives."""
    from tests import test_poc_remaining as r

    late = {"output": ["out.ticket_id == 'NO-TICKET'"]}
    graph = r._graph("Ticket", r.TICKET, (r.QUEUE,), budget={"fuel": 200_000}, default=late)
    ran = r._Ran(graph, lambda note: burn())
    assert ran.error is None and r._events(ran) == ["NO-TICKET: help"]


def test_a_default_on_a_node_that_is_a_graph_is_refused():
    parent = copy.deepcopy(load_graph_dict("support-platform"))
    node = next(n for n in parent["nodes"] if n["name"] == "CustomerSupport")
    child = load_graph_dict("customer-support")
    node["default"] = LATE
    assert "is on a node that is a graph" in " ".join(validate_graph_dicts([parent, child]))
    node["budget"] = FUEL  # which such a node may not have either
    assert validate_graph_dicts([parent, child])
