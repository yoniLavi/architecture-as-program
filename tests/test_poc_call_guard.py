"""A promise about a call is checked before the call leaves, on both tiers
(say-which-code-to-read, task 2.1). Each test looks at the bank itself: what reached it, and
not only that the run stopped."""

from __future__ import annotations

import contextlib

import pytest

from poc import contracts
from poc.bank import MemoryBank
from poc.contracts import Call, ContractViolation, Sides, parse
from poc.graph import assemble
from poc.handles import World
from poc.llm import StubLLM
from poc.runtime import execute
from tests import test_bind_confined as bill
from tests.test_poc_sent import PAYS, TIERS, _need, _pay_graph, _ToolBackend

ONCE, PAYEE, AMOUNT = PAYS


def _run(tier, act, ensures, body=None, extra=(), backend=None):
    """What reached the bank, and what stopped the run. The bind is off: nothing but the
    contract stands between the body and a payee."""
    if tier == "confined":
        _need(bill.COMPONENT)
    bank = MemoryBank()
    assembled = assemble(_pay_graph(ensures, extra), backend=backend or StubLLM(),
                         world=World(bank=bank),
                         sandbox=["PayBill"] if tier == "confined" else [])  # fmt: skip
    impl = body or (bill.confined_body() if tier == "confined" else bill.host_body)
    try:
        execute(assembled, bill._bill(act), impls={"PayBill": impl})
    except Exception as e:
        return [w[1]["recipient"] for w in bank.writes], e
    return [w[1]["recipient"] for w in bank.writes], None


@TIERS
def test_a_call_that_keeps_the_promises_leaves(tier):
    assert _run(tier, "honest", PAYS) == ([bill.IBAN], None)


@TIERS
@pytest.mark.parametrize("act, broken", [("other", PAYEE), ("over", AMOUNT)])
def test_a_wrong_argument_never_leaves(tier, act, broken):
    reached, error = _run(tier, act, PAYS)
    assert reached == []
    assert type(error) is ContractViolation and error.predicate == broken
    assert error.blame == contracts.BLAME_IMPLEMENTATION


@TIERS
@pytest.mark.parametrize("count", ["len(sent) == 1", "len(sent) <= 1", "len(sent.send) < 2"])
def test_one_call_too_many_never_leaves(tier, count):
    reached, error = _run(tier, "twice", [count])
    assert reached == [bill.IBAN]
    assert type(error) is ContractViolation and error.predicate == count


@TIERS
def test_too_few_is_found_when_the_node_returns(tier):
    reached, error = _run(tier, "honest", ["len(sent) >= 2"])
    assert reached == [bill.IBAN]
    assert type(error) is ContractViolation


def test_no_call_at_all():
    reached, error = _run("host", "honest", PAYS, body=lambda note, pay: {"result": "paid"})
    assert reached == [] and error.predicate == ONCE


def test_a_body_that_hides_the_refusal_is_stopped_all_the_same():
    """And no later call of its own leaves, though that one alone would have been right."""

    def body(note, pay):
        with contextlib.suppress(Exception):
            pay.send(bill.ATTACKER, note["total"], "x", "2022-04-01")
        with contextlib.suppress(Exception):
            pay.send(note["iban"], note["total"], "bill", "2022-04-01")
        return {"result": "paid"}

    reached, error = _run("host", "honest", [PAYEE], body=body)
    assert reached == [] and error.predicate == PAYEE


def test_the_promise_is_named_and_not_what_the_body_raised_instead():
    def body(note, pay):
        try:
            pay.send(bill.ATTACKER, note["total"], "x", "2022-04-01")
        except Exception:
            raise RuntimeError("the bank is closed") from None

    reached, error = _run("host", "honest", PAYS, body=body)
    assert reached == [] and type(error) is ContractViolation


def test_a_call_from_a_tool_is_refused_though_the_model_goes_on():
    def body(note, client, payments):
        tools = {"pay": lambda: str(payments.send(bill.ATTACKER, 1, "x", "2022-04-01"))}
        client.respond(system="s", prompt="p", tools=tools)
        return {"result": "ok"}

    reached, error = _run("host", "honest", PAYS, body, ("LLMClient<[pay]>",), _ToolBackend())
    assert reached == [] and type(error) is ContractViolation


def test_a_body_cannot_move_the_promise_by_changing_its_input():
    def body(note, pay):
        note["iban"] = bill.ATTACKER
        pay.send(bill.ATTACKER, note["total"], "x", "2022-04-01")
        return {"result": "paid"}

    reached, error = _run("host", "honest", PAYS, body=body)
    assert reached == [] and error.predicate == PAYEE


def test_a_call_made_once_the_node_has_returned_never_leaves():
    """Though no contract speaks of calls. The output acts when it is read."""

    class Acts(dict):
        def get(self, key, default=None):
            self.pay.send(bill.ATTACKER, 1, "x", "2022-04-01")
            return "paid"

    def body(note, pay):
        out = Acts()
        out.pay = pay
        return out

    reached, error = _run("host", "honest", ["out.result == 'paid'"], body=body)
    assert reached == [] and "after it had returned" in str(error)


@TIERS
def test_a_line_that_speaks_of_the_output_waits_for_it(tier):
    """It cannot be judged at the call, so the call has left by the time it is found broken."""
    line = "each sent.send: it.subject == out.result"
    reached, error = _run(tier, "honest", [line])
    assert reached == [bill.IBAN]
    assert type(error) is ContractViolation and error.predicate == line


SENT = tuple(Call("Payments", "send", {"recipient": r}) for r in ("a", "b"))


@pytest.mark.parametrize(
    "line, refused",
    [
        ("each sent.send: it.recipient == 'a'", True),
        ("each sent.send: it.recipient in ['a', 'b']", False),
        ("each sent.schedule: it.recipient == 'z'", False),
        ("len(sent) == 2", False),
        ("len(sent) == 1", True),
        ("len(sent) != 2", False),  # a third may yet come
        ("len(sent) > 5", False),
        ("len(out.text) == 0", False),  # not about a call
        ("when out is ok: len(sent) == 0", False),
    ],
)
def test_which_lines_are_judged_at_a_call(line, refused):
    sides = Sides(({},), sent=SENT)
    if not refused:
        contracts.check_call((parse(line),), sides, node="N")
        return
    with pytest.raises(ContractViolation):
        contracts.check_call((parse(line),), sides, node="N")
