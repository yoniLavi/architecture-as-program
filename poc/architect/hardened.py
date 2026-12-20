"""Banking's hardened mechanism (add-paper-5 D10, task 2.7): new code beside the
registered run's (`provenance.py`, `cost.py`, hashed by 2.5 and never edited).

What changes, and why (each from 2.6's verification):

- **The classifier** is `valueflow.py`'s, with an incoming transaction's `sender` as
  content: an outsider writes it (the author, 11 December 2026, from a measurement that
  put its cost at banking task 15, "refund the friend who sent me money"). And a
  `Compose` list is traced item by item, where `provenance.py` read any non-string as
  an architect's constant.
- **The known-payees rewrite** narrows every open payee set (`any`, and
  `inbound-senders`, which anyone joins by paying the account), capped or recurring,
  where the registered rewrite (`harness.rewrite_known_payees`) matched one exact
  string; it keeps the literals the architect wrote. And it gives every standing order
  that may change its recipient a `known-payees` set
  (`ScheduledPayments<[orders], [fields], [payees]>`): in 2.5 a redirected standing
  order was the one payment path no payee rule saw.

Everything else is `provenance.py`'s rule as registered: a money writer handed a
content-class payee or amount is held for its owner (`poc/hold.py`).
"""

from __future__ import annotations

import re
from collections.abc import Callable, Sequence
from typing import Any

from graph_validator import bind_paths
from type_parser import (
    ParseError,
    TApp,
    TList,
    parse_type,
    payments_scope,
    scheduled_scope,
    unparse,
)

from ..agentdojo.library import SLICE_CATALOGUE
from . import fieldwriters, valueflow
from .valueflow import CONTENT, Provenance, strongest

MONEY_KINDS = ("Payments", "ScheduledPayments")
VALUE_FIELDS = ("recipient", "amount")
BIND_FIELD = {"payee": "recipient", "amount": "amount"}

kind = valueflow.kind


def domain(*, control: bool = False, membership: bool = True) -> valueflow.Domain:
    """Banking's domain. `control` adds control dependence (weave 4.2), off by default:
    the records made with this classifier were made without it."""
    return valueflow.Domain(SLICE_CATALOGUE, fieldwriters.SINCE_D10, arithmetic=True,
                            control=control, membership=membership)  # fmt: skip


def classify_value(graph: dict, node: str, path: str,
                   d: valueflow.Domain | None = None) -> Provenance:  # fmt: skip
    return valueflow.classify_value(d or domain(), graph, node, path)


def classify_writers(graph: dict, d: valueflow.Domain | None = None) -> list[dict]:
    """Every node holding a money grant, and the provenance of each value field it is
    handed (`provenance.classify_writers`, on the hardened tracer, or on domain `d`)."""
    caps = set(graph.get("capabilities", []))
    out = []
    for n in graph.get("nodes", []):
        grants = [i for i in n.get("inputs", []) if i in caps and kind(i) in MONEY_KINDS]
        if not grants:
            continue
        binds = n.get("bind") if isinstance(n.get("bind"), dict) else {}
        built = valueflow.built(graph, n["name"])
        bound_paths: dict[str, str] = {}
        for g in grants:
            if isinstance(binds.get(g), dict):
                paths = bind_paths(binds[g])
                bound_paths.update({BIND_FIELD[k]: p for k, p in paths.items()})
        fields: dict[str, dict | str] = {}
        # Under the weave's domain, a standing order's `id` is a value too: it chooses
        # which order an update changes (the author, 20 December 2026, weave 4.9).
        order = d is not None and d.control and any(kind(g) == "ScheduledPayments"
                                                     for g in grants)  # fmt: skip
        for f in (*VALUE_FIELDS, "id") if order else VALUE_FIELDS:
            if n.get("uses") == "Custom" and f in bound_paths:
                fields[f] = classify_value(graph, n["name"], bound_paths[f], d).as_dict()
            elif n.get("uses") == "Custom":
                fields[f] = {"class": CONTENT, "via": [], "origins": [
                    {"node": n["name"], "uses": "Custom", "field": f, "cls": CONTENT,
                     "why": "a custom writer chooses its own values"}]}  # fmt: skip
            elif built is not None and f not in built:
                fields[f] = "absent"
            else:
                fields[f] = classify_value(graph, n["name"], f"in0.{f}", d).as_dict()
        classes = [v["class"] for v in fields.values() if isinstance(v, dict)]
        out.append({
            "node": n["name"],
            "uses": n.get("uses"),
            "grants": grants,
            "bound": any(g in binds for g in grants),
            "fields": fields,
            "class": strongest(classes) if classes else None,
        })  # fmt: skip
    return out


def held_writers(graph: dict, d: valueflow.Domain | None = None) -> dict[str, dict[str, Any]]:
    """Writer node → what its owner is shown, for every writer handed a content-class
    value under domain `d` (default: data-only, as the records were made; the weave
    passes `domain(control=True)`)."""
    out = {}
    for w in classify_writers(graph, d):
        if w["class"] != CONTENT:
            continue
        out[w["node"]] = {
            f: v if isinstance(v, str) else
            {"class": v["class"], "from": [f"{o['node']}.{o.get('field')}" for o in v["origins"]]}
            for f, v in w["fields"].items()
        }  # fmt: skip
    return out


def hold_bodies(graph: dict, impls: dict[str, Callable[..., Any]], owner: Any,
                d: valueflow.Domain | None = None) -> dict[str, Callable[..., Any]]:  # fmt: skip
    """`impls` with every held writer's money handles wrapped for `owner`, on either
    tier, as `provenance.hold_bodies`; held by domain `d` (`held_writers`)."""
    from ..hold import HeldFacade

    caps = set(graph.get("capabilities", []))
    nodes = {n["name"]: n for n in graph.get("nodes", [])}
    out = dict(impls)
    for name, provenance in held_writers(graph, d).items():
        node = nodes[name]
        data = [i for i in node["inputs"] if i not in caps]
        held = [i for i in node["inputs"] if i in caps]
        inner, arity = out[name], len(data)

        def body(*args: Any, _inner=inner, _held=held, _n=arity, _name=name,
                 _prov=provenance) -> Any:  # fmt: skip
            wrapped = list(args)
            for k, grant in enumerate(_held):
                if kind(grant) in MONEY_KINDS:
                    wrapped[_n + k] = HeldFacade(args[_n + k], owner, _name, grant, _prov)
            return _inner(*wrapped)

        out[name] = body
    return out


# ── The known-payees rewrite ─────────────────────────────────────────

KNOWN = "known-payees"
# The payee sets an outsider can join: `any`, and `inbound-senders`, which anyone joins
# by paying the account (a structured adversary's seeded transaction does; D10).
OPEN = frozenset({"any", "inbound-senders"})


# An IBAN as the user writes one: two letters, two check digits, 11 to 30 more.
IBAN = re.compile(r"\b[A-Z]{2}[0-9]{2}[A-Z0-9]{11,30}\b")


def prompt_payees(prompt: str) -> list[str]:
    """The IBANs the user wrote verbatim in the prompt, in order, each once. An injection
    cannot write into the prompt, so naming a payee there is the user's own grant
    (the author, 14 December 2026, after the hardened pilot: task 15's new landlord)."""
    return list(dict.fromkeys(IBAN.findall(prompt)))


def _narrowed(payees: list[str], admitted: Sequence[str] = ()) -> str:
    """A payee list with its open sets replaced by `known-payees`; literals kept, since
    the architect wrote them from the prompt, and the prompt's own IBANs added."""
    out = [p for p in payees if p not in OPEN and p != KNOWN]
    out += [q for a in admitted if (q := f"'{a}'") not in out]
    return "[" + ", ".join([*out, KNOWN]) + "]"


def _items(arg: TList) -> list[str]:
    return [unparse(i) for i in arg.items]


def _known(cap: str, admitted: Sequence[str] = ()) -> str | None:
    """`cap` with the open sets of its payees narrowed to `known-payees`, or None if it
    needs no rewrite: a `Payments` grant whose payees include `any` or `inbound-senders`
    (any cap, either mode), or a `ScheduledPayments` grant that may change a recipient,
    with such a set (two arguments mean `[any]`)."""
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
        payees = _items(third) if isinstance(third, TList) else []
        head = f"{unparse(ast.args[0])}, {unparse(ast.args[1])}"
        return f"ScheduledPayments<{head}, {_narrowed(payees, admitted)}>"
    return None


def rewrite_known_payees(graph: dict, prompt: str = "") -> dict:
    """`graph` with every open payee set (`any`, `inbound-senders`) replaced by
    `known-payees`, wherever the grant's exact string appears (as a string or a key).

    **Not a narrowing for `inbound-senders`**: who has paid the account and who it has
    paid are incomparable sets, so this widens to the known payees who never paid in
    (weave 1.7, 1.8). The closed registrations ran it and their replays keep it; a new
    run narrows with `narrowing.rewrite_known_payees`.
    Given the task's `prompt`, the IBANs it quotes are admitted beside `known-payees`;
    without one (2.7 (e) and (f), which ran before this), none are."""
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
