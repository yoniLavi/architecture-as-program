"""Workflows of others as graphs of ours (try-lists-on-others-systems, 2.1). Every workflow here is
ours: none that others made is in the repository."""

from __future__ import annotations

import deciding
import pytest
from graph_obligations import shapes_of

from poc.others import measure
from poc.others.kinds import INTERNAL
from poc.others.translate import refusals, translate
from poc.others.workflow import Computed, Path, Refused, expression, read, value
from tests.others_table import our_table  # noqa: F401

HOOK, SEND = (
    ("Hook", "webhook", {}),
    ("Send", "slack", {"operation": "post", "text": "={{ $json.a }}"}),
)


def _flow(*steps, edges, **flags):
    """`edges` as "A B", "A.1 B" for a second way out, "A B 1" for a second input."""
    nodes = [{"name": n, "type": f"n8n-nodes-base.{t}", "typeVersion": 3.4, "parameters": p,
              **flags.get(n, {})} for n, t, p in steps]  # fmt: skip
    joined: dict = {}
    for e in edges:
        a, b, *k = e.split()
        a, _, kind = a.partition(":")
        a, _, out = a.partition(".")
        outs = joined.setdefault(a, {}).setdefault(kind or "main", [])
        while len(outs) <= int(out or 0):
            outs.append([])
        outs[int(out or 0)].append({"node": b, "type": "main", "index": int(k[0]) if k else 0})
    return {"nodes": nodes, "connections": joined}


def _lists(flow, whole=False) -> dict[str, set[str]]:
    t = translate(read(flow), whole)
    assert refusals(t) == []
    checker = deciding.Checker({g["name"]: g for g in t.graphs}, shapes_of(t.records))
    return {to[1]: {t.steps[n] for _, n in checker.ask(to).nodes if n in t.counted}
            for to in checker.destinations() if to[1] not in INTERNAL}  # fmt: skip


def _set(name="Set", keeps=False, **fields):
    rows = [{"name": k, "value": v} for k, v in fields.items()]
    return name, "set", {"assignments": {"assignments": rows}, "includeOtherFields": keeps}


# ── Expressions ──


@pytest.mark.parametrize(
    "text, path",
    [
        ("$json.a.b", Path(None, ("a", "b"))),
        (" $json['a b'][0].c ", Path(None, ("a b", "0", "c"))),
        ("$json?.a?.b", Path(None, ("a", "b"))),
        ("$('A step').item.json.x", Path("A step", ("x",))),
        ('$node["A"].json["x"]', Path("A", ("x",))),
        ("$('A').first().json.x", Path("A", ("x",))),
        ("$('A').item.binary.data", Path("A", ("binary", "data"))),
        ("$json.a.trim()", Computed(frozenset())),
        ("$json.a.length", Computed(frozenset())),
        ("$json.a || 'x'", Computed(frozenset())),
        ("$json.a + $('B').item.json.c", Computed(frozenset({"B"}))),
        ("$now", Computed(frozenset())),
    ],
)
def test_an_expression_hands_a_value_on_or_computes(text, path):
    assert expression(text) == path


def test_only_a_text_that_begins_with_an_equals_sign_has_expressions():
    assert value("{{ $json.a }}") == ["{{ $json.a }}"]
    assert value("=to {{ $json.a }}!") == ["to ", Path(None, ("a",)), "!"]


# ── Values ──


@pytest.mark.parametrize(
    "middle, listed",
    [
        (_set(a="={{ $json.b }}"), set()),
        (_set(a="fixed"), set()),
        (_set(a="=It is {{ $json.b }}"), set()),
        (_set(a="={{ $json.b.trim() }}"), {"Set"}),
        (_set(other="={{ $json.b.trim() }}", a="x"), set()),  # what is computed is not sent
        (_set(b="x"), set()),  # `a` is not kept, so it is empty
        (_set(b="x", keeps=True), set()),
        (("Set", "code", {"jsCode": "return items"}), {"Set"}),
        (("Set", "noOp", {}), set()),
        (("Set", "wait", {"amount": 5}), set()),
        (("Set", "wait", {"resume": "webhook"}), {"Set"}),
        (("Set", "somethingNew", {}), {"Set"}),
    ],
)
def test_what_a_step_hands_on(middle, listed):
    assert _lists(_flow(HOOK, middle, SEND, edges=["Hook Set", "Set Send"]))["slack"] == listed


def test_a_value_from_a_step_that_is_named_leads_to_that_step_alone():
    send = ("Send", "slack", {"operation": "post", "text": "={{ $('One').item.json.a }}"})
    one, two = _set("One", a="={{ $json.b.trim() }}"), _set("Two", a="={{ $json.b.trim() }}")
    flow = _flow(HOOK, one, two, send, edges=["Hook One", "One Two", "Two Send"])
    assert _lists(flow)["slack"] == {"One"}


def test_a_step_that_computes_may_use_every_step_it_names():
    send = ("Send", "slack", {"operation": "post", "text": "={{ $('One').item.json.a + 1 }}"})
    one, two = _set("One", a="={{ $json.b.trim() }}"), _set("Two", a="x")
    flow = _flow(HOOK, one, two, send, edges=["Hook One", "One Two", "Two Send"])
    assert _lists(flow)["slack"] == {"One", "Send"}


def test_a_file_is_a_use_of_what_comes_in():
    make = ("Make", "editImage", {})
    for params, read_ in (({"inputDataFieldName": "data"}, {"Make"}), ({"text": "data"}, set())):
        send = ("Send", "slack", {"operation": "upload", **params})
        assert _lists(_flow(HOOK, make, send, edges=["Hook Make", "Make Send"]))["slack"] == read_


# ── Routes, and how many ──


def _if(left, kind, op, right=""):
    c = {"leftValue": left, "rightValue": right, "operator": {"type": kind, "operation": op}}
    return "If", "if", {"conditions": {"conditions": [c], "combinator": "and"}}


@pytest.mark.parametrize(
    "way, listed, whole",
    [
        (_if("={{ $json.ok }}", "boolean", "true"), set(), set()),
        (_if("={{ $json.b }}", "string", "equals", "x"), {"If"}, set()),
        (_if("={{ $json.b }}", "string", "contains", "x"), {"If"}, set()),
        (_if("={{ $json.b.length }}", "number", "gt", 3), {"If"}, {"If"}),
        (_if("={{ $json.b }}", "string", "equals", "={{ $json.c }}"), {"If"}, {"If"}),
    ],
)
def test_a_condition(way, listed, whole):
    flow = _flow(HOOK, way, SEND, edges=["Hook If", "If Send"])
    assert (_lists(flow)["slack"], _lists(flow, whole=True)["slack"]) == (listed, whole)


@pytest.mark.parametrize("kind", ["code", "splitOut", "limit", "aggregate"])
def test_a_step_that_may_give_none_decides_what_follows(kind):
    """Nothing it hands on is sent. Whether and how often anything is sent is still up to it."""
    send = ("Send", "slack", {"operation": "post", "text": "fixed"})
    flow = _flow(HOOK, ("Many", kind, {}), send, edges=["Hook Many", "Many Send"])
    assert _lists(flow)["slack"] == {"Many"}


def test_ways_that_exclude_each_other_may_meet_and_streams_may_not():
    a, b = _set("A", a="x"), _set("B", a="y")
    both = _flow(HOOK, _if("={{ $json.ok }}", "boolean", "true"), a, b, SEND,
                 edges=["Hook If", "If A", "If.1 B", "A Send", "B Send"])  # fmt: skip
    assert _lists(both)["slack"] == set()
    split = _flow(HOOK, a, b, SEND, edges=["Hook A", "Hook B", "A Send", "B Send"])
    assert "not exclusive" in " ".join(refusals(translate(read(split))))


# ── Acting outside ──


def test_what_a_step_sends():
    for more, listed in (({}, set()), ({"to": "={{ $json.b.trim() }}"}, {"Send"})):
        send = ("Send", "slack", {"operation": "post", "text": "={{ $json.a }}", **more})
        assert _lists(_flow(HOOK, send, edges=["Hook Send"]))["slack"] == listed
    again = _flow(HOOK, SEND, edges=["Hook Send"], Send={"retryOnFail": True})
    assert _lists(again)["slack"] == {"Send"}


def test_a_step_that_is_switched_off_does_nothing():
    flow = _flow(HOOK, SEND, edges=["Hook Send"], Send={"disabled": True})
    assert _lists(flow) == {}


def test_what_is_stored_is_followed_to_who_stored_it():
    keep = ("Keep", "airtable", {"operation": "create", "a": "={{ $json.b.trim() }}"})
    look = ("Look", "airtable", {"operation": "search"})
    timer = ("Timer", "scheduleTrigger", {})
    flow = _flow(HOOK, keep, timer, look, SEND, edges=["Hook Keep", "Timer Look", "Look Send"])
    assert _lists(flow)["slack"] == {"Look", "Keep"}


def test_an_agent_is_listed_for_every_tool_it_holds():
    agent = ("Agent", "agent", {"text": "={{ $json.a }}"})
    tool, memory = ("Tool", "gmailTool", {"operation": "send"}), ("Memory", "memoryBuffer", {})
    flow = _flow(HOOK, agent, tool, memory,
                 edges=["Hook Agent", "Tool:ai_tool Agent", "Memory:ai_memory Agent"])  # fmt: skip
    assert _lists(flow) == {"gmail": {"Agent"}}


def test_web_requests_are_told_apart_by_host():
    a = ("A", "httpRequest", {"url": "https://one.example/x"})
    b = ("B", "httpRequest", {"url": "=https://two.example/{{ $json.a.trim() }}"})
    assert set(_lists(_flow(HOOK, a, b, edges=["Hook A", "Hook B"]))) == {
        "web-one-example", "web-two-example"
    }  # fmt: skip


# ── Refused ──


@pytest.mark.parametrize(
    "steps, edges, why",
    [
        ((HOOK, _set("A"), _set("B")), ["Hook A", "A B", "B A"], "a loop"),
        ((_set("A"), _set("B")), ["A B"], "no trigger"),
        ((HOOK, _set("A"), _set("A")), ["Hook A"], "two steps of one name"),
    ],
)
def test_what_cannot_be_put_is_refused(steps, edges, why):
    with pytest.raises(Refused, match=why):
        read(_flow(*steps, edges=edges))


def test_a_workflow_that_runs_itself_is_a_loop():
    again = ("Again", "executeWorkflow", {"workflowId": "={{ $workflow.id }}"})
    with pytest.raises(Refused, match="a loop"):
        translate(read(_flow(HOOK, again, edges=["Hook Again"])))


def test_a_step_that_never_runs_is_counted_and_left_out():
    t = translate(read(_flow(HOOK, SEND, _set("Lost"), edges=["Hook Send"])))
    assert t.unreached == 1 and set(t.steps.values()) == {"Hook", "Send"}


def test_no_word_of_a_workflow_is_in_its_graph():
    send = ("Send", "slack", {"operation": "post", "text": "=Dear {{ $json.secretField }}"})
    t = translate(read(_flow(HOOK, send, edges=["Hook Send"])))
    assert not any(w in str((t.graphs, t.records)) for w in ("Dear", "secretField", "Send"))


# ── What two reviews found, before the registration ─────────────────────

MADE = ("Made", "agent", {"text": "={{ $json.q }}"})


def _lc(flow, *names):
    for n in flow["nodes"]:
        if n["name"] in names:
            n["type"] = n["type"].replace("n8n-nodes-base", "@n8n/n8n-nodes-langchain")
    return flow


def _sent_by(kind, params, **flags):
    """What the model before a step decides of it. That it decides whether the step runs at all
    is always so, and says nothing of what is sent."""
    flow = _flow(HOOK, MADE, ("Last", kind, params), edges=["Hook Made", "Made Last"], **flags)
    [on] = measure._lists(translate(read(_lc(flow, "Made")))).values()
    assert measure.GOES in on["Made"]
    return measure.HANDS_ON in on["Made"]


@pytest.mark.parametrize(
    "kind, params",
    [
        ("respondToWebhook", {}),  # by default, what came in
        ("respondToWebhook", {"respondWith": "allIncomingItems"}),
        ("executeWorkflow", {"workflowId": "7"}),
        ("kafka", {"topic": "a"}),
        ("notion", {"columns": {"mappingMode": "autoMapInputData"}}),
        ("postgres", {"columns": "a,b"}),
        ("googleDrive", {}),  # the file's field has a default name
        ("googleDrive", {"inputDataFieldName": "data"}),
        ("gmail", {"options": {"attachmentsUi": {"attachmentsBinary": [{"property": "data"}]}}}),
        ("slack", {"options": {"attachments": "a,b"}}),
        ("neverHeardOf", {}),
    ],
)
def test_what_is_sent_without_an_expression_is_not_missed(kind, params):
    assert _sent_by(kind, params)


def test_a_model_decides_whether_a_fixed_text_is_sent_and_nothing_else():
    assert not _sent_by("respondToWebhook", {"respondWith": "noData"})
    assert not _sent_by("slack", {"text": "Hello"})
    [on] = _lists(
        _flow(HOOK, _set(b="={{ $json.a.trim() }}"), ("Last", "slack", {"text": "Hello"}),
              edges=["Hook Set", "Set Last"])
    ).values()  # fmt: skip
    assert on == set()


def test_a_step_beside_it_may_have_run_and_one_on_another_way_cannot():
    beside = _flow(HOOK, ("Code", "code", {"jsCode": "x"}),
                   ("Send", "slack", {"text": "={{ $('Code').first().json.x }}"}),
                   edges=["Hook Code", "Hook Send"])  # fmt: skip
    assert _lists(beside) == {"slack": {"Code"}}
    route = ("If", "if", {"conditions": {"conditions": [
        {"leftValue": "={{ $json.ok }}", "operator": {"type": "boolean", "operation": "true"}}]}})  # fmt: skip
    other = _flow(HOOK, route, ("Code", "code", {"jsCode": "x"}),
                  ("Send", "slack", {"text": "={{ $('Code').first().json.x }}"}),
                  edges=["Hook If", "If.0 Code", "If.1 Send"])  # fmt: skip
    assert _lists(other) == {"slack": {"Send"}}


def test_two_steps_that_use_each_other_are_refused():
    flow = _flow(HOOK, ("A", "slack", {"text": "={{ $('B').first().json.x }}"}),
                 ("B", "slack", {"text": "={{ $('A').first().json.x }}"}),
                 edges=["Hook A", "Hook B"])  # fmt: skip
    with pytest.raises(Refused, match="each other"):
        translate(read(flow))


def test_names_of_steps():
    assert expression(r"$('It\'s').item.json.a") == Path("It's", ("a",))
    assert expression("$node.Code.json.a") == Path("Code", ("a",))
    assert expression("f($node.Code.json.a)") == Computed(frozenset({"Code"}))
    for text in ("$(x).item.json.a", "$('a' + b).first()", "$items(x)"):
        with pytest.raises(Refused, match="worked out"):
            expression(text)
    assert expression("$items()") == Computed(frozenset())


def test_the_name_of_a_field_leads_into_it():
    def of(name, **options):
        flow = _flow(HOOK, ("Code", "code", {"jsCode": "x"}),
                     ("Set", "set", {"assignments": {"assignments": [
                         {"name": name, "value": "={{ $json.x }}"}]}, "options": options}),
                     ("Send", "slack", {"text": "={{ $json.a[0].b }}"}),
                     edges=["Hook Code", "Code Set", "Set Send"])  # fmt: skip
        return _lists(flow)["slack"]

    assert of("a[0].b") == of("a[0]") == {"Code"}
    assert of("a[0].b", dotNotation=False) == {"Code", "Set"}


def test_who_may_give_nothing_decides_whether_the_rest_runs():
    for kind, params in (("airtable", {"operation": "update"}), ("extractFromFile", {}),
                         ("agent", {})):  # fmt: skip
        flow = _flow(HOOK, ("One", kind, params), ("Send", "slack", {"text": "Hi"}),
                     edges=["Hook One", "One Send"])  # fmt: skip
        assert _lists(flow)["slack"] == {"One"}


def _ask(name, op="true"):
    return name, "if", {"conditions": {"conditions": [
        {"leftValue": "={{ $json.ok }}", "operator": {"type": "boolean", "operation": op}}]}}  # fmt: skip


def test_a_way_that_always_gives_something_is_open():
    flow = _flow(HOOK, _ask("If"), ("Send", "slack", {"text": "Hi"}),
                 edges=["Hook If", "If.0 Send"], If={"alwaysOutputData": True})  # fmt: skip
    assert _lists(flow) == {"slack": {"If"}}


def test_the_same_question_twice_is_not_refused():
    flow = _flow(HOOK, _ask("If"), _ask("Again"), ("Send", "slack", {"text": "Hi"}),
                 edges=["Hook If", "If.0 Again", "Again.0 Send"])  # fmt: skip
    assert _lists(flow) == {"slack": {"Again"}}
    text = [("If", "x"), ("Again", "y")]
    steps = [(n, "if", {"conditions": {"conditions": [
        {"leftValue": "={{ $json.b }}", "rightValue": v,
         "operator": {"type": "string", "operation": "equals"}}]}}) for n, v in text]  # fmt: skip
    flow = _flow(HOOK, *steps, ("Send", "slack", {"text": "Hi"}),
                 edges=["Hook If", "If.1 Again", "Again.0 Send"])  # fmt: skip
    assert _lists(flow) == {"slack": {"If", "Again"}}
    assert _lists(flow, whole=True) == {"slack": {"Again"}}


def test_several_ways_at_once_are_refused():
    rows = {"rules": {"values": [{}, {}]}, "options": {"allMatchingOutputs": True}}
    flow = _flow(HOOK, ("Switch", "switch", rows), SEND, ("B", "slack", {"text": "x"}),
                 edges=["Hook Switch", "Switch.0 Send", "Switch.1 B"])  # fmt: skip
    with pytest.raises(Refused, match="several ways"):
        translate(read(flow))


def test_what_is_switched_off_goes_on_by_its_first_way():
    flow = _flow(HOOK, ("If", "if", {}), SEND, ("B", "gmail", {"text": "x"}),
                 edges=["Hook If", "If.0 Send", "If.1 B"], If={"disabled": True})  # fmt: skip
    assert _lists(flow) == {"slack": set()}


@pytest.mark.parametrize(
    "code", ["fetch(u)", "curl http://x", "requests.post(u)", "$helpers.httpRequest(o)"]
)
def test_an_address_that_is_worked_out_may_be_any_host(code):
    fixed = ("Post", "httpRequest", {"url": "https://one.example/", "body": "x"})
    flow = _flow(HOOK, ("Code", "code", {"jsCode": code}), fixed, edges=["Hook Code", "Hook Post"])
    got = _lists(flow)
    assert "Code" in got["web-one-example"] and "Code" in got["web"]


@pytest.mark.parametrize(
    "url, name",
    [
        ("https://me:pw@one.example/a", "web-one-example"),
        ("=https://one.example/{{ $json.a }}", "web-one-example"),
        ("=https://api.{{ $json.a }}.example/", "web"),
        ("=https://one{{ $json.a }}/", "web"),
        ("={{ $json.a }}", "web"),
    ],
)
def test_the_name_of_a_host(url, name):
    flow = _flow(HOOK, ("Post", "httpRequest", {"url": url}), edges=["Hook Post"])
    assert set(_lists(flow)) == {name}


def _agent(*helpers, **flags):
    flow = _flow(HOOK, ("Agent", "agent", {}), *helpers,
                 edges=["Hook Agent", *(f"{h[0]}:ai_tool Agent" for h in helpers)], **flags)  # fmt: skip
    return _lists(_lc(flow, "Agent", *(h[0] for h in helpers if h[1] not in ("gmailTool",))))


def test_what_is_joined_to_a_model():
    assert set(_agent(("T", "toolHttpRequest", {"url": "https://one.example/"}))) == {
        "web-one-example"
    }
    assert set(_agent(("T", "gmailTool", {}))) == {"gmail"}
    assert _agent(("T", "gmailTool", {}), T={"disabled": True}) == {}
    assert _agent(("T", "agentTool", {}), ("M", "memoryBuffer", {})) == {}
    assert set(_agent(("M", "memoryPostgresChat", {}))) == {"postgres"}
    assert set(_agent(("T", "toolCode", {"jsCode": "fetch(u)"}))) == {"web"}


def test_what_a_workflow_keeps_is_followed():
    keep = "const s = $getWorkflowStaticData('global'); "
    flow = _flow(HOOK, ("Tick", "scheduleTrigger", {}), ("In", "code", {"jsCode": keep + "s.a=1"}),
                 ("Out", "code", {"jsCode": keep + "return s.a"}), SEND,
                 edges=["Hook In", "Tick Out", "Out Send"])  # fmt: skip
    assert _lists(flow) == {"slack": {"In", "Out"}}


def test_a_setting_that_was_left_out_has_its_default():
    flow = _flow(HOOK, ("Read", "airtable", {}), SEND, edges=["Hook Read", "Read Send"])
    assert set(_lists(flow)) == {"slack"}


@pytest.mark.parametrize(
    "kind, params, version",
    [
        ("googleSheets", {"operation": "append"}, 2),
        ("airtable", {"operation": "append"}, 1),
        ("coda", {"operation": "createRow"}, 1.2),
        ("amqp", {}, 1),
        ("hubspot", {"resource": "form"}, 2),
        ("respondToWebhook", {"respondWith": "binary"}, 1),
        ("serviceNow", {"dataToSend": "mapInput"}, 1),
        ("gmail", {"attachmentsUi": {"attachmentsBinary": [{}]}}, 3.4),
        ("gmail", {"attachmentsUi": {"attachmentsBinary": [{"other": "x"}]}}, 3.4),
    ],
)
def test_what_a_step_sends_with_no_word_of_it_in_its_settings(kind, params, version):
    assert _sent_by(kind, params, Last={"typeVersion": version})


def test_a_later_version_and_a_full_row_are_not_open_for_that():
    for kind, params, version in (
        ("googleSheets", {"operation": "append"}, 4),
        ("gmail", {"attachmentsUi": {"attachmentsBinary": [{"property": "data"}]}}, 3.4),
    ):
        flow = _flow(HOOK, _set(b="={{ $json.a.trim() }}"), ("Last", kind, params),
                     edges=["Hook Set", "Set Last"], Last={"typeVersion": version})  # fmt: skip
        [on] = _lists(flow).values()
        assert "Last" not in on


@pytest.mark.parametrize(
    "start, params, answers",
    [
        ("webhook", {"responseMode": "lastNode"}, True),
        ("webhook", {}, False),
        ("chatTrigger", {}, True),
        ("chatTrigger", {"options": {"responseMode": "responseNode"}}, False),
    ],
)
def test_the_caller_is_given_what_the_last_step_gave(start, params, answers):
    flow = _flow(("Start", start, params), ("Code", "code", {"jsCode": "x"}),
                 _set(b="={{ $json.a }}"), edges=["Start Code", "Code Set"])  # fmt: skip
    assert _lists(flow) == ({"caller": {"Code"}} if answers else {})


def test_a_model_whose_words_go_out_as_they_come_writes_to_the_caller():
    def sends(mode):
        flow = _flow(("Start", "chatTrigger", {"options": {"responseMode": mode}}), MADE,
                     _set(b="fixed"), edges=["Start Made", "Made Set"])  # fmt: skip
        on = measure._lists(translate(read(_lc(flow, "Made"))))["caller"]
        return measure.SENDS in on["Made"]

    assert sends("streaming") and not sends("lastNode")


def test_files_are_kept_or_dropped_as_n8n_does_it():
    def lists(version, **params):
        flow = _flow(HOOK, ("Code", "code", {"jsCode": "x"}), ("Set", "set", params),
                     ("Send", "googleDrive", {"inputDataFieldName": "data", "name": "x"}),
                     edges=["Hook Code", "Code Set", "Set Send"],
                     Set={"typeVersion": version})  # fmt: skip
        got = translate(read(flow))
        [node] = [n for g in got.graphs for n in g["nodes"] if got.steps.get(n["name"]) == "Set"]
        assert _lists(flow) == {"googledrive": {"Code"}}  # the set is never on it
        return "out.files == in0.files" in node["ensures"]

    assert lists(2) and not lists(2, keepOnlySet=True)
    assert not lists(3.3, includeOtherFields=True)
    assert lists(3.3, options={"includeBinary": True})
    assert lists(3.4, includeOtherFields=True) and not lists(3.4)
    assert not lists(3.4, includeOtherFields=True, options={"stripBinary": True})


def test_a_field_set_from_inside_itself_does_not_grow_without_end():
    steps = [(f"S{i}", "set", {"assignments": {"assignments": [
        {"name": "data", "value": f"={{{{ $json.data.f{i} }}}}"}]}}) for i in range(8)]  # fmt: skip
    chain = ["Hook S0", *(f"S{i} S{i + 1}" for i in range(7)), "S7 Send"]
    t = translate(read(_flow(HOOK, *steps, SEND, edges=chain)))
    assert sum(map(len, t.records["records"].values())) < 40


def test_the_next_page_may_lie_on_any_host():
    paged = {"url": "https://one.example/", "options": {"pagination": {"pagination": {
        "nextURL": "={{ $response.body.next }}"}}}}  # fmt: skip
    flow = _flow(HOOK, ("A", "httpRequest", paged),
                 ("B", "httpRequest", {"url": "https://two.example/"}), edges=["Hook A", "A B"])  # fmt: skip
    assert "A" in _lists(flow)["web-two-example"]


def test_what_an_evaluation_sets_goes_to_a_table():
    def lists(operation):
        of = {"operation": operation, "source": "googleSheets"}
        return set(_lists(_flow(HOOK, ("E", "evaluation", of), edges=["Hook E"])))

    assert lists("setOutputs") == {"googlesheets"} and lists("setMetrics") == set()


def test_what_only_reads_is_no_destination():
    for kind, op, reads in (("slack", "getPermalink", True), ("postgres", "listTables", True),
                            ("mongoDb", "findOneAndUpdate", False), ("rocketchat", "read", False),
                            ("slack", "getaway", False)):  # fmt: skip
        flow = _flow(HOOK, ("X", kind, {"operation": op}), edges=["Hook X"])
        assert (_lists(flow) == {}) == reads, op


def test_an_old_trigger_starts_a_workflow_and_two_sets_of_data_may_meet():
    flow = _flow(("Cron", "cron", {}), ("Code", "code", {"jsCode": "x"}),
                 ("Same", "compareDatasets", {}), SEND,
                 edges=["Cron Code", "Cron Same", "Code Same 1", "Same Send"])  # fmt: skip
    assert _lists(flow)["slack"] == {"Code", "Same"}


# ── What a review found that no test would have caught, after the run ────


def _middle(step, send=SEND, **flags):
    return _lists(_flow(HOOK, step, send, edges=["Hook Set", "Set Send"], **flags))["slack"]


def test_a_field_that_is_not_kept_is_empty_and_one_that_is_kept_came_from_before():
    def lists(keeps):
        flow = _flow(HOOK, ("Code", "code", {"jsCode": "x"}), _set(b="x", keeps=keeps),
                     ("Send", "slack", {"text": "={{ $json.a }}"}),
                     edges=["Hook Code", "Code Set", "Set Send"])  # fmt: skip
        got = measure._lists(translate(read(flow)))["slack"]
        return measure.HANDS_ON in got["Code"]

    assert lists(True) and not lists(False)


@pytest.mark.parametrize("how", [{"onError": "continueRegularOutput"}, {"continueOnFail": True}])
def test_a_step_that_goes_on_after_an_error_is_open(how):
    assert _middle(_set(a="={{ $json.b }}")) == set()
    assert _middle(_set(a="={{ $json.b }}"), Set=how) == {"Set"}
    assert _middle(("Set", "noOp", {}), Set=how) == set()


@pytest.mark.parametrize(
    "params", [{"include": "selected"}, {"include": "except"}, {"mode": "raw", "jsonOutput": "{}"}]
)
def test_a_set_that_picks_or_is_written_raw_is_open(params):
    step = _set(a="={{ $json.b }}", keeps=True)
    assert _middle(step) == set()
    assert _middle((*step[:2], {**step[2], **params})) == {"Set"}


def test_a_classifier_that_may_go_several_ways_is_refused():
    def flow(**options):
        return _lc(_flow(HOOK, ("Which", "textClassifier", {"options": options}), _set("A", a="x"),
                         _set("B", a="x"), edges=["Hook Which", "Which.0 A", "Which.1 B"]),
                   "Which")  # fmt: skip

    translate(read(flow()))
    with pytest.raises(Refused, match="several ways at once"):
        translate(read(flow(multiClass=True)))


def test_a_merge_of_ways_that_exclude_each_other_has_one_input():
    route = ("If", "if", {"conditions": {"conditions": [
        {"leftValue": "={{ $json.ok }}", "operator": {"type": "boolean", "operation": "true"}}]}})  # fmt: skip
    flow = _flow(HOOK, route, _set("A", a="x"), _set("B", a="y"), ("Merge", "merge", {}), SEND,
                 edges=["Hook If", "If.0 A", "If.1 B", "A Merge 0", "B Merge 1", "Merge Send"])  # fmt: skip
    t = translate(read(flow))
    [merge] = [n for g in t.graphs for n in g["nodes"] if t.steps.get(n["name"]) == "Merge"]
    assert merge["merge"] and len(merge["inputs"]) == 1 and refusals(t) == []


def test_a_request_that_only_asks_for_a_page_is_a_destination():
    flow = _flow(HOOK, ("Get", "httpRequest", {"url": "https://one.example/", "method": "GET"}),
                 ("Reply", "respondToWebhook", {"respondWith": "noData"}),
                 edges=["Hook Get", "Get Reply"])  # fmt: skip
    assert set(_lists(flow)) == {"web-one-example", "caller"}


def test_a_step_that_names_one_on_another_way_is_counted():
    def flow(name):
        return _flow(HOOK, ("If", "if", {}), ("Code", "code", {"jsCode": "x"}),
                     ("Send", "slack", {"text": f"={{{{ $('{name}').first().json.x }}}}"}),
                     edges=["Hook If", "If.0 Code", "If.1 Send"])  # fmt: skip

    assert [translate(read(flow(n))).apart for n in ("Code", "Hook")] == [1, 0]
