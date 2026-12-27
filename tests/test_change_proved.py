"""A changed node that acts outside, held to a proof (measure-change-review 2.2a). No model is
called: the core and the proof in `fixtures/change/` are those of the change made by hand, which
no measured case may reuse. That the proof itself is accepted, and refuses a second message, is
checked by `make change-proof` (`tests/change_proof_check.py`): Lake asks `git`, and no test may."""

from __future__ import annotations

import copy
from pathlib import Path

import pytest

from poc import contracts
from poc import developer as dev
from poc.architect.architect import Caller
from poc.change import architect as a
from poc.change import boundary, proved
from tests.test_change_architect import BASE, CONFIRM, Scripted
from tests.test_change_developer import CHANGED, EDIT, NEW, G, answer, d, faulted
from tests.test_developer import RUST

FIXTURES = Path(__file__).parent / "fixtures" / "change"
CORE = (FIXTURES / "confirm_escalation.rs").read_text()
PROOF = (FIXTURES / "ConfirmEscalation.lean").read_text()


def both(core: str = CORE, proof: str = PROOF) -> str:
    return f"```rust\n{core}```\n\n```lean\n{proof}```\n"


def node(system: a.System, name: str, graph: str = G) -> dict:
    return boundary.node_of(system.graphs[graph], name)


# ── The statement is the contract's ──────────────────────────────────


def test_a_node_needs_a_proof_if_it_acts_outside_in_a_graph_under_obligation():
    assert proved.needs_proof(EDIT.after, G, NEW) and proved.needs_proof(EDIT.after, G, CHANGED)
    assert not proved.needs_proof(EDIT.after, G, "ParseMessage")
    after = copy.deepcopy(EDIT.after)
    del after.graphs[G]["obligations"]
    assert not proved.needs_proof(after, G, NEW)


def test_the_statement_holds_every_line_of_the_contract_and_the_copys_own_words(tmp_path):
    made = proved.project(EDIT.after, G, NEW, tmp_path / "p")
    assert proved.weaker(made.statement, CONFIRM["ensures"]) == []
    assert "out.2.2.length = 1" in made.lean and "| .Unknown => []" in made.lean
    assert any("attempts exactly 1 message" in line for line in made.prose)


@pytest.mark.parametrize("line", CONFIRM["ensures"])
def test_a_statement_that_lacks_a_line_of_the_contract_is_found(line, tmp_path):
    def drop(after):
        node(after, NEW)["ensures"].remove(line)

    after = faulted(drop).after
    try:
        made = proved.project(after, G, NEW, tmp_path / "p")
    except proved.NoStatement as e:
        pytest.fail(str(e))
    assert proved.weaker(made.statement, CONFIRM["ensures"]) == [line]


def test_a_contract_silent_of_the_words_is_listed(tmp_path):
    def loosen(after):
        node(after, NEW)["ensures"] = ["out.ticket_id == in0.ticket_id", "len(sent) == 1"]

    model = Scripted(*[answer("no")] * dev.MAX_ATTEMPTS)
    got = d.prove(faulted(loosen), G, NEW, Caller(model, None), tmp_path)
    assert any("text" in gap for gap in got["unsaid"])
    assert not got["fixed_message"]


@pytest.mark.parametrize(("ensures", "why"), [
    (["out.ticket_id == in0.ticket_id"], "does not speak of what is sent"),
    (["when out is ok: len(sent) == 1"], ""),
])  # fmt: skip
def test_a_contract_with_no_statement_leaves_the_node_unproved_and_no_model_is_asked(
    ensures, why, tmp_path
):
    def change(after):
        node(after, NEW)["ensures"] = ensures

    got = d.prove(faulted(change), G, NEW, Caller(Scripted(), None), tmp_path)
    assert got["outcome"] == d.UNPROVED and got["attempts"] == []
    assert got["reason"].startswith("no statement can be made of its contract: ")
    assert why in got["reason"]


def test_a_wider_grant_reaches_the_core_and_is_said_to_be_unstated(tmp_path):
    """What the contract does not speak of is listed, not refused. `len(sent)` is of every
    operation, so beside a second one it has no statement: a limit of this step's recorder,
    which logs one, and the reason says so."""

    def widen(after):
        node(after, NEW)["inputs"].append("EventEmitter<'support-queue'>")

    with pytest.raises(proved.NoStatement, match="calls to several operations"):
        proved.project(faulted(widen).after, G, NEW, tmp_path / "p")

    def widen_and_name(after):
        widen(after)
        lines = node(after, NEW)["ensures"]
        lines[lines.index("len(sent) == 1")] = "len(sent.send) == 1"

    after = faulted(widen_and_name).after
    assert any("emit" in gap for gap in d.go.unsaid(after.graphs[G], node(after, NEW)))
    made = proved.project(after, G, NEW, tmp_path / "p")
    lib = (made.root / "proofs/cores/src/lib.rs").read_text()
    assert "says nothing of a call to `emit`.\n    fn emit(" in lib
    assert "says nothing of a call to `send`" not in lib


def test_a_contract_may_quote_a_value_that_someone_outside_wrote(tmp_path):
    """Found on the practice system: a marked value is reached through `value` in the language,
    and the statement had no such path, so a node that passes one on could not be proved."""

    def quote(after):
        n = node(after, NEW)
        n["inputs"].insert(1, "Untrusted<RawMessage>")
        n["ensures"] = ["len(sent) == 1",
                        'each sent.send: it.text == "{in0.ticket_id}: {in1.value.text}"']  # fmt: skip

    made = proved.project(faulted(quote).after, G, NEW, tmp_path / "p")
    lean = (made.root / "proofs/lean/Statements.lean").read_text()
    assert "in1.text" in lean and "in1.value" not in lean


def _saving(ensures: list[str]) -> a.System:
    """The practice system, with these promises on the node that writes to its store."""
    from poc.change import practice

    with practice.installed():
        system = a.load(practice.NAME)
    save = next(n for n in system.graphs["BookingDesk"]["nodes"] if n["name"] == "SaveBooking")
    save["ensures"] = ensures
    return system


WRITES = 'each sent.put: it.value == in0.note'  # fmt: skip


def test_an_operation_that_the_contract_rules_out_is_not_given_to_the_core(tmp_path):
    """Found on the practice system: `len(sent) == 1` on a store that can also delete had no
    statement, the architect loosened it to count the writes, and reviewers rightly objected."""
    for i, lines in enumerate((
        ["len(sent) == 1", WRITES], ["len(sent.put) == 1", "len(sent.delete) == 0", WRITES],
    )):  # fmt: skip
        made = proved.project(_saving(lines), "BookingDesk", "SaveBooking", tmp_path / str(i))
        lib = (made.root / "proofs/cores/src/lib.rs").read_text()
        assert "fn put(" in lib and "delete" not in lib
        assert "delete" not in (made.root / "proofs/lean/Hosts.lean").read_text()
        assert "out.2.2.length = 1" in made.lean
    assert "0 = 0" in made.lean
    # Without the line that rules it out, the core has it, and its host logs the writes alone.
    made = proved.project(_saving(["len(sent.put) == 1", WRITES]), "BookingDesk", "SaveBooking",
                          tmp_path / "open")  # fmt: skip
    assert "says nothing of a call to `delete`" in (
        made.root / "proofs/cores/src/lib.rs").read_text()  # fmt: skip
    # And where no line says which one it means, there is nothing to choose by.
    with pytest.raises(proved.NoStatement, match="name one of them"):
        proved.project(_saving(["len(sent) == 1"]), "BookingDesk", "SaveBooking", tmp_path / "x")


def test_a_contract_that_sends_what_is_not_text_has_no_statement(tmp_path):
    """Found in the trial: a list of records was to be stored, the core's `put` takes text, and
    five attempts were spent on a body that could not be written."""
    lines = ["len(sent) == 1", "each sent.put: it.value == in0.room"]  # an enum, and no text
    with pytest.raises(proved.NoStatement, match=r"with `in0\.room`, which is not"):
        proved.project(_saving(lines), "BookingDesk", "SaveBooking", tmp_path / "p")
    assert "`put(key: String, value: String)`" in a.system()


def test_two_grants_of_one_interface_are_not_given_to_a_body(tmp_path):
    def twice(after):
        g = after.graphs[G]
        g["capabilities"].append("EventEmitter<'other'>")
        node(after, CHANGED)["inputs"].append("EventEmitter<'other'>")

    got = d.prove(faulted(twice), G, CHANGED, Caller(Scripted(), None), tmp_path)
    assert got["outcome"] == d.UNWRITABLE and "are one interface" in got["reason"]


def test_nodes_with_a_fixed_message_are_told_apart():
    fixed = {n["name"] for n in BASE.graphs[G]["nodes"] if proved.fixed_message(n)}
    assert fixed == {"HandleLLMError", "NotifyUser", "EscalateToHuman"}
    assert proved.fixed_message(CONFIRM)


# ── What the developer is shown ──────────────────────────────────────


def test_the_brief_holds_the_statement_the_decisions_and_the_body_from_before(tmp_path):
    made = proved.project(EDIT.after, G, CHANGED, tmp_path / "p")
    text = d.proof_prompt(EDIT, made)
    for wanted in (made.target.theorem, EDIT.decisions[0], "def ticket_number", "todo!()",
                   "fn emit(&mut self", "theorem push_all_spec", "The core may not use"):  # fmt: skip
        assert wanted in text, wanted
    assert "Tell the customer" not in text  # the request


# ── No proof, no body ────────────────────────────────────────────────


def test_a_node_with_no_accepted_proof_is_refused_and_every_attempt_is_kept(monkeypatch, tmp_path):
    monkeypatch.setattr(
        dev, "gate", lambda *_, **__: dev.Verdict(False, "proof", "REFUSED: sorry", 0.0)
    )
    model = Scripted("nothing", *[both()] * (dev.MAX_ATTEMPTS - 1))
    got = d.prove(EDIT, G, NEW, Caller(model, None), tmp_path)
    assert got["outcome"] == d.UNPROVED and got["files"] is None
    assert [x["verdict"]["stage"] for x in got["attempts"]] == [
        d.FORMAT, *["proof"] * (dev.MAX_ATTEMPTS - 1),
    ]  # fmt: skip
    assert "stopped at `proof`" in got["reason"]
    assert "REFUSED: sorry" in model.sent[-1].prompt


# ── The gate itself ──────────────────────────────────────────────────


def by_run(system: a.System, name: str):
    def judge(component: Path):
        verdict = d.judge(system, G, name, component)
        return None if verdict.passed else (verdict.stage, verdict.detail)

    return judge


@pytest.fixture(scope="module")
def cache(tmp_path_factory) -> Path:
    """One build cache, so that the shells' dependencies are compiled once."""
    return tmp_path_factory.mktemp("cache")


def gated(system, name, core, tmp_path, *, cache=None, proof=PROOF, until=None, judge=None):
    made = proved.project(system, G, name, tmp_path / "p")
    return dev.gate(made.target, dev.Submission(core, proof), tmp_path / "g",
                    cache=cache or tmp_path / "cache", root=made.root, until=until,
                    judge=judge or by_run(system, name))  # fmt: skip


TWICE = CORE.replace("    host.send(&text);\n", "    host.send(&text);\n    host.send(&text);\n")


@RUST
@pytest.mark.slow
def test_a_core_runs_in_its_generated_shell_and_a_wrong_one_is_caught_by_the_run(tmp_path, cache):
    assert (
        gated(EDIT.after, NEW, CORE, tmp_path, cache=cache, until="contract").stage == "unfinished"
    )
    refused = gated(EDIT.after, NEW, TWICE, tmp_path, cache=cache, until="contract")
    assert (refused.stage, "len(sent) == 1" in refused.reason) == (d.CONTRACT, True)


# Every form a value or a capability takes: a record in a record, lists, a mark, a sum, a
# number, a switch, an enum; a model, a clock, a store, a fetch, a notice.
WIDE = {
    "WideNotify": (
        ["Notes", "RunInfo", "List<Untrusted<FeedItem>>", "LLMClient<inference>", "Clock",
         "StateHandle<'seen', read>", "Notifier<'digest'>"],
        "sent: Note | quiet: RunInfo", ["len(sent) <= 1"],
        """    let t = host.now();
    let s = host.stored(&in1.date);
    let r = host.infer(&in1.date, &in1.date, &in1.date);
    if t > 5 && in2.len() < 3 && s.is_none() { host.notify(&r); }
    if in0.notes.len() > 0 { WideNotifyOutput::Sent(in0.notes[0].clone()) }
    else { WideNotifyOutput::Quiet(in1) }""",
    ),
    "WideFetch": (
        ["Notes", "HTTPClient<['lobste.rs']>"], "Notes",
        ["each sent.fetch: it.url in in0.urls", "out.notes == in0.notes"],
        """    let mut i = 0;
    while i < in0.urls.len() {
        match host.fetch(&in0.urls[i]) { Ok(_) => (), Err(_) => () };
        i += 1;
    }
    in0""",
    ),
    "WideStore": (
        ["Note", "StateHandle<'seen', read-write>"], "Note",
        ["len(sent.put) == 1", "each sent.put: it.key == in0.id", "out.count == in0.count",
         "out.kind == in0.kind"],
        """    let v = match host.stored(&in0.id) { Some(v) => v, None => in0.id.clone() };
    host.put(&in0.id, &v);
    in0""",
    ),
}  # fmt: skip


@RUST
@pytest.mark.slow
def test_every_form_of_value_and_capability_crosses_the_generated_shell(tmp_path, cache):
    system = copy.deepcopy(a.load("feed-triage"))
    system.records["records"] |= {
        "Note": {"id": "String", "count": "Int", "urgent": "Bool", "kind": "Category"},
        "Notes": {"notes": "List<Note>", "urls": "List<String>"},
    }
    graph = system.graphs["FeedTriage"]
    graph["capabilities"].append("HTTPClient<['lobste.rs']>")
    for name, (inputs, output, ensures, body) in WIDE.items():
        graph["nodes"].append(
            {"name": name, "inputs": inputs, "output": output, "ensures": ensures}
        )
        made = proved.project(system, "FeedTriage", name, tmp_path / name)
        lib = (made.root / "proofs/cores/src/lib.rs").read_text()
        start, end = dev.section_span(lib, name)
        core = lib[start:end].replace("    todo!()", body)

        def judge(component: Path, name=name):
            verdict = d.judge(system, "FeedTriage", name, component)
            assert verdict.passed and verdict.cases, (name, verdict)

        got = dev.gate(made.target, dev.Submission(core, ""), tmp_path / "g",
                       cache=cache, root=made.root, until="contract",
                       judge=judge)  # fmt: skip
        assert got.stage == "unfinished", (name, got.reason)  # stopped there, as asked


def test_the_renderer_reads_the_words_of_the_copy_and_only_inside(tmp_path):
    made = proved.project(EDIT.after, G, NEW, tmp_path / "p")
    assert "BillingQuestion" in made.lean
    assert contracts.texts() != EDIT.after.shapes.texts
