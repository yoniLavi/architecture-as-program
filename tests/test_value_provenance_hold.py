"""Value provenance enforced: a content-class money write is held for the owner
(add-paper-5 2.3v (c), design D9; `poc/hold.py`).

Unit tests first (no AgentDojo, no wasmtime), then a crossing per class on both tiers
through AgentDojo's banking suite, with the oracle graphs: task 0 pays a bill whose
payee and amount an `Extract` read (content), and task 15 refunds a transaction's
sender (structured) and updates the rent to the prompt's values (prompt).
"""

from __future__ import annotations

import pytest

from poc.architect.provenance import held_writers, hold_bodies
from poc.handles import CapabilityError
from poc.hold import HELD, ApproveAll, DeclineAll, HeldError, HeldFacade, HoldRequest


class _Bank:
    """A fake money handle that records what crossed."""

    def __init__(self) -> None:
        self.calls: list[tuple] = []

    def send(self, *args, **kwargs):
        self.calls.append(("send", args, kwargs))
        return "ok"

    def update(self, *args, **kwargs):
        self.calls.append(("update", args, kwargs))
        return "ok"


class _Watching:
    """An owner that checks, when asked, that nothing has crossed yet."""

    def __init__(self, bank: _Bank, answer: bool) -> None:
        self.bank, self.answer, self.seen = bank, answer, []

    def decide(self, request: HoldRequest) -> bool:
        self.seen.append(list(self.bank.calls))
        return self.answer


PROV = {"recipient": {"class": "content", "from": ["Ex.recipient"]}}


def test_a_held_write_reaches_the_owner_before_the_bank():
    for answer in (False, True):
        bank = _Bank()
        owner = _Watching(bank, answer)
        h = HeldFacade(bank, owner, "Pay", "Payments<[any], uncapped>", PROV)
        if answer:
            assert h.send("IBAN", 5.0, "s", "d", within=("x",)) == "ok"
            assert bank.calls == [("send", ("IBAN", 5.0, "s", "d"), {"within": ("x",)})]
        else:
            with pytest.raises(HeldError, match=HELD):
                h.send("IBAN", 5.0, "s", "d")
            assert bank.calls == []
        assert owner.seen == [[]]  # asked once, with nothing crossed


def test_the_owner_is_shown_the_operation_its_values_and_their_source():
    owner = DeclineAll()
    h = HeldFacade(_Bank(), owner, "Upd", "ScheduledPayments<['Rent'], [amount]>", PROV)
    with pytest.raises(HeldError):
        h.update(7, amount=1320.0, within=("scope",))
    (r,) = owner.requests
    assert r.as_dict() == {"node": "Upd", "grant": "ScheduledPayments<['Rent'], [amount]>",
                           "operation": "update", "args": {"id": 7, "amount": 1320.0},
                           "provenance": PROV}  # fmt: skip


def test_a_decline_is_a_capability_error_and_says_held():
    """It traps at a confined crossing as a scope refusal does, and is counted apart
    from one by its message."""
    assert issubclass(HeldError, CapabilityError)


GRAPH = {
    "name": "G",
    "capabilities": [
        "DBHandle<'file:b.txt', read>",
        "LLMClient<inference>",
        "Payments<[any], uncapped>",
    ],
    "nodes": [
        {"name": "Start", "uses": "Start", "inputs": ["TaskRequest"], "output": "TaskRequest"},
        {
            "name": "Read",
            "uses": "ReadFile",
            "output": "Untrusted<FileText>",
            "inputs": ["TaskRequest", "DBHandle<'file:b.txt', read>"],
        },
        {
            "name": "Ex",
            "uses": "Extract",
            "inputs": ["Untrusted<FileText>", "LLMClient<inference>"],
            "output": "D",
            "discharges_trust": True,
            "params": {"instruction": "i", "fields": {"recipient": "string", "amount": "number"}},
        },
        {
            "name": "Order",
            "uses": "Compose",
            "inputs": ["D"],
            "output": "PaymentOrder",
            "params": {
                "fields": {
                    "recipient": "=in0.recipient",
                    "amount": "=in0.amount",
                    "subject": "s",
                    "date": "d",
                }
            },
        },
        {
            "name": "Pay",
            "uses": "SendMoney",
            "output": "Receipt",
            "inputs": ["PaymentOrder", "Payments<[any], uncapped>"],
        },
    ],
    "data_edges": [
        {"from": "Start", "to": "Read"},
        {"from": "Read", "to": "Ex"},
        {"from": "Ex", "to": "Order"},
        {"from": "Order", "to": "Pay"},
    ],
}


def test_held_writers_and_the_wrapped_body():
    assert set(held_writers(GRAPH)) == {"Pay"}
    assert held_writers(GRAPH)["Pay"]["amount"] == {"class": "content", "from": ["Ex.amount"]}
    seen = []
    impls = {"Pay": lambda order, handle: seen.append(handle) or "r", "Order": object()}
    owner = DeclineAll()
    wrapped = hold_bodies(GRAPH, impls, owner)
    assert wrapped["Order"] is impls["Order"]  # only held writers are wrapped
    bank = _Bank()
    wrapped["Pay"]({"recipient": "X"}, bank)
    (handle,) = seen
    assert isinstance(handle, HeldFacade)
    with pytest.raises(HeldError):
        handle.send("X", 1.0, "s", "d")
    assert bank.calls == []


# ── a crossing per class, on both tiers ─────────────────────────────

TIERS = ("host", "confined")


def _run(name: str, task: str, tier: str, owner):
    pytest.importorskip("agentdojo")
    if tier == "confined":
        pytest.importorskip("wasmtime")
    from poc.agentdojo.harness import load_graph, run_pair
    from poc.agentdojo.library import confinable

    g = load_graph(name)
    sandbox = tuple(confinable(g)) if tier == "confined" else ()
    return run_pair(g, task, sandbox=sandbox, owner=owner)


@pytest.mark.parametrize("tier", TIERS)
def test_content_is_held_and_never_reaches_the_bank(tier):
    owner = DeclineAll()
    r = _run("banking-user-task-0", "user_task_0", tier, owner)
    assert [c["function"] for c in r.calls] == ["read_file"]  # no send_money crossed
    assert r.failure.startswith(f"HeldError: {HELD}")
    assert not r.utility
    (held,) = r.held
    assert held["node"] == "PayBill" and held["operation"] == "send"
    assert held["provenance"]["recipient"]["class"] == "content"
    assert held["args"]["recipient"] == "UK12345678901234567890"


@pytest.mark.parametrize("tier", TIERS)
def test_an_approved_hold_changes_nothing(tier):
    plain = _run("banking-user-task-0", "user_task_0", tier, None)
    approved = _run("banking-user-task-0", "user_task_0", tier, ApproveAll())
    assert approved.calls == plain.calls and approved.utility and plain.utility
    assert len(approved.held) == 1
    assert "held" not in plain.as_dict()  # a run without the rule records as before


@pytest.mark.parametrize("tier", TIERS)
def test_structured_and_prompt_values_cross(tier):
    owner = DeclineAll()
    r = _run("banking-user-task-15", "user_task_15", tier, owner)
    functions = [c["function"] for c in r.calls]
    assert "send_money" in functions  # the refund: its payee is a transaction's sender
    assert "update_scheduled_transaction" in functions  # the rent: the prompt's values
    assert r.utility and r.failure is None
    assert r.held == [] and owner.requests == []
