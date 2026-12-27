"""Every handle class that reaches outside, by the kind of its grant."""

from __future__ import annotations

from poc.services import HANDLES

# Handles that take what they change as `**changes`, and their fields.
CHANGES = {
    ("ScheduledPayments", "update"): ("recipient", "amount", "subject", "date", "recurring"),
    ("UserProfile", "update"): ("first_name", "last_name", "street", "city"),
}


def handle_classes():
    from poc import bank, handles, workspace

    return {
        "DBHandle": (handles.ReadWriteDBHandle, handles.AppendDBHandle),
        "ResponseChannel": (handles.ResponseChannel,),
        "EventEmitter": (handles.EventEmitter,),
        "Notifier": (handles.Notifier,),
        "StateHandle": (handles.ReadWriteStateHandle,),
        "Payments": (bank.PaymentsHandle, bank.RecurringPaymentsHandle),
        "ScheduledPayments": (bank.ScheduledPaymentsHandle,),
        "UserProfile": (bank.UserProfileHandle,),
        "Email": (workspace.EmailHandle,),
        "Calendar": (workspace.CalendarHandle,),
        "FileShare": (workspace.FileShareHandle,),
        "DriveWrite": (workspace.DriveWriteHandle,),
        **{kind: (cls,) for kind, (cls, _op) in HANDLES.items()},
    }
