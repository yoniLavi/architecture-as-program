"""n8n's promises (`poc/others/promises.py`): that each holds of what n8n's own code was seen to
give, that each does something in the lists, and that none is made where n8n does otherwise."""

from __future__ import annotations

import json
from collections import defaultdict

import pytest

from poc.others import kinds, measure, promises, trial
from poc.others.promises import CODE, KEPT, SERVICE, Promise
from poc.others.sample import RECORDS
from poc.others.stated import Mended, Stated
from poc.others.translate import translate
from poc.others.workflow import Step, read
from tests.others_table import our_table  # noqa: F401
from tests.test_others_translate import HOOK, SEND, _flow, _lc

SEEN = json.loads(trial.RECORD.read_text())
ROWS = trial.unpacked(SEEN)
MEASURED = json.loads((RECORDS / "stated.json").read_text())


def _steps(row):
    for v in row["versions"]:
        s = Step("Step", row["type"], v, row["settings"], {})
        if row["parser"]:
            s.helpers.append(Step("P", "x.outputParserStructured", 1, {}, {}))
        yield s


def _given(row):
    return trial._short(trial.items(row["items"], row["content"]))


def _wrong(p: Promise, row) -> list[str]:
    return trial.broken(p, _given(row), row["out"])


HELD = [r for r in ROWS if "shows" not in r and r["kind"] in promises.KINDS]
SHOWN = [r for r in ROWS if "shows" in r]


def test_the_record_is_packed_without_loss():
    again = trial.packed(ROWS)
    assert again == {k: SEEN[k] for k in again}
    assert trial.unpacked(again) == ROWS


def test_every_promise_holds_of_what_n8n_gave():
    for row in HELD:
        for s in _steps(row):
            p = promises.of(s)
            assert p, (row["kind"], s.version, row["settings"])  # taken away, it is missed
            assert row["out"] is None or not _wrong(p, row), (row["kind"], s.version, p)


def test_the_older_rules_hold_too():
    old = [r for r in ROWS if r["kind"] in promises.OLD]
    assert {r["kind"] for r in old} >= {"set", "if", "switch", "filter", "wait", "crypto"}
    for row in old:  # what a set step keeps is read off all its settings, which are not recorded
        if row["kind"] != "set":
            for s in _steps(row):
                assert not _wrong(trial._old(s), row)


def test_a_promise_that_says_more_is_found_out():
    said = defaultdict(list)
    for row in HELD:
        [p, *_] = map(promises.of, _steps(row))
        if p != promises._all(CODE) and row["out"] is not None:
            said[row["kind"], json.dumps(row["settings"], sort_keys=True)].append(row)
    assert len(said) > 80
    for what, rows in said.items():
        assert any(_wrong(promises._all(CODE), r) for r in rows), what


def test_what_a_condition_leaves_out_does_go_wrong():
    assert len({r["kind"] for r in SHOWN}) >= 12
    for row in SHOWN:
        assert not any(map(promises.of, _steps(row)))
    by_kind = defaultdict(list)
    for row in SHOWN:
        by_kind[row["kind"], row["shows"]].append(bool(_wrong(promises._all(CODE), row)))
    assert all(map(any, by_kind.values()))


def test_a_promise_that_rests_on_the_service_is_marked():
    """One that n8n's code forces holds when the service answers with a list, or with nothing."""
    forced = [r for r in HELD if r["form"] in ("list", "none") and r["out"] is not None]
    assert forced
    assert all(promises.of(s).one == CODE for r in forced for s in _steps(r))


def test_every_kind_and_operation_with_a_promise_was_tried():
    tried = {(r["kind"], r["settings"].get("resource"), r["settings"].get("operation"))
             for r in HELD if r["out"] is not None}  # fmt: skip
    by_name = {(k, of, op) for k, kind in promises.KINDS.items()
               for of, ops in getattr(kind.says, "ops", {}).items() for op in ops}  # fmt: skip
    assert len(by_name) > 15 and by_name <= tried
    silent = {k for k, kind in promises.KINDS.items() if getattr(kind.says, "never", False)}
    assert set(promises.KINDS) - silent == {k for k, _, _ in tried}


def test_every_common_kind_was_read():
    common = {k for k, v in MEASURED["kinds"].items() if v["workflows"] >= 2}
    assert common - {"not published by n8n"} <= set(promises.KINDS) | promises.OLD | kinds.CODE


@pytest.mark.parametrize("flag", [
    {"onError": "continueRegularOutput"}, {"continueOnFail": True}, {"alwaysOutputData": True},
    {"executeOnce": True}, {"disabled": True}])  # fmt: skip
def test_none_where_n8n_changes_what_a_step_gives(flag):
    params = {"destinationKey": "q"}
    assert promises.of(Step("S", "n8n-nodes-base.markdown", 1, params, {}))
    assert not promises.of(Step("S", "n8n-nodes-base.markdown", 1, params, flag))


@pytest.mark.parametrize("kind, version, params", [
    ("httpRequest", 4.2, {"options": "={{ $json.o }}"}),
    ("httpRequest", 4.2, {"options": {"response": {"response": {"responseFormat": "={{ 1 }}"}}}}),
    ("httpRequest", 4.2, {"options": {"pagination": {}, "response": {"response": {
        "responseFormat": "={{ 1 }}"}}}}),
    ("googleSheets", 4.5, {"operation": "append", "columns": "={{ $json.c }}"}),
    ("gmail", 2.1, {"resource": "message", "operation": "={{ $json.o }}"}),
    ("dataTable", 1.1, {"resource": "row", "operation": "insert",
                        "options": {"optimizeBulk": "={{ true }}"}}),
    ("respondToWebhook", 1.4, {"enableResponseOutput": "={{ true }}"}),
    ("removeDuplicates", 2, {"options": {"removeOtherFields": "={{ true }}"}}),
    ("unheardOf", 1, {}),
])  # fmt: skip
def test_none_where_a_setting_is_worked_out(kind, version, params):
    assert not promises.of(Step("S", f"n8n-nodes-base.{kind}", version, params, {}))


def test_a_name_that_is_worked_out_leaves_only_the_count():
    s = Step("S", "n8n-nodes-base.markdown", 1, {"destinationKey": "={{ $json.k }}"}, {})
    assert promises.of(s) == Promise(CODE)


def _listed(flow, by):
    return {to: set(on) for to, on in measure._lists(translate(read(flow), by=by)).items()}


def _through(kind, params, version=1, send=SEND, **raw):
    return _flow(HOOK, ("Made", kind, params), send, edges=["Hook Made", "Made Send"],
                 Made={"typeVersion": version, **raw})  # fmt: skip


MARK = {"mode": "markdownToHtml", "destinationKey": "html", "markdown": "x"}


def test_a_promise_takes_a_step_off_a_list_and_a_condition_puts_it_back():
    plain = _through("markdown", MARK)
    assert _listed(plain, Mended)["slack"] == {"Made"}
    assert _listed(plain, Stated)["slack"] == set()
    kept = _through("markdown", MARK, alwaysOutputData=True)
    assert _listed(kept, Stated)["slack"] == {"Made"}
    named = _through("markdown", {**MARK, "destinationKey": "a"})  # the field that is sent
    assert _listed(named, Stated)["slack"] == {"Made"}
    inside = _through("markdown", {**MARK, "destinationKey": "a.b"})
    assert _listed(inside, Stated)["slack"] == {"Made"}


def test_each_part_can_be_left_out():
    flow = _through("telegram", {"resource": "message", "operation": "sendMessage",
                                 "text": "={{ $json.a }}"},
                    send=("Send", "slack", {"text": "fixed"}))  # fmt: skip
    assert _listed(flow, Mended)["slack"] == {"Made"}
    assert _listed(flow, Stated)["slack"] == set()  # that it gives one is enough
    for left_out in ({"one": False}, {"service": False}):
        assert _listed(flow, type("Less", (Stated,), left_out))["slack"] == {"Made"}
    marked = _through("markdown", MARK)
    assert _listed(marked, type("Less", (Stated,), {"keeps": False}))["slack"] == {"Made"}
    chain = _lc(_through("chainLlm", {}, send=("Send", "slack", {"text": "fixed"})), "Made")
    assert _listed(chain, Stated)["slack"] == set()
    assert _listed(chain, type("Less", (Stated,), {"models": False}))["slack"] == {"Made"}


def test_pages_taken_from_a_list_give_several():
    flow = _through("html", {"operation": "extractHtmlContent", "sourceData": "json"},
                    send=("Send", "slack", {"text": "fixed"}))  # fmt: skip
    assert _listed(flow, Mended)["slack"] == {"Made"}
    assert {to: set(on) for to, on in measure._lists(translate(read(flow))).items()} == {
        "slack": set()
    }  # as entry 09 had it: too short


FIXED = ("Send", "slack", {"text": "fixed"})


@pytest.mark.parametrize("kind, version, params, fault", [
    ("dateTime", 1, {}, True), ("dateTime", 2, {}, False),
    ("wait", 1.1, {"resume": "webhook"}, True), ("wait", 1.1, {"resume": "form"}, True),
    ("wait", 1.1, {"resume": "timeInterval"}, False), ("wait", 1.1, {}, False)])  # fmt: skip
def test_older_rules_that_took_one_result_for_granted(kind, version, params, fault):
    flow = _through(kind, params, version, send=FIXED)
    assert _listed(flow, Mended)["slack"] == ({"Made"} if fault else set())


@pytest.mark.parametrize("settings, fault", [
    ({"includeOtherFields": True}, False), ({"includeOtherFields": "={{ false }}"}, True),
    ({"includeOtherFields": True, "options": {"stripBinary": "={{ false }}"}}, True),
    ({"includeOtherFields": True, "options": "={{ $json.o }}"}, True)])  # fmt: skip
def test_a_set_step_whose_yes_or_no_is_worked_out_promises_nothing(settings, fault):
    flow = _through("set", {"assignments": {"assignments": []}, **settings}, 3.4)
    assert _listed(flow, Mended)["slack"] == ({"Made"} if fault else set())


def test_inputs_written_over_what_came_in_are_not_handed_on():
    def of(version, inputs):
        params = {"options": {"waitForSubWorkflow": False}, "workflowInputs": inputs}
        return promises.of(Step("S", "n8n-nodes-base.executeWorkflow", version, params, {}))

    assert of(1.2, {"value": {}, "schema": []}) == of(1.1, {"value": {"a": 1}}) == (
        promises._all(CODE))  # fmt: skip
    for inputs in ({"value": {"a": 1}}, {"schema": [{"id": "a", "removed": True}]}, "={{ 1 }}"):
        assert of(1.2, inputs) == Promise(CODE, None, KEPT)


def test_none_where_files_are_kept_among_the_fields():
    flow = _through("markdown", MARK)
    assert _listed(flow, Stated)["slack"] == set()
    assert _listed({**flow, "settings": {"binaryMode": "combined"}}, Stated)["slack"] == {"Made"}


def test_a_reply_to_a_chat_may_wait():
    s = Step("S", "n8n-nodes-base.respondToWebhook", 1.4, {}, {})
    chat = read(_lc(_flow(("Hook", "chatTrigger", {}), SEND, edges=["Hook Send"]), "Hook"))
    assert promises.of(s, read(_flow(HOOK, SEND, edges=["Hook Send"]))).json == KEPT
    assert not promises.of(s, chat)


def test_sorts_are_the_two_that_are_reported():
    ones = {promises.of(s).one for r in HELD for s in _steps(r)}
    assert ones == {CODE, SERVICE, None}
