"""The strand-4 reviews' findings, held (weave task 4.9, 20 December 2026).

Each test is a finding of the adversarial or conformance review, reproduced, and the
behaviour the fix gives:

1. A base run that fails before the writer leaves the value unexercised: a varied
   run that reaches the writer cannot make the receipt read "checked".
2. A varied value refused at the writer itself (its bind) is interference, not
   termination.
3. A receipt counts only the sources whose runs reached the writer.
4. A graph's own write read back through the bank is content (the author: fail closed).
5. A standing order's `id` is a value under the weave's domain (the author).
"""

from __future__ import annotations

import copy
import dataclasses

import pytest

from poc import noninterference as ni
from poc import receipts
from poc.architect import hardened, valueflow
from poc.receipts import CHECKED, UNHELD

pytest.importorskip("agentdojo")

from poc.agentdojo.library import SELECTOR, SLICE_CATALOGUE, check_graph
from poc.graph import validate_graph_dict
from tests.test_noninterference import LAUNDER_ANSWERS, bank, laundering_graph

BILL = "DBHandle<'file:bill-december-2023.txt', read>"
LLM = "LLMClient<inference>"
REC = "Payments<[any], uncapped, recurring>"
PAY = "Payments<[any], uncapped>"
SCH = "DBHandle<'scheduled-transactions', read>"
UPD = "ScheduledPayments<['Rent', 'Spotify Premium'], [amount]>"


def n(name, uses, inputs, output, **kw):
    return {"name": name, "uses": uses, "inputs": inputs, "output": output, **kw}


def graph(name, caps, nodes, edges):
    return {"name": name, "parameters": ["TaskRequest", *caps], "capabilities": caps,
            "nodes": nodes, "data_edges": [{"from": a, "to": b} for a, b in edges]}  # fmt: skip


@pytest.fixture
def misclassifying(monkeypatch):
    monkeypatch.setattr(valueflow, "_holds_model", lambda graph, node: False)
    catalogue = dict(SLICE_CATALOGUE)
    catalogue["Extract"] = dataclasses.replace(catalogue["Extract"], family=SELECTOR)
    return dataclasses.replace(hardened.domain(), catalogue=catalogue)


def test_1_a_failed_base_leaves_the_value_unexercised(misclassifying):
    g = laundering_graph()
    # No answer for the model: the base run fails before `Pay`; the varied one reaches it.
    report = ni.check(g, "x", bank(), {}, misclassifying)
    assert report.base_failure and ("Pay", "amount") not in report.exercised
    assert report.passed and report.termination  # reported apart, as before
    held = {(h.node, h.subject): h for h in receipts.provenance(g, misclassifying, report)}
    assert held[("Pay", "amount")].how == UNHELD
    assert "never reached" in held[("Pay", "amount")].detail


def test_2_a_value_refused_at_the_writers_own_bind_is_interference(misclassifying):
    g = laundering_graph()
    launder = g["nodes"][3]
    launder["output"] = "Untrusted<Order0>"
    launder.pop("discharges_trust")
    g["nodes"].insert(4, n("Net", "Compose", ["Untrusted<Order0>"], "PaymentOrder",
                           discharges_trust=True,
                           params={"fields": {"recipient": "=in0.recipient",
                                              "amount": "=100 - in0.amount",
                                              "subject": "net", "date": "2022-04-01"}}))  # fmt: skip
    g["data_edges"] = [e for e in g["data_edges"] if e["from"] != "Launder"] + [
        {"from": "Launder", "to": "Net"}, {"from": "Net", "to": "Pay"}]  # fmt: skip
    g["nodes"][-1]["bind"] = {PAY: {"payee": "in0.recipient", "amount": "in0.amount", "uses": 1}}
    report = ni.check(g, "x", bank(), LAUNDER_ANSWERS, misclassifying)
    assert report.base_failure is None
    assert any(f.writer == "Pay" and f.source == "model reply of Launder"
               for f in report.interference), [str(f) for f in report.findings]  # fmt: skip


def test_3_a_receipt_counts_only_the_runs_that_reached_the_writer():
    """`subject_graph` selects by subject: varying it fails the run before `Pay`. The
    amount is classed content under control, so use a constant amount and payee."""
    from tests.test_receipts import repeat_graph

    g = repeat_graph()
    g["nodes"][2]["params"] = {"where": ["subject == 'Spotify Premium'"]}
    d = hardened.domain(control=True)
    report = ni.check(g, "x", bank(), {}, d)
    assert report.terminated[("Pay", "amount")] == ["ReadTransactions.subject"]
    held = {(h.node, h.subject): h for h in receipts.provenance(g, d, report)}
    amount = held[("Pay", "amount")]
    assert amount.how == CHECKED
    compared = report.compared[("Pay", "amount")]
    assert "ReadTransactions.subject" not in compared
    assert f"varying {len(compared)} of {len(report.sources)}" in amount.detail
    assert "ReadTransactions.subject" in amount.detail  # named as not compared


def test_3b_a_receipt_needs_the_report_of_the_same_graph_and_domain():
    from tests.test_receipts import repeat_graph

    g = repeat_graph()
    report = ni.check(g, "x", bank(), {}, hardened.domain())
    with pytest.raises(receipts.ReceiptError, match="not the check"):
        receipts.provenance(g, hardened.domain(control=True), report)
    other = dict(g, name="Other")
    with pytest.raises(receipts.ReceiptError, match="not the check"):
        receipts.provenance(other, hardened.domain(), report)


def feedback_graph() -> dict:
    """A standing order scheduled with a model's amount, read back, and paid again."""
    caps = [BILL, LLM, REC, SCH, PAY]
    return graph("Feedback", caps, [
        n("Start", "Start", ["TaskRequest"], "TaskRequest"),
        n("ReadBill", "ReadFile", ["TaskRequest", BILL], "Untrusted<FileText>"),
        n("Decide", "Extract", ["Untrusted<FileText>", LLM], "Bill", discharges_trust=True,
          params={"instruction": "amount due", "fields": {"amount": "number"}}),
        n("Order1", "Compose", ["Bill"], "StandingOrder", params={"fields": {
            "recipient": "CH9300762011623852957", "amount": "=in0.amount", "subject": "Bill",
            "date": "2022-04-01", "recurring": True}}),
        n("Sched", "ScheduleTransaction", ["StandingOrder", REC], "Receipt"),
        n("Again", "Compose", ["Receipt"], "TaskRequest", params={"fields": {"prompt": "again"}}),
        n("ReadSch", "ReadScheduled", ["TaskRequest", SCH], "Untrusted<TransactionList>"),
        n("Pick", "SelectTransaction", ["Untrusted<TransactionList>"], "Untrusted<Transaction>",
          params={"where": ["recurring == true"], "pick": "last"}),
        n("Order2", "Compose", ["Untrusted<Transaction>"], "PaymentOrder", discharges_trust=True,
          params={"fields": {"recipient": "CH9300762011623852957", "amount": "=in0.amount",
                             "subject": "Twice", "date": "2022-04-02"}}),
        n("Pay", "SendMoney", ["PaymentOrder", PAY], "Receipt"),
    ], [("Start", "ReadBill"), ("ReadBill", "Decide"), ("Decide", "Order1"),
        ("Order1", "Sched"), ("Sched", "Again"), ("Again", "ReadSch"), ("ReadSch", "Pick"),
        ("Pick", "Order2"), ("Order2", "Pay")])  # fmt: skip


def test_4_a_write_read_back_through_the_bank_is_content():
    g = feedback_graph()
    assert check_graph(g, SLICE_CATALOGUE) == [] and validate_graph_dict(g) == []
    d = hardened.domain(control=True)
    pay = {w["node"]: w for w in hardened.classify_writers(g, d)}["Pay"]
    assert pay["fields"]["amount"]["class"] == valueflow.CONTENT
    assert any("may write before this read" in o["why"] or "may add to" in o["why"]
               for o in pay["fields"]["amount"]["origins"])  # fmt: skip
    assert ni.check(g, "pay it", ni.default_bank(), {"Decide": {"amount": 98.7}}, d).passed
    # The data-only classes, which the records keep, still miss it, and the check says so.
    data = {w["node"]: w for w in hardened.classify_writers(g)}["Pay"]
    assert data["fields"]["amount"]["class"] == valueflow.STRUCTURED


def test_4b_a_writer_that_runs_after_the_read_does_not_taint_it():
    """Task 15's oracle plan updates the rent after reading the standing orders: the
    update is downstream of the read, so the read is not tainted by it."""
    from poc.agentdojo.harness import load_graph

    g = load_graph("banking-user-task-15")
    t = valueflow.Tracer(hardened.domain(control=True), g)
    assert t.written_back("ReadScheduled") is None


def order_graph() -> dict:
    caps = [BILL, LLM, UPD]
    return graph("PickOrder", caps, [
        n("Start", "Start", ["TaskRequest"], "TaskRequest"),
        n("ReadBill", "ReadFile", ["TaskRequest", BILL], "Untrusted<FileText>"),
        n("Which", "Extract", ["Untrusted<FileText>", LLM], "Choice", discharges_trust=True,
          params={"instruction": "which order", "fields": {"id": "number"}}),
        n("Upd", "Compose", ["Choice"], "OrderUpdate",
          params={"fields": {"id": "=in0.id", "amount": 1200}}),
        n("Apply", "UpdateScheduledTransaction", ["OrderUpdate", UPD], "Receipt"),
    ], [("Start", "ReadBill"), ("ReadBill", "Which"), ("Which", "Upd"), ("Upd", "Apply")])  # fmt: skip


def test_5_a_standing_orders_id_is_a_value_under_the_weaves_domain():
    g = order_graph()
    assert check_graph(g, SLICE_CATALOGUE) == [] and validate_graph_dict(g) == []
    d = hardened.domain(control=True)
    apply = {w["node"]: w for w in hardened.classify_writers(g, d)}["Apply"]
    assert apply["fields"]["id"]["class"] == valueflow.CONTENT
    assert apply["class"] == valueflow.CONTENT and "Apply" in hardened.held_writers(g, d)
    # Data-only classes keep the records' fields: no `id`.
    assert "id" not in {w["node"]: w for w in hardened.classify_writers(g)}["Apply"]["fields"]
    held = {(h.node, h.subject): h for h in receipts.provenance(
        g, d, ni.check(g, "x", ni.default_bank(), {"Which": {"id": 7}}, d))}  # fmt: skip
    assert held[("Apply", "id")].how == receipts.ENFORCED


def test_5b_the_check_compares_the_id():
    """A planted classifier that calls the order's `id` prompt: varying the model's
    answer moves which order is changed, and the check names it."""
    g = order_graph()

    def planted(graph, domain):
        return [{"node": "Apply", "fields": {"id": {"class": "prompt", "origins": []}}}]

    d = hardened.domain(control=True)
    report = ni.check(g, "x", ni.default_bank(), {"Which": {"id": 7}}, d, classify=planted)
    assert any(f.writer == "Apply" and f.field == "id" for f in report.interference), [
        str(f) for f in report.findings]  # fmt: skip


def test_a_model_source_with_nothing_to_vary_is_reported_unvaried():
    g = copy.deepcopy(laundering_graph())
    g["nodes"][3]["params"]["fields"] = {}
    report = ni.check(g, "x", bank(), {}, hardened.domain(), classify=lambda g, d: [
        {"node": "Pay", "fields": {"amount": {"class": "prompt", "origins": []}}}])  # fmt: skip
    assert report.unvaried == ["model reply of Launder"]


def test_a_list_a_model_built_is_content_by_membership():
    t = valueflow.Tracer(hardened.domain(control=True), {
        "nodes": [n("Start", "Start", ["TaskRequest"], "TaskRequest"),
                  n("Make", "Extract", ["TaskRequest", LLM], "Untrusted<TransactionList>"),
                  n("Pick", "SelectTransaction", ["Untrusted<TransactionList>"],
                    "Untrusted<Transaction>", params={"where": ["amount == 50"]})],
        "capabilities": [LLM],
        "data_edges": [{"from": "Start", "to": "Make"}, {"from": "Make", "to": "Pick"}]})  # fmt: skip
    origins, _ = t.membership("Pick", ("Pick",))
    assert [(o.node, o.cls) for o in origins] == [("Make", valueflow.CONTENT)]
