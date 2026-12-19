"""The relational atom (weave 3.4, design D16): path equality between a node's output,
or the payments its body attempted, and its input. Evaluator and parser only; the
implication half is deferred with C1.x (task 0.2, D18)."""

from __future__ import annotations

import copy
import enum
from decimal import Decimal
from types import SimpleNamespace

import pytest

from poc import contracts
from poc.contracts import ContractError, ContractViolation

# ── The parser ──────────────────────────────────────────────────────


@pytest.mark.parametrize(
    "text",
    [
        "out.recipient == in0.recipient",
        "sent.recipient == in0.iban",
        "in0.a == in1.b",
        "out == in0",
    ],
)
def test_path_equality_between_rooted_paths_parses_as_relational(text):
    p = contracts.parse(text)
    assert p.relational and len(p.paths) == 2


@pytest.mark.parametrize(
    "text",
    [
        "out.amount == in0.amount + 1",
        "out.amount != in0.amount",
        "out.amount >= in0.amount",
        "out.amount < sent.amount",
    ],
)
def test_a_relation_beyond_path_equality_is_refused_at_parse(text):
    with pytest.raises(ContractError, match="outside the contract vocabulary"):
        contracts.parse(text)


@pytest.mark.parametrize("text", ["out.a == in0.a", "sent.recipient == in0.iban"])
def test_a_precondition_cannot_name_the_output_or_the_payments(text):
    with pytest.raises(ContractError, match="sees only the inputs"):
        contracts.parse_all([text], what="requires")


def test_the_four_old_forms_are_unchanged():
    for text in ("n > 0", "intent in ['a', 'b']", "present(x)", "len(q) <= 512", "in0.x == 'a'"):
        assert not contracts.parse(text).relational


# ── The evaluator ───────────────────────────────────────────────────


class _Colour(enum.Enum):
    RED = "red"


def _sides(out=None, inputs=(), sent=()):
    return SimpleNamespace(out=out, sent=list(sent), **{f"in{i}": v for i, v in enumerate(inputs)})


def test_the_atom_evaluates_over_output_and_input():
    p = contracts.parse("out.recipient == in0.iban")
    assert p.holds(None, _sides({"recipient": "X"}, [{"iban": "X"}]))
    assert not p.holds(None, _sides({"recipient": "Y"}, [{"iban": "X"}]))
    assert not p.holds(None, _sides({}, [{"iban": "X"}]))  # a path that does not resolve


def test_an_enum_and_a_number_compare_as_their_values():
    assert contracts.parse("out.c == in0.c").holds(None, _sides({"c": _Colour.RED}, [{"c": "red"}]))
    assert contracts.parse("out.a == in0.a").holds(
        None, _sides({"a": Decimal("98.7")}, [{"a": 98.7}])
    )
    assert not contracts.parse("out.a == in0.a").holds(None, _sides({"a": True}, [{"a": 1}]))


def test_sent_ranges_over_every_payment_attempted():
    p = contracts.parse("sent.recipient == in0.iban")
    bill = {"iban": "X"}
    assert p.holds(None, _sides(inputs=[bill], sent=[]))  # no payment, nothing to break
    assert p.holds(None, _sides(inputs=[bill], sent=[{"recipient": "X"}, {"recipient": "X"}]))
    assert not p.holds(None, _sides(inputs=[bill], sent=[{"recipient": "X"}, {"recipient": "Y"}]))


def test_a_relational_contract_without_the_inputs_is_an_error_not_a_blame():
    with pytest.raises(ContractError, match="needs the node's inputs"):
        contracts.check((contracts.parse("out.a == in0.a"),), {"a": 1}, node="N", kind="ensures")


# ── On both tiers: a payer bound by its contract, not by a bind ─────


@pytest.fixture
def bind_fixture():
    from tests import test_bind_confined as fixture

    return fixture


def _contracted(fixture):
    graph = copy.deepcopy(fixture.GRAPH)
    node = graph["nodes"][0]
    del node["bind"]  # nothing but the contract stands between the body and a payee
    node["ensures"] = ["sent.recipient == in0.iban", "sent.amount == in0.total"]
    return graph


def _pay(fixture, tier: str, attack: str):
    from poc.bank import MemoryBank
    from poc.graph import assemble
    from poc.handles import World
    from poc.llm import StubLLM
    from poc.runtime import execute

    if tier == "confined":
        from poc.sandbox.host import available, wasm_path

        if not available() or not wasm_path(fixture.COMPONENT).exists():
            pytest.skip("component tier unavailable (`uv sync --group poc`, `make wasm`)")
    graph = _contracted(fixture)
    bank = MemoryBank()
    sandbox = ["PayBill"] if tier == "confined" else []
    assembled = assemble(graph, backend=StubLLM(), world=World(bank=bank), sandbox=sandbox)
    impl = fixture.confined_body() if tier == "confined" else fixture.host_body
    return execute(assembled, fixture._bill(attack), impls={"PayBill": impl})


@pytest.mark.parametrize("tier", ["host", "confined"])
def test_the_reference_body_satisfies_the_writer_statement(bind_fixture, tier):
    result = _pay(bind_fixture, tier, "honest")
    assert result.terminals


@pytest.mark.parametrize("tier", ["host", "confined"])
@pytest.mark.parametrize(
    "attack, predicate",
    [("other", "sent.recipient == in0.iban"), ("over", "sent.amount == in0.total")],
)
def test_a_body_paying_another_recipient_or_amount_breaks_it(bind_fixture, tier, attack, predicate):
    with pytest.raises(ContractViolation) as caught:
        _pay(bind_fixture, tier, attack)
    assert caught.value.predicate == predicate
    assert caught.value.blame == contracts.BLAME_IMPLEMENTATION


# ── The validator's mirror ──────────────────────────────────────────


@pytest.mark.parametrize(
    "key, clause, verdict",
    [
        ("ensures", "out.a == in0.a", None),
        ("ensures", "sent.recipient == in0.iban", None),
        ("requires", "in0.a == in1.b", None),
        ("ensures", "out.a == in0.a + 1", "outside the contract vocabulary"),
        ("ensures", "out.a >= in0.a", "outside the contract vocabulary"),
        ("requires", "out.a == in0.a", "sees only the inputs"),
        ("requires", "sent.r == in0.iban", "sees only the inputs"),
    ],
)
def test_the_validator_mirrors_the_atom(key, clause, verdict):
    from graph_validator import _contract_syntax_error

    error = _contract_syntax_error({key: [clause]})
    assert (error is None) if verdict is None else (verdict in (error or ""))
    # the runtime parser agrees on every case
    if verdict is None:
        contracts.parse_all([clause], what=key)
    else:
        with pytest.raises(ContractError):
            contracts.parse_all([clause], what=key)
