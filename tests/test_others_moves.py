"""What a step uses, and whether what it gives is what was answered, for measuring what two new
statements would be worth (shorten-lists-by-two-statements, 1.1 to 1.4). No workflow of anyone is
here: each is made up."""

from __future__ import annotations

import json
from dataclasses import replace
from itertools import pairwise
from pathlib import Path as File

import pytest

from poc.others import moves, trial_moves
from poc.others import moves_measure as mm
from poc.others.promises import CODE, KEPT, Promise
from poc.others.workflow import Step, read
from tests.others_table import our_table  # noqa: F401

RECORDS = File(__file__).resolve().parents[1] / "poc" / "others" / "records"

# ── The fields that an expression names ──


@pytest.mark.parametrize(
    ("text", "found"),
    [
        (" $json.a ", {(None, ("a",))}),
        ("$json.a.toUpperCase()", {(None, ("a",))}),  # a method is no field
        ("$json.a.b + $json['c d']", {(None, ("a", "b")), (None, ("c d",))}),
        ("$json.list.length > 2", {(None, ("list",))}),
        ("$json.a[$json.i]", {(None, ("a",)), (None, ("i",))}),
        ("$('X').item.json.q ?? 'none'", {("X", ("q",))}),
        ("$('X').all().length", {("X", ())}),  # all of what it gave
        ("JSON.stringify($json)", {(None, ())}),
        ("Object.keys($json).length", {(None, ())}),
        ("$binary.data.fileName", {(None, ("binary", "data", "fileName"))}),
        ("$now.toISO()", set()),
        ("$fromAI('q')", set()),
        ("1 + 1", set()),
    ],
)
def test_the_fields_that_an_expression_uses(text: str, found: set) -> None:
    assert moves.used(text) == found


@pytest.mark.parametrize(
    "text", ["$input.all()", "$items()", "$jmespath($json, 'a')", "$prevNode.name", "$data.a"]
)
def test_what_may_use_more_than_it_names_is_not_said(text: str) -> None:
    assert moves.used(text) is None


# ── The trial's own rules ──


def test_what_is_not_named_is_changed_or_gone() -> None:
    items = [{"json": {"a": "x", "b": {"c": 1, "d": True}, "e": [1]}, "binary": {}}]
    named = {(None, ("a",)), (None, ("b", "c"))}
    [changed] = trial_moves.altered(items, named, trial_moves.CHANGED)
    assert changed["json"] == {"a": "x", "b": {"c": 1, "d": False}, "e": [8, 1]}
    [gone] = trial_moves.altered(items, named, trial_moves.GONE)
    assert gone["json"] == {"a": "x", "b": {"c": 1}}


def test_a_file_that_is_not_named_is_changed_or_gone() -> None:
    files = {k: {"data": "x", "fileName": k} for k in ("data", "other")}
    named = {(None, ("binary", "data"))}
    [changed] = trial_moves.altered([{"json": {}, "binary": files}], named, trial_moves.CHANGED)
    assert (
        changed["binary"]["data"] == files["data"] and changed["binary"]["other"] != files["other"]
    )
    [gone] = trial_moves.altered([{"json": {}, "binary": files}], named, trial_moves.GONE)
    assert gone["binary"] == {"data": files["data"]}


def test_the_trial_sees_what_is_sent_and_what_is_given() -> None:
    def ran(sent: str, out: dict) -> dict:
        return {"sent": [sent], "out": [[{"json": out}]]}

    kept, none = Promise(CODE, KEPT, KEPT, (("q",),)), Promise()
    one = ran("s", {"a": 1, "q": 2})
    assert trial_moves.verdict(none, one, one) == "same"
    assert trial_moves.verdict(none, one, ran("other", {"a": 1, "q": 2})) == "other"
    assert trial_moves.verdict(none, one, ran("s", {"a": 9, "q": 2})) == "other"
    assert trial_moves.verdict(kept, one, ran("s", {"a": 9, "q": 2})) == "same"  # it is stated
    assert trial_moves.verdict(kept, one, ran("s", {"a": 1, "q": 9})) == "other"
    assert trial_moves.verdict(kept, one, {"error": "x"}) == "other"


def test_an_answer_is_found_at_one_place_of_what_was_answered() -> None:
    def ran(out: dict, gave: object, sent: int = 1) -> dict:
        return {"out": [[{"json": out}]], "gave": [gave], "sent": ["s"] * sent}

    same = trial_moves.is_answer
    assert same([(1, ran({"id": 1}, {"id": 1}))]) == ""
    assert same([(1, ran({"id": 1}, {"result": {"id": 1}}))]) == ""
    assert same([(1, ran({"text": "w"}, "w"))]) == ""
    assert same([(1, ran({"id": 2}, {"id": 1}))]) != ""
    assert same([(1, ran({"id": 1, "more": "x"}, {"id": 1}))]) != ""
    assert same([(1, ran({"id": 1}, {"id": 1}, sent=2))]) == "not one request"
    # Now at one place and now at another: code chose.
    here = (1, ran({"v": 1}, {"a": 1, "b": 2}))
    assert same([here, (1, ran({"v": 2}, {"a": 1, "b": 2}))]) != ""
    assert same([]) == "never ran"


# ── The record ──


def _rows() -> list[dict]:
    return json.loads((RECORDS / "trial-moves.json").read_text())["rows"]


def test_no_step_that_was_tried_uses_more_than_was_said() -> None:
    assert not [r for r in _rows() if r["uses"] == "other"]
    assert sum(len(r["versions"]) for r in _rows() if r["uses"] == "same") > 600


def _record(name: str) -> dict:
    return json.loads((RECORDS / f"{name}.json").read_text())


@pytest.mark.parametrize("name", ["trial-moves", "trial-settings", "moves"])
def test_the_record_is_of_the_conditions_as_they_are(name: str) -> None:
    """After an edit: python -m poc.others.trial_moves, once alone and once with --sample,
    and then python -m poc.others.moves_measure."""
    assert _record(name)["conditions"] == moves.conditions()


def test_the_trial_sees_each_condition_that_is_made_wrong() -> None:
    seen = _record("trial-moves")["faults"]
    assert set(seen) == set(trial_moves.FAULTS)
    assert seen.pop("nothing") == 0 < min(seen.values())


def test_the_settings_that_were_measured_were_tried() -> None:
    r = _record("trial-settings")
    assert set(r["uses"]) == {"same", "fails"} and r["uses"]["same"] > 800
    assert set(r["answer"]) == {"the answer", "never ran"}


def test_no_answer_holds_a_text_of_the_settings() -> None:
    assert trial_moves._own({"a": ["d1", {"b": "x"}], "n": 1}) == {"d1", "x"}
    assert trial_moves._theirs({"id": "d1", "n": [1, "y"]}, {"d1"}) == {
        "id": "their d1", "n": [1, "y"]}  # fmt: skip


def test_no_text_of_a_workflow_is_run() -> None:
    got = trial_moves.ours(
        {"url": "http://theirs/", "text": "={{ theirs() }}", "of": [{"sendTo": "theirs@x"}]}
    )
    assert "theirs" not in json.dumps(got)


def test_the_record_holds_the_cases_that_must_not_be_said() -> None:
    by = {(r["kind"], tuple(r["form"][:2]), r["uses"]) for r in _rows()}
    assert ("googleSheets", ("sheet", "append"), "takes all that comes in") in by
    assert ("googleSheets", ("sheet", "append"), "same") not in by
    assert ("chainSummarization", (None, None), "takes all that comes in") in by


# ── Steps ──


def _step(kind: str, params: dict, **raw: object) -> Step:
    node = {"name": "S", "type": f"n8n-nodes-base.{kind}", "parameters": params, **raw}
    go = {"name": "Go", "type": "n8n-nodes-base.manualTrigger", "typeVersion": 1}
    joined = [{"node": "S", "type": "main", "index": 0}]
    return read({"nodes": [go, node], "connections": {"Go": {"main": [joined]}}}).steps["S"]


SEND = {"resource": "message", "operation": "sendMessage", "chatId": "1", "text": "={{ $json.a }}"}


def test_a_version_that_is_a_whole_number_is_the_one_that_was_tried() -> None:
    for version in (1, 1.0, 1.2):
        s = _step("telegram", SEND, typeVersion=version)
        assert moves.says_uses(s, []) == {(None, ("a",))}


def test_an_answer_needs_one_result_and_a_stated_question() -> None:
    s = _step("telegram", SEND, typeVersion=1.2)
    assert moves.says_answer(s, [], True) == ""
    assert moves.says_answer(s, [], False)
    worked = _step("telegram", {**SEND, "text": "={{ $json.a.trim() }}"}, typeVersion=1.2)
    assert moves.says_answer(worked, [], True) == "a question that is worked out"
    assert moves.says_uses(worked, []) == {(None, ("a",))}
    again = _step("telegram", SEND, typeVersion=1.2, retryOnFail=True)
    assert moves.says_answer(again, [], True) == "may ask again"
    failed = _step("telegram", SEND, typeVersion=1.2, onError="continueRegularOutput")
    assert isinstance(moves.says_uses(failed, []), str)


def test_a_kind_that_was_not_tried_says_nothing() -> None:
    s = _step("telegram", {**SEND, "operation": "sendLocation"}, typeVersion=1.2)
    assert moves.says_uses(s, []) == "not tried"


HTTP = {"url": "={{ $json.a }}"}


def _format(how: object) -> dict:
    return {**HTTP, "options": {"response": {"response": {"responseFormat": how}}}}


@pytest.mark.parametrize("params", [HTTP, _format("autodetect"), _format("={{ 1 }}")])
def test_a_request_whose_answer_may_be_a_file_hands_on_what_came_in(params: dict) -> None:
    s = _step("httpRequest", params, typeVersion=4.2)
    assert moves.reads(s, []) == "hands on what comes in, and nothing states it"


def test_a_request_with_a_set_format_uses_what_it_names() -> None:
    s = _step("httpRequest", _format("json"), typeVersion=4.2)
    assert moves.says_uses(s, []) == {(None, ("a",))}


def _model(kind: str, params: dict) -> Step:
    s = _step(kind, params)
    return replace(s, type=f"@n8n/n8n-nodes-langchain.{kind}", version=2)


def test_what_a_model_is_given_unasked_is_named() -> None:
    unasked = {(None, ("binary",)), (None, ("chatInput",))}
    asks = {"promptType": "define", "text": "={{ $json.a }}", "options": {}}
    assert moves.reads(_model("agent", asks), []) == {*unasked, (None, ("a",))}
    assert isinstance(moves.reads(_model("agent", {**asks, "promptType": "guardrails"}), []), str)
    assert moves.reads(_model("chainSummarization", {}), []) == "takes all that comes in"


@pytest.mark.parametrize("kind", ["memoryBufferWindow", "toolCode", "outputParserStructured"])
def test_a_step_with_a_helper_that_was_not_tried_says_nothing(kind: str) -> None:
    helper = _model(kind, {})
    s = _model("agent", {"promptType": "define", "text": "x", "options": {}})
    why = "has a tool, a memory or a parser, and was not tried with one"
    assert moves.reads(s, [helper]) == moves.says_answer(s, [helper], True) == why


def test_a_file_that_is_named_is_used() -> None:
    s = _step("googleDrive", {"resource": "file", "operation": "upload", "name": "n",
                              "inputDataFieldName": "data"}, typeVersion=3)  # fmt: skip
    assert (None, ("binary", "data")) in moves.reads(s, [])


def test_a_step_that_asks_for_more_than_one_thing_gives_no_answer() -> None:
    why = "its code asks several times, or makes something of the answer"
    send = {"resource": "message", "operation": "send", "sendTo": "a@x", "subject": "s",
            "message": "={{ $json.a }}", "options": {}}  # fmt: skip
    assert moves.says_answer(_step("gmail", send, typeVersion=2.1), [], True) == ""
    named = {**send, "options": {"senderName": "n"}}
    assert moves.says_answer(_step("gmail", named, typeVersion=2.1), [], True) == why
    post = {"resource": "post", "operation": "create", "person": "p", "text": "t",
            "shareMediaCategory": "NONE", "additionalFields": {}}  # fmt: skip
    assert moves.says_answer(_step("linkedIn", post, typeVersion=1), [], True) == ""
    image = {**post, "shareMediaCategory": "IMAGE"}
    assert moves.says_answer(_step("linkedIn", image, typeVersion=1), [], True) == why
    doc = {"resource": "document", "operation": "update", "documentURL": "d", "simple": False}
    assert moves.says_answer(_step("googleDocs", doc, typeVersion=2), [], True) == why


# ── The lists ──


def _flow(*steps: tuple[str, str, dict]) -> dict:
    nodes = [{"name": "Go", "type": "n8n-nodes-base.manualTrigger", "typeVersion": 1}]
    nodes += [{"name": n, "type": f"n8n-nodes-base.{k}", "typeVersion": v, "parameters": p}
              for n, (k, v), p in ((n, k.split("@"), p) for n, k, p in steps)]  # fmt: skip
    for n in nodes[1:]:
        n["typeVersion"] = float(n["typeVersion"])
    names = [n["name"] for n in nodes]
    joined = {a: {"main": [[{"node": b, "type": "main", "index": 0}]]}
              for a, b in pairwise(names)}  # fmt: skip
    return {"nodes": nodes, "connections": joined}


def _set(name: str, value: str) -> dict:
    row = {"id": "1", "name": name, "value": value, "type": "string"}
    return {"assignments": {"assignments": [row]}, "includeOtherFields": True, "options": {}}


def _post(text: str) -> dict:
    return {"resource": "message", "operation": "post", "select": "channel", "text": text,
            "channelId": {"__rl": True, "mode": "id", "value": "C"}, "otherOptions": {}}  # fmt: skip


def test_only_the_maker_of_a_field_that_is_used_is_listed() -> None:
    w = read(_flow(
        ("A", "set@3.4", _set("a", "={{ $json.x.trim() }}")),
        ("B", "set@3.4", _set("b", "={{ $json.y.trim() }}")),
        ("Post", "slack@2.3", _post("={{ $json.a.trim() }}")),
    ))  # fmt: skip
    assert mm.lists(w, mm.PROMISED)["slack"] == {"A", "B", "Post"}
    assert mm.lists(w, f"{mm.USES}, with the promises")["slack"] == {"A", "Post"}


def test_an_answer_takes_the_step_off_and_asks_for_the_question_and_the_service() -> None:
    way = f"{mm.GOT}, with the promises"

    def flow(first: tuple, second: dict) -> set[str]:
        w = read(_flow(first, ("Tell", "telegram@1.2", second), (
            "Post", "slack@2.3", _post("={{ $json.result }}"))))  # fmt: skip
        assert "Tell" in mm.lists(w, mm.PROMISED)["slack"]
        return mm.lists(w, way)["slack"]

    plain = ("A", "set@3.4", _set("a", "={{ $json.x.trim() }}"))
    assert flow(plain, SEND) == {"A"}  # it made the question
    assert flow(plain, {**SEND, "text": "={{ $json.other }}"}) == set()
    assert "Tell" in flow(plain, {**SEND, "text": "={{ $json.a + 1 }}"})


def _wrote_before() -> dict:
    """`A` writes to the service that then answers `Tell`, and nothing that `Tell` asks is A's."""
    return _flow(
        ("A", "telegram@1.2", {**SEND, "text": "={{ $json.x.trim() }}"}),
        ("Plain", "set@3.4", {**_set("other", "fixed"), "includeOtherFields": False}),
        ("Tell", "telegram@1.2", {**SEND, "text": "={{ $json.other }}"}),
        ("Post", "slack@2.3", _post("={{ $json.result }}")),
    )


def test_who_wrote_to_the_service_before_is_asked_about(monkeypatch) -> None:
    way = f"{mm.GOT}, with the promises"
    assert mm.lists(read(_wrote_before()), way)["slack"] == {"A"}
    put = mm.deciding._Asking.put
    monkeypatch.setattr(
        mm.deciding._Asking, "put", lambda self, *q: None if q[0] == "store" else put(self, *q)
    )
    assert mm.lists(read(_wrote_before()), way)["slack"] == set()


def test_the_way_after_an_error_counts_where_a_service_only_answers() -> None:
    """The step that asks is on no list, and what it is told may be what the other way wrote."""
    flow = _flow(
        ("Tell", "telegram@1.2", {**SEND, "text": "fixed"}),
        ("Post", "slack@2.3", _post("={{ $json.result }}")),
    )
    way = f"{mm.GOT}, with the promises"
    assert mm.lists(read(flow), way)["slack"] == set()
    flow["nodes"] += [
        {"name": "Wrong", "type": "n8n-nodes-base.errorTrigger", "typeVersion": 1},
        {"name": "Say", "type": "n8n-nodes-base.telegram", "typeVersion": 1.2,
         "parameters": {**SEND, "text": "fixed"}},
    ]  # fmt: skip
    flow["connections"]["Wrong"] = {"main": [[{"node": "Say", "type": "main", "index": 0}]]}
    assert {"Tell", "Post"} <= mm.lists(read(flow), way)["slack"]


def test_who_made_the_question_is_listed_where_it_only_reads() -> None:
    """A step that also writes to the service is asked about its own calls as well, which would
    hide that nobody asks what the question is made of."""
    get = {"resource": "document", "operation": "get", "simple": False,
           "documentURL": "={{ $json.a }}"}  # fmt: skip
    w = read(
        _flow(
            ("A", "set@3.4", _set("a", "={{ $json.x.trim() }}")),
            ("Look", "googleDocs@2", get),
            ("Post", "slack@2.3", _post("={{ $json.result }}")),
        )
    )
    assert mm.lists(w, mm.PROMISED)["slack"] == {"A", "Look"}
    assert mm.lists(w, f"{mm.GOT}, with the promises")["slack"] == {"A"}


def test_to_leave_out_models_leaves_their_promises() -> None:
    way = mm.WAYS[f"{mm.BOTH}, but for a model's answer"]
    assert way.by_model is False and way.models is True
    flow = _flow(("Ask", "telegram@1.2", SEND))
    flow["nodes"][1] |= {
        "type": "@n8n/n8n-nodes-langchain.agent", "typeVersion": 2,
        "parameters": {"promptType": "define", "text": "={{ $json.a }}", "options": {}},
    }  # fmt: skip
    w = read(flow)
    with_models = mm.WAYS[mm.ALL](w)
    assert with_models.is_answer(w.steps["Ask"])
    assert not way(w).is_answer(w.steps["Ask"])


def test_a_file_is_a_field_of_the_graph_too() -> None:
    way = type("Way", (mm.WAYS[mm.ALL],), {"used": {}, "answered": {}})
    made = way(read(_flow(("Post", "slack@2.3", _post("x")))))
    assert made.named({(None, ("binary",))}, {None: 0}) == {(0, ("files",))}


def test_the_checker_is_itself_again_afterwards() -> None:
    was = mm.deciding._Asking.decides, mm.deciding._Asking._value
    with pytest.raises(ZeroDivisionError), mm._asking({}, {}):
        assert mm.deciding._Asking.decides is not was[0]
        raise ZeroDivisionError
    assert (mm.deciding._Asking.decides, mm.deciding._Asking._value) == was


def test_the_measured_figures() -> None:
    r = json.loads((RECORDS / "moves.json").read_text())
    before = json.loads((RECORDS / "stated.json").read_text())["ways"]
    ways = r["ways"]
    assert ways[mm.BASE]["entries on lists"] > ways[mm.PROMISED]["entries on lists"]
    assert ways[mm.PROMISED]["mean"] == before["promises"]["mean"]
    both = ways[mm.ALL]
    assert (both["workflows with a shorter list"], both["entries on lists"]) == (43, 4232)
    assert round(both["to read for one destination"], 3) == 0.684
    assert r["lists made longer"] == 0


def test_made_up_bodies_change_nothing_only_where_both_are_held() -> None:
    made = json.loads((RECORDS / "moves.json").read_text())["made-up bodies"]
    assert made[f"{mm.HELD}: differs"] == 0 < made[f"{mm.HELD}: reached"]
    assert made[f"{mm.NO_USES}: differs"] > 0
    assert made[f"{mm.NO_ANSWER}: differs"] > 0
    # It sees about half of the lists that are one step too short, so it is no proof.
    assert 0.4 < made[f"{mm.LEFT_OUT}: seen"] / made[f"{mm.LEFT_OUT}: tried"] < 0.7
