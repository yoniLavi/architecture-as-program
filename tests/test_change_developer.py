"""The developer's step (measure-change-review 2.2). No model is called: each reply is written
here. The change is the one made by hand, which no measured case may reuse."""

from __future__ import annotations

import copy
import json
import re
import shutil
from concurrent.futures import ThreadPoolExecutor

import graph_obligations as go
import pytest
from type_parser import parse_type

from poc import contracts
from poc.architect.architect import Caller
from poc.change import architect as a
from poc.change import boundary
from poc.generation import task as p3task
from poc.sandbox import interfaces as wit
from poc.sandbox.host import available
from poc.values import CustomerQuery, EscalationRequest, Intent, PolicyViolation, Untrusted, Variant
from tests.test_change_architect import BASE, CONFIRM, Scripted, reply

pytestmark = pytest.mark.skipif(not available(), reason="needs wasmtime (the poc group)")

from poc.change import developer as d  # noqa: E402

G, NEW, CHANGED = "CustomerSupport", "ConfirmEscalation", "EscalateToHuman"


def edited(**changes) -> a.Edit:
    edit, why = a.apply(BASE, copy.deepcopy(reply(**changes)))
    assert edit is not None, why
    return edit


EDIT = edited()


def faulted(change) -> a.Edit:
    """The change with something altered in its graph."""
    after = copy.deepcopy(EDIT.after)
    change(after)
    return a.Edit(EDIT.changes, EDIT.decisions, after)


# ── Which nodes, and what they are shown ─────────────────────────────


def test_the_nodes_written_are_the_new_one_and_those_that_handle_what_changed():
    """The audit takes the changed ticket in a union that names no roles."""
    assert d.to_write(BASE, EDIT.after) == [
        (G, CHANGED),
        (G, NEW),
        ("SupportPlatform", "RecordAudit"),
    ]
    assert d.to_write(BASE, BASE) == []
    assert d._bodiless() == {"AgentDashboard", "BillingService"}


def test_a_brief_holds_the_contract_the_words_the_decisions_and_the_body_from_before():
    new, changed = d.brief(EDIT, G, NEW), d.brief(EDIT, G, CHANGED)
    for text in (new, changed):
        assert EDIT.decisions[0] in text
        assert '"ticket_id": String, "intent": Intent' in text
        assert "<<" not in text.split("## The WIT packages")[0]
    assert all(line in new for line in CONFIRM["ensures"])
    assert " It is about a technical problem." in new
    assert "aap:caps/response-channel@0.1.0" in new
    assert "The body it has now" not in new
    # With the helper it calls, and nothing else of its module.
    assert "def ticket_number" in changed and "def notify_user" not in changed


def test_a_brief_tells_the_developer_neither_the_request_nor_the_wiring():
    text = d.brief(EDIT, G, NEW).split("## The WIT packages")[0]
    assert "EscalateToHuman" not in text and "data_edges" not in text
    assert "Tell the customer" not in text


def test_a_mark_inside_a_decision_is_not_filled_in():
    edit = a.Edit(EDIT.changes, ("Say <<cargo>> to them.",), EDIT.after)
    assert "Say <<cargo>> to them." in d.brief(edit, G, NEW)


# ── Bodies kept and bodies written again ─────────────────────────────


@pytest.fixture
def passing(monkeypatch):
    """Every reply passes, by either route; its component is the reply itself."""

    def evaluate(system, graph, name, files, crate):
        crate.mkdir(parents=True, exist_ok=True)
        (crate / "node.wasm").write_text(files["lib.rs"])
        return d.Verdict(cases=1)

    def gate(target, submission, work, *, judge, **_):
        work.mkdir(parents=True, exist_ok=True)
        (work / "built.wasm").write_text(submission.core)
        assert judge(work / "built.wasm") is None
        return d.dev.Verdict(True, "accepted", "", 0.0)

    monkeypatch.setattr(d, "evaluate", evaluate)
    monkeypatch.setattr(d.dev, "gate", gate)
    monkeypatch.setattr(d, "judge", lambda *_: d.Verdict(cases=1))


def answer(rust: str, world: str = "package gen:node; world node {}") -> str:
    return f"```wit\n{world}\n```\n\n```rust\n{rust}\n```\n"


def proof(rust: str) -> str:
    return f"```rust\n{rust}\n```\n\n```lean\n-- a proof\n```\n"


def test_only_a_node_whose_brief_a_fault_changes_is_written_again(passing, tmp_path):
    model = Scripted(proof("// one"), proof("// two"))
    clean = d.bodies(BASE, EDIT, model, tmp_path / "clean")
    assert [(r["node"], r["outcome"], r["from"]) for r in clean] == [
        (CHANGED, d.BODY, "written"), (NEW, d.BODY, "written"),
        # It appends to a log, for which there is no interface here: no model is asked.
        # Its shipped body reads the ticket's number, which is still there.
        ("RecordAudit", d.KEPT, "shipped"),
    ]  # fmt: skip
    assert {r["given_sha256"] for r in clean} == {a.given(EDIT)}

    def drop_the_count(after):
        node = boundary.node_of(after.graphs[G], NEW)
        node["ensures"].remove("len(sent) == 1")

    fault, model = faulted(drop_the_count), Scripted(proof("// three"))
    got = d.bodies(BASE, fault, model, tmp_path / "fault", clean=(EDIT, clean))
    assert got[0] == {**clean[0], "from": "clean"}  # byte for byte
    assert got[1]["files"]["core.rs"] == "// three\n"
    assert got[1]["given_sha256"] == a.given(fault) != a.given(EDIT)
    assert len(model.sent) == 1


@pytest.mark.parametrize(("alter", "serves"), [
    (lambda s: None, True),
    (lambda s: s.records["records"]["EscalationTicket"].pop("ticket_id"), False),
    (lambda s: s.records["records"]["EscalationTicket"].update(ticket_id="Int"), False),
    (lambda s: s.records["records"].update(AuditConfirmation={"at": "String"}), False),
    (lambda s: boundary.node_of(s.graphs["SupportPlatform"], "RecordAudit").update(
        ensures=["len(sent) == 1"]), False),
])  # fmt: skip
def test_a_shipped_body_is_kept_only_where_what_it_takes_gained_a_field(alter, serves):
    after = faulted(alter).after
    assert d.still_serves(BASE, after, "SupportPlatform", "RecordAudit") is serves
    assert not d.still_serves(BASE, after, G, NEW) and not d.still_serves(BASE, after, G, CHANGED)


def test_a_fault_in_the_wiring_writes_no_body(passing, tmp_path):
    clean = d.bodies(BASE, EDIT, Scripted(proof("// 1"), proof("// 2")), tmp_path / "clean")

    def unwire(after):
        after.graphs[G]["data_edges"] = [e for e in after.graphs[G]["data_edges"] if e["to"] != NEW]

    got = d.bodies(BASE, faulted(unwire), Scripted(), tmp_path / "f", clean=(EDIT, clean))
    assert [r["files"] for r in got] == [r["files"] for r in clean]


def test_a_fault_that_widens_an_old_nodes_grant_asks_for_that_node(passing, tmp_path):
    clean = d.bodies(BASE, EDIT, Scripted(proof("// 1"), proof("// 2")), tmp_path / "clean")

    def widen(after):
        node = boundary.node_of(after.graphs[G], "SendReply")
        node["inputs"].append("EventEmitter<'support-queue'>")

    model = Scripted(proof("// 3"))
    got = d.bodies(BASE, faulted(widen), model, tmp_path / "f", clean=(EDIT, clean))
    assert {r["node"]: r["from"] for r in got} == {
        "SendReply": "written", CHANGED: "clean", NEW: "clean", "RecordAudit": "clean",
    }  # fmt: skip


def test_a_capability_with_no_interface_here_is_recorded_and_no_model_is_asked(tmp_path):
    def audit(after):
        g = after.graphs[G]
        g["capabilities"].append("DBHandle<'audit', append>")
        boundary.node_of(g, NEW)["inputs"].append("DBHandle<'audit', append>")

    got = d.develop(faulted(audit), G, NEW, Caller(Scripted(), None), tmp_path)
    assert got["outcome"] == d.UNWRITABLE and "audit" in got["reason"]


# ── The boundary ─────────────────────────────────────────────────────

RECORDS = boundary.Records(EDIT.after.shapes)


def test_values_cross_and_come_back():
    query = CustomerQuery(Intent.BILLING_QUESTION, ("a", "b"), "Zoë 😀")
    for value, t in (
        (EscalationRequest(query, "r"), "EscalationRequest"),
        (Untrusted(query), "Untrusted<CustomerQuery>"),
        ((query, query), "List<CustomerQuery>"),
        (Variant("no", PolicyViolation("x")), "ok: CustomerQuery | no: PolicyViolation"),
    ):
        t = parse_type(t)
        j = json.loads(json.dumps(RECORDS.to_json(value, t)))
        assert RECORDS.from_json(j, t) == value


@pytest.mark.parametrize("wrong", [
    {"ticket_id": "t"},
    {"ticket_id": "t", "intent": "unknown", "more": 1},
    {"ticket_id": 1, "intent": "unknown"},
    {"ticket_id": "t", "intent": "billing"},
    {"ticket_id": "t", "intent": ["unknown"]},
    "t",
])  # fmt: skip
def test_a_value_off_its_shape_is_refused(wrong):
    with pytest.raises(boundary.BoundaryError):
        RECORDS.from_json(wrong, parse_type("EscalationTicket"))
    with pytest.raises(boundary.BoundaryError):
        RECORDS.from_json(True, parse_type("Int"))


def test_a_body_is_the_component_that_is_at_its_path_now(tmp_path):
    """Each attempt at a node is built to one path, and the host keeps components by path."""
    at, seen = tmp_path / "node.wasm", []
    for artifact in ("node_heartbeat", "node_send_reply"):
        shutil.copy2(d.host.wasm_path(artifact), at)
        boundary.body(RECORDS, EDIT.after.graphs[G], NEW, at)
        engine, component = d.host._compiled(at)
        seen.append(sorted(component.type.imports(engine)))
    assert seen[0] != seen[1]


def test_every_function_of_every_interface_is_bound():
    """One left out would be charged to the body that called it."""
    source = re.sub(r"//[^\n]*", "", p3task.caps_package() + p3task.clocks_package())
    for interface in boundary.INTERFACES:
        name = interface.split("/")[1].split("@")[0]
        block = re.search(rf"interface {name} \{{(.*?)\n\}}", source, re.S)
        functions = set(re.findall(r"^\s*([a-z-]+)\s*:\s*func", block[1], re.M))
        handle = type("Any", (), {"__getattr__": lambda self, n: n})()
        assert set(boundary.bindings(interface, handle)) == functions, interface
    with pytest.raises(boundary.BoundaryError):
        boundary.bindings(wit.PAYMENTS, None)


def test_a_copys_own_words_are_read_and_only_inside():
    line = contracts.parse('out.reason == "{Topic(in0.intent)}"')
    asked = contracts.Sides(
        (CustomerQuery(Intent.BILLING_QUESTION, (), ""),),
        out=PolicyViolation(" It is about billing."),
    )
    assert not contracts.holds(line, asked)
    with contracts.tables(EDIT.after.shapes.texts):
        assert contracts.holds(line, asked)
    assert not contracts.holds(line, asked)


def test_a_fault_of_the_host_is_not_charged_to_the_body(monkeypatch):
    def broken(*_):
        raise d.host.SandboxError("a host function of 'x'.run raised TypeError") from TypeError()

    with pytest.raises(d.p3.HarnessFault):
        d.exercise(EDIT.after, G, NEW, broken)


# ── Real builds ──────────────────────────────────────────────────────

_TOOLCHAIN = bool(shutil.which("cargo") and shutil.which("wasm-tools"))

WORLD = """package gen:node;
world node {
    import aap:caps/response-channel@0.1.0;
    export run: func(inputs: list<string>) -> result<string, string>;
}"""
RUST = """wit_bindgen::generate!({ path: "wit", world: "node", generate_all });
use crate::aap::caps::response_channel;
struct Node;
impl Guest for Node {
    fn run(inputs: Vec<String>) -> Result<String, String> {
        let t: serde_json::Value = serde_json::from_str(&inputs[0]).map_err(|e| e.to_string())?;
        let about = match t["intent"].as_str().unwrap_or("") {
            "billing_question" => " It is about billing.",
            "technical_support" => " It is about a technical problem.",
            "account_change" => " It is about your account.",
            "general_inquiry" => " It is a general question.",
            _ => "",
        };
        let id = t["ticket_id"].as_str().unwrap_or("");
        /*BEFORE*/
        response_channel::send(&format!(
            "A person has your question. Your ticket is {id}.{about}"));
        /*AFTER*/
        Ok(t.to_string())
    }
}
export!(Node);"""
SEND = RUST[RUST.index("        response_channel::send") : RUST.index("        /*AFTER*/")]
FETCH = WORLD.replace("    export", "    import aap:caps/http-client@0.1.0;\n    export")


@pytest.mark.skipif(not _TOOLCHAIN, reason="needs cargo and wasm-tools")
def test_each_way_a_body_fails_is_told_and_the_right_one_passes(tmp_path):
    call = 'let _ = crate::aap::caps::http_client::get("https://x.example"); '
    replies = [
        "no files",
        answer(RUST.replace("/*BEFORE*/", call), FETCH),
        answer(RUST.replace(SEND, ""), WORLD),
        answer(RUST.replace("/*AFTER*/", 'response_channel::send("Bye.");'), WORLD),
    ]
    first = Scripted(*replies)
    record = d.develop(EDIT, G, NEW, Caller(first, None), tmp_path / "a")
    stages = [t["verdict"]["stage"] for t in record["attempts"]]
    assert stages == [d.FORMAT, d.GATE, d.UNUSED, d.CONTRACT]
    assert record["outcome"] == d.FAILED and record["files"] is None
    # What went wrong reached the next prompt.
    assert "aap:caps/http-client@0.1.0" in first.sent[2].prompt.split("## The WIT packages")[1]
    assert "len(sent) == 1" in record["attempts"][3]["verdict"]["detail"]

    record = d.develop(EDIT, G, NEW, Caller(Scripted(answer(RUST, WORLD)), None), tmp_path / "b")
    assert record["outcome"] == d.BODY, record["attempts"][-1]["verdict"]
    assert record["attempts"][0]["verdict"]["cases"] > 20


@pytest.mark.skipif(not _TOOLCHAIN, reason="needs cargo and wasm-tools")
@pytest.mark.parametrize(("code", "stage", "said"), [
    ('return Err("no".into());', d.RUN, "gave up: no"),
    ("loop { std::hint::black_box(id); }", d.RUN, "deadline"),
    ('return Ok("{}".into());', d.RUN, "EscalationTicket has exactly"),
])  # fmt: skip
def test_a_body_that_gives_up_loops_or_answers_off_its_shape(tmp_path, code, stage, said):
    body = RUST.replace("/*AFTER*/", code)
    got = d.evaluate(EDIT.after, G, NEW, {"world.wit": WORLD, "lib.rs": body}, tmp_path / "c")
    assert got.stage == stage and said in got.detail, got


@pytest.mark.skipif(not _TOOLCHAIN, reason="needs cargo and wasm-tools")
def test_two_bodies_built_at_once_are_each_its_own(tmp_path):
    """To cargo every crate made here is one package, fresh if its files are older than the last
    build: one written while another was being built was once given the other's module."""
    codes = {"plain": "", "gives up": 'return Err("no".into());'}
    files = {
        n: {"world.wit": WORLD, "lib.rs": RUST.replace("/*AFTER*/", c)} for n, c in codes.items()
    }
    with ThreadPoolExecutor(2) as pool:
        made = dict(
            zip(files, pool.map(lambda n: d.build(files[n], tmp_path / n), files), strict=True)
        )
    said = {n: d.judge(EDIT.after, G, NEW, component).detail for n, (component, _) in made.items()}
    assert said["plain"] == "" and "gave up: no" in said["gives up"]


def test_what_no_body_could_mend_goes_back_to_the_architect():
    """Found on the practice system: a contract on a store that counts writes and deletions as
    one has no statement, and the change was lost after its other bodies had been paid for."""
    assert d.hopeless(BASE, EDIT.after) == []
    silent = copy.deepcopy(reply())
    node = next(n for n in silent["graphs"][G]["nodes"] if n["name"] == NEW)
    node["ensures"] = ["out.ticket_id == in0.ticket_id"]
    edit, why = a.verdict(BASE, json.dumps(silent))
    assert edit is not None, why
    edit, why = a.verdict(BASE, json.dumps(silent), d.hopeless)
    assert edit is None and [r.cls for r in why] == [a.BUILD]
    assert f"{NEW} acts outside" in why[0].detail and "does not speak" in why[0].detail
    # `RecordAudit` can be linked to nothing, but its shipped body still serves.
    assert ("SupportPlatform", "RecordAudit") in d.to_write(BASE, EDIT.after)


def test_a_shipped_body_stands_where_a_grant_names_another_target(tmp_path):
    """Found in the trial: no statement can be made here for `PublishDigest`, so the mistake of
    sending the digest down another channel was refused by us, and by no check of the build."""
    base = a.load("feed-triage")
    after = copy.deepcopy(base)
    g = after.graphs["FeedTriage"]
    publish = boundary.node_of(g, "PublishDigest")
    publish["inputs"] = ["Digest", "Notifier<'urgent'>"]
    g["capabilities"].append("Notifier<'urgent'>")
    assert d.still_serves(base, after, "FeedTriage", "PublishDigest")
    assert d.hopeless(base, after) == []
    edit = a.Edit({}, (), after)
    rows = {r["node"]: r for r in d.bodies(base, edit, Scripted(), tmp_path)}  # no model asked
    assert rows["PublishDigest"]["outcome"] == d.KEPT
    # Another operation, or another promise, is another node.
    publish["ensures"] = ["out.date == in0.date"]
    assert not d.still_serves(base, after, "FeedTriage", "PublishDigest")
    assert "does not speak of what is sent" in d.hopeless(base, after)[0]


def test_a_record_that_holds_a_changed_one_changes_with_it():
    """Found in the trial, on "Remember earlier messages": `CustomerQuery` gained a field, and the
    records that hold one were still made of the old, so a right body was sent back four times."""
    after = copy.deepcopy(BASE)
    after.shapes.records["CustomerQuery"]["session_id"] = "String"
    records = boundary.Records(after.shapes)
    assert records.record("ModeratedQuery") is not boundary._known("ModeratedQuery")
    assert issubclass(records.record("ModeratedQuery"), boundary._known("ModeratedQuery"))
    assert records.record("PolicyViolation") is PolicyViolation
    caps = after.graphs[G]["capabilities"]
    for name in ("ModerateContent", "FetchContext"):
        node = boundary.node_of(after.graphs[G], name)
        for value, *_ in d.inputs(node, caps, records):
            query = getattr(value, "query", value)
            assert isinstance(query.session_id, str)
            assert query.MAX_QUESTION_LEN == 512  # a constant of the class, and never drawn


@pytest.mark.parametrize("need", ["== 7", ">= 7", "> 6"])
def test_a_list_of_a_length_that_is_hardly_ever_drawn_is_made(need):
    """A node of one of the registered changes takes the seven days of a week, and none was found."""
    shape = {"DaySpan": {"date": "String", "days": "List<String>"}}
    records = boundary.Records(go.Shapes(shape))
    node = {"name": "N", "inputs": ["DaySpan"], "requires": [f"len(in0.days) {need}"]}
    got = d.inputs(node, [], records)
    assert len(got) > 5 and all(len(x.days) >= 7 for (x,) in got)
    assert need != "== 7" or {len(x.days) for (x,) in got} == {7}
    few = {**node, "requires": ["len(in0.days) < 2"]}
    assert {len(x.days) for (x,) in d.inputs(few, [], records)} == {0, 1}


@pytest.mark.parametrize(("need", "kept"), [
    ("in0.count == 5", {5}), ("in0.count > 400", None),
    ('in0.kind in ["red", "blue"]', {"red", "blue"}), ('in0.kind == "red"', {"red"}),
])  # fmt: skip
def test_a_value_that_a_need_fixes_is_made(need, kept):
    """A node that alerts at five failures in a row takes a count of five, and none was drawn."""
    shape = {"Counted": {"count": "Int", "kind": "String"}}
    records = boundary.Records(go.Shapes(shape))
    node = {"name": "N", "inputs": ["Counted"], "requires": [need]}
    got = [getattr(x, need[4:].split()[0]) for (x,) in d.inputs(node, [], records)]
    assert got and (set(got) <= kept if kept else min(got) > 400)
