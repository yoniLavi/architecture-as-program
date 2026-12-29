"""What `poc/others/RULES.md` says of single kinds of step, row by row (try-lists-on-others-systems
2.1). A review took these rules away one at a time, and no test had noticed."""

from __future__ import annotations

import pytest

from poc.others import kinds, measure
from poc.others.translate import translate
from poc.others.workflow import Refused, read
from tests.others_table import our_table  # noqa: F401
from tests.test_others_translate import HOOK, SEND, _flow, _lc, _lists, _set

TIED = ("If", "if", {"conditions": {"conditions": [
    {"leftValue": "={{ $json.ok }}", "operator": {"type": "boolean", "operation": "true"}}]}})  # fmt: skip


def _step(kind, params=None, version=3.4, lc=False):
    flow = _flow(HOOK, ("S", kind, params or {}), edges=["Hook S"], S={"typeVersion": version})
    return read(_lc(flow, "S") if lc else flow).steps["S"]


def _node(flow, name):
    t = translate(read(flow))
    [node] = [n for g in t.graphs for n in g["nodes"] if t.steps.get(n["name"]) == name]
    return node


@pytest.mark.parametrize(
    "kind", ["code", "function", "functionItem", "executeCommand", "aiTransform", "ssh"]
)
def test_what_counts_as_hand_written(kind):
    assert kinds.is_code(_step(kind)) and not kinds.is_code(_step("set"))


@pytest.mark.parametrize(
    "kind, params, name",
    [
        *((k, {}, "disk") for k in ("readWriteFile", "readBinaryFile", "readBinaryFiles",
                                    "writeBinaryFile", "localFile")),
        *((k, {}, "caller") for k in ("respondToWebhook", "respondToChat", "chat", "form")),
        *((k, {}, "another-workflow") for k in ("executeWorkflow", "toolWorkflow",
                                                "retrieverWorkflow")),
        ("graphql", {"endpoint": "https://one.example/"}, "web-one-example"),
        ("vectorStorePGVector", {}, "postgres"),
        ("vectorStoreMongoDBAtlas", {}, "mongodb"),
        ("vectorStoreInMemory", {}, kinds.HELD),
        ("vectorStoreQdrant", {}, "qdrant"),
        ("memoryRedisChat", {}, "redis"),
    ],
)  # fmt: skip
def test_the_name_of_what_a_step_acts_on(kind, params, name):
    assert kinds.service(_step(kind, params)) == name


@pytest.mark.parametrize(
    "kind, params, only",
    [
        *(
            (k, {}, True)
            for k in (
                "rssFeedRead",
                "hackerNews",
                "openWeatherMap",
                "wikipedia",
                "toolSerpApi",
                "readBinaryFile",
                "readBinaryFiles",
            )
        ),
        *((k, {"operation": "read"}, False) for k in ("rocketchat", "jinaAi", "airtop")),
        ("notion", {"operation": "getAll"}, True),
        ("notion", {"operation": "update"}, False),
        ("vectorStoreQdrant", {"mode": "load"}, True),
        ("vectorStoreQdrant", {"mode": "insert"}, False),
        ("httpRequest", {"operation": "get"}, False),
        ("form", {"operation": "get"}, False),
    ],
)
def test_what_is_known_to_read_only(kind, params, only):
    assert kinds.reads_only(_step(kind, params)) is only


def test_what_code_acts_on_by_its_kind():
    for kind, name in (("executeCommand", "disk"), ("ssh", "ssh")):
        assert set(_lists(_flow(HOOK, ("Run", kind, {}), edges=["Hook Run"]))) == {name}


def test_a_store_in_memory_is_no_destination():
    flow = _flow(HOOK, ("Keep", "vectorStoreInMemory", {"mode": "insert"}), edges=["Hook Keep"])
    assert _lists(_lc(flow, "Keep")) == {}


def test_a_switch_with_no_way_for_the_rest_may_give_nothing():
    def ways(**options):
        rule = {"conditions": TIED[2]["conditions"]}
        flow = _flow(HOOK, ("Way", "switch", {"rules": {"values": [rule, rule]},
                                              "options": options}), SEND,
                     edges=["Hook Way", "Way Send"])  # fmt: skip
        return _node(flow, "Way")["output"]

    assert "none" in ways() and "none" not in ways(fallbackOutput="extra")


def test_a_second_way_out_for_an_error():
    def ways(**how):
        return _node(_flow(HOOK, _set(a="x"), edges=["Hook Set"], Set=how), "Set")["output"]

    assert "o1" in ways(onError="continueErrorOutput") and "o1" not in ways()


def test_whether_a_set_keeps_the_rest_by_its_version():
    def keeps(version, **params):
        flow = _flow(HOOK, ("Set", "set", params), edges=["Hook Set"], Set={"typeVersion": version})
        return "out.rest == in0.rest" in _node(flow, "Set")["ensures"]

    assert keeps(2) and not keeps(2, keepOnlySet=True)
    assert keeps(3) and keeps(3.1, include="all") and not keeps(3.1, include="none")
    assert keeps(3.4, includeOtherFields=True) and not keeps(3.4)


def test_a_field_that_is_set_to_a_file_is_open():
    def listed(kind):
        row = {"name": "data", "value": "x", "type": kind}
        flow = _flow(HOOK, ("Set", "set", {"assignments": {"assignments": [row]}}),
                     ("Send", "googleDrive", {"inputDataFieldName": "data", "name": "x"}),
                     edges=["Hook Set", "Set Send"])  # fmt: skip
        return "Set" in _lists(flow)["googledrive"]

    assert listed("binary") and not listed("string")


def test_a_wait_until_a_time_hands_on_what_came_in():
    for how, passes in (("timeInterval", True), ("specificTime", True), ("webhook", False)):
        node = _node(_flow(HOOK, ("W", "wait", {"resume": how}), edges=["Hook W"]), "W")
        assert (node["ensures"] == ["out == in0"]) is passes


def test_a_wait_may_answer_the_caller():
    for mode, to in (("lastNode", {"caller"}), ("onReceived", set())):
        wait = ("W", "wait", {"resume": "webhook", "responseMode": mode})
        assert set(_lists(_flow(HOOK, wait, _set(a="x"), edges=["Hook W", "W Set"]))) == to


def test_a_step_that_stops_all_acts_on_nothing():
    flow = _flow(HOOK, ("Stop", "stopAndError", {}), edges=["Hook Stop"])
    assert _lists(flow) == {} and "none" not in _node(flow, "Stop")["output"]


def test_what_works_on_each_item_gives_one_for_it():
    for kind, may in (("html", False), ("limit", True)):
        node = _node(_flow(HOOK, ("Do", kind, {}), edges=["Hook Do"]), "Do")
        assert ("none" in node["output"]) is may


def test_the_old_triggers():
    for kind in ("cron", "interval", "start"):
        assert read(_flow(("T", kind, {}), SEND, edges=["T Send"])).triggers


def test_a_dollar_that_picks_a_piece_of_a_page_names_no_step():
    def flow(code):
        return _flow(HOOK, ("Code", "code", {"jsCode": code}), edges=["Hook Code"])

    translate(read(flow("const $ = cheerio.load(x); return $(y)")))
    with pytest.raises(Refused, match="worked out"):
        translate(read(flow("return $(y)")))


def test_every_reason_of_the_checker_is_one_of_three():
    assert {measure._decides(x) for x in ("which way it goes", "whether and how", "out")} == {
        measure.GOES, measure.SENDS, measure.HANDS_ON}  # fmt: skip


def test_a_filter_may_give_nothing():
    assert "none" in _node(_flow(HOOK, ("F", "filter", {}), edges=["Hook F"]), "F")["output"]


def test_a_value_that_is_true_or_false_is_open_within_a_text():
    def says(path):
        send = ("Send", "slack", {"text": f"=It is {{{{ $json.{path} }}}}"})
        node = _node(_flow(HOOK, TIED, send, edges=["Hook If", "If Send"]), "Send")
        return any("it.value" in e for e in node["ensures"])

    assert says("a") and not says("ok")  # the condition takes `ok` as true or false
