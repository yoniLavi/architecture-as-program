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
    iteration (23 operators in S1); the bound is that it stays within 64."""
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
    assert 0 < spent - hi <= 64


def test_fuel_is_deterministic():
    spent = set()
    for _ in range(5):
        sb = _spin()
        sb.call("burn", 5000)
        spent.add(sb.fuel_spent())
    assert len(spent) == 1


def test_a_runaway_guest_is_stopped_by_the_deadline_and_classed_deadline():
    from poc.sandbox.host import StoreBudget

    with pytest.raises(BudgetExhausted) as caught:
        _spin(StoreBudget(deadline_ms=20)).call("burn", FOREVER)
    assert caught.value.kind == "Deadline"


def test_fuel_too_small_to_instantiate_is_a_budget_not_an_ungranted_import():
    from poc.sandbox.host import StoreBudget

    with pytest.raises(BudgetExhausted) as caught:
        _spin(StoreBudget(fuel=10))
    assert caught.value.kind == "Fuel"


def test_the_memory_limit_holds_and_its_refusal_is_reported_as_ambiguous():
    from poc.sandbox.host import GuestTrapped, StoreBudget

    budget = StoreBudget(memory_bytes=4 * 1024 * 1024)
    assert _spin(budget).call("hog", 1) > 0
    with pytest.raises(GuestTrapped, match="cannot tell which"):
        _spin(budget).call("hog", 16)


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
        _support({"fuel": 20_000}, "confined")
    error = caught.value
    while not isinstance(error, BudgetExhausted) and error.__cause__ is not None:
        error = error.__cause__
    assert isinstance(error, BudgetExhausted) and error.kind == "Fuel"


def test_a_budget_on_a_host_tier_node_is_refused_not_ignored():
    from poc.runtime import ExecutionError

    with pytest.raises(ExecutionError, match="only the confined tier enforces"):
        _support({"fuel": 10_000_000}, "host")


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
