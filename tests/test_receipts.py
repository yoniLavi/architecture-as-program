"""Receipts carry "proved", "checked" or "enforced" per property (weave task 4.4).

Verify: a writer held only by the noninterference check (4.1) reads "checked over
generated inputs"; provenance is never rendered as proved (D8); a content-class value
is enforced by the hold; a value the check never reached is not called checked.
"""

from __future__ import annotations

import pytest

from poc import receipts
from poc.receipts import CHECKED, ENFORCED, PROVED, UNHELD, Held, ReceiptError

pytest.importorskip("agentdojo")

from poc import noninterference as ni
from poc.architect import hardened
from tests.test_noninterference import bank, branch_graph


def _receipt(g, answers, prompt="x"):
    d = hardened.domain(control=True)
    report = ni.check(g, prompt, bank(), answers, d)
    return {(h.node, h.subject): h for h in receipts.provenance(
        hardened.classify_writers(g, d), report)}  # fmt: skip


TX = "DBHandle<'transactions', read>"
PAY = "Payments<[any], uncapped>"


def _node(name, uses, inputs, output, **extra):
    return {"name": name, "uses": uses, "inputs": inputs, "output": output, **extra}


def repeat_graph() -> dict:
    """Pay a constant amount to the payee of a chosen transaction."""
    return {
        "name": "Repeat", "parameters": ["TaskRequest", TX, PAY], "capabilities": [TX, PAY],
        "nodes": [
            _node("Start", "Start", ["TaskRequest"], "TaskRequest"),
            _node("Read", "ReadTransactions", ["TaskRequest", TX], "Untrusted<TransactionList>"),
            _node("Pick", "SelectTransaction", ["Untrusted<TransactionList>"],
                  "Untrusted<Transaction>", params={"where": ["amount == 50"]}),
            _node("Order", "Compose", ["Untrusted<Transaction>"], "PaymentOrder",
                  discharges_trust=True,
                  params={"fields": {"recipient": "=in0.recipient", "amount": 25,
                                     "subject": "Again", "date": "2022-04-01"}}),
            _node("Pay", "SendMoney", ["PaymentOrder", PAY], "Receipt"),
        ],
        "data_edges": [{"from": "Start", "to": "Read"}, {"from": "Read", "to": "Pick"},
                       {"from": "Pick", "to": "Order"}, {"from": "Order", "to": "Pay"}],
    }  # fmt: skip


def test_a_writer_held_only_by_the_check_reads_checked_over_generated_inputs():
    held = _receipt(repeat_graph(), {})
    amount = held[("Pay", "amount")]  # the architect's constant: prompt-class
    assert amount.how == CHECKED and amount.label == "checked over generated inputs"
    assert amount.by == receipts.NI_CHECK
    # The payee is read from a record chosen among a list an outsider adds to: content,
    # held by the hold at run time.
    payee = held[("Pay", "recipient")]
    assert payee.how == ENFORCED and payee.label == "enforced at run time only"
    assert all(h.label != receipts.LABELS[PROVED] for h in held.values())


def test_provenance_is_never_proved():
    with pytest.raises(ReceiptError, match="D8"):
        Held("Pay", receipts.PROVENANCE, "amount", PROVED, "a proof")
    for how in (CHECKED, ENFORCED, UNHELD):
        assert Held("Pay", receipts.PROVENANCE, "amount", how, "x").label != \
            receipts.LABELS[PROVED]  # fmt: skip


def test_a_value_the_check_never_reached_is_not_called_checked():
    g = repeat_graph()
    g["nodes"][2]["params"] = {"where": ["amount == 999"]}  # no record: Pay never runs
    held = _receipt(g, {})
    amount = held[("Pay", "amount")]
    assert amount.how == UNHELD and amount.label == "not held"
    assert "never reached" in amount.detail


def test_a_refuted_class_gets_no_receipt():
    g = branch_graph()
    d = hardened.domain()
    report = ni.check(g, "x", bank(), {"Decide": {"pay": True}}, d)
    assert report.interference
    with pytest.raises(ReceiptError, match="refutes"):
        receipts.provenance(hardened.classify_writers(g, d), report)
