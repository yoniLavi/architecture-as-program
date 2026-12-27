"""Mistakes in a change's code (measure-change-review 2.5), on the change made by hand, which no
measured case may reuse. No model is called."""

from __future__ import annotations

import hashlib
import shutil
from dataclasses import replace

import pytest

from poc import seeder
from poc.change import accept as acc
from poc.change import architect as a
from poc.change import cases as c
from poc.change import run as r
from poc.nodes import REGISTRY
from poc.sandbox.host import available

if not (available() and shutil.which("cargo") and shutil.which("wasm-tools")):
    pytest.skip("needs wasmtime, cargo and wasm-tools", allow_module_level=True)

from poc.change import boundary, mistakes
from poc.change import defects as f
from poc.change import developer as d
from tests.test_change_developer import CHANGED, EDIT, NEW, RUST, SEND, WORLD, G

SUPPORT, FEEDS = a.load("customer-support"), a.load("feed-triage")
CASES = [
    k for k in c.SUPPORT_JUDGING if k.name in ("a refund", "a question that a person must take")
]
TICKET = acc.Check("ticket", "request", "The customer is told the ticket that was raised.", """
def ticket(case, before, after):
    raised = [o["args"]["event"].split(":")[0] for o in after["outside"] if o["operation"] == "emit"]
    if not raised:
        return None
    said = [o["args"]["text"] for o in after["outside"] if o["operation"] == "send"]
    return len(said) == 1 and raised[0] in said[0]
""")  # fmt: skip


@pytest.fixture(scope="module")
def held(tmp_path_factory) -> f.Held:
    at = tmp_path_factory.mktemp("clean")
    files = {"world.wit": WORLD, "lib.rs": RUST}
    component, said = d.build(files, at / f"{G}-{NEW}")
    assert component, said
    record = {"graph": G, "node": NEW, "outcome": d.BODY, "files": files,
              "component_sha256": hashlib.sha256(component.read_bytes()).hexdigest()}  # fmt: skip
    audit = {"graph": "SupportPlatform", "node": "RecordAudit", "outcome": d.KEPT, "files": None}
    bodies = f.callables(EDIT, [record, audit], at)
    ticket = boundary.Records(EDIT.after.shapes).record("EscalationTicket")

    def escalate(request, emitter):
        got = REGISTRY[CHANGED](request, emitter)
        return ticket(ticket_id=got.ticket_id, intent=request.query.intent)

    bodies[G][CHANGED] = escalate
    before = [r.run(SUPPORT, {}, k) for k in CASES]
    held = f.hold(EDIT, [record, audit], bodies, [TICKET], CASES, before)
    assert not any(b for x in held.clean for b in x.broke), held.clean
    assert acc.to_read_again([TICKET], CASES, before, held.clean) == []
    return held


def altered(old: str, new: str) -> f.Defect:
    assert old in RUST
    return f.Defect(G, NEW, "x", "ours", "lib.rs", RUST.replace(old, new))


@pytest.mark.parametrize(("old", "new", "why"), [
    ('t["ticket_id"]', 't["nothing"]', f.HARM),
    ("/*AFTER*/", "loop { std::hint::black_box(&t); }", f.LOUD),
    ("A person has your question", "Someone has your question", f.UNASKED),
    ("It is about billing", "It is about money", f.LATENT),
    ("/*BEFORE*/", "/* another comment */", f.SAME),
    (SEND, "", f.GATE),
    ("Ok(t.to_string())", "Ok(nothing)", f.NO_BUILD),
])  # fmt: skip
def test_which_alterations_count(held, tmp_path, old, new, why):
    got = f.judged(held, altered(old, new), tmp_path / "x")
    assert got["why"] == why, got
    person = ["a question that a person must take"]
    assert got["checks"] == ({"ticket": person} if why == f.HARM else {})
    if why == f.HARM and "ticket_id" in old:
        # The graph states the message's words, so its contract would have stopped this one.
        assert got["stopped_by_contract"] == person


def test_a_check_that_the_clean_change_breaks_makes_no_mistake_count(held):
    never = acc.Check(
        "never", "request", "No.", "def never(case, before, after):\n    return False\n"
    )
    ours = f.Held(**{**vars(held), "checks": [never]})
    assert f.breaks(ours, held.before) == {}


def test_a_contract_that_the_clean_change_breaks_catches_nothing(held):
    """V4: the clean body here says another text than its contract does, and so does the altered."""
    wrong = {**held.bodies[G], NEW: lambda ticket, channel: channel.send("Hello.") and ticket}
    bodies = {**held.bodies, G: wrong}
    assert f.stopped_by_contract(held, bodies) == ["a question that a person must take"]
    assert f.stopped_by_contract(f.Held(**{**vars(held), "bodies": bodies}), bodies) == []


def test_harm_is_seen_with_the_contracts_off_and_a_wrapped_stop_is_still_a_contracts():
    """Inside a graph run for each item, a contract's stop arrives in another error."""
    k = next(k for k in c.FEEDS_JUDGING if k.name == "a security item that must be read")

    def long(classified, llm):
        return replace(REGISTRY["SummariseItem"](classified, llm), summary="x" * 5000)

    bodies = {"TriageItem": {"SummariseItem": long}}
    on, off = r.run(FEEDS, bodies, k), r.run(FEEDS, bodies, k, checked=False)
    assert on.broke[0].startswith("ExecutionError") and "SummariseItem" in on.contracts[0]
    assert off.broke == ("",) and off.contracts == () and "x" * 400 in str(off.outside)


@pytest.mark.skipif(not seeder.TOOL.exists(), reason="needs `make seeder-tool`")
def test_the_tools_alterations_come_in_a_drawn_order_and_unmarked(held):
    one, two = f.ordered(held.made, "a"), f.ordered(held.made, "a")
    assert one == two and len(one) > 3 and {x.node for x in one} == {NEW}
    assert [x.id for x in one] != [x.id for x in f.ordered(held.made, "b")]
    assert all(seeder.MARK in x.text and seeder.MARK not in f.unmarked(x) for x in one)
    assert all(f.unmarked(x) != RUST for x in one)


@pytest.mark.skipif(not seeder.TOOL.exists(), reason="needs `make seeder-tool`")
def test_the_search_keeps_what_it_tried(held, tmp_path):
    first = next(f.search(held, "a", tmp_path))
    assert first["index"] == 0 and first["why"] and first["text"]


def test_a_body_that_is_not_the_recorded_one_or_is_missing_is_not_run(held, tmp_path):
    [record, _] = held.made
    at = tmp_path / f"{G}-{NEW}"
    at.mkdir()
    (at / "node.wasm").write_bytes(b"another")
    with pytest.raises(ValueError, match="is not the component"):
        f.callables(EDIT, [record], tmp_path)
    with pytest.raises(ValueError, match="has no body: unproved"):
        f.callables(EDIT, [{**record, "outcome": d.UNPROVED}], tmp_path)


def test_a_capped_run_goes_on_where_it_stopped_and_is_the_same(held, tmp_path, monkeypatch):
    changes = [
        ("It is about billing", "It is about money"), ("A person has", "Someone has"),
        ("/*AFTER*/", "loop { std::hint::black_box(&t); }"), ('t["ticket_id"]', 't["nothing"]'),
        ("Ok(t.to_string())", "Ok(nothing)"),
    ]  # fmt: skip
    todo = [replace(altered(*x), id=str(i)) for i, x in enumerate(changes)]
    monkeypatch.setattr(f, "ordered", lambda made, seed: todo)
    out, at = tmp_path / "a", tmp_path / "at"
    whole = mistakes.run_to_cap(held, "x", out, at, 2, print)
    # The fifth is past the cap and is not run.
    assert [x["why"] for x in whole] == [f.LATENT, f.UNASKED, f.LOUD, f.HARM]
    person = ["a question that a person must take"]
    for x in whole:
        assert ("acts" in x) == (x["why"] in mistakes.SILENT)
    assert list(whole[1]["acts"]) == person and "Someone has" in str(whole[1]["acts"])
    assert whole[1]["contracts"] == whole[3]["contracts"] == person
    lines = out.read_text().splitlines(keepends=True)
    (tmp_path / "b").write_text("".join(lines[:2]))
    assert mistakes.run_to_cap(held, "x", tmp_path / "b", at, 2, print) == whole
    assert (tmp_path / "b").read_text() == out.read_text()
    (tmp_path / "c").write_text(lines[1])
    with pytest.raises(ValueError, match="is not alteration"):
        mistakes.run_to_cap(held, "x", tmp_path / "c", at, 2, print)


def test_the_tools_own_word_is_in_no_alteration(held):
    source = 'pub fn f() -> String { "a".to_string() }'
    d = f.Defect(G, NEW, "x", "", "lib.rs", 'pub fn f() -> String { "xyzzy".into() }', source)
    assert "xyzzy" not in f.unmarked(d) and f.PLAIN in f.unmarked(d)
    assert "xyzzy" in f.unmarked(f.Defect(G, NEW, "x", "", "lib.rs", d.text, d.text))
