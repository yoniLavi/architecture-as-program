"""What the review of shorten-lists-by-two-statements found: ways to a list that was too short,
each run both ways, and right bodies that were stopped."""

from __future__ import annotations

import contextlib

import pytest
from deciding import Checker
from graph_obligations import shapes_of
from type_parser import parse_type

from poc import contracts
from poc.bank import MemoryBank
from poc.contracts import ContractViolation
from poc.crossing import Records
from poc.graph import assemble, reading, validate_graph_dicts
from poc.handles import World
from poc.llm import LLMResponse
from poc.remaining import Left
from poc.runtime import ExecutionError, execute
from poc.values import Untrusted

SHAPES = shapes_of(
    {
        "enums": {"Kind": ["bug", "praise", "other"]},
        "records": {
            "Note": {"text": "String", "kind": "Kind", "to": "String"},
            "Items": {"items": "List<String>"},
            "Boxed": {"value": "String", "other": "String"},
            "Odd": {"thing": "Mystery", "text": "String"},
        },
        "texts": {},
    }
)
KINDS = ("EventEmitter", "StateHandle", "LLMClient", "DBHandle", "HTTPClient", "Payments",
         "ResponseChannel", "WebpagePost", "ChannelPosting")  # fmt: skip
QUEUE = "EventEmitter<'queue'>"
STORE = "StateHandle<'store', read-write>"
PAY = "Payments<[any], '100'>"
BOOK = "DBHandle<'transactions', read>"
WEB = "HTTPClient<['a.example']>"
SENDS = ["len(sent) == 1", "each sent.emit: it.event == in0.text"]
TO_QUEUE = ("EventEmitter", "queue")
PAID = ["len(sent.send) == 1", "each sent.send: it.recipient == in0.to",
        "each sent.send: it.subject == in0.text", "each sent.send: it.date == '2026-01-01'",
        "each sent.send: it.amount == 1"]  # fmt: skip
READS = ["len(asked.read) == 1", "each asked.read: it.key == 'x'", "out.items == got.read"]
SWAP = ["len(sent.put) == 1", "len(sent.delete) == 0", "each sent.put: it.key == in0.to",
        "each sent.put: it.value == in0.text", "len(asked.get) == 1",
        "each asked.get: it.key == in0.to", "out.text == got.get"]  # fmt: skip


def _node(name, inputs=("Note",), output="Note", ensures=(), **more):
    return {"name": name, "inputs": list(inputs), "output": output,
            "ensures": list(ensures), **more}  # fmt: skip


def _graph(nodes, edges=(), name="G", param="Note", **more):
    caps = list(dict.fromkeys(i for n in nodes for i in n["inputs"] if i.startswith(KINDS)))
    made = []
    for e in edges:
        a, b, *k = e.split()
        made.append({"from": a, "to": b, **({"to_input": int(k[0])} if k else {})})
    return {"name": name, "parameters": [param, *caps], "capabilities": caps, "nodes": nodes,
            "data_edges": made, **more}  # fmt: skip


def _read(to, *graphs):
    assert validate_graph_dicts(list(graphs), SHAPES) == []
    return {n for _, n in Checker({g["name"]: g for g in graphs}, SHAPES).ask(to).nodes}


class _Model:
    def generate(self, _):
        return LLMResponse(text="answer")


def _run(graphs, bodies, world=None, held=(), note=None):
    known = {g["name"]: g for g in graphs}
    world = world or World()
    with reading(known, SHAPES):
        made = assemble(graphs[0], backend=_Model(), world=world)
        for key, text in held:
            world.store("store").put(key, text)
        value = {"text": "new", "kind": "bug", "to": "k", **(note or {})}
        value = Records(SHAPES).from_json(value, parse_type("Note"))
        done = execute(made, value, graphs=known, bodies=bodies)
    return [(e.operation, dict(e.args)) for t in done.trace.walk() for e in t.effects
            if e.kind == "call" and e.outcome == "crossed"]  # fmt: skip


def _with(note, text):
    return type(note)(text=text, kind=note.kind, to=note.to)


def _record(name, **fields):
    return Records(SHAPES).record(name)(**fields)


# ── A node that changes what it then asks about ──


def test_a_node_that_writes_and_reads_one_store_picks_the_order():
    graph = _graph([_node("Swap", ["Note", STORE], ensures=SWAP),
                    _node("Send", ["Note", QUEUE], ensures=SENDS)], ["Swap Send"])  # fmt: skip

    def before(note, store):
        old = store.get(note.to)
        store.put(note.to, note.text)
        return _with(note, old)

    def after(note, store):
        store.put(note.to, note.text)
        return _with(note, store.get(note.to))

    def sent(body):
        def send(note, queue):
            queue.emit(note.text)
            return note

        calls = _run([graph], {"G": {"Swap": body, "Send": send}}, held=[("k", "old")])
        return [a["event"] for op, a in calls if op == "emit"]

    assert (sent(before), sent(after)) == (["old"], ["new"])  # and neither run stops
    assert "Swap" in _read(TO_QUEUE, graph)


def test_where_the_runtime_makes_the_write_it_comes_after():
    nodes = [_node("Swap", ["Note", STORE], ensures=[*SWAP, "out.kind == in0.kind"]),
             _node("Send", ["Note", QUEUE], ensures=SENDS)]  # fmt: skip
    assert "Swap" not in _read(TO_QUEUE, _graph(nodes, ["Swap Send"], remaining_types=True))


def test_a_node_that_pays_and_reads_the_book_picks_the_order():
    def listed(grants, says):
        return _read(TO_QUEUE, _graph([_node("Pay", ["Note", *grants], "Items", says),
                                       _node("Send", ["Items", QUEUE], "Items")],
                                      ["Pay Send"]))  # fmt: skip

    assert listed([PAY, BOOK], [*PAID, *READS]) == {"Pay", "Send"}
    assert listed([PAY, BOOK], ["len(sent) == 0", *READS]) == {"Send"}
    assert listed([BOOK], READS) == {"Send"}


def test_what_a_service_did_is_asked_about_for_what_a_table_answers():
    graph = _graph([_node("Start"), _node("Pay", ["Note", PAY]),
                    _node("Look", ["Note", BOOK], "Items", READS),
                    _node("Send", ["Items", QUEUE], "Items")],
                   ["Start Pay", "Pay Look", "Look Send"])  # fmt: skip
    assert _read(TO_QUEUE, graph) == {"Start", "Pay", "Send"}


def test_the_order_of_calls_to_two_services_is_the_codes():
    post = "ChannelPosting<['general']>"
    says = [x.replace("sent.send", "sent.Payments.send") for x in PAID]
    says += ["len(sent.ChannelPosting.send) == 1",
             "each sent.ChannelPosting.send: it.channel == 'general'",
             "each sent.ChannelPosting.send: it.body == in0.text"]  # fmt: skip
    graph = _graph([_node("Both", ["Note", PAY, post], ensures=says)])
    assert _read(("Payments", "any"), graph) == {"Both"}


# ── A bind, and what its refusal tells ──


@pytest.mark.parametrize("more", [{}, {"given": []}], ids=["all", "nothing"])
def test_a_bind_of_the_node_that_runs_a_graph_is_asked_about(more):
    child = _graph([_node("Payer", ["Note", PAY], **more)], name="Sub")
    bound = _node("Sub", ["Note", PAY], bind={PAY: {"payee": "in0.to", "uses": 1}})
    parent = _graph([_node("Start"), _node("Pick", ensures=["out.text == in0.text"]), bound],
                    ["Start Pick", "Pick Sub"])  # fmt: skip
    assert _read(("Payments", "any"), parent, child) == {"Payer", "Pick", "Start"}

    def paid(who):
        def pick(note):
            return {"text": note.text, "kind": "bug", "to": who}  # a bind goes by a mapping

        def tries(note, pay):
            for name in ("ann", "bob"):
                try:
                    pay.send(name, 1, "s", "2026-01-01")
                    return note
                except Exception:
                    continue

        bodies = {"G": {"Start": lambda n: n, "Pick": pick}, "Sub": {"Payer": tries}}
        calls = _run([parent, child], bodies, World(bank=MemoryBank()))
        return [a["recipient"] for op, a in calls if op == "send"]

    assert (paid("ann"), paid("bob")) == (["ann"], ["bob"])


def test_a_bind_decides_whether_a_stated_call_is_let_through():
    child = _graph([_node("Payer", ["Note", PAY], ensures=[
        x.replace("in0.to", "'ann'") for x in PAID])], name="Sub")  # fmt: skip
    bound = _node("Sub", ["Note", PAY], bind={PAY: {"payee": "in0.to", "uses": 1}})
    parent = _graph([_node("Pick", ensures=["out.text == in0.text"]), bound], ["Pick Sub"])
    assert _read(("Payments", "any"), parent, child) == {"Pick"}


def test_a_bind_by_a_field_that_the_code_is_not_given_is_refused():
    def errors(given):
        node = _node("Payer", ["Note", PAY], given=given,
                     bind={PAY: {"payee": "in0.to", "uses": 1}})  # fmt: skip
        return "\n".join(validate_graph_dicts([_graph([node])], SHAPES))

    assert "a bind goes by `in0.to`" in errors(["in0.text"])
    assert errors(["in0.to"]) == ""


# ── What is marked `Untrusted` ──


def _marked(given, output="Boxed", ensures=("out.value == 'x'",)):
    return _graph([_node("Mid", output=output, ensures=ensures),
                   _node("Send", [f"Untrusted<{output}>", QUEUE], "Untrusted<Note>", given=given)],
                  ["Mid Send"])  # fmt: skip


def test_a_path_into_a_value_that_gets_its_mark_on_the_way():
    assert _read(TO_QUEUE, _marked(["in0.value.other"])) == {"Mid", "Send"}
    assert _read(TO_QUEUE, _marked(["in0.value.value"])) == {"Send"}
    plain = _marked(["in0.value.to"], "Note", ["out.to == 'x'"])
    assert _read(TO_QUEUE, plain) == {"Send"}


def test_a_marked_value_keeps_its_mark():
    t = parse_type("Untrusted<Note>")
    value = Records(SHAPES).from_json({"text": "a", "kind": "bug", "to": "b"}, t)
    for paths in ([], [("value", "to")], [()]):
        assert isinstance(Records(SHAPES).only(value, t, paths), Untrusted)
    assert Records(SHAPES).only(value, t, [("value", "to")]).value.to == "b"


# ── Joins, graphs and types ──


def test_each_input_of_a_join_has_its_own_blanks():
    seen = []

    def body(one, two):
        seen.append((one.text, one.to, two.text, two.to))
        return one

    graph = _graph([_node("Start"), _node("Left"), _node("Right"),
                    _node("Join", ["Note", "Note"], given=["in0.to", "in1.text"])],
                   ["Start Left", "Start Right", "Left Join 0", "Right Join 1"])  # fmt: skip
    same = {n: (lambda note: note) for n in ("Start", "Left", "Right")}
    _run([graph], {"G": {**same, "Join": body}})
    assert seen == [("", "k", "new", "")]


def test_a_node_that_is_a_graph_cannot_say_it():
    child = _graph([_node("Inner")], name="Sub")
    parent = _graph([_node("Sub", given=["in0.to"])])
    assert "is a graph" in "\n".join(validate_graph_dicts([parent, child], SHAPES))


def test_a_type_with_no_blank_is_refused():
    graph = _graph([_node("Take", ["Odd"], "Note", given=["in0.text"])], param="Odd")
    assert "needs the shape of Mystery" in "\n".join(validate_graph_dicts([graph], SHAPES))


def test_a_model_with_tools_cannot_be_said_to_be_asked_once():
    node = _node("Ask", ["Note", "LLMClient<[lookup]>"], ensures=["len(asked) == 1"])
    assert "no grant that only asks" in "\n".join(validate_graph_dicts([_graph([node])], SHAPES))


def test_the_runtime_supplies_equalities_only():
    def errors(line, **more):
        node = _node("Take", ["Items"], "Items", [line], given=[])
        return "\n".join(validate_graph_dicts([_graph([node], param="Items", **more)], SHAPES))

    assert errors("out.items == in0.items", remaining_types=True) == ""
    assert "is not given" in errors("out.items == in0.items")
    assert "is not given" in errors("each out.items: it in in0.items", remaining_types=True)


# ── Right bodies that were stopped ──


def test_a_page_handed_on():
    says = [
        "len(sent.fetch) == 1",
        "each sent.fetch: it.url == in0.to",
        "out.text == got.fetch.body",
    ]
    graph = _graph([_node("Fetch", ["Note", WEB], ensures=says)])
    world = World(web={"http://a.example/": "a page"})

    def right(note, web):
        return _with(note, web.fetch(note.to).body)

    def wrong(note, web):
        web.fetch(note.to)
        return _with(note, "another page")

    note = {"to": "http://a.example/"}
    [(op, _)] = _run([graph], {"G": {"Fetch": right}}, world, note=note)
    assert op == "fetch"
    with pytest.raises(ContractViolation, match="got"):
        _run([graph], {"G": {"Fetch": wrong}}, world, note=note)


def test_the_kind_says_which_of_two_operations_answered():
    talk = "ResponseChannel<user>"
    says = ["len(sent.ResponseChannel.send) == 1", "len(sent.Payments.send) == 1",
            "out.text == got.ResponseChannel.send.session_id"]  # fmt: skip
    graph = _graph([_node("Both", ["Note", talk, PAY], ensures=says)])

    def body(note, channel, pay):
        pay.send("ann", 1, "s", "2026-01-01")
        return _with(note, channel.send("hi").session_id)

    for line in (says[2], says[2].replace("ResponseChannel.", "")):
        graph["nodes"][0]["ensures"][2] = line
        assert len(_run([graph], {"G": {"Both": body}}, World(bank=MemoryBank()))) == 2


def test_a_value_with_no_class_is_handed_over_in_part():
    whole = {"text": "a", "kind": "bug", "to": "b"}
    made = Records(SHAPES).only(whole, parse_type("Note"), [("to",)])
    assert made == {"text": "", "kind": "bug", "to": "b"}


# ── What the second review found untested ──

GET = "StateHandle<'store', read>"
MODEL = "LLMClient<inference>"
ONCE = ["len(asked.get) == 1", "each asked.get: it.key == in0.to", "out.text == got.get"]


def test_who_else_asks_a_site_is_asked_about():
    says = ["len(sent.fetch) == 1", "each sent.fetch: it.url == 'http://a.example/'",
            "len(sent.get) == 0", "out.text == got.fetch.body"]  # fmt: skip
    graph = _graph([_node("Start"), _node("Other", ["Note", WEB]),
                    _node("Fetch", ["Note", WEB], ensures=says),
                    _node("Send", ["Note", QUEUE], ensures=SENDS)],
                   ["Start Other", "Start Fetch", "Fetch Send"])  # fmt: skip
    assert _read(TO_QUEUE, graph) == {"Start", "Other"}


def test_a_question_stated_for_another_form_is_not_stated():
    def listed(guard):
        says = ["when out is a: len(asked.get) == 1", "when out is a: out.text == got.get",
                f"when out is {guard}: each asked.get: it.key == in0.to"]  # fmt: skip
        nodes = [_node("Fork", ["Note", GET], "a: Note | b: Note", says),
                 _node("Send", ["Note", QUEUE], ensures=SENDS), _node("End")]  # fmt: skip
        graph = _graph(nodes, ["Fork.a Send", "Fork.b End"])
        assert validate_graph_dicts([graph], SHAPES) == []
        return Checker({"G": graph}, SHAPES).ask(TO_QUEUE).nodes[("G", "Fork")]

    assert listed("a") == {"which way it goes"}
    assert listed("b") == {"which way it goes", "`text`"}


def test_a_default_cannot_stand_in_for_an_answer():
    stated = {"output": ["out.kind == 'bug'", "out.to == in0.to"]}
    node = _node("Look", ["Note", GET], ensures=ONCE, budget={"deadline_ms": 5}, default=stated)
    assert "could not be kept" in "\n".join(validate_graph_dicts([_graph([node])], SHAPES))


def test_an_answer_where_the_runtime_supplies_the_rest():
    says = ["len(asked.infer) == 1", "out.text == got.infer", "out.to == in0.to"]
    graph = _graph([_node("Ask", ["Note", MODEL], ensures=says)], remaining_types=True)

    def ask(text):
        def body(note, llm):
            said = llm.infer(system="s", prompt="p", task="t")
            return Left({"text": text or said, "kind": note.kind})

        return _run([graph], {"G": {"Ask": body}})

    assert len(ask(None)) == 1
    with pytest.raises(ContractViolation, match="got"):
        ask("another answer")


def test_a_question_that_was_refused_is_not_answered_by_nothing():
    """What is absent equals what is absent, so a refusal must not count as a null answer."""
    one = contracts.Call("StateHandle", "get", {"key": "a"})
    line = contracts.parse("out.text == got.get")
    assert not contracts.holds(line, contracts.Sides((), out={"text": None}, asked=(one,)))

    says = [ONCE[0], ONCE[2]]
    graph = _graph([_node("Look", ["Note", GET], ensures=says)])

    def body(note, store):
        with contextlib.suppress(TypeError):
            store.get("a", "b")
        return _with(note, None)

    with pytest.raises(ContractViolation, match="got"):
        _run([graph], {"G": {"Look": body}})


def test_a_question_asked_when_the_output_is_read():
    graph = _graph([_node("Look", ["Note", GET], ensures=["len(asked) <= 5", "out.to == in0.to"])])

    class Late:
        def __init__(self, note, store):
            self._note, self._store = note, store

        def __getattr__(self, name):
            self._store.get("late")
            return getattr(self._note, name)

    with pytest.raises(ExecutionError, match="after it had returned"):
        _run([graph], {"G": {"Look": Late}})


def test_the_type_of_an_answer_is_known_where_obligations_are_stated():
    says = [*ONCE[:2], "out.kind == got.get.kind"]
    node = _node("Look", ["Note", GET], ensures=says)
    assert "with no `kind`" in "\n".join(validate_graph_dicts([_graph([node])], SHAPES))


def test_part_of_a_marked_value_is_given_in_a_run():
    seen = []

    def send(boxed, queue):
        seen.append(boxed)
        return Untrusted(Records(SHAPES).blank(parse_type("Note")))

    bodies = {"Mid": lambda n: _record("Boxed", value="x", other="y"), "Send": send}
    _run([_marked(["in0.value.other"])], {"G": bodies})
    [boxed] = seen
    assert isinstance(boxed, Untrusted) and (boxed.value.value, boxed.value.other) == ("", "y")


def test_a_message_names_an_operation_of_its_own_side():
    for text in ("each asked: it.key == 'a'", "asked.key == 'a'"):
        with pytest.raises(contracts.ContractError, match=r"each asked\.read"):
            contracts.parse(text)


# ── What the last review found ──

POST = "WebpagePost<['http://a.example/']>"
PAGE = ["len(sent.fetch) == 1", "each sent.fetch: it.url == 'http://a.example/'",
        "len(sent.get) == 0", "out.text == got.fetch.body"]  # fmt: skip


@pytest.mark.parametrize("says", [PAGE, []])
def test_a_page_may_show_what_a_node_posted(says):
    graph = _graph([_node("Poster", ["Note", POST]), _node("Fetch", ["Note", WEB], ensures=says),
                    _node("Send", ["Note", QUEUE], ensures=SENDS)],
                   ["Poster Fetch", "Fetch Send"])  # fmt: skip
    assert _read(TO_QUEUE, graph) == {"Poster"} | (set() if says else {"Fetch"})


def test_a_node_that_posts_and_fetches_picks_the_order():
    posts = ["len(sent.post) == 1", "each sent.post: it.url == 'http://a.example/'",
             "each sent.post: it.content == 'x'"]  # fmt: skip
    graph = _graph([_node("Both", ["Note", POST, WEB], ensures=[*posts, *PAGE]),
                    _node("Send", ["Note", QUEUE], ensures=SENDS)], ["Both Send"])  # fmt: skip
    assert _read(TO_QUEUE, graph) == {"Both"}


def test_a_form_that_goes_by_what_the_code_is_not_given_is_refused():
    says = ["out.kind == in0.kind", "when out is a: out.kind == 'bug'",
            "when out is b: out.kind in ['praise', 'other']"]  # fmt: skip

    def errors(given):
        nodes = [_node("Fork", output="a: Note | b: Note", ensures=says, given=given),
                 _node("One"), _node("Two")]  # fmt: skip
        return validate_graph_dicts(
            [_graph(nodes, ["Fork.a One", "Fork.b Two"], remaining_types=True)], SHAPES
        )

    assert "decides the form of output" in "\n".join(errors(["in0.text"]))
    assert errors(["in0.text", "in0.kind"]) == []
