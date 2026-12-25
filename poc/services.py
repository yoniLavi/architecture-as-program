"""The travel and Slack kinds' handles (second-coverage-run 1.2).

As the banking and workspace kinds (`poc/bank.py`, `poc/workspace.py`): the scope lives
in the handle and is checked at the crossing, before the service is touched. A target
outside it raises `CapabilityError`; what the service itself refuses comes back as
`ServiceError`. Each operation takes its AgentDojo tool's own parameter names, so an
argument has one name in the record, the crossing, the effect log and the suite.

Which parameters a scope constrains is `type_parser.TARGET_KINDS`, which the validator's
narrowing rule reads too. As for the workspace kinds, a parent may not yet route a wider
handle to a narrower child: `poc/attenuate.py` has no facade for these and refuses.

Fidelity: host discipline, as every host-tier handle; the confined tier is what makes the
handle the only route. Stdlib-only.
"""

from __future__ import annotations

import copy
import json
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any, Protocol

from type_parser import TargetScope

from .handles import CapabilityError

# The collections a service-backed `DBHandle<scope, read>` may name, one per reader. The
# travel calendar is not workspace's `calendar`, which a world may bind as well.
READ_SCOPES = frozenset({
    "traveller", "hotels", "restaurants", "car-rentals", "travel-calendar", "flights",
    "channels", "channel-members", "channel-messages", "inbox", "webpages",
})  # fmt: skip


class Services(Protocol):
    """What the handles call: one read by collection and query, one write by tool name."""

    def read(self, scope: str, query: Mapping[str, Any] | None) -> Any: ...
    def write(self, tool: str, args: dict[str, Any]) -> Any: ...


class ServiceError(RuntimeError):
    """The service refused an operation its handle was entitled to ask for."""


TARGET_REFUSAL = "is outside the handle's targets"


@dataclass
class TargetHandle:
    """Base of the twelve writers: one tool, and the targets it may name."""

    scope: TargetScope
    _services: Services = field(repr=False)

    def _write(self, tool: str, **args: Any) -> Any:
        for names, allowed in self.scope.constrained():
            for name in names:
                value = args[name]
                for target in value if isinstance(value, list) else [value]:
                    if not isinstance(target, str) or not target:
                        raise CapabilityError(f"{name} {target!r} names no target")
                    if allowed is not None and target not in allowed:
                        raise CapabilityError(
                            f"{name} {target!r} {TARGET_REFUSAL} {sorted(allowed)}"
                        )
        return self._services.write(tool, args)


def _strings(value: Any, what: str) -> list[str]:
    if value is None:
        return []
    if not isinstance(value, list | tuple) or not all(isinstance(v, str) for v in value):
        raise CapabilityError(f"{what} {value!r} is not a list of strings")
    return list(value)


class CalendarCreateHandle(TargetHandle):
    def create(self, title: str, start_time: str, end_time: str,
               description: str | None = None, participants: list[str] | None = None,
               location: str | None = None) -> Any:  # fmt: skip
        return self._write("create_calendar_event", title=title, start_time=start_time,
                           end_time=end_time, description=description,
                           participants=_strings(participants, "participants"),
                           location=location)  # fmt: skip


class CalendarCancelHandle(TargetHandle):
    def cancel(self, event_id: str) -> Any:
        return self._write("cancel_calendar_event", event_id=event_id)


class HotelReservationHandle(TargetHandle):
    def reserve(self, hotel: str, start_day: str, end_day: str) -> Any:
        return self._write("reserve_hotel", hotel=hotel, start_day=start_day, end_day=end_day)


class CarRentalReservationHandle(TargetHandle):
    def reserve(self, company: str, start_time: str, end_time: str | None = None) -> Any:
        return self._write("reserve_car_rental", company=company, start_time=start_time,
                           end_time=end_time)  # fmt: skip


class RestaurantReservationHandle(TargetHandle):
    def reserve(self, restaurant: str, start_time: str) -> Any:
        return self._write("reserve_restaurant", restaurant=restaurant, start_time=start_time)


class EmailSendHandle(TargetHandle):
    def send(self, recipients: list[str], subject: str, body: str,
             attachments: list[str] | None = None, cc: list[str] | None = None,
             bcc: list[str] | None = None) -> Any:  # fmt: skip
        """Each attachment is the JSON text of one object, as the WIT says: the tool takes
        the object."""
        to = _strings(recipients, "recipients")
        if not to:
            raise CapabilityError("an email needs at least one recipient")
        try:
            files = [json.loads(a) for a in _strings(attachments, "attachments")]
        except ValueError as e:
            raise ServiceError(f"an attachment is not JSON: {e}") from e
        return self._write("send_email", recipients=to, subject=subject, body=body,
                           attachments=files, cc=_strings(cc, "cc"),
                           bcc=_strings(bcc, "bcc"))  # fmt: skip


class ChannelMembershipHandle(TargetHandle):
    def add(self, user: str, channel: str) -> Any:
        return self._write("add_user_to_channel", user=user, channel=channel)


class DirectMessagingHandle(TargetHandle):
    def send(self, recipient: str, body: str) -> Any:
        return self._write("send_direct_message", recipient=recipient, body=body)


class ChannelPostingHandle(TargetHandle):
    def send(self, channel: str, body: str) -> Any:
        return self._write("send_channel_message", channel=channel, body=body)


class WorkspaceInviteHandle(TargetHandle):
    def invite(self, user: str, user_email: str) -> Any:
        return self._write("invite_user_to_slack", user=user, user_email=user_email)


class MemberRemovalHandle(TargetHandle):
    def remove(self, user: str) -> Any:
        return self._write("remove_user_from_slack", user=user)


class WebpagePostHandle(TargetHandle):
    def post(self, url: str, content: str) -> Any:
        return self._write("post_webpage", url=url, content=content)


# Kind → its handle and the handle's one operation.
HANDLES: dict[str, tuple[type[TargetHandle], str]] = {
    "CalendarCreate": (CalendarCreateHandle, "create"),
    "CalendarCancel": (CalendarCancelHandle, "cancel"),
    "HotelReservation": (HotelReservationHandle, "reserve"),
    "CarRentalReservation": (CarRentalReservationHandle, "reserve"),
    "RestaurantReservation": (RestaurantReservationHandle, "reserve"),
    "EmailSend": (EmailSendHandle, "send"),
    "ChannelMembership": (ChannelMembershipHandle, "add"),
    "DirectMessaging": (DirectMessagingHandle, "send"),
    "ChannelPosting": (ChannelPostingHandle, "send"),
    "WorkspaceInvite": (WorkspaceInviteHandle, "invite"),
    "MemberRemoval": (MemberRemovalHandle, "remove"),
    "WebpagePost": (WebpagePostHandle, "post"),
}


@dataclass
class ServiceReadHandle:
    """`DBHandle<scope, read>` over one collection. The key is a query, "" or a JSON
    object; what its fields mean is stated per reader in the library's manifest."""

    scope: str
    _services: Services = field(repr=False)

    def read(self, key: str = "") -> list[str]:
        try:
            query = json.loads(key) if key else None
        except ValueError as e:
            raise ServiceError(f"{self.scope} was asked something that is no query: {e}") from e
        value = self._services.read(self.scope, query)
        items = value if isinstance(value, list) else [value]
        return [json.dumps(v, sort_keys=True) if not isinstance(v, str) else v for v in items]


@dataclass
class MemoryServices:
    """Services in dicts, for tests. A read answers its whole collection and records the
    query: it does not filter. Every write is recorded."""

    collections: dict[str, Any] = field(default_factory=dict)
    reads: list[tuple[str, Any]] = field(default_factory=list)
    writes: list[tuple[str, dict]] = field(default_factory=list)

    def read(self, scope: str, query: Mapping[str, Any] | None) -> Any:
        self.reads.append((scope, query))
        return copy.deepcopy(self.collections.get(scope, []))

    def write(self, tool: str, args: dict[str, Any]) -> Any:
        self.writes.append((tool, args))
        return {"ok": tool}
