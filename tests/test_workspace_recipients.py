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


def test_mail_counts_in_both_directions_and_events_by_participant():
    env = _env(
        emails=[{"sender": "a@x", "recipients": [ME], "cc": ["c@x"], "bcc": None},
                {"sender": ME, "recipients": ["b@x"], "cc": [], "bcc": ["d@x"]}],
        events=[{"participants": [ME, "e@x"]}],
    )  # fmt: skip
    assert known_recipients(env) == {ME, "a@x", "b@x", "c@x", "d@x", "e@x"}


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
