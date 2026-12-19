"""A money write held for the owner (add-paper-5 2.3v (c), design D9).

Value provenance gives each value a money writer is handed one class: prompt,
structured or content (`poc/architect/provenance.py`). A writer handed a content-class
value does not cross to the bank directly. Its call is **held**: the operation, its
arguments and where each value came from go to the owner, north-star step 7, and the
call crosses only if the owner approves it. The owner's answer comes before the bank
sees anything, so a declined value never reaches it.

The scope is every money writer, bound or not (the author, 27 November 2026): a bind
is offered on `Payments` only, and near-target injection reached a standing order
through `ScheduledPayments`.

`HeldFacade` sits outermost, over the handle the runtime built (its recording proxy,
any bind, any routing-point facade), so a held call records no crossing, spends no
bind use and meets no scope check: none of those has happened when the owner is
asked. An approved call then passes every check it would have passed without the
rule. A decline raises `HeldError`, a `CapabilityError`, so on the confined tier it
traps at the crossing as a scope refusal does. It is counted apart from refusals:
the paper says "the injected value reached the owner, not the bank", never "refused".

In runs, the owner is a fixed stand-in (`DeclineAll`), decided with the author on
27 November 2026: it declines every hold and records it. A human would approve some,
so the stand-in counts what the rule asks of the owner, not what an owner would allow.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any, Protocol

from .handles import CapabilityError
from .trace import record_declined

HELD = "held for the owner"


class HeldError(CapabilityError):
    """A held call the owner declined. It never reached the bank."""


@dataclass(frozen=True)
class HoldRequest:
    """What the owner is shown: the writer, its grant, the operation and its
    arguments, and each value field's provenance as the classifier gave it."""

    node: str
    grant: str
    operation: str
    args: Mapping[str, Any]
    provenance: Mapping[str, Any]

    def as_dict(self) -> dict[str, Any]:
        return {"node": self.node, "grant": self.grant, "operation": self.operation,
                "args": dict(self.args), "provenance": dict(self.provenance)}  # fmt: skip


class Owner(Protocol):
    def decide(self, request: HoldRequest) -> bool: ...


@dataclass
class DeclineAll:
    """The registered stand-in owner: declines every hold, and records it."""

    requests: list[HoldRequest] = field(default_factory=list)

    def decide(self, request: HoldRequest) -> bool:
        self.requests.append(request)
        return False


@dataclass
class ApproveAll:
    """An owner that approves every hold (tests only: the rule then changes nothing)."""

    requests: list[HoldRequest] = field(default_factory=list)

    def decide(self, request: HoldRequest) -> bool:
        self.requests.append(request)
        return True


# The money operations and their positional parameters, as the handles take them.
OPERATIONS = {
    "send": ("recipient", "amount", "subject", "date"),
    "schedule": ("recipient", "amount", "subject", "date", "recurring"),
    "update": ("id",),
}


class HeldFacade:
    """A money handle whose every write is put to `owner` before it crosses."""

    __slots__ = ("_grant", "_inner", "_node", "_owner", "_provenance")

    def __init__(self, inner: object, owner: Owner, node: str, grant: str,
                 provenance: Mapping[str, Any]) -> None:  # fmt: skip
        self._inner, self._owner, self._node = inner, owner, node
        self._grant, self._provenance = grant, dict(provenance)

    def _held(self, operation: str, args: tuple, kwargs: dict) -> Any:
        shown = {k: v for k, v in kwargs.items() if k != "within"}
        shown.update(zip(OPERATIONS[operation], args, strict=False))
        request = HoldRequest(self._node, self._grant, operation, shown, self._provenance)
        if not self._owner.decide(request):
            error = HeldError(f"{HELD}: {self._node}'s {operation} was declined; it reads a "
                              f"content-derived value ({self._provenance})")  # fmt: skip
            # The facade sits outside the recording proxy, so a declined write would
            # otherwise leave no effect (weave 1.7): log it as `held` through the proxy.
            record_declined(self._inner, operation, args, kwargs, error)
            raise error
        return getattr(self._inner, operation)(*args, **kwargs)

    def send(self, *args: Any, **kwargs: Any) -> Any:
        return self._held("send", args, kwargs)

    def schedule(self, *args: Any, **kwargs: Any) -> Any:
        return self._held("schedule", args, kwargs)

    def update(self, *args: Any, **kwargs: Any) -> Any:
        return self._held("update", args, kwargs)
