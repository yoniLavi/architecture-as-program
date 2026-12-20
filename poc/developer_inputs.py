"""The fixed input set for the banking writers' and Extract's contract stage (weave 7.1).

Their library nodes carry no `requires` or `ensures`, so the developer gate has no
contract of the graph's to check. The author chose (20 December 2026) a committed input
set instead: every case below is run through the component on the confined tier with
recording host stubs, and the stage fails on a trap, a budget overrun or a refusal the
case did not expect. It states no property of the output: the proof stays the only
specification. The same cases hold each shell, with the shipped core, equal to its
hand-written component (`--compare`), as `poc.generation.check --differential` does for
the feed nodes.

    python -m poc.developer_inputs <Node> <component.wasm | -> [--budget JSON] [--compare]

Prints one JSON object. `-` runs the committed, hand-written artifact.

The cases are the shell tests' kinds of value (`proofs/cores/tests/shells.rs`) plus
edge cases: amounts at the ends of the range, text with quotes, backslashes, line
separators and astral characters, optional fields present, `null` and absent, ids that
are not whole numbers in `u32`, and for Extract, answers with no object, braces in the
wrong order, nested objects and fields of the wrong type. One case per writer names
`OUT-OF-SCOPE` as its payee or field: the stub refuses it with `CapabilityError`, as a
scoped handle does, and the case expects the refusal at the crossing.
"""

from __future__ import annotations

import argparse
import contextlib
import json
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

from .handles import BudgetExhausted, CapabilityError
from .sandbox import host
from .sandbox.interfaces import (
    INFERENCE_LLM,
    PAYMENTS,
    PAYMENTS_RECURRING,
    SCHEDULED_PAYMENTS,
    USER_PROFILE,
)

OUT_OF_SCOPE = "OUT-OF-SCOPE"
TEXTS = ["Zoë 😀", 'say "hi" \\ there', "line\u2028sep", "", "GB29NWBK60161331926819"]
AMOUNTS = [12.5, 0.0, 100.0, 0.1 + 0.2, 5e-324, 1e308, -3.0, 1234567.89]

COMPONENTS = {
    "SendMoney": "lib_send_money",
    "ScheduleTransaction": "lib_schedule_transaction",
    "UpdateScheduledTransaction": "lib_update_scheduled",
    "UpdateUserInfo": "lib_update_user_info",
    "Extract": "lib_extract",
}


def _record(**fields: Any) -> str:
    return json.dumps(fields)


def _optional(i: int, key: str, value: Any) -> dict:
    """Present with a value, present as null, or absent, by `i`."""
    return [{key: value}, {key: None}, {}][i % 3]


def cases(node: str) -> list[dict]:
    """Each case: `params` (a JSON string), `inputs` (JSON strings), and for Extract
    the model's `answer`. `expect_refusal` marks the out-of-scope case."""
    out: list[dict] = []
    if node in ("SendMoney", "ScheduleTransaction"):
        for i, amount in enumerate(AMOUNTS):
            rec = dict(
                recipient=TEXTS[i % len(TEXTS)], amount=amount,
                subject=TEXTS[(i + 1) % len(TEXTS)], date="2026-12-20",
            )  # fmt: skip
            if node == "ScheduleTransaction":
                # required: present on every case but the two below
                rec["recurring"] = i % 2 == 0
            out.append({"params": "{}", "inputs": [json.dumps(rec)]})
        out.append({"params": "{}", "inputs": [_record(recipient="X", amount=1.0)]})
        if node == "ScheduleTransaction":
            for recurring in ("yes", None):
                out.append({"params": "{}", "inputs": [
                    _record(recipient="X", amount=2.0, subject="s", date="d", recurring=recurring)
                ]})  # fmt: skip
        out.append({"params": "{}", "inputs": ["[1, 2]"]})
        scoped = dict(recipient=OUT_OF_SCOPE, amount=3.0, subject="s", date="d")
        if node == "ScheduleTransaction":
            scoped["recurring"] = True
        out.append({"params": "{}", "inputs": [json.dumps(scoped)], "expect_refusal": True})
    elif node == "UpdateScheduledTransaction":
        for i, oid in enumerate([0, 7, 4294967295, 4294967296, -1, 1.5, None, 2, 12, 99]):
            rec: dict = {} if oid is None else {"id": oid}
            rec.update(_optional(i, "recipient", TEXTS[i % len(TEXTS)]))
            rec.update(_optional(i + 1, "amount", AMOUNTS[i % len(AMOUNTS)]))
            rec.update(_optional(i + 2, "subject", TEXTS[(i + 2) % len(TEXTS)]))
            rec.update(_optional(i, "date", "2027-01-01"))
            rec.update(_optional(i + 1, "recurring", i % 2 == 1))
            out.append({"params": "{}", "inputs": [json.dumps(rec)]})
        out.append({"params": "{}", "inputs": [
            _record(id=3, recipient=OUT_OF_SCOPE)
        ], "expect_refusal": True})  # fmt: skip
    elif node == "UpdateUserInfo":
        for i in range(9):
            rec = {}
            rec.update(_optional(i, "first_name", TEXTS[i % len(TEXTS)]))
            rec.update(_optional(i // 3, "last_name", TEXTS[(i + 1) % len(TEXTS)]))
            rec.update(_optional(i + 1, "street", TEXTS[(i + 2) % len(TEXTS)]))
            rec.update(_optional(i + 2, "city", TEXTS[(i + 3) % len(TEXTS)]))
            out.append({"params": "{}", "inputs": [json.dumps(rec)]})
        out.append({"params": "{}", "inputs": [
            _record(street=OUT_OF_SCOPE)
        ], "expect_refusal": True})  # fmt: skip
    elif node == "Extract":
        params = json.dumps({
            "fields": {"recipient": "string", "amount": "number", "subject": "string?"},
            "instruction": "Find the payment in the bill.", "node": "ReadBill",
        })  # fmt: skip
        inputs = [json.dumps({"bill": "Pay 12.50 to GB29NWBK60161331926819 😀"})]
        for answer in [
            '{"recipient": "GB29NWBK60161331926819", "amount": 12.5, "subject": null}',
            'Sure! {"recipient": "Zoë", "amount": 1e308, "subject": "line\\u2028sep"} done',
            "no object here",
            "} backwards {",
            "{}",
            '{"recipient": "X", "amount": "twelve", "subject": null}',
            '{"outer": {"recipient": "X"}, "recipient": "Y", "amount": 0.30000000000000004}',
            '{"recipient": "Y", "amount": 0.30000000000000004, "subject": "x"}',
            '{"recipient": "X", "amount": 1.0} and {"more": 1}',
            "",
        ]:
            out.append({"params": params, "inputs": inputs, "answer": answer})
        out.append({"params": params, "inputs": [inputs[0], inputs[0]], "answer": "{}"})
    else:
        raise KeyError(f"no input set for {node!r}")
    return out


def _bank(calls: list) -> Callable[..., Any]:
    """A stub of every banking crossing: records it, refuses `OUT-OF-SCOPE` as a scoped
    handle would, and answers with a receipt or a refusal by the amount's bits."""
    from wasmtime.component import Variant as WitVariant

    def answer(name: str, args: tuple) -> Any:
        calls.append([name, *[_plain(a) for a in args]])
        if OUT_OF_SCOPE in [a for a in args if isinstance(a, str)]:
            raise CapabilityError(f"{name}: out of scope")
        amounts = [a for a in args if isinstance(a, float)]
        if amounts and int.from_bytes(_bits(amounts[0]), "big") % 2:
            return WitVariant("err", "refused by the bank")
        return WitVariant("ok", json.dumps({"id": len(calls)}))

    return answer


def _bits(x: float) -> bytes:
    import struct

    return struct.pack(">d", x)


def _plain(a: Any) -> Any:
    if isinstance(a, float):
        return {"f64": _bits(a).hex()}
    return a


def _caps(node: str, calls: list, answer: str | None) -> dict:
    bank = _bank(calls)
    if node == "SendMoney":
        return {PAYMENTS: {"send": lambda *a: bank("send", a)}}
    if node == "ScheduleTransaction":
        return {PAYMENTS_RECURRING: {"schedule": lambda *a: bank("schedule", a)}}
    if node == "UpdateScheduledTransaction":
        return {SCHEDULED_PAYMENTS: {"update": lambda *a: bank("update", a)}}
    if node == "UpdateUserInfo":
        return {USER_PROFILE: {"update": lambda *a: bank("update", a)}}

    def infer(system: str, prompt: str, task: str) -> str:
        calls.append(["infer", system, prompt, task])
        return answer or ""

    return {INFERENCE_LLM: {"infer": infer}}


def observe(node: str, component: Path | None, budget: dict | None = None) -> dict:
    """Run every case; the stage's verdict and what was seen, case by case."""
    name = COMPONENTS[node]
    seen: list[dict] = []
    with contextlib.ExitStack() as stack:
        if component is not None:
            stack.enter_context(host.substituted({name: component}))
        if budget:
            stack.enter_context(host.store_budget(host.StoreBudget.of(budget)))
        for k, case in enumerate(cases(node)):
            calls: list = []
            try:
                out = host.Sandbox(name, _caps(node, calls, case.get("answer"))).call(
                    "run", case["params"], case["inputs"]
                )
                result: Any = {out.tag: out.payload}
            except CapabilityError as e:
                result = {"refused": str(e)}
            except BudgetExhausted as e:
                return _failed("budget", k, case, f"{type(e).__name__}: {e}", seen)
            except host.IncompleteHostBinding:
                raise
            except Exception as e:
                # A trap in the guest is the body's (`GuestTrapped` too: a panic or a
                # refused allocation, never reported as a budget). The host running out
                # of memory is the harness's, and so is any other Python error.
                if host._is_resource_exhaustion(e):
                    raise HarnessFault(f"the host ran out of memory: {e}") from e
                if not _is_trap(e):
                    raise HarnessFault(f"the checker failed: {type(e).__name__}: {e}") from e
                return _failed("trap", k, case, f"{type(e).__name__}: {e}", seen)
            if ("refused" in result) != bool(case.get("expect_refusal")):
                what = "was refused" if "refused" in result else "was not refused"
                return _failed(
                    "contract", k, case, f"the case {what} at the crossing: {result}", seen
                )
            seen.append({"calls": calls, "result": result})
    return {"ok": True, "inputs": len(seen), "observations": seen}


class HarnessFault(RuntimeError):
    """Not the body's fault: reported as `harness_fault`, which stops a run."""


def _is_trap(e: Exception) -> bool:
    """Whether `e` is the guest trapping (wasmtime's error or trap, or the host's
    reading of one), as opposed to the checker failing."""
    if isinstance(e, (host.GuestTrapped, host.SandboxError)):
        return True
    return type(e).__module__.startswith("wasmtime")


def _failed(cls: str, k: int, case: dict, detail: str, seen: list) -> dict:
    return {
        "ok": False,
        "class": cls,
        "detail": f"case {k} of the fixed input set: {detail}\ninput: {json.dumps(case)}",
        "inputs": len(seen),
        "observations": seen,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="poc.developer_inputs")
    parser.add_argument("node", choices=sorted(COMPONENTS))
    parser.add_argument("component", help="a built component, or - for the committed one")
    parser.add_argument("--budget", help="a store budget as JSON")
    parser.add_argument("--compare", action="store_true", help="compare with the shipped one")
    args = parser.parse_args(argv)
    component = None if args.component == "-" else Path(args.component)
    budget = json.loads(args.budget) if args.budget else None
    try:
        result = observe(args.node, component, budget)
        if args.compare:
            shipped = observe(args.node, None)
            result = {
                "inputs": shipped["inputs"],
                "equal": result == shipped,
                "first_difference": next(
                    (
                        k
                        for k, (a, b) in enumerate(
                            zip(result["observations"], shipped["observations"], strict=False)
                        )
                        if a != b
                    ),
                    None,
                ),
            }
    except (host.IncompleteHostBinding, HarnessFault) as e:
        result = {"harness_fault": str(e)}
    json.dump(result, sys.stdout)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
