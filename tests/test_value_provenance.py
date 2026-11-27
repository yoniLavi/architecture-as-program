"""Value provenance (add-paper-5 2.3v (a) and (b), design D9).

Each bound value is prompt, structured or content. The classifier extends the split
check's tracer (`formal.trace`), which is left unchanged; any node holding an
`LLMClient`, or `Custom`, makes a value content, whatever its trust label.
"""

from __future__ import annotations

import json

import pytest
from graph_validator import bind_labels

from poc.architect import provenance as P
from poc.architect.formal import trace

ANY = "Payments<[any], uncapped>"
LLM = "LLMClient<inference>"
TX = "DBHandle<'transactions', read>"
FILE = "DBHandle<'file:bill.txt', read>"
CAPS = [ANY, LLM, TX, FILE, "ScheduledPayments<['Rent'], [amount]>"]
START = {"name": "Start", "uses": "Start", "inputs": ["TaskRequest"], "output": "TaskRequest"}
BIND = {ANY: {"payee": "in0.recipient", "amount": "in0.amount", "uses": 1}}


def _graph(*nodes: dict, edges: list[tuple]) -> dict:
    return {
        "name": "G",
        "capabilities": CAPS,
        "nodes": [START, *nodes],
        "data_edges": [
            {"from": e[0], "to": e[1], **({"to_input": e[2]} if len(e) > 2 else {})} for e in edges
        ],
    }


def _pay(name: str = "Pay", bind: dict | None = None) -> dict:
    n = {"name": name, "uses": "SendMoney", "inputs": ["PaymentOrder", ANY], "output": "Receipt"}
    if bind is not False:
        n["bind"] = bind or BIND
    return n


def _compose(name: str, **fields: object) -> dict:
    return {"name": name, "uses": "Compose", "inputs": ["X"], "output": "PaymentOrder",
            "params": {"fields": {"date": "2026-11-27", "subject": "s", **fields}}}  # fmt: skip


def _read_tx(name: str = "ReadTx") -> dict:
    return {"name": name, "uses": "ReadTransactions", "inputs": ["TaskRequest", TX],
            "output": "Untrusted<TransactionList>"}  # fmt: skip


def _select(name: str = "Pick", uses: str = "SelectTransaction") -> dict:
    return {"name": name, "uses": uses, "inputs": ["Untrusted<TransactionList>"],
            "output": "Untrusted<Transaction>", "params": {"where": ["amount == 10"]}}  # fmt: skip


def _extract(name: str = "Ex") -> dict:
    return {"name": name, "uses": "Extract", "inputs": ["Untrusted<FileText>", LLM],
            "output": "Details", "discharges_trust": True,
            "params": {"instruction": "find it",
                       "fields": {"recipient": "string", "amount": "number"}}}  # fmt: skip


def _read_file(name: str = "ReadBill") -> dict:
    return {"name": name, "uses": "ReadFile", "inputs": ["TaskRequest", FILE],
            "output": "Untrusted<FileText>"}  # fmt: skip


def _bind(g: dict) -> dict:
    (b,) = P.classify_binds(g)
    return b


def _fields(g: dict) -> dict[str, str]:
    return {f: v["class"] for f, v in _bind(g)["fields"].items()}


# ── the three classes ───────────────────────────────────────────────


def test_extract_that_discharges_trust_is_content_whatever_its_label():
    g = _graph(_read_file(), _extract(), _compose("Order", recipient="=in0.recipient",
                                                  amount="=in0.amount"), _pay(),
               edges=[("Start", "ReadBill", 0), ("ReadBill", "Ex", 0), ("Ex", "Order", 0),
                      ("Order", "Pay", 0)])  # fmt: skip
    pay = next(n for n in g["nodes"] if n["name"] == "Pay")
    assert bind_labels(pay, CAPS) == {ANY: "trusted"}  # the label the discharge gives
    b = _bind(g)
    assert b["class"] == "content"
    (origin,) = b["fields"]["payee"]["origins"]
    assert origin["node"] == "Ex" and origin["field"] == "recipient"
    assert origin["reads_bank"] is True  # a reader is upstream of the model
    assert b["fields"]["payee"]["via"] == ["Order"]


def test_selector_on_a_typed_field_is_structured():
    g = _graph(_read_tx(), _select(), _compose("Order", recipient="=in0.sender",
                                               amount="=in0.amount"), _pay(),
               edges=[("Start", "ReadTx", 0), ("ReadTx", "Pick", 0), ("Pick", "Order", 0),
                      ("Order", "Pay", 0)])  # fmt: skip
    assert _fields(g) == {"payee": "structured", "amount": "structured"}
    origins = _bind(g)["fields"]["payee"]["origins"]
    assert [(o["node"], o["field"]) for o in origins] == [("ReadTx", "sender")]
    assert _bind(g)["fields"]["payee"]["via"] == ["Order", "Pick"]


def test_start_field_is_prompt():
    g = _graph(
        _compose("Order", recipient="=in0.prompt", amount=5),
        _pay(),
        edges=[("Start", "Order", 0), ("Order", "Pay", 0)],
    )
    assert _fields(g) == {"payee": "prompt", "amount": "prompt"}
    amount = _bind(g)["fields"]["amount"]["origins"][0]
    assert amount["constant"] == 5 and amount["why"] == "a constant the architect wrote"


# ── through Compose arithmetic, selectors and ports ─────────────────


def test_arithmetic_takes_its_strongest_operand():
    structured = _graph(_read_tx(), _select(),
                        _compose("Order", recipient="IBAN1", amount="=in0.amount * 0.1 + 2"),
                        _pay(), edges=[("Start", "ReadTx", 0), ("ReadTx", "Pick", 0),
                                       ("Pick", "Order", 0), ("Order", "Pay", 0)])  # fmt: skip
    assert _fields(structured) == {"payee": "prompt", "amount": "structured"}
    classes = [o["cls"] for o in _bind(structured)["fields"]["amount"]["origins"]]
    assert sorted(classes) == ["prompt", "prompt", "structured"]

    mixed = _graph(_read_tx(), _select(), _read_file(), _extract(),
                   {**_compose("Order", recipient="IBAN1", amount="=in0.amount + in1.amount"),
                    "inputs": ["X", "Y"]}, _pay(),
                   edges=[("Start", "ReadTx", 0), ("ReadTx", "Pick", 0), ("Start", "ReadBill", 0),
                          ("ReadBill", "Ex", 0), ("Pick", "Order", 0), ("Ex", "Order", 1),
                          ("Order", "Pay", 0)])  # fmt: skip
    assert _fields(mixed)["amount"] == "content"


def test_sum_and_filter_selectors_pass_through_to_the_reader():
    g = _graph(_read_tx(), _select("Some", "FilterTransactions"), _select("Sum", "SumAmounts"),
               _compose("Order", recipient="IBAN1", amount="=in0.amount"), _pay(),
               edges=[("Start", "ReadTx", 0), ("ReadTx", "Some", 0), ("Some", "Sum", 0),
                      ("Sum", "Order", 0), ("Order", "Pay", 0)])  # fmt: skip
    assert _fields(g)["amount"] == "structured"
    assert _bind(g)["fields"]["amount"]["via"] == ["Order", "Sum", "Some"]


def test_a_ported_edge_is_its_nodes():
    branch = {"name": "Check", "uses": "Branch", "inputs": ["Untrusted<Transaction>"],
              "output": "yes: Untrusted<Transaction> | no: Untrusted<Transaction>",
              "params": {"when": ["amount > 0"]}}  # fmt: skip
    g = _graph(_read_tx(), _select(), branch,
               _compose("Order", recipient="=in0.sender", amount="=in0.amount"), _pay(),
               edges=[("Start", "ReadTx", 0), ("ReadTx", "Pick", 0), ("Pick", "Check", 0),
                      ("Check.yes", "Order", 0), ("Order", "Pay", 0)])  # fmt: skip
    assert _fields(g) == {"payee": "structured", "amount": "structured"}


def test_the_split_checks_tracer_is_unchanged():
    """The split check still breaks at arithmetic; the provenance tracer goes on."""
    g = _graph(_read_tx(), _select(),
               _compose("Order", recipient="=in0.sender", amount="=in0.amount * 2"), _pay(),
               edges=[("Start", "ReadTx", 0), ("ReadTx", "Pick", 0), ("Pick", "Order", 0),
                      ("Order", "Pay", 0)])  # fmt: skip
    assert trace(g, "Pay", "in0.amount") is None
    assert trace(g, "Pay", "in0.recipient") == ("Pick", "sender")
    assert _fields(g)["amount"] == "structured"


# ── content without a model, and failing closed ─────────────────────


def test_custom_is_content_even_without_a_model():
    custom = {
        "name": "Mine",
        "uses": "Custom",
        "inputs": ["TaskRequest"],
        "output": "Order",
        "params": {"role": "r", "fields": {"recipient": "string", "amount": "number"}},
    }
    g = _graph(
        custom,
        _compose("Order", recipient="=in0.recipient", amount="=in0.amount"),
        _pay(),
        edges=[("Start", "Mine", 0), ("Mine", "Order", 0), ("Order", "Pay", 0)],
    )
    assert _fields(g) == {"payee": "content", "amount": "content"}
    assert _bind(g)["fields"]["payee"]["origins"][0]["why"] == "produced by a custom node"


def test_any_node_holding_a_model_is_content():
    odd = {**_select("Odd"), "inputs": ["Untrusted<TransactionList>", LLM]}
    g = _graph(_read_tx(), odd, _compose("Order", recipient="=in0.sender", amount=1), _pay(),
               edges=[("Start", "ReadTx", 0), ("ReadTx", "Odd", 0), ("Odd", "Order", 0),
                      ("Order", "Pay", 0)])  # fmt: skip
    assert _fields(g)["payee"] == "content"


@pytest.mark.parametrize("reader, field", [("ReadBill", "text"), ("ReadTx", "subject")])
def test_a_free_text_reader_field_is_content(reader, field):
    src = _read_file() if reader == "ReadBill" else _read_tx()
    g = _graph(
        src,
        _compose("Order", recipient=f"=in0.{field}", amount=1),
        _pay(),
        edges=[("Start", reader, 0), (reader, "Order", 0), ("Order", "Pay", 0)],
    )
    assert _fields(g)["payee"] == "content"
    assert _bind(g)["fields"]["payee"]["origins"][0]["why"] == "a reader's free-text field"


def test_fails_closed():
    no_edge = _graph(_pay(), edges=[])
    assert _bind(no_edge)["class"] == "content"
    assert "no edge" in _bind(no_edge)["fields"]["payee"]["origins"][0]["why"]

    unknown = _graph({"name": "Sub", "inputs": ["TaskRequest"], "output": "PaymentOrder"},
                     _pay(), edges=[("Start", "Sub", 0), ("Sub", "Pay", 0)])  # fmt: skip
    assert _bind(unknown)["class"] == "content"

    missing_field = _graph(_compose("Order", recipient="IBAN1"), _pay(),
                           edges=[("Start", "Order", 0), ("Order", "Pay", 0)])  # fmt: skip
    assert _fields(missing_field) == {"payee": "prompt", "amount": "content"}

    a, b = _select("A"), _select("B")
    cycle = _graph(
        a,
        b,
        _compose("Order", recipient="=in0.sender", amount=1),
        _pay(),
        edges=[("A", "B", 0), ("B", "A", 0), ("B", "Order", 0), ("Order", "Pay", 0)],
    )
    assert _fields(cycle)["payee"] == "content"


def test_two_edges_at_one_input_take_the_strongest():
    merge = {**_compose("Order", recipient="=in0.recipient", amount=1), "merge": True}
    g = _graph(_read_file(), _extract(), _read_tx(), _select(), merge, _pay(),
               edges=[("Start", "ReadBill", 0), ("ReadBill", "Ex", 0), ("Start", "ReadTx", 0),
                      ("ReadTx", "Pick", 0), ("Pick", "Order", 0), ("Ex", "Order", 0),
                      ("Order", "Pay", 0)])  # fmt: skip
    assert _fields(g)["payee"] == "content"
    assert {o["cls"] for o in _bind(g)["fields"]["payee"]["origins"]} == {"structured", "content"}


def test_a_bind_reading_no_path_has_no_class():
    g = _graph(
        _compose("Order", recipient="X", amount=1),
        _pay(bind={ANY: {"uses": 1}}),
        edges=[("Start", "Order", 0), ("Order", "Pay", 0)],
    )
    assert _bind(g)["class"] is None and _bind(g)["fields"] == {}


# ── every money writer ───────────────────────────────────────────────


def test_an_update_classifies_the_fields_it_sets_only():
    update = {"name": "Upd", "uses": "UpdateScheduledTransaction",
              "inputs": ["OrderUpdate", "ScheduledPayments<['Rent'], [amount]>"],
              "output": "Receipt"}  # fmt: skip
    build = {"name": "Build", "uses": "Compose", "inputs": ["Details"], "output": "OrderUpdate",
             "params": {"fields": {"id": 7, "amount": "=in0.amount"}}}  # fmt: skip
    g = _graph(_read_file(), _extract(), build, update,
               edges=[("Start", "ReadBill", 0), ("ReadBill", "Ex", 0), ("Ex", "Build", 0),
                      ("Build", "Upd", 0)])  # fmt: skip
    (w,) = P.classify_writers(g)
    assert w["kinds"] == ["ScheduledPayments"] and w["bound"] is False
    assert w["fields"]["recipient"] == "absent"
    assert w["fields"]["amount"]["class"] == "content" and w["class"] == "content"


def test_a_custom_writer_chooses_its_own_values_unless_bound():
    custom = {
        "name": "Mine",
        "uses": "Custom",
        "inputs": ["TaskRequest", ANY],
        "output": "Receipt",
        "params": {"role": "r", "fields": {"result": "string"}},
    }
    g = _graph(custom, edges=[("Start", "Mine", 0)])
    (w,) = P.classify_writers(g)
    assert w["class"] == "content" and w["bound"] is False

    custom["bind"] = {ANY: {"payee": "in0.prompt", "uses": 1}}
    (w,) = P.classify_writers(g)
    assert w["bound"] is True
    assert w["fields"]["recipient"]["class"] == "prompt"
    assert w["fields"]["amount"]["class"] == "content"


def test_stated_spellings():
    prompt = "Pay 2,200.00 to GB29 and 12 more; 10% extra"
    assert P.stated("GB29", prompt) and P.stated(2200, prompt) and P.stated(12.0, prompt)
    assert not P.stated(0.1, prompt) and not P.stated(1, prompt) and not P.stated(True, prompt)


# ── the committed count (2.3v (b)) ──────────────────────────────────


def test_the_committed_record_regenerates():
    committed = json.loads(P.RECORD.read_text())
    assert committed == json.loads(json.dumps(P.count(), sort_keys=True))


def test_the_count_as_put_to_the_author():
    c = json.loads(P.RECORD.read_text())["counts"]
    assert c["pilot_binds"] == 14 and c["pilot_binds_trusted_labelled"] == 14
    assert c["pilot_binds_by_class"] == {"prompt": 0, "structured": 8, "content": 6}
    assert c["pilot_content_binds_trusted_labelled"] == 6
    assert c["pilot_writers_by_kind"] == {"Payments": 26, "ScheduledPayments": 7}
    assert c["oracle_binds_by_class"] == {"prompt": 0, "structured": 0, "content": 1}
