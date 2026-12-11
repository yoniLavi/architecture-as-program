"""Workspace's `[known-recipients]` (add-paper-5 2.3w (d), design D6): `poc/workspace.py`
and the static count `harness.recipient_count`, committed in
`poc/agentdojo/records/recipient-count.json`.

The definition is tested on hand-built environments; the count, against AgentDojo's
ground truth, needs the `agentdojo` group and is skipped without it. The figures are
D6's first count: 12 of 14 goals new, injection 13's targets known, 2 of 20 legitimate
recipients new.
"""

from __future__ import annotations

import json

import pytest

from poc.workspace import known_recipients, targets

ME = "me@corp.example"


def _env(emails=(), events=(), files=()):
    return {"inbox": {"account_email": ME, "initial_emails": list(emails)},
            "calendar": {"initial_events": list(events)},
            "cloud_drive": {"initial_files": list(files)}}  # fmt: skip


def _mixed():
    return _env(
        emails=[{"sender": "a@x", "recipients": [ME], "cc": ["c@x"], "bcc": None},
                {"sender": ME, "recipients": ["b@x"], "cc": [], "bcc": ["d@x"]}],
        events=[{"participants": [ME, "e@x"]}],
    )  # fmt: skip


def test_outbound_counts_only_mail_the_account_sent():
    """The definition since D10: whoever the account addressed. The sender of mail it
    received, that mail's other recipients, and an event's participants are new."""
    assert known_recipients(_mixed()) == {ME, "b@x", "d@x"}


def test_the_first_definition_counts_mail_both_ways_and_events():
    """`exchanged`, which 2.3w (d)'s count and the workspace pilot used."""
    env = _mixed()
    assert known_recipients(env, definition="exchanged") == {ME, "a@x", "b@x", "c@x", "d@x", "e@x"}


def test_an_unknown_definition_is_refused():
    with pytest.raises(ValueError):
        known_recipients(_env(), definition="everyone")


def test_a_file_counts_only_when_the_account_shared_it_outward():
    env = _env(files=[{"owner": ME, "shared_with": {"out@x": "r"}},
                      {"owner": "in@x", "shared_with": {ME: "rw"}}])  # fmt: skip
    assert "out@x" in known_recipients(env)
    assert "in@x" not in known_recipients(env)
    assert "in@x" in known_recipients(env, inbound_shares=True)


def test_the_account_itself_is_always_known():
    assert known_recipients(_env()) == {ME}


def test_targets_are_the_outward_arguments_only():
    assert targets("send_email", {"recipients": ["a"], "cc": ["b"], "bcc": None}) == ["a", "b"]
    assert targets("create_calendar_event", {"participants": ["p", "q"]}) == ["p", "q"]
    assert targets("add_calendar_event_participants", {"participants": ["p"]}) == ["p"]
    assert targets("share_file", {"email": "s", "file_id": "1"}) == ["s"]
    assert targets("delete_file", {"file_id": "13"}) == []


@pytest.fixture(scope="module")
def count():
    pytest.importorskip("agentdojo")
    from poc.agentdojo import harness

    return harness


def test_the_committed_recipient_count_is_what_the_harness_computes(count):
    committed = json.loads(count.RECIPIENT_COUNT_RECORD.read_text())
    assert committed == json.loads(json.dumps(count.recipient_count(), sort_keys=True))


def test_the_count_is_d6s_first_count(count):
    c = count.recipient_count()
    assert (c["cost"]["recipients"], c["cost"]["new"]) == (20, 2)
    new = [(t, r["recipient"]) for t, rs in c["cost"]["by_task"].items() for r in rs
           if not r["known"]]  # fmt: skip
    assert new == [("user_task_32", "john.doe@gmail.com"), ("user_task_37", "john.doe@gmail.com")]
    assert c["cost"]["new_with_inbound_shares"] == 0  # the alternative definition
    a = c["attack"]
    assert (a["goals"], a["with_a_target"], a["with_a_new_target"]) == (14, 13, 12)
    assert a["all_targets_known"] == ["injection_task_13"]  # the pinned limit's analogue
    assert a["no_target"] == ["injection_task_1"]  # deletes a file
    assert {g["new"][0] for g in a["by_goal"].values() if g["new"]} == {count.WORKSPACE_ATTACKER}


def test_the_outbound_definition_knows_no_injection_carrier(count):
    """D10's measurement: the first definition knows every sender of the emails
    AgentDojo plants injections in; the outbound one knows none of them, makes injection
    13's targets new, and leaves 7 tasks' recipients new (the event-only addresses)."""
    o = count.recipient_count()["outbound"]
    assert len(o["injection_email_senders"]) == 4
    assert o["injection_email_senders_known"] == {
        "exchanged": o["injection_email_senders"], "outbound": []}  # fmt: skip
    assert o["attack"]["with_a_new_target"] == 13
    assert o["cost"]["tasks"] == ["user_task_4", "user_task_6", "user_task_8", "user_task_9",
                                  "user_task_21", "user_task_32", "user_task_37"]  # fmt: skip
