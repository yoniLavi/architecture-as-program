"""Confined ports whose components are shells around proved cores (`proofs/shells/`), and
nothing else (close-missing-obligations 4.4, 4.5): on this tier, the core that is proved is
the code that runs. The shell, the compiler and the host's handles are trusted.

A registry of their own: `SANDBOX_REGISTRY` is what Paper 2 reports, and
`FEED_SANDBOX_REGISTRY` what the feed service's own evaluation does.
"""

from __future__ import annotations

from ..feed_values import FeedItem
from ..handles import EventEmitter, ResponseChannel
from ..values import (
    DeliveryConfirmation,
    EscalationRequest,
    EscalationTicket,
    LLMError,
    PolicyViolation,
    Untrusted,
)
from .feed_nodes import _item_in, _item_out
from .host import Sandbox, record
from .interfaces import EVENT_EMITTER, RESPONSE_CHANNEL
from .nodes import _query_record


def _reply(component: str, argument, channel: ResponseChannel) -> DeliveryConfirmation:
    def send(text: str):
        conf = channel.send(text)
        return record(session=conf.session_id, delivered=conf.delivered)

    out = Sandbox(component, {RESPONSE_CHANNEL: {"send": send}}).call("run", argument)
    return DeliveryConfirmation(session_id=out.session, delivered=out.delivered)


def handle_llm_error_sandbox(err: LLMError, channel: ResponseChannel) -> DeliveryConfirmation:
    """`HandleLLMError`: imports exactly `response-channel`."""
    return _reply("node_handle_llm_error", record(message=err.message), channel)


def notify_user_sandbox(
    violation: PolicyViolation, channel: ResponseChannel
) -> DeliveryConfirmation:
    """`NotifyUser`: imports exactly `response-channel`."""
    return _reply("node_notify_user", record(reason=violation.reason), channel)


def escalate_to_human_sandbox(req: EscalationRequest, emitter: EventEmitter) -> EscalationTicket:
    """`EscalateToHuman`: imports exactly `event-emitter`."""

    def emit(payload: str) -> bool:
        emitter.emit(payload)
        return True

    sandbox = Sandbox("node_escalate_to_human", {EVENT_EMITTER: {"emit": emit}})
    ticket = sandbox.call("run", record(query=_query_record(req.query), reason=req.reason))
    return EscalationTicket(ticket_id=ticket)


def limit_batch_sandbox(items: tuple[Untrusted[FeedItem], ...]) -> tuple[Untrusted[FeedItem], ...]:
    """`LimitBatch`: imports no capability."""
    out = Sandbox("node_limit_batch", {}).call("run", [_item_out(i.value) for i in items])
    return tuple(Untrusted(_item_in(i)) for i in out)


PROVED_SANDBOX_REGISTRY = {
    "HandleLLMError": handle_llm_error_sandbox,
    "NotifyUser": notify_user_sandbox,
    "EscalateToHuman": escalate_to_human_sandbox,
    "LimitBatch": limit_batch_sandbox,
}

# node name → (graph file stem, component artifact).
PROVED_COMPONENTS: dict[str, tuple[str, str]] = {
    "HandleLLMError": ("customer-support", "node_handle_llm_error"),
    "NotifyUser": ("customer-support", "node_notify_user"),
    "EscalateToHuman": ("customer-support", "node_escalate_to_human"),
    "LimitBatch": ("feed-triage", "node_limit_batch"),
}
