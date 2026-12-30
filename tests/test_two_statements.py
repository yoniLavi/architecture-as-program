"""What a node says its code is given, and what a call answered (shorten-lists-by-two-statements,
D2 to D6, D9 and D10): what the checker makes of each, and bodies that try to get round them."""

from __future__ import annotations

import contextlib
import re
from dataclasses import replace

import contract_language as cl
import pytest
from graph_obligations import shapes_of
from graph_validator import validate_files
from type_parser import parse_type

from poc import contracts, reading_list
from poc.contracts import ContractViolation
from poc.crossing import Records
from poc.demo import BENIGN, STORES
from poc.graph import assemble, load_graph_dict, reading, validate_graph_dicts
from poc.handles import ReadDBHandle, World
from poc.llm import LLMResponse, StubLLM
from poc.nodes import REGISTRY
from poc.remaining import Left
from poc.runtime import execute
from poc.sandbox import host
from poc.sandbox.nodes import SANDBOX_REGISTRY
from poc.values import CustomerRequest
from tests.test_deciding import _found, _graph, _node

SHAPES = shapes_of(
    {
        "enums": {"Kind": ["bug", "praise", "other"]},
        "records": {
            "Note": {"text": "String", "kind": "Kind", "to": "String"},
            "Pair": {"left": "Note", "right": "Note"},
        },
        "texts": {},
    }
)
QUEUE = "EventEmitter<'queue'>"
STORE = "StateHandle<'store', read>"
WRITE = "StateHandle<'store', read-write>"
MODEL = "LLMClient<inference>"
SENDS = ["len(sent) == 1", "each sent.emit: it.event == in0.text"]
ASKS = ["len(asked.get) == 1", "each asked.get: it.key == in0.to", "out.text == got.get"]
PROMPT = [
    "len(asked.infer) == 1",
    "each asked.infer: it.system == 'Sum up.'",
    "each asked.infer: it.task == 'sum'",
    'each asked.infer: it.prompt == "Of {in0.to}: {in0.text}"',
    "out.text == got.infer",
]


def _line(middle, grants=(), first=(), more=(), edges=(), **says):
    """Start → Middle → Send, which speaks of the queue."""
    return _graph(
        [
            _node("Start", ensures=first),
            _node("Middle", ["Note", *grants], ensures=middle, **says),
            _node("Send", ["Note", QUEUE], ensures=SENDS),
            *more,
        ],
        ["Start Middle", "Middle Send", *edges],
    )


def _read(graph) -> set[str]:
    return {n for _, n in _found(graph).nodes}


def _errors(graph) -> str:
    whole = {**graph, "parameters": ["Note", *graph["capabilities"]]}
    return "\n".join(validate_graph_dicts([whole], SHAPES))


# ── What the checker makes of an answer ──


def test_an_answer_moves_the_question_to_what_was_asked():
    assert _read(_line(ASKS, [STORE])) == {"Start"}
    assert _read(_line(ASKS, [STORE], first=["out.to == in0.to"])) == set()


@pytest.mark.parametrize(
    "without",
    [
        ["len(asked.get) == 1"],
        ["each asked.get: it.key == in0.to"],
        ["out.text == got.get"],
    ],
)
def test_a_question_that_is_not_stated_in_full_leaves_the_node_listed(without):
    lines = [x for x in ASKS if x not in without]
    assert _read(_line(lines, [STORE])) == {"Start", "Middle"}


@pytest.mark.parametrize("its", ["out.to", "out.text"])
def test_a_question_made_of_the_nodes_own_output_is_its_codes_choice(its):
    """The second is a circle: the code may pick any key whose answer is that key."""
    lines = [ASKS[0], f"each asked.get: it.key == {its}", ASKS[2]]
    assert _read(_line(lines, [STORE])) == {"Start", "Middle"}


def test_who_wrote_to_the_store_is_asked_about():
    keep = _node("Keep", ["Note", WRITE], ensures=["len(sent) == 1"])
    graph = _line(ASKS, [STORE], more=[keep], edges=["Start Keep"])
    assert _read(graph) == {"Start", "Keep"}


def test_a_node_that_writes_to_what_it_reads_is_still_listed():
    assert _read(_line(ASKS, [WRITE])) == {"Start", "Middle"}
    assert _read(_line([*ASKS, "len(sent) == 0"], [WRITE])) == {"Start"}


def test_a_model_is_one_only_with_its_whole_prompt_and_is_told_apart():
    found = _found(_line(PROMPT, [MODEL]))
    assert {n for _, n in found.nodes} == {"Start"}
    assert found.answers == {("G", "Middle"): {"LLMClient"}}
    assert "what a model answers" in found.trusted
    for line in PROMPT[1:4]:
        some = [x for x in PROMPT if x != line]
        assert _read(_line(some, [MODEL])) == {"Start", "Middle"}


def test_the_report_names_the_nodes_left_out_for_an_answer_and_says_whose():
    row = next(
        d for d in reading_list.of({"G": _line(PROMPT, [MODEL])}, SHAPES, set())
        if d["target"] == "queue"
    )  # fmt: skip
    assert row["answers"] == [{"node": "G.Middle", "of": ["LLMClient"]}]
    data = {"destinations": [row], "trusted": {}, "trusted_lines": 0, "beside": [], "stops": ""}
    assert "states the question: G.Middle (LLMClient)" in reading_list.render(data)


def test_an_answer_says_nothing_of_the_other_fields():
    graph = _line(ASKS, [STORE])
    graph["nodes"][2]["ensures"] = [SENDS[0], "each sent.emit: it.event == in0.to"]
    assert _read(graph) == {"Start", "Middle"}


# ── What the checker makes of `given` ──


def test_only_what_the_code_is_given_is_asked_about():
    first = ["out.to == in0.to"]
    assert _read(_line([], first=first)) == {"Start", "Middle"}
    assert _read(_line([], first=first, given=["in0.to"])) == {"Middle"}
    assert _read(_line([], first=first, given=["in0.text"])) == {"Start", "Middle"}
    assert _read(_line([], given=[])) == {"Middle"}


def test_whether_a_node_runs_is_asked_whatever_it_is_given():
    fork = _node("Fork", output="a: Note | b: Note")
    graph = _graph(
        [fork, _node("Middle", given=[]), _node("Other"),
         _node("Send", ["Note", QUEUE], ensures=SENDS)],
        ["Fork.a Middle", "Fork.b Other", "Middle Send"],
    )  # fmt: skip
    assert _read(graph) == {"Fork", "Middle"}


# ── What the validator refuses ──


@pytest.mark.parametrize(
    "lines, why",
    [
        ([ASKS[2]], "exactly once"),
        (["len(asked.get) <= 1", ASKS[2]], "exactly once"),
        (["len(asked.get) == 2", ASKS[2]], "exactly once"),
        ([ASKS[0], "out.text == got.get.body"], "has no fields"),
        ([ASKS[0], "out.text == got.put"], "answers something"),
        ([ASKS[0], "out.text == got"], "no operation"),
        ([ASKS[0], "len(got.get) <= 5"], "otherwise than by holding the output"),
        ([ASKS[0], "in0.text == got.get"], "otherwise than by holding the output"),
        (["len(asked.read) == 1"], "read"),
        (["each asked.get: it.name == in0.to"], "no argument"),
    ],
)
def test_a_line_that_is_refused(lines, why):
    assert _errors(_line([], [STORE])) == ""
    assert why in _errors(_line(lines, [STORE]))


def test_a_precondition_sees_no_answer():
    with pytest.raises(cl.ContractError, match="sees only the inputs"):
        cl.parse_all(["out.text == got.get"], what="requires")
    with pytest.raises(cl.ContractError, match="sees only the inputs"):
        cl.parse_all(["len(asked.get) == 1"], what="requires")


def test_an_operation_of_two_grants_does_not_say_which_answer():
    two = [STORE, "StateHandle<'other', read>"]
    assert "several grants" in _errors(_line(ASKS, two))


@pytest.mark.parametrize(
    "given, lines, why",
    [
        (["in0.nothing"], [], "has no `nothing`"),
        (["in1.text"], [], "1 data input"),
        (["out.text"], [], "no field of an input"),
        (["in0.to", "in0.to"], [], "twice"),
        ("in0.to", [], "a list of fields"),
        ([], ["out.text == in0.text"], "is not given `in0.text`"),
        (["in0.text.more"], [], "which has no fields"),
    ],
)
def test_what_a_node_may_not_say_it_is_given(given, lines, why):
    assert why in _errors(_line(lines, given=given))


def test_a_node_cannot_need_what_its_code_is_not_given():
    graph = {**_line([], given=["in0.to"]), "remaining_types": True}
    graph["nodes"][1]["requires"] = ["len(in0.text) <= 5"]
    assert "cannot need" in _errors(graph)
    graph["nodes"][1]["given"].append("in0.text")
    assert _errors(graph) == ""


def test_with_remaining_types_the_runtime_supplies_what_the_code_is_not_given():
    graph = {**_line(["out.text == in0.text"], given=[]), "remaining_types": True}
    assert _errors(graph) == ""


# ── Bodies that try to get round them ──

VALUE = {"text": "help", "kind": "praise", "to": "ann"}


class _Counting:
    """A model that never gives the same answer twice."""

    def __init__(self) -> None:
        self.n = 0

    def generate(self, request):
        self.n += 1
        return LLMResponse(text=f"answer {self.n}")


def _one(ensures, grants=(), **says):
    return {"name": "G", "parameters": ["Note", *grants], "capabilities": list(grants),
            "nodes": [_node("Middle", ["Note", *grants], ensures=ensures, **says)],
            "data_edges": []}  # fmt: skip


def _run(graph, body, note=None, held=None):
    world = World()
    with reading({"G": graph}, SHAPES):
        made = assemble(graph, backend=_Counting(), world=world)
        for handle in made.handles.values():
            for k, v in (held or {}).items():
                handle.put(k, v)
        records = Records(SHAPES)
        value = records.from_json({**VALUE, **(note or {})}, parse_type("Note"))
        out = execute(made, value, impls={"Middle": body}).terminals["Middle"]
        return records.to_json(out, parse_type("Note"))


def _with(note, **fields):
    kept = {f: getattr(note, f) for f in ("text", "kind", "to")}
    return type(note)(**{**kept, **fields})


def test_a_blank_is_the_same_whatever_came_in():
    seen = []

    def body(note):
        seen.append((note.text, note.kind.value, note.to))
        return note

    graph = _one([], given=["in0.to"])
    _run(graph, body)
    _run(graph, body, {"text": "other", "kind": "other"})
    assert seen == [("", "bug", "ann")] * 2
    _run(_one([]), body)
    assert seen[-1] == ("help", "praise", "ann")


def test_a_field_that_no_shape_has_does_not_go_along():
    value = Records(SHAPES).from_json(VALUE, parse_type("Note"))
    object.__setattr__(value, "hidden", "a signal")
    made = Records(SHAPES).only(value, parse_type("Note"), [("to",)])
    assert not hasattr(made, "hidden") and made.to == "ann"


def test_contract_lines_are_checked_on_the_whole_input():
    """The code gave a value that rests on a blank, and the promise is of what came in."""
    graph = {**_one(["out.text == in0.text"], given=["in0.to"]), "remaining_types": True}

    def body(note, *_):
        assert note.text == ""
        return Left({"kind": type(note.kind)("bug"), "to": note.to})

    assert _run(graph, body)["text"] == "help"


ANSWER = [PROMPT[0], PROMPT[4]]


def _ask(llm, prompt="q"):
    return llm.infer(system="s", prompt=prompt, task="t")


def test_the_answer_handed_on():
    assert _run(_one(ANSWER, [MODEL]), lambda n, m: _with(n, text=_ask(m)))["text"] == "answer 1"


def _changed(note, llm):
    return _with(note, text=_ask(llm) + "!")


def _asked_twice(note, llm):
    first = _ask(llm)
    _ask(llm)
    return _with(note, text=first)


def _never_asked(note, llm):
    return _with(note, text="answer 1")


KEPT: list[str] = []


def _an_earlier_one(note, llm):
    KEPT.append(_ask(llm))
    return _with(note, text=KEPT[0])


@pytest.mark.parametrize("body", [_changed, _asked_twice, _never_asked])
def test_another_answer_stops_the_run(body):
    with pytest.raises(ContractViolation) as stopped:
        _run(_one(ANSWER, [MODEL]), body)
    assert "Middle" in str(stopped.value)


def test_an_answer_kept_from_an_earlier_run():
    KEPT[:] = ["answer 0"]
    with pytest.raises(ContractViolation, match=re.escape("got.infer")):
        _run(_one(ANSWER, [MODEL]), _an_earlier_one)


def test_another_question_than_the_one_stated_stops_the_run():
    graph = _one(PROMPT, [MODEL])
    says = {"system": "Sum up.", "task": "sum"}
    good = "Of ann: help"
    done = _run(graph, lambda n, m: _with(n, text=m.infer(prompt=good, **says)))
    assert done["text"] == "answer 1"
    with pytest.raises(ContractViolation):
        _run(graph, lambda n, m: _with(n, text=m.infer(prompt="Of bob: help", **says)))


def test_two_answers_are_no_answer():
    """The count refuses the second call too; this line does not rest on that."""
    one, two = (contracts.Call("StateHandle", "get", {"key": k}, k) for k in "ab")
    line = contracts.parse("out.text == got.get")
    out = {"text": "a"}
    assert contracts.holds(line, contracts.Sides((), out=out, asked=(one,)))
    assert not contracts.holds(line, contracts.Sides((), out=out, asked=(one, two)))


def test_an_answer_that_never_came():
    """A refused call was made and not answered, so nothing equals its answer."""

    def body(note, store):
        with contextlib.suppress(TypeError):
            store.get("a", "b")
        return _with(note, text="")

    with pytest.raises(ContractViolation):
        _run(_one([ASKS[0], ASKS[2]], [STORE]), body)


def test_an_answer_altered_in_place():
    grant = "DBHandle<'kb', read>"
    shapes = shapes_of({"enums": {}, "records": {"Key": {"key": "String"},
                        "Found": {"items": "List<String>"}}, "texts": {}})  # fmt: skip
    graph = {"name": "G", "parameters": ["Key", grant], "capabilities": [grant],
             "nodes": [{"name": "Middle", "inputs": ["Key", grant], "output": "Found",
                        "ensures": ["len(asked.read) == 1", "each asked.read: it.key == in0.key",
                                    "out.items == got.read"]}],
             "data_edges": []}  # fmt: skip
    records = Records(shapes)

    def run(body):
        with reading({"G": graph}, shapes):
            made = assemble(graph, backend=_Counting(), stores={"kb": {"a": ["one", "two"]}})
            value = records.from_json({"key": "a"}, parse_type("Key"))
            return execute(made, value, impls={"Middle": body}).terminals["Middle"]

    Found = records.record("Found")

    def altered(key, db):
        found = db.read(key.key)
        found.append("three")
        return Found(items=tuple(found))

    assert list(run(lambda k, db: Found(items=tuple(db.read(k.key)))).items) == ["one", "two"]
    with pytest.raises(ContractViolation):
        run(altered)


# ── Our own graph, on both tiers ──

TIERS = pytest.mark.parametrize("confined", [False, True], ids=["host", "confined"])


def _support(confined, **wrapped):
    """Customer support, with some of its shipped bodies wrapped."""
    if confined and not host.available():
        pytest.skip("component tier unavailable (`uv sync --group poc`)")
    shipped = SANDBOX_REGISTRY if confined else REGISTRY
    graph = assemble(load_graph_dict("customer-support"), backend=StubLLM(), stores=STORES,
                     sandbox=list(wrapped) if confined else ())  # fmt: skip
    request = CustomerRequest(session_id="user-session", body=BENIGN)
    impls = {n: how(shipped[n]) for n, how in wrapped.items()}
    return execute(graph, request, impls=impls)


@TIERS
def test_the_code_that_answers_is_given_a_blank_for_what_was_found(confined):
    seen = []

    def spying(body):
        return lambda ctx, *handles: (seen.append(ctx), body(ctx, *handles))[1]

    assert _support(confined, GenerateResponse=spying).terminals["SendReply"].delivered
    [ctx] = seen
    assert ctx.question and ctx.knowledge == ()


@TIERS
def test_the_context_is_what_the_store_answered(confined):
    done = _support(confined, FetchContext=lambda body: body)
    assert list(done.received["GenerateResponse"].knowledge)

    def adding(body):
        return lambda q, db: replace(body(q, db), knowledge=("made up",))

    with pytest.raises(ContractViolation, match=r"got\.read"):
        _support(confined, FetchContext=adding)


@TIERS
def test_a_second_question_is_refused_before_it_is_answered(confined, monkeypatch):
    def twice(body):
        return lambda q, db: (body(q, db), body(q, db))[1]

    answered, whole = [], ReadDBHandle.read

    def read(self, key):
        answered.append(key)
        return whole(self, key)

    monkeypatch.setattr(ReadDBHandle, "read", read)
    with pytest.raises(ContractViolation, match="asked"):
        _support(confined, FetchContext=twice)
    assert len(answered) == 1


def test_every_committed_graph_is_accepted():
    from poc.graph import GRAPHS_DIR

    assert validate_files([p for p in GRAPHS_DIR.glob("*.json") if p.name != "schema.json"]) == []
