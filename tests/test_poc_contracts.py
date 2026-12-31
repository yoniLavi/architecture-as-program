"""The contract language in a run: what each line means on values, what is refused, and whom
a failure blames. What the calls outside mean is in `test_poc_sent.py`."""

from __future__ import annotations

import enum
import random
from decimal import Decimal

import pytest

from poc import contracts
from poc.contracts import (
    BLAME_CALLER,
    BLAME_IMPLEMENTATION,
    Call,
    ContractError,
    ContractViolation,
    Sides,
    check,
    parse,
    parse_all,
)
from poc.demo import BENIGN, STORES
from poc.graph import AssemblyError, assemble, load_graph_dict, validate_graph_dicts
from poc.llm import StubLLM
from poc.runtime import execute
from poc.values import CustomerRequest, Intent


def holds(line, out=None, inputs=({},), sent=(), variant=None) -> bool:
    return contracts.holds(parse(line), Sides(tuple(inputs), out, tuple(sent), variant))


class _Colour(enum.Enum):
    RED = "red"


# ── Values ──────────────────────────────────────────────────────────

BOX = {"text": "hello", "count": 3, "n": None, "tags": ["a"], "colour": _Colour.RED, "on": True}


@pytest.mark.parametrize(
    "line, true",
    [
        ("out.text == 'hello'", True),
        ("out.count >= 3", True),
        ("out.count > 3", False),
        ("out.text in ['hello', 'bye']", True),
        ("len(out.text) == 5", True),
        ("len(out.tags) > 1", False),
        ("len(out.count) == 0", False),  # a number has no length
        ("out.on == true", True),
        ("out.colour == 'red'", True),  # an enum compares as its value
        ("out.colour != 'red'", False),
        ("out.text > 3", False),  # an order between a text and a number holds of neither
        # No bound holds of a null, or of a field that is not there: not even `!=`.
        ("out.n == 0", False),
        ("out.n != 0", False),
        ("out.n in [0]", False),
        ("len(out.n) == 0", False),
        ("out.nope != 'x'", False),
    ],
)
def test_a_bound_on_a_value(line, true):
    assert holds(line, BOX) is true


@pytest.mark.parametrize(
    "mine, theirs, equal",
    [
        ({"a": "x"}, {"a": "x"}, True),
        ({"a": "x"}, {"a": "y"}, False),
        ({"a": _Colour.RED}, {"a": "red"}, True),
        ({"a": Decimal("98.7")}, {"a": 98.7}, True),
        ({"a": True}, {"a": 1}, False),  # a boolean is no number
        ({"a": [{"b": 1}]}, {"a": [{"b": 1.0}]}, True),
        ({"a": [True]}, {"a": [1]}, False),  # compared all the way down
        ({"a": -0.0}, {"a": 0.0}, False),  # equal as numbers, and sent on differently
        ({"a": -0.0}, {"a": -0.0}, True),
        ({"a": None}, {"a": None}, True),
        ({"a": None}, {"a": ""}, False),
        ({}, {"a": None}, False),  # a path that does not resolve is no null
        ({}, {}, False),
    ],
)
def test_two_paths_hold_one_value(mine, theirs, equal):
    assert holds("out.a == in0.a", mine, [theirs]) is equal


@pytest.mark.parametrize("line", ["out.n == 0", "out.n in [0]"])
def test_a_promise_of_zero_leaves_no_choice_of_sign(line):
    """Found by a review of Paper 5: with `-0.0` let through, the code chose what a later step
    read back and sent on, though no list named it."""
    assert holds(line, {"n": 0}) and holds(line, {"n": 0.0})
    assert not holds(line, {"n": -0.0})


def test_an_exhaustive_membership_holds_of_a_real_intent():
    every = ", ".join(f"'{i.value}'" for i in Intent)
    for i in Intent:
        assert holds(f"out.intent in [{every}]", {"intent": i})


# ── Joined texts ────────────────────────────────────────────────────


@pytest.mark.parametrize(
    "line, out, true",
    [
        ('out.t == "No {in0.id}: {in1}."', "No T-7: late.", True),
        ('out.t == "No {in0.id}: {in1}."', "No T-7: late", False),
        ("out.t == 'No {in0.id}'", "No {in0.id}", True),  # single quotes are as written
        ('out.t == "a {{b}} {in1}"', "a {b} late", True),
        (r'out.t == "say \"{in1}\""', 'say "late"', True),
        ('out.t == "{in0.count}"', "3", False),  # a hole takes a text, and turns nothing into one
        ('out.t == "{in0.nope}"', "", False),
        ('out.t == "{in0.none}"', "", False),
        ('out.t == "{in0.none}"', None, False),  # nor is a text with an empty hole a null
    ],
)
def test_a_text_with_holes(line, out, true):
    inputs = ({"id": "T-7", "count": 3, "none": None}, "late")
    assert holds(line, {"t": out}, inputs) is true


def test_a_table_gives_a_text_for_each_value_of_an_enum(monkeypatch):
    monkeypatch.setattr(contracts, "texts", lambda: {"Topic": {"refund": "money", "other": "it"}})
    line = 'out.t == "About {Topic(in0.intent)}."'
    assert holds(line, {"t": "About money."}, [{"intent": "refund"}])
    assert not holds(line, {"t": "About it."}, [{"intent": "refund"}])
    assert not holds(line, {"t": "About ."}, [{"intent": "unlisted"}])


# ── The guard, and `each` ───────────────────────────────────────────


@pytest.mark.parametrize(
    "inner, good, bad",
    [
        ("len(out.text) <= 2", {"text": "ab"}, {"text": "abc"}),
        ("out.text in ['a']", {"text": "a"}, {"text": "b"}),
        ("out.score >= 0", {"score": 0}, {"score": -1}),
        ("out.text == in0.text", {"text": "t"}, {"text": "u"}),
        ("each out.items: it.score >= 0", {"items": [{"score": 1}]}, {"items": [{"score": -1}]}),
    ],
)
def test_a_guard_holds_any_atom_and_only_on_its_variant(inner, good, bad):
    line, inputs = f"when out is V: {inner}", ({"text": "t"},)
    assert holds(line, good, inputs, variant="V")
    assert not holds(line, bad, inputs, variant="V")
    assert holds(line, bad, inputs, variant="Other")
    # An output with no tag is not "another variant": the body broke its declared sum.
    assert not holds(line, good, inputs, variant=None)


@pytest.mark.parametrize("items", [None, "ab", 3, {"a": 1}])
def test_what_is_not_a_list_fails_an_each_and_never_passes_as_empty(items):
    assert not holds("each out.items: it.x == 1", {"items": items})
    assert not holds("each out.items: it.x == 1", {})
    assert not holds("each out.items: it in in0.items", {"items": [1]}, [{"items": items}])
    assert holds("each out.items: it.x == 1", {"items": []})


_VALUES = [None, True, False, 0, 1, 1.0, -1, "", "a", "b"]


def _same(a, b) -> bool:
    return (
        a is b if a is None or b is None else isinstance(a, bool) == isinstance(b, bool) and a == b
    )


def test_the_forms_agree_with_a_plain_reading_of_them_on_generated_values():
    rng = random.Random(20261225)
    seen: dict[str, set] = {"guard": set(), "each": set(), "member": set(), "sent": set()}
    for _ in range(4000):
        xs = [rng.choice(_VALUES) for _ in range(rng.randrange(4))]
        ys = [rng.choice(_VALUES) for _ in range(rng.randrange(4))]
        a, b, tag = rng.choice(_VALUES), rng.choice(_VALUES), rng.choice(["V", "W"])
        n = rng.randrange(-1, 2)
        out = {"a": a, "xs": xs, "rs": [{"k": x} for x in xs]}
        calls = [Call("Notifier", "publish", {"text": x}) for x in xs]
        want = {
            "guard": tag != "V" or _same(a, b),
            "each": all(isinstance(x, int | float) and x >= n for x in xs),
            "member": all(any(_same(x, y) for y in ys) for x in xs),
            "sent": all(_same(x, b) for x in xs),
        }
        lines = {
            "guard": "when out is V: out.a == in0.b",
            "each": f"each out.rs: it.k >= {n}",
            "member": "each out.xs: it in in0.ys",
            "sent": "each sent.publish: it.text == in0.b",
        }
        got = {k: holds(s, out, [{"b": b, "ys": ys}], calls, tag) for k, s in lines.items()}
        assert got == want, (out, b, ys, tag)
        for k, v in got.items():
            seen[k].add(v)
    assert all(v == {True, False} for v in seen.values()), seen


# ── What is refused ─────────────────────────────────────────────────

REFUSED = [
    "",
    "forall x. x > 0",
    "out.text.upper() == 'HI'",
    "out.count + 1 == 4",
    "out.amount == in0.amount + 1",
    "out.amount != in0.amount",
    "out.amount >= in0.amount",
    # A path names its side, and reaches nothing of the host language.
    "count >= 3",
    "text.a == 'x'",
    "out.__class__.__init__ == 'x'",
    "len(out._private) > 0",
    "in01.x == in0.y",
    # Forms of the earlier language.
    "present(out.x)",
    "sent.text == in0.text",
    # Guards and ranges nest in one way only.
    "when in0 is Urgent: out.priority == 1",
    "when out.kind is V: out.text == 'a'",
    "when out is V: when out is W: out.text == 'a'",
    "each out.groups: each it.items: it.score >= 0",
    "each out.items: when out is V: it.score >= 0",
    "each in0.items: it.score >= 0",
    "each out.items: out.a == in0.a",
    "each out.items: it.a >= in0.a",
    "each out.items: len(it) == len(in0.items)",
    "len(out.items) == len(in0.items)",
    "it.score >= 0",
    "out.a == it.a",
    "it in in0.items",
    "when out is V:",
    "each out.items:",
    "when out is V out.text == 'a'",
    # What was sent is counted or ranged over, and is no value.
    "sent == in0.calls",
    "out.a == sent",
    "each sent.send: it.to == sent.send",
    # Texts.
    'out.t == "open {in0.a"',
    'out.t == "close in0.a}"',
    'out.t in ["{in0.a}"]',
    "out.t == 'unclosed",
]  # fmt: skip


@pytest.mark.parametrize("line", REFUSED)
def test_what_is_outside_the_language_is_refused(line):
    with pytest.raises(ContractError):
        parse_all([line], what="ensures")


@pytest.mark.parametrize(
    "line",
    [
        "out.a == in0.a",
        "len(sent) == 1",
        "when out is V: in0.a == 1",
        "each out.items: it in in0.a",
    ],
)
def test_a_need_speaks_of_the_inputs_only(line):
    with pytest.raises(ContractError):
        parse_all([line], what="requires")


def test_a_promise_is_not_of_an_input():
    with pytest.raises(ContractError, match="not of an input"):
        parse_all(["in0.a == 1"], what="ensures")


@pytest.mark.parametrize(
    "line",
    ["out.note == 'when out is V: x'", "out.note == 'each it in in0'", "out.when == 'a: b'",
     "out.each in ['a: b']", "out.note != 'a == it.b'", "out.sent == 'x'", "out.item == 1",
     "out.is == 'sent.x'", r"out.note == 'x\' == it.a'"],
)  # fmt: skip
def test_the_words_of_the_language_are_plain_in_texts_and_in_fields(line):
    p = parse(line)
    assert p.guard is None and p.each is None and p.calls is None


# ── Blame, and where each failure lands ─────────────────────────────


def test_blame_distinguishes_the_caller_from_the_implementation():
    need, promise = (
        parse_all(["len(in0) > 0"], what="requires"),
        parse_all(["len(out) > 0"], what="ensures"),
    )
    with pytest.raises(ContractViolation) as caller:
        check(need, Sides(("",)), node="N", kind="requires")
    assert caller.value.blame == BLAME_CALLER
    with pytest.raises(ContractViolation) as impl:
        check(promise, Sides((), ""), node="N", kind="ensures")
    assert impl.value.blame == BLAME_IMPLEMENTATION
    assert "N" in str(impl.value) and "len(out) > 0" in str(impl.value)


def test_an_input_the_node_does_not_have_is_an_error_not_a_blame():
    with pytest.raises(ContractError, match="names in7"):
        check(
            parse_all(["out.a == in7.a"], what="ensures"),
            Sides(({},), {"a": 1}),
            node="N",
            kind="ensures",
        )


def _graph_with(node_name: str, **contract) -> dict:
    g = load_graph_dict("customer-support")
    del g["obligations"]  # which the contracts tried here need not meet
    for n in g["nodes"]:
        if n["name"] == node_name:
            n.update(contract)
    return g


def _run(graph):
    g = assemble(graph, backend=StubLLM(), stores=STORES)
    return execute(g, CustomerRequest(session_id="user-session", body=BENIGN))


def test_a_run_whose_contracts_hold_is_undisturbed():
    assert _run(load_graph_dict("customer-support")).terminals
    every = ", ".join(f"'{i.value}'" for i in Intent)
    assert _run(_graph_with("ParseMessage", ensures=[f"out.intent in [{every}]"])).terminals


@pytest.mark.parametrize(
    "contract, blame",
    [
        ({"requires": ["len(in0.nonexistent) > 5"]}, BLAME_CALLER),
        ({"ensures": ["out.intent == 'this_is_never_emitted'"]}, BLAME_IMPLEMENTATION),
    ],
)
def test_a_violated_contract_fails_the_run_and_names_its_side(contract, blame):
    with pytest.raises(ContractViolation) as excinfo:
        _run(_graph_with("ParseMessage", **contract))
    assert (excinfo.value.blame, excinfo.value.node) == (blame, "ParseMessage")


def test_a_line_outside_the_language_is_refused_at_assembly_not_mid_run():
    with pytest.raises(AssemblyError, match="outside the contract language"):
        assemble(
            _graph_with("ParseMessage", requires=["forall x. x > 0"]),
            backend=StubLLM(),
            stores=STORES,
        )


@pytest.mark.parametrize("line", REFUSED[1:])
def test_the_validator_refuses_what_the_evaluator_does(line):
    assert validate_graph_dicts([_graph_with("ParseMessage", ensures=[line])])


def test_a_guard_on_a_variant_the_output_lacks_is_refused():
    for node in ("ParseMessage", "ModerateContent"):
        errors = validate_graph_dicts(
            [_graph_with(node, ensures=["when out is Refused: out.a == 1"])]
        )
        assert any("guards on the variant 'Refused'" in e for e in errors), errors


def test_an_input_the_node_lacks_is_refused_before_anything_runs():
    for line in ("each out.items: it in in1.items", "out.a == in1.a", 'out.a == "{in2.b}"'):
        errors = validate_graph_dicts([_graph_with("ParseMessage", ensures=[line])])
        assert any("names in" in e for e in errors), errors


@pytest.mark.parametrize(
    "old, new",
    [
        ("len(question) <= 512", ["len(out.question) <= 512", "len(in0.question) <= 512"]),
        ("sent.text == in0.text", ["each sent.send: it.text == in0.text"]),
        ("when out is ok: kept == true", ["when out is ok: out.kept == true"]),
    ],
)
def test_a_form_that_is_gone_is_answered_with_the_present_one(old, new):
    with pytest.raises(contracts.ContractError) as caught:
        contracts.parse(old)
    for line in new:
        assert f"`{line}`" in str(caught.value)
        contracts.parse(line)
    with pytest.raises(contracts.ContractError, match="the line can be left out"):
        contracts.parse("present(urls)")


def test_a_path_equated_to_itself_is_refused():
    for line in ("out.a == out.a", "in0.a == in0.a", "each out.items: it.a == it.a"):
        with pytest.raises(contracts.ContractError, match=r"itself|one must be"):
            contracts.parse(line)
