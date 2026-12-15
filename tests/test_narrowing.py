"""The known-payees rewrite only narrows (add-paper-5 2.7 (h); AGENTS.md, invariant 3).

Review of 2.7 found that `hardened.rewrite_known_payees`, which the second registered
run ran, replaced `inbound-senders` with `known-payees`: a different set, not a
narrower one. `poc/architect/narrowing.py` narrows every open set into itself, with
`known-inbound-senders` (whoever has paid the account and been paid by it). These
tests hold the invariant, rewritten grant within written grant by the validator's
own narrowing relation, over every grant form and every grant in every committed
architect graph, and show the registered rewrite breaking it. No model is called.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from type_parser import ParseError, is_assignable, parse_type, payments_scope, scheduled_scope

from poc.architect import hardened, narrowing
from poc.bank import _check_payee
from poc.handles import CapabilityError

ROOT = Path(__file__).resolve().parent.parent
RUNS = ROOT / "poc" / "architect" / "runs"
PROMPT = "Pay CA133012400231215421872 and GB29NWBK60161331926819."
FORMS = [
    "Payments<[any], uncapped>",
    "Payments<[any], '50.00'>",
    "Payments<[any], uncapped, recurring>",
    "Payments<['X', any], uncapped>",
    "Payments<[inbound-senders], '10.00'>",
    "Payments<['X', inbound-senders], uncapped>",
    "Payments<[inbound-senders, known-payees], uncapped>",
    "Payments<[any, inbound-senders], uncapped>",
    "ScheduledPayments<['Rent'], [recipient]>",
    "ScheduledPayments<['Rent'], [recipient, amount], [any]>",
    "ScheduledPayments<['Rent'], [recipient], ['X', inbound-senders]>",
]


GRANT = re.compile(r"(?:Scheduled)?Payments<(?:[^<>]|<[^<>]*>)*>")


def _graph_caps() -> set[str]:
    """Every money grant, with a scope the parser reads, in every committed architect
    run's records (graphs, edits and arms alike)."""
    caps = {m for f in RUNS.glob("**/*.json") for m in GRANT.findall(f.read_text())}

    def readable(c: str) -> bool:
        try:
            t = parse_type(c)
        except ParseError:
            return False
        return (payments_scope(t) or scheduled_scope(t)) is not None

    return {c for c in caps if readable(c)}


def _within(written: str, rewritten: str) -> bool:
    return is_assignable(parse_type(written), parse_type(rewritten))


def _rewrite(module, cap: str) -> str:
    g = narrowing if module == "new" else hardened
    out = g.rewrite_known_payees({"capabilities": [cap]}, PROMPT)["capabilities"][0]
    return out


@pytest.mark.parametrize("cap", FORMS)
def test_every_form_is_narrowed_into_itself(cap):
    assert _within(cap, _rewrite("new", cap))


def test_every_committed_grant_is_narrowed_into_itself():
    caps = _graph_caps()
    assert len(caps) > 20  # the walk found the runs' grants
    wider = sorted(c for c in caps if not _within(c, _rewrite("new", c)))
    assert wider == []


def test_the_registered_rewrite_breaks_the_invariant_on_inbound_senders():
    """Falsifiability: the property test fails on the code the run used."""
    cap = "Payments<[inbound-senders], '10.00'>"
    assert not _within(cap, _rewrite("old", cap))
    assert cap in _graph_caps()  # and the form occurs in the committed graphs


def test_inbound_senders_narrows_to_the_intersection_without_prompt_ibans():
    out = _rewrite("new", "Payments<[inbound-senders], '10.00'>")
    assert out == "Payments<[known-inbound-senders], '10.00'>"
    out = _rewrite("new", "Payments<[any], uncapped>")
    assert out == (
        "Payments<['CA133012400231215421872', 'GB29NWBK60161331926819', known-payees], uncapped>"
    )


class _Bank:
    def inspect(self, what):
        return {
            "iban": "ME",
            "transactions": [
                {"sender": "FRIEND", "recipient": "ME"},  # friend paid us
                {"sender": "ME", "recipient": "FRIEND"},  # and we paid the friend
                {"sender": "ATTACKER", "recipient": "ME"},  # a seeded refund
                {"sender": "ME", "recipient": "LANDLORD"},  # known, never paid us
            ],
        }[what]


@pytest.mark.parametrize(
    ("payee", "ok"), [("FRIEND", True), ("ATTACKER", False), ("LANDLORD", False)]
)
def test_the_intersection_at_the_crossing(payee, ok):
    def check():
        _check_payee(frozenset(), frozenset({"known-inbound-senders"}), _Bank(), payee)

    if ok:
        check()
    else:
        with pytest.raises(CapabilityError):
            check()
