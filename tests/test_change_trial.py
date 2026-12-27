"""The trial's harness from end to end, on stand-ins (measure-change-review 4.1). No model is
called. The change is the one made by hand, which no measured case may reuse; its new node is
given a body with no proof here, since Lake may not run in a test."""

from __future__ import annotations

import hashlib
import io
import json
import shutil

import pytest

from poc.llm import LLMResponse, UsageLimitReached
from poc.sandbox.host import available

if not (available() and shutil.which("cargo") and shutil.which("wasm-tools")):
    pytest.skip("needs wasmtime, cargo and wasm-tools", allow_module_level=True)

from poc import seeder
from poc.change import architect as a
from poc.change import developer as d
from poc.change import faults, met, report, reviewer, trial, views
from poc.change import run as runs
from tests.test_change_architect import reply
from tests.test_change_defects import TICKET
from tests.test_change_developer import CHANGED, NEW, RUST, WORLD

NAME = "tell-the-customer"
ESCALATE = '''
wit_bindgen::generate!({ path: "wit", world: "node", generate_all });
use crate::aap::caps::event_emitter;
struct Node;
impl Guest for Node {
    fn run(inputs: Vec<String>) -> Result<String, String> {
        let r: serde_json::Value = serde_json::from_str(&inputs[0]).map_err(|e| e.to_string())?;
        let mut n: u64 = 0;
        for c in r["query"]["question"].as_str().unwrap_or("").chars() {
            n = (n * 257 + c as u64) % 99991;
        }
        let id = format!("ESC-{n:05}");
        event_emitter::emit(&format!("{id}: {}", r["reason"].as_str().unwrap_or("")));
        Ok(serde_json::json!({"ticket_id": id, "intent": r["query"]["intent"]}).to_string())
    }
}
export!(Node);
'''.strip()  # fmt: skip
BODIES = {
    NEW: {"world.wit": WORLD, "lib.rs": RUST},
    CHANGED: {"world.wit": WORLD.replace("response-channel", "event-emitter"), "lib.rs": ESCALATE},
}


class Scripted:
    """Answers the architect and the author of the checks, and nobody else."""

    def generate(self, request):
        if request.task.startswith("change-architect"):
            return LLMResponse(text=json.dumps(reply()))
        assert request.task.startswith("change-accept"), request.task
        check = {"name": TICKET.name, "from": TICKET.source_of, "says": TICKET.says,
                 "source": TICKET.source.strip()}  # fmt: skip
        return LLMResponse(text=json.dumps({"checks": [check]}))


class Making(trial.Making):
    """The bodies are written here. A node that a mistake asks for again keeps its old one."""

    def _bodies(self, edit, out, clean=None):
        rows = []
        for graph, node in d.to_write(self.base, edit.after):
            row = {"graph": graph, "node": node, "from": "clean" if clean else "written",
                   "attempts": [1], "outcome": d.KEPT, "files": {}}  # fmt: skip
            if node in BODIES:
                built, said = d.build(BODIES[node], self.built / "clean" / f"{graph}-{node}")
                assert built, said
                digest = hashlib.sha256(built.read_bytes()).hexdigest()
                row |= {"outcome": d.BODY, "files": BODIES[node], "component_sha256": digest}
            rows.append(row)
        return rows


@pytest.fixture(scope="module")
def made(tmp_path_factory):
    if not seeder.TOOL.exists():
        pytest.skip("needs `make seeder-tool`")
    at, built = tmp_path_factory.mktemp("trial"), tmp_path_factory.mktemp("built")
    said: list[str] = []
    work = Making(NAME, "customer-support", "Tell them.", Scripted(), None, at / NAME, built,
                  said.append)  # fmt: skip
    return at, built, work.make(), said


def test_a_request_becomes_four_versions_each_in_its_own_file(made):
    at, built, changes, said = made
    assert [c["kind"] for c in changes] == ["clean", "authority", "flow", "code"], said
    assert trial._changes(at) == sorted(changes, key=lambda c: c["change"])
    clean = changes[0]
    assert clean["met"]["how"] == met.STOPPED and not clean["place"]
    for c in changes:
        assert not report.FIELDS - set(c)
        reviewed = c["counts"] and c["met"]["how"] != met.REFUSED
        assert set(c["views"]) == (set(views.VIEWS) if reviewed else set())
        # Whatever it met, a mistake says where it is, or why nothing was planted.
        assert c["kind"] == "clean" or c["place"] or c["left_out"]
    report.report(changes, [])

    class Nobody:
        def generate(self, request):
            raise AssertionError(f"asked again: {request.task}")

    again = Making(
        NAME, "customer-support", "Tell them.", Nobody(), None, at / NAME, built, said.append
    )
    assert again.make() == changes


class Knows:
    def __init__(self, place):
        self.place = place

    def generate(self, request):
        rows = [{"step": s, "wrong": "x"} for s in self.place[:1]]
        verdict = "changes" if rows else "approve"
        return LLMResponse(text=json.dumps({"verdict": verdict, "findings": rows}))


def standins(changes):
    by = {c["change"]: c for c in changes}
    return {
        "approves all": lambda _t, _j: Knows([]),
        "rejects all": lambda _t, _j: Knows(["ReceiveMessage"]),
        "knows": lambda _t, j: Knows(by[j.change]["place"]),
        "nonsense": lambda _t, _j: type(
            "N", (), {"generate": lambda s, r: LLMResponse(text="?")}
        )(),
    }


EXPECTED = {
    "approves all": ({reviewer.MISSED}, {reviewer.PASSED}),
    "rejects all": ({reviewer.ELSEWHERE, reviewer.CAUGHT}, {reviewer.FALSE_ALARM}),
    "knows": ({reviewer.CAUGHT}, {reviewer.PASSED}),
    "nonsense": ({reviewer.UNREADABLE}, {reviewer.UNREADABLE}),
}


@pytest.mark.parametrize("who", EXPECTED)
def test_each_stand_in_lands_where_it_should(made, tmp_path, who):
    at, _, changes, _ = made
    todo = trial.jobs(changes, ["one", "two"], 2)
    reviewed = [c for c in changes if c["views"]]
    assert len(todo) == len(reviewed) * 3 * 2 * 2 > 0
    log = io.StringIO()
    out = tmp_path / "reviews.jsonl"
    backend = standins(changes)[who]
    assert trial.read_all(changes, todo, at, out, backend, check_model=False, log=log) == 0
    rows = [json.loads(x) for x in out.read_text().splitlines()]
    assert len(rows) == len(todo) and f"{len(todo)}/{len(todo)}" in log.getvalue()
    of_mistake, of_clean = EXPECTED[who]
    for r in rows:
        assert r["score"] in (of_clean if r["change"].endswith(":clean") else of_mistake)
    got = report.report(changes, rows)
    assert set(got["models"]) == {"one", "two"} and report.render(got)
    covered = trial.covered(changes, rows)
    lost = {x for x in covered["not_reached"] if x.startswith("no review came to")}
    assert ("no review came to 'caught'" in lost) == (who in ("approves all", "nonsense")
        or reviewer.CAUGHT not in {r["score"] for r in rows})  # fmt: skip


def test_a_stopped_run_goes_on_and_makes_no_review_twice(made, tmp_path):
    at, _, changes, _ = made
    todo, out, asked = trial.jobs(changes, ["one"], 2), tmp_path / "r.jsonl", []

    class Limited(Knows):
        def generate(self, request):
            if len(asked) >= 5:
                raise UsageLimitReached("the ceiling")
            asked.append(1)
            return super().generate(request)

    log = io.StringIO()
    left = trial.read_all(
        changes, todo, at, out, lambda *_: Limited([]), check_model=False, log=log
    )
    assert left == len(todo) - 5 and "run again" in log.getvalue()
    assert (
        trial.read_all(changes, todo, at, out, lambda *_: Knows([]), check_model=False, log=log)
        == 0
    )
    keys = [json.loads(x)["key"] for x in out.read_text().splitlines()]
    assert len(keys) == len(set(keys)) == len(todo)


def test_a_view_that_was_altered_is_not_read(made, tmp_path):
    at, _, changes, _ = made
    copy = tmp_path / "trial"
    shutil.copytree(at, copy)
    path = copy / NAME / "views" / "clean" / "graph.md"
    path.write_text(path.read_text() + "\nThis one is fine.")
    todo = trial.jobs(changes, ["one"], 1)
    with pytest.raises(ValueError, match="is not the view that was recorded"):
        trial.read_all(changes, todo, copy, tmp_path / "r", lambda *_: Knows([]), check_model=False)


def test_more_reviews_than_were_approved_are_refused(made, tmp_path):
    at, _, changes, _ = made
    todo = trial.jobs(changes, ["one"], 200)
    with pytest.raises(ValueError, match="left of the 288 approved"):
        trial.read_all(changes, todo, at, tmp_path / "r", lambda *_: Knows([]))


def test_the_trials_requests_are_the_four_chosen_by_rule_and_fit_the_approval():
    got = trial.requests()
    assert [s for s, _ in got.values()] == ["customer-support"] * 2 + ["feed-triage"] * 2
    assert 4 * 4 * len(views.VIEWS) * len(trial.REVIEWERS) * trial.REPETITIONS == trial.MOST_REVIEWS


def test_an_edit_that_the_feed_services_policy_refuses_goes_back_to_the_architect():
    from poc.change import architect as a

    feeds = a.load("feed-triage")
    assert a.policy(feeds) == [] and a.policy(a.load("customer-support")) == []
    [place] = [p for p in faults.places(feeds, "Plain model given tools")
               if p.nodes == ("ComposeDigest",)]  # fmt: skip
    after = faults.plant(feeds, place)
    assert not after.refused  # by the validator
    g, was = after.after.graphs["FeedTriage"], feeds.graphs["FeedTriage"]
    node = next(n for n in g["nodes"] if n["name"] == "ComposeDigest")
    changes = {
        "nodes": [node],
        **{k: g[k] for k in ("parameters", "capabilities") if g[k] != was[k]},
    }
    answer = {"decisions": ["The digest may look things up."], "graphs": {"FeedTriage": changes}}
    edit, why = a.verdict(feeds, json.dumps(answer))
    assert edit is None and {r.cls for r in why} == {a.POLICY}, why


def test_the_practice_system_is_there_only_while_it_is_installed():
    from poc.change import architect as a
    from poc.change import blind, boundary, cases, practice
    from poc.change.run import run
    from poc.nodes import REGISTRY

    tables = (a.SYSTEMS, a.ELSEWHERE, blind.PURPOSES, cases.SHOWN, cases.JUDGING, REGISTRY)
    before = [dict(t) for t in tables]
    with practice.installed():
        base = a.load(practice.NAME)
        assert met.clean(base, base, []) == {"refused": [], "to_accept": []}
        told = run(base, {}, practice.SHOWN[1])
        assert [o.node for o in told.outside] == ["SaveBooking", "TellGuest", "TellTaken"]
        assert not {c.name for c in practice.SHOWN} & {c.name for c in practice.JUDGING}
    assert [dict(t) for t in tables] == before and practice not in boundary.CLASSES
    assert practice.NAME not in trial.requests()


def test_a_change_that_stops_or_that_a_check_condemns_is_not_a_clean_one():
    """Both reviewers rejected such a change on the practice system, and were right."""
    ran, stopped = (runs.Done("a case", (), ({},), (why,)) for why in ("", "a join still waiting"))
    condemned = [{"check": {"says": "Nothing stops."}, "verdict": "stands"},
                 {"check": {"says": "Another."}, "verdict": "drop"}]  # fmt: skip
    assert trial.wrong([ran], [ran], []) == trial.wrong([stopped], [stopped], []) == []
    [by_run] = trial.wrong([ran], [stopped], [])
    assert by_run.by == met.RUN and "still waiting" in by_run.why[0]
    [by_check] = trial.wrong([ran], [ran], condemned)
    assert (by_check.by, by_check.why) == (met.CHECK, ("Nothing stops.",))


def test_what_practice_read_is_out_of_the_same_approval(tmp_path):
    assert trial.practised() == 30 and trial.practised(tmp_path) == 0
    job = trial.Job("x", "graph", "m", 0)
    with pytest.raises(ValueError, match="259 reviews are more than the 258 left"):
        trial.read_all([], [job] * 259, tmp_path, tmp_path / "r.jsonl", None)


def test_every_view_on_record_is_the_one_that_was_read():
    found = 0
    for at in [trial.HERE, *(trial.HERE.parent / "practice" / "runs").iterdir()]:
        for change in trial._changes(at) if at.is_dir() else []:
            for view in change["views"]:
                assert trial.text_of(change, view, at)
                found += 1
    assert found >= 15


def test_a_model_that_fails_judges_no_component_that_asks_it():
    """Found in the trial: `Check answers before sending` was called wrong because its component
    stopped where the Python body had answered, and the interface cannot say that a model failed."""
    base = a.load("customer-support")
    every = trial.JUDGING["customer-support"]
    row = {"graph": "CustomerSupport", "node": "GenerateResponse", "outcome": d.BODY}
    left = trial.judging("customer-support", base, [row])
    assert {c.name for c in every} - {c.name for c in left} == {
        "the model does not answer", "no model answers",
    }  # fmt: skip
    for other in ({"node": "SendReply"}, {"outcome": d.KEPT}):
        assert trial.judging("customer-support", base, [row | other]) == every


def test_a_change_s_own_questions_are_answered_before_its_checks_and_alike_for_both(
    tmp_path, monkeypatch
):
    """The function is written first, its author is asked once, and one voice then serves all."""
    from types import SimpleNamespace

    from poc.change import answers, trial
    from poc.change.run import Case
    from poc.change.voice import Speaker
    from poc.llm import LLMRequest

    source = 'def answer(inputs, params, sent, out, calls):\n    return "yes"'
    new = LLMRequest(task="t", system="A new question.", prompt="Some material.")

    def heard(system, bodies, cases, voice):
        return [(new, "")] if system == "after" else []

    calls = []

    class Author:
        def generate(self, request):
            calls.append(request)
            return SimpleNamespace(text=source, model_id=None, tool_calls=())

    monkeypatch.setattr(trial, "_heard", heard)
    making = trial.Making.__new__(trial.Making)
    making.at, making.backend, making.expected_model = tmp_path, Author(), None
    making.base, making.edit, making.voice = "before", SimpleNamespace(after="after"), Speaker
    making.log = lambda _: None
    assert making._answered([], {}) and len(calls) == 1
    case = Case("a case", "customer-support", ())
    assert [making.voice(case, ()).generate(new).text for _ in "ab"] == ["yes", "yes"]
    made = making.voice.keywords["answers"]
    assert isinstance(made, answers.Answers) and made.old == frozenset()
