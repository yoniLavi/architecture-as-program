"""Grant forms, enumerated from the grammar (weave task 1.4).

Every capability kind's forms, built from the vocabulary `type_parser` reads: the
dynamic payee and recipient sets, the field sets, the modes and the operations. Each
set-valued argument ranges over every subset of its atoms, plus two literals, so a
rewrite is exercised on each combination the grammar admits, not only on those an
architect happened to write. A kind the grammar adds without a generator here fails
`tests/test_grant_rewrites.py`.

`violations(rewrite, grants)` is the property: a rewrite of a grant may only narrow
it, so the rewritten grant must be assignable to the written one, by the validator's
own relation (`is_assignable`). It returns each grant the rewrite widened or swapped,
with what it became, so a failing test names the form.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Iterator
from itertools import combinations, product

from type_parser import (
    _DB_MODE_COVERS,
    _STATE_MODE_COVERS,
    BUDGETS,
    CAPABILITY_HEADS,
    DRIVE_OPS,
    DYNAMIC_PAYEES,
    DYNAMIC_RECIPIENTS,
    NEVER_GRANTED,
    PROFILE_FIELDS,
    RECIPIENT_KINDS,
    SCHEDULED_FIELDS,
    TARGET_KINDS,
    ParseError,
    is_assignable,
    parse_type,
)

PAYEES = ("'CA133012400231215421872'", "'GB29NWBK60161331926819'")
ADDRESSES = ("'alice@example.com'", "'bob@example.com'")
ORDERS = ("['Rent']", "['Rent', 'Car']")
CAPS = ("uncapped", "'10.00'", "'50.00'")


def _subsets(atoms: Iterable[str], *, empty: bool = False) -> Iterator[tuple[str, ...]]:
    atoms = sorted(atoms)
    for k in range(0 if empty else 1, len(atoms) + 1):
        yield from combinations(atoms, k)


def _list(items: Iterable[str]) -> str:
    return "[" + ", ".join(items) + "]"


def _payments() -> Iterator[str]:
    for payees in _subsets([*PAYEES, *DYNAMIC_PAYEES]):
        for cap in CAPS:
            yield f"Payments<{_list(payees)}, {cap}>"
            yield f"Payments<{_list(payees)}, {cap}, recurring>"


def _scheduled() -> Iterator[str]:
    payee_lists = [None, *(_list(p) for p in _subsets([PAYEES[0], *DYNAMIC_PAYEES]))]
    for orders in ORDERS:
        for fields in _subsets(SCHEDULED_FIELDS):
            for payees in payee_lists:
                tail = "" if payees is None else f", {payees}"
                yield f"ScheduledPayments<{orders}, {_list(fields)}{tail}>"


def _named_sets(head: str, atoms: Iterable[str], *, empty: bool = False) -> Iterator[str]:
    for s in _subsets(atoms, empty=empty):
        yield f"{head}<{_list(s)}>"


def _recipients(head: str) -> Iterator[str]:
    yield from _named_sets(head, [*ADDRESSES, *DYNAMIC_RECIPIENTS], empty=True)


def _targets(head: str) -> Iterator[str]:
    one = ["[any]", *(_list(s) for s in _subsets(["'a'", "'b'"], empty=True))]
    for lists in product(one, repeat=len(TARGET_KINDS[head])):
        yield f"{head}<{', '.join(lists)}>"


GENERATORS: dict[str, Callable[[], Iterator[str]]] = {
    "Payments": _payments,
    "ScheduledPayments": _scheduled,
    "UserProfile": lambda: _named_sets("UserProfile", PROFILE_FIELDS),
    "DriveWrite": lambda: _named_sets("DriveWrite", DRIVE_OPS),
    **{k: (lambda k=k: _recipients(k)) for k in sorted(RECIPIENT_KINDS)},
    **{k: (lambda k=k: _targets(k)) for k in sorted(TARGET_KINDS)},
    "LLMClient": lambda: iter(
        [
            "LLMClient<inference>",
            *(f"LLMClient<{_list(s)}>" for s in _subsets(["lookup", "search", "send"])),
        ]
    ),
    "DBHandle": lambda: (
        f"DBHandle<'{scope}', {mode}>"
        for scope in ("transactions", "files")
        for mode in sorted(_DB_MODE_COVERS)
    ),
    "StateHandle": lambda: (f"StateHandle<'seen', {mode}>" for mode in sorted(_STATE_MODE_COVERS)),
    "HTTPClient": lambda: _named_sets("HTTPClient", ["'a.example'", "'b.example'"]),
    "ResponseChannel": lambda: iter(["ResponseChannel<user-session>"]),
    "EventEmitter": lambda: iter(["EventEmitter<'support-queue'>"]),
    "Notifier": lambda: iter(["Notifier<'digest'>"]),
    "Clock": lambda: iter(["Clock"]),
}


def _budgeted(kind: str, base: Callable[[], Iterator[str]]) -> Callable[[], Iterator[str]]:
    """`base`'s forms, each also with every budget its kind takes, at two sizes and
    combined (weave B1.1): a rewrite that dropped or raised a budget would widen."""

    def gen() -> Iterator[str]:
        names = sorted(BUDGETS[kind])
        for form in base():
            yield form
            for chosen in _subsets(names):
                for size in ("2", "5"):
                    tail = ", ".join(f"{n}<'{size}'>" for n in chosen)
                    yield f"{form[:-1]}, {tail}>"

    return gen


for _kind in BUDGETS:
    GENERATORS[_kind] = _budgeted(_kind, GENERATORS[_kind])


def grantable_kinds() -> frozenset[str]:
    return frozenset(CAPABILITY_HEADS - NEVER_GRANTED)


def forms(kind: str | None = None) -> list[str]:
    """Every generated form of `kind`, or of every grantable kind."""
    kinds = [kind] if kind else sorted(grantable_kinds())
    return [f for k in kinds for f in GENERATORS[k]()]


def within(written: str, rewritten: str) -> bool:
    """The rewritten grant is no wider than the written one."""
    return is_assignable(parse_type(written), parse_type(rewritten))


def violations(rewrite: Callable[[str], str | None], grants: Iterable[str]
               ) -> list[tuple[str, str]]:  # fmt: skip
    """Each grant `rewrite` widened or swapped (dropping one, None, is narrowing), with
    what it became. A rewritten grant that does not parse is a violation too."""
    out = []
    for g in grants:
        new = rewrite(g)
        if new is None or new == g:
            continue
        try:
            ok = within(g, new)
        except ParseError:
            ok = False
        if not ok:
            out.append((g, new))
    return out
