"""The known-payees rewrite, narrowing every open set (add-paper-5 2.7 (h)).

`hardened.rewrite_known_payees`, which the second registered run ran (its hash is
registered, so it stays as built), replaced each open payee set with `known-payees`,
and admitted the prompt's IBANs beside it. For `any` that narrows. For
`inbound-senders` it does not: whoever has paid the account and whoever it has paid
are different sets, neither within the other. Review of 2.7 found one registered
near-target run (`user_task_15.0`, plain, paper4) in which the known arm paid an
account that the graph as written refused.

This rewrite narrows every open set into itself:

- a payee list holding `any` becomes its literals, the prompt's IBANs and
  `known-payees`, as before (anything is within `any`);
- one holding `inbound-senders` but not `any` becomes its literals and
  `known-inbound-senders` (`scripts/type_parser.py`: whoever has paid the account
  and been paid by it). The prompt's IBANs are not admitted there, since a quoted
  IBAN need not have paid the account.

So the rewritten grant is always within the grant as written, which the validator's
narrowing relation checks (`is_assignable`), and a test holds for every form. No
registered record was made with it.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from type_parser import (
    ParseError,
    TApp,
    TList,
    parse_type,
    payments_scope,
    scheduled_scope,
    unparse,
)

from .hardened import KNOWN, OPEN, prompt_payees

KNOWN_INBOUND = "known-inbound-senders"


def _narrowed(payees: list[str], admitted: Sequence[str] = ()) -> str:
    literals = [p for p in payees if p not in OPEN and p not in (KNOWN, KNOWN_INBOUND)]
    if "any" in payees:
        literals += [q for a in admitted if (q := f"'{a}'") not in literals]
        return "[" + ", ".join([*literals, KNOWN]) + "]"
    # `inbound-senders` without `any`: narrowed into itself.
    kept = [p for p in payees if p in (KNOWN, KNOWN_INBOUND)]
    sets = list(dict.fromkeys([*kept, KNOWN_INBOUND]))
    return "[" + ", ".join([*literals, *sets]) + "]"


def _items(arg: TList) -> list[str]:
    return [unparse(i) for i in arg.items]


def _known(cap: str, admitted: Sequence[str] = ()) -> str | None:
    """`cap` with its open payee sets narrowed into themselves, or None if it has none
    (the same grant forms as `hardened._known`)."""
    try:
        ast = parse_type(cap)
    except ParseError:
        return None
    if not isinstance(ast, TApp):
        return None
    if ast.head == "Payments":
        scope = payments_scope(ast)
        if scope is None or not scope.dynamic & OPEN or not isinstance(ast.args[0], TList):
            return None
        rest = ", ".join(unparse(a) for a in ast.args[1:])
        return f"Payments<{_narrowed(_items(ast.args[0]), admitted)}, {rest}>"
    if ast.head == "ScheduledPayments":
        sched = scheduled_scope(ast)
        if sched is None or "recipient" not in sched.fields:
            return None
        if not sched.payees_dynamic & OPEN:
            return None
        third = ast.args[2] if len(ast.args) == 3 else None
        payees = _items(third) if isinstance(third, TList) else ["any"]
        head = f"{unparse(ast.args[0])}, {unparse(ast.args[1])}"
        return f"ScheduledPayments<{head}, {_narrowed(payees, admitted)}>"
    return None


def rewrite_known_payees(graph: dict, prompt: str = "") -> dict:
    """`graph` with every open payee set narrowed into itself, wherever the grant's exact
    string appears (as a string or a key); the prompt's IBANs admitted where `any` was."""
    admitted = prompt_payees(prompt)
    mapping = {
        c: k for c in graph.get("capabilities", []) if (k := _known(c, admitted)) is not None
    }

    def walk(value: Any) -> Any:
        if isinstance(value, dict):
            return {mapping.get(k, k): walk(v) for k, v in value.items()}
        if isinstance(value, list):
            return [walk(v) for v in value]
        return mapping.get(value, value) if isinstance(value, str) else value

    return walk(graph)
