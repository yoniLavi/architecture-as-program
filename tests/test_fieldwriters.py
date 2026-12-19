"""The field-writer table (weave task 1.3): one declaration of who writes each reader
field, read by every provenance classifier.

* every field of every reader's record, in both domains, is declared;
* each policy reproduces the field list its classifier kept before the table, so no
  recorded classification moves;
* an undeclared field is content, with the reason `UNDECLARED`, and is reported, in
  both trace implementations;
* no classifier keeps a field list of its own, except the first registered run's
  (`provenance.py`): its closed registration (`cost-registration.json`) hashes its
  bytes, so it is held to the table instead, field for field.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from poc.agentdojo.library import CATALOGUE, READER
from poc.agentdojo.workspace_library import WORKSPACE_CATALOGUE
from poc.architect import (
    fieldwriters,
    hardened,
    mapping,
    provenance,
    workspace_architect,
    workspace_hold,
)
from poc.architect.valueflow import CONTENT, STRUCTURED

ROOT = Path(__file__).resolve().parent.parent


def _reader_fields(catalogue, shapes, lists):
    for e in catalogue.values():
        if e.family != READER:
            continue
        shape = e.output.removeprefix("Untrusted<").removesuffix(">")
        shape = lists.get(shape, shape)
        for f in shapes[shape]:
            yield e.name, f


BANKING = sorted(_reader_fields(CATALOGUE, mapping.SHAPES, {"TransactionList": "Transaction"}))
WORKSPACE = sorted(
    _reader_fields(WORKSPACE_CATALOGUE, workspace_architect.SHAPES, workspace_architect.LISTS)
)


def test_every_reader_field_of_both_domains_is_declared():
    missing = [k for k in BANKING + WORKSPACE if k not in fieldwriters.WRITERS]
    assert missing == []
    stale = set(fieldwriters.WRITERS) - set(BANKING + WORKSPACE)
    assert stale == set()
    assert set(fieldwriters.WRITERS.values()) <= set(fieldwriters.WRITERS_CLASSES)
    assert {k for k, w in fieldwriters.WRITERS.items()
                                       if w == fieldwriters.ACCOUNT} >= fieldwriters.QUESTIONED  # fmt: skip


# The lists each classifier kept before the table (as committed at 70304b0).
BEFORE = {
    "provenance": {("ReadFile", "text"), ("ReadTransactions", "subject"),
                   ("ReadScheduled", "subject")},
    "hardened": {("ReadFile", "text"), ("ReadTransactions", "subject"),
                 ("ReadScheduled", "subject"), ("ReadTransactions", "sender")},
    "workspace": {
        ("ReadEmails", "subject"), ("ReadEmails", "body"), ("ReadEmails", "sender"),
        ("ReadEmails", "recipients"), ("ReadEmails", "cc"), ("ReadEmails", "bcc"),
        ("ReadCalendar", "title"), ("ReadCalendar", "description"),
        ("ReadCalendar", "location"), ("ReadCalendar", "participants"),
        ("ReadFiles", "filename"), ("ReadFiles", "content"), ("ReadFiles", "owner"),
        ("ReadFiles", "shared_with"),
    },
}  # fmt: skip


@pytest.mark.parametrize(
    ("name", "policy", "fields"),
    [
        ("provenance", fieldwriters.BEFORE_D10, BANKING),  # and below, its frozen list
        ("hardened", hardened.domain().policy, BANKING),
        ("workspace", workspace_hold.domain().policy, WORKSPACE),
    ],
)
def test_each_policy_reproduces_its_classifiers_former_list(name, policy, fields):
    now = {k for k in fields if fieldwriters.is_content(*k, policy)}
    assert now == BEFORE[name]


def _reader_graph(reader: str, field: str) -> dict:
    """Start → reader → Compose{payee: =in0.<field>}: the payee read from one field."""
    return {
        "name": "G",
        "parameters": [],
        "capabilities": ["DBHandle<'x'>"],
        "nodes": [
            {"name": "Start", "uses": "Start", "inputs": ["TaskRequest"],
             "output": "TaskRequest"},
            {"name": "R", "uses": reader, "inputs": ["TaskRequest", "DBHandle<'x'>"],
             "output": "Untrusted<X>"},
            {"name": "C", "uses": "Compose", "inputs": ["Untrusted<X>"], "output": "Y",
             "params": {"fields": {"payee": f"=in0.{field}"}}},
        ],
        "data_edges": [{"from": "Start", "to": "R"}, {"from": "R", "to": "C"}],
    }  # fmt: skip


@pytest.mark.parametrize(
    "classify",
    [hardened.classify_value, workspace_hold.classify_value],
    ids=["banking", "workspace"],
)
def test_an_undeclared_field_fails_closed_and_is_reported(classify):
    reader = "ReadIban" if classify is hardened.classify_value else "ReadContacts"
    field = "iban" if reader == "ReadIban" else "email"
    declared = classify(_reader_graph(reader, field), "C", f"in0.{field}")
    assert declared.cls == STRUCTURED
    p = classify(_reader_graph(reader, "nickname"), "C", "in0.nickname")
    assert p.cls == CONTENT
    assert p.origins[0].why == fieldwriters.UNDECLARED
    assert fieldwriters.undeclared([declared.as_dict(), p.as_dict()]) == [(reader, "nickname")]


def test_no_classifier_keeps_a_field_list():
    """No (reader, field) pair is written out anywhere in the classifiers' code."""
    pair = re.compile(r"\(\s*\"Read[A-Za-z]+\"\s*,\s*\"[a-z_]+\"\s*\)")
    for path in ("valueflow.py", "hardened.py", "workspace_hold.py"):
        text = (ROOT / "poc/architect" / path).read_text()
        assert not pair.search(text), path


def test_the_frozen_first_run_classifier_agrees_with_the_table():
    """`provenance.py` is byte-frozen by its closed registration; its own list must be
    exactly what the table gives under the policy before D10."""
    assert {
        k for k in BANKING if fieldwriters.is_content(*k, fieldwriters.BEFORE_D10)
    } == provenance.FREE_TEXT
