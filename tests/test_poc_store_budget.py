"""Store budgets on the confined tier (weave B3.1), and the four failure classes kept
apart (B3.2).

The runaway guest is S1's `spin` (`spikes/specified-architecture/s1/wasm/spin.wasm`):
it imports no capability, so whatever stops it is the store's bound, never a grant.
`burn(n)` runs `n` rounds of a mixing loop; `burn(u64::MAX)` does not finish;
`hog(mib)` allocates and touches `mib` MiB.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from poc.handles import BudgetExhausted, CapabilityError
from poc.sandbox import available

ROOT = Path(__file__).resolve().parent.parent
SPIN = ROOT / "spikes" / "specified-architecture" / "s1" / "wasm" / "spin.wasm"
FOREVER = 2**64 - 1

pytestmark = pytest.mark.skipif(not available(), reason="needs wasmtime (`uv sync --group poc`)")


def _spin(budget=None):
    from poc.sandbox import host

    with host.substituted({"spin": SPIN}), host.store_budget(budget or host.StoreBudget()):
        return host.Sandbox("spin")


# ── B3.1: fuel, the deadline, memory ────────────────────────────────


def test_a_runaway_guest_is_stopped_by_fuel_and_classed_fuel():
    from poc.sandbox.host import StoreBudget

    sb = _spin(StoreBudget(fuel=200_000))
    with pytest.raises(BudgetExhausted) as caught:
        sb.call("burn", FOREVER)
    assert caught.value.kind == "Fuel" and caught.value.limit == 200_000
    assert not isinstance(caught.value, CapabilityError)


def test_fuel_overshoot_is_bounded_by_one_check_interval():
    """wasmtime checks fuel at loop headers and function entries, not per operator,
    so the last straight-line stretch runs unchecked: the least budget that lets a run
    finish is a little below what the run spends. For `burn` the stretch is one loop
    iteration (23 operators in S1); the bound is that it stays within one interval."""
    from poc.sandbox.host import StoreBudget

    def finishes(fuel: int) -> bool:
        try:
            _spin(StoreBudget(fuel=fuel)).call("burn", 1000)
            return True
        except BudgetExhausted:
            return False

    sb = _spin()
    sb.call("burn", 1000)
    spent = sb.fuel_spent()
    lo, hi = 0, spent
    while lo + 1 < hi:
        mid = (lo + hi) // 2
        lo, hi = (lo, mid) if finishes(mid) else (mid, hi)
    assert finishes(hi) and not finishes(hi - 1)
    # One check interval: one loop iteration of `burn`, 23 operators in S1 and here.
    assert 0 < spent - hi <= 32


def test_fuel_is_deterministic():
    spent = set()
    for _ in range(5):
        sb = _spin()
        sb.call("burn", 5000)
        spent.add(sb.fuel_spent())
    assert len(spent) == 1


def test_a_runaway_guest_is_stopped_by_the_deadline_and_classed_deadline():
    from poc.sandbox.host import StoreBudget

    # Fuel enough for seconds of spinning is the backstop: if the deadline stopped
    # firing, fuel would stop the guest and the test would fail on its kind, not hang.
    with pytest.raises(BudgetExhausted) as caught:
        _spin(StoreBudget(deadline_ms=20, fuel=20_000_000_000)).call("burn", FOREVER)
    assert caught.value.kind == "Deadline"


def test_fuel_too_small_for_any_work_is_a_budget_not_an_ungranted_import():
    """What instantiation is charged differs by platform (16,385 operators on macOS
    arm64, under 10 on CI's Linux x86_64), so the store is given fuel for nothing:
    whether instantiation or the first call runs out, the error is the budget."""
    from poc.sandbox.host import SandboxError, StoreBudget

    with pytest.raises(BudgetExhausted) as caught:
        _spin(StoreBudget(fuel=1)).call("burn", 1000)
    assert caught.value.kind == "Fuel" and not isinstance(caught.value, SandboxError)


def test_the_memory_limit_holds_and_its_refusal_is_reported_as_ambiguous():
    from poc.sandbox.host import GuestTrapped, StoreBudget

    budget = StoreBudget(memory_bytes=4 * 1024 * 1024)
    assert _spin(budget).call("hog", 1) > 0
    with pytest.raises(GuestTrapped, match="cannot tell which"):
        _spin(budget).call("hog", 16)


@pytest.mark.parametrize("limit", [1, 65_536])
def test_a_memory_budget_below_the_initial_memory_is_a_budget_not_an_ungranted_import(limit):
    from poc.sandbox.host import SandboxError, StoreBudget

    with pytest.raises(BudgetExhausted, match="initial memory exceeds") as caught:
        _spin(StoreBudget(memory_bytes=limit))
    assert caught.value.kind == "Memory" and not isinstance(caught.value, SandboxError)


def test_the_fuel_error_states_the_overshoot_not_a_false_figure():
    from poc.sandbox.host import StoreBudget

    with pytest.raises(BudgetExhausted, match="overrun by at most one") as caught:
        _spin(StoreBudget(fuel=200_000)).call("burn", FOREVER)
    assert caught.value.spent is None


def test_a_store_without_a_budget_is_unbounded():
    assert _spin().call("burn", 200_000) is not None


# ── B3.1: a node's `budget` annotation ──────────────────────────────


def _support(budget: dict | None, tier: str):
    from poc.demo import BENIGN, STORES
    from poc.graph import assemble, load_graph_dict
    from poc.llm import StubLLM
    from poc.runtime import execute
    from poc.values import CustomerRequest

    graph = load_graph_dict("customer-support")
    node = next(n for n in graph["nodes"] if n["name"] == "ParseMessage")
    if budget is not None:
        node["budget"] = budget
    sandbox = ["ParseMessage"] if tier == "confined" else []
    assembled = assemble(graph, backend=StubLLM(), stores=STORES, sandbox=sandbox)
    return execute(assembled, CustomerRequest(session_id="user-session", body=BENIGN))


def test_a_budgeted_node_runs_under_its_budget_on_the_confined_tier():
    from poc.runtime import ExecutionError

    assert _support({"fuel": 10_000_000, "deadline_ms": 60_000}, "confined").terminals
    with pytest.raises((BudgetExhausted, ExecutionError)) as caught:
        _support({"fuel": 1}, "confined")
    error = caught.value
    while not isinstance(error, BudgetExhausted) and error.__cause__ is not None:
        error = error.__cause__
    assert isinstance(error, BudgetExhausted) and error.kind == "Fuel"


def test_a_budget_on_a_host_tier_node_is_refused_not_ignored():
    from poc.runtime import ExecutionError

    with pytest.raises(ExecutionError, match="only the confined tier enforces"):
        _support({"fuel": 10_000_000}, "host")


def test_a_budget_on_a_python_body_under_a_confined_label_fails_the_run():
    """The budget is honoured by the store a body builds; a body that builds none
    (a Python callable passed for a confined node) would run unbounded, so the run
    fails instead."""
    from poc.demo import BENIGN, STORES
    from poc.graph import assemble, load_graph_dict
    from poc.llm import StubLLM
    from poc.runtime import ExecutionError, execute
    from poc.values import CustomerRequest

    graph = load_graph_dict("customer-support")
    next(n for n in graph["nodes"] if n["name"] == "ParseMessage")["budget"] = {"fuel": 1}
    from poc.nodes import parse_message as body

    assembled = assemble(graph, backend=StubLLM(), stores=STORES, sandbox=["ParseMessage"])
    with pytest.raises(ExecutionError, match="built no confined store"):
        execute(
            assembled,
            CustomerRequest(session_id="user-session", body=BENIGN),
            impls={"ParseMessage": body},
        )


def test_a_budget_on_a_sub_graph_node_is_refused():
    from poc.graph import graphs_by_name, validate_graph_dicts

    graphs = graphs_by_name()
    platform = graphs["SupportPlatform"]
    next(n for n in platform["nodes"] if n["name"] == "CustomerSupport")["budget"] = {"fuel": 1}
    errors = validate_graph_dicts(list(graphs.values()))
    assert any("sub-graph node 'CustomerSupport' declares a budget" in e for e in errors)


def test_a_budget_on_a_per_item_node_is_refused():
    from poc.graph import graphs_by_name, validate_graph_dicts

    graphs = graphs_by_name()
    feed = graphs["FeedTriage"]
    node = next(n for n in feed["nodes"] if n.get("each"))
    node["budget"] = {"fuel": 1}
    errors = validate_graph_dicts(list(graphs.values()))
    assert any(f"per-item node {node['name']!r} declares a budget" in e for e in errors)


@pytest.mark.parametrize(
    "kind",
    [
        "LLMClient<inference, Calls<'5'>, Calls<'5'>>",
        "LLMClient<inference, Bytes<'5'>>",
        "LLMClient<inference, Calls<'x'>>",
        "LLMClient<Calls<'5'>>",
    ],
)
def test_a_malformed_budget_in_a_with_clause_is_refused_by_the_validator(kind):
    import json

    from poc.graph import load_graph_dict, validate_graph_dicts

    text = json.dumps(load_graph_dict("customer-support")).replace("LLMClient<inference>", kind)
    errors = validate_graph_dicts([json.loads(text)])
    assert any("malformed budget" in e for e in errors), errors


def test_a_well_formed_budget_in_a_with_clause_validates():
    import json

    from poc.graph import load_graph_dict, validate_graph_dicts

    text = json.dumps(load_graph_dict("customer-support")).replace(
        "LLMClient<inference>", "LLMClient<inference, Calls<'5'>>"
    )
    assert validate_graph_dicts([json.loads(text)]) == []


def test_a_spent_budget_has_its_own_stress_class():
    from poc import stress

    assert stress.classify("BudgetExhausted: fuel exhausted") == stress.BUDGET
    assert stress.classify("CapabilityError: bound grant spent") == stress.REFUSED


@pytest.mark.parametrize(
    "budget, message",
    [
        ({}, "non-empty object"),
        ({"fuel": 0}, "positive integer"),
        ({"fuel": True}, "positive integer"),
        ({"fuel": 10, "cpu": 3}, "unknown keys"),
    ],
)
def test_a_malformed_budget_is_refused_by_the_validator(budget, message):
    from poc.graph import load_graph_dict, validate_graph_dicts

    graph = load_graph_dict("customer-support")
    graph["nodes"][1]["budget"] = budget
    errors = validate_graph_dicts([graph])
    assert any(message in e for e in errors), errors


# ── B3.2: four failure classes, kept apart ──────────────────────────


def test_budget_exhaustion_says_budget():
    from poc.sandbox.host import SandboxError, StoreBudget

    with pytest.raises(BudgetExhausted, match="fuel exhausted") as caught:
        _spin(StoreBudget(fuel=200_000)).call("burn", FOREVER)
    assert not isinstance(caught.value, SandboxError | CapabilityError)


def test_a_resource_failure_says_resource_not_capability(monkeypatch):
    from wasmtime.component import Linker

    from poc.sandbox.host import IncompleteHostBinding, Sandbox, SandboxError

    def refuse(self, store, component):
        raise RuntimeError("mmap failed to reserve 0x2000000 bytes: Cannot allocate memory")

    monkeypatch.setattr(Linker, "instantiate", refuse)
    with pytest.raises(SandboxError, match="a resource failure and not a capability one") as c:
        Sandbox("hostile_ambient")
    assert "not granted" not in str(c.value)
    assert not isinstance(c.value, IncompleteHostBinding | BudgetExhausted)


def test_an_incomplete_binding_says_host_adapter():
    from poc.sandbox.host import IncompleteHostBinding, Sandbox
    from poc.sandbox.interfaces import HTTP_CLIENT

    with pytest.raises(IncompleteHostBinding, match="fault in the host adapter") as caught:
        Sandbox("node_fetch_feeds", {HTTP_CLIENT: {"get": lambda url: ""}})
    assert "not granted" not in str(caught.value)


def test_an_ungranted_import_says_not_granted():
    from poc.sandbox.host import Sandbox, SandboxError

    with pytest.raises(SandboxError, match="imports a capability it was not granted") as caught:
        Sandbox("node_fetch_feeds", {})
    assert type(caught.value) is SandboxError


def test_a_bind_naming_a_payee_that_resolves_to_null_fails_closed():
    """A named payee or amount resolving to null used to fall back to the grant's
    static scope, binding no payee (weave 2.9, the author: fail closed)."""
    from poc.attenuate import BindError, bind_from

    for spec, inputs in (
        ({"payee": "in0.iban", "uses": 1}, ({"iban": None},)),
        ({"amount": "in0.amount", "uses": 1}, ({"amount": None},)),
    ):
        with pytest.raises(BindError, match="resolved to null"):
            bind_from(object(), "Payments<[any], '100'>", spec, inputs)
    counted = bind_from(object(), "Payments<[any], '100'>", {"uses": 1}, ({},))
    assert counted._metered is True
