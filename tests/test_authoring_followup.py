"""The follow-up run's design, guards and figures (D9). No model is called."""

from __future__ import annotations

import dataclasses
import hashlib
import json

import pytest

pytest.importorskip("wasmtime")

from poc import authoring_brief as brief
from poc import authoring_followup as fu
from poc import authoring_judge as j
from poc import authoring_nodes as nodes
from poc import authoring_registration as reg
from poc import authoring_run as run
from poc import coverage
from poc.records import Store
from tests import gitrepo


def test_without_the_additions_a_prompt_is_the_first_runs():
    store, seen = Store(reg.o.REPO / reg.RUNS), 0
    for job in fu.jobs():
        if job.told == brief.PLAIN:
            held = store.get(f"asked/{job.name}")
            now = hashlib.sha256(brief.prompt(run.subject(job), job.arm).encode()).hexdigest()
            assert held is not None and held["prompt_sha256"] == now
            seen += 1
    assert seen == 14 * 2 * 2 * 3


def test_each_condition_adds_only_what_it_names():
    for name in fu.PRIMARY:
        for s in nodes.subjects(name):
            said = {c: brief.prompt(s, *x) for c, x in fu.CONDITIONS.items()}
            for c, text in said.items():
                for line in brief.decisions(s):
                    assert (f"- {line}\n" in text) == ("decisions" in c)
                assert ("with what it was answered" in text) == ("answers" in c)
                assert ("is shown to a check" in text) == (c in ("free", "free+decisions"))
    for s in nodes.subjects("F1"):  # an answer is described for a check, and not for the language
        assert brief.prompt(s, *fu.CONDITIONS["language+decisions"]).count("its answer is") == 0


def test_the_run_asks_every_condition_of_every_primary_node():
    jobs = fu.jobs()
    assert len(jobs) == len({x.name for x in jobs}) == 14 * 6 * 2 * 3 == 504
    assert not {x.set_name for x in jobs} - {"F1", "F2"}
    assert {x.condition for x in jobs} == set(fu.CONDITIONS)
    assert not {x.set_name for x in fu.pilot_jobs()} & {"F1", "F2", "TS", "B"}


def test_the_decisions_cover_every_primary_node_and_nothing_else():
    held = json.loads(brief.DECISIONS.read_text())["decisions"]
    assert set(held) == {s.node.name for n in fu.PRIMARY for s in nodes.subjects(n)}
    assert all(held.values())


@pytest.fixture
def tree(tmp_path):
    made = {**fu.design(), "approved": True}
    entry = {"registrations": [reg.REGISTRATION, fu.REGISTRATION]}
    for rel, x in ((fu.REGISTRATION, made), ("notebook/04-x/entry.json", entry)):
        path = tmp_path / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(x))
    gitrepo.scratch_repo(tmp_path)
    gitrepo.commit_all(tmp_path, "registered")
    return tmp_path


def _ready(tree, **over):
    held = json.loads((tree / fu.REGISTRATION).read_text())["fixed"]
    reached = {"rows": {f"{x['arm']} | {x['path']}": 1 for x in fu.COUNTS_ON}}
    return fu.ready(tree, **{"current": lambda: held, "pilot": lambda: reached} | over)


def test_a_whole_registration_may_run_and_writes_to_its_own_store(tree):
    session = _ready(tree)
    assert session.registered["primary"] == "T1"
    assert session.RUNS == fu.RUNS != reg.RUNS


@pytest.mark.parametrize(("change", "said"), [
    (lambda r: r.update(approved=False), "not approved"),
    (lambda r: r.update(repetitions=1), "repetitions"),
    (lambda r: r["conditions"].pop(), "conditions"),
    (lambda r: r["priors"]["caught"]["free"].update(because="x"), "priors"),
])  # fmt: skip
def test_a_changed_or_unapproved_registration_is_refused(tree, change, said):
    path = tree / fu.REGISTRATION
    made = json.loads(path.read_text())
    change(made)
    path.write_text(json.dumps(made))
    gitrepo.commit_all(tree, "changed")
    with pytest.raises(reg.Refused, match=said):
        _ready(tree)


def test_decisions_that_moved_are_refused(tree, tmp_path, monkeypatch):
    moved = tmp_path / "decisions.json"
    held = json.loads(brief.DECISIONS.read_text())
    held["decisions"]["StartRun"].append("And one more.")
    moved.write_text(json.dumps(held))
    monkeypatch.setattr(brief, "DECISIONS", moved)
    with pytest.raises(reg.Refused, match="decisions_sha256"):
        _ready(tree, current=fu.fixed)


def test_a_measured_node_is_not_asked_about_without_the_run():
    with pytest.raises(run.o.HarnessFault, match="before the registration"):
        run.ask(fu.jobs()[0])


# ── the figures, on the pilot's nodes ────────────────────────────────

LINES = {
    "nothing": {"language": "present(id)", "free": "def c(inputs, params, sent, out, calls):\n"
                "    return True"},
    "id": {"language": "out.id == in0.id", "free": "def c(inputs, params, sent, out, calls):\n"
           "    return out['id'] == inputs[0]['id']"},
    "wrong": {"language": "len(body) <= 3", "free": "def c(inputs, params, sent, out, calls):\n"
              "    return len(out['body']) <= 3"},
}  # fmt: skip


@pytest.fixture
def quick(monkeypatch):
    """The beliefs on a coarse grid: each report makes a hundred of them."""
    from functools import partial

    from poc import belief
    from poc.architect import cost_model

    monkeypatch.setattr(belief, "after", partial(belief.after, grid=cost_model.COARSE))


def _rows(says):
    """A record for each condition, repetition and model; `says` gives what is written."""
    made = []
    for job in fu.pilot_jobs():
        if job.set_name != "D":
            continue
        kept = [LINES[says(job)][job.arm]]
        record = {**dataclasses.asdict(job), "kept": kept, "refused": [], "malformed": None,
                  "replies": [""], "condition": job.condition}  # fmt: skip
        made.append({**record, **run.judge_record(record)})
    return made


def test_a_rise_a_fall_and_no_difference_each_come_out(quick):
    views = {"D": run.load("D")}

    def model(says):
        return next(iter(fu.report(views, _rows(says)).values()))

    up = model(lambda x: "id" if x.told.decisions else "nothing")
    assert up["contrasts"]["language+decisions less language"]["mean_over_functions"] > 0
    assert up["contrasts"]["free+decisions less free"]["defects"] == 1
    assert up["contrasts"]["free+answers less free"]["defects"] == 0
    down = model(lambda x: "nothing" if x.told.decisions else "id")
    assert down["contrasts"]["language+decisions less language"]["mean_over_functions"] < 0
    for prior in ("stated", "weak"):  # the belief goes the way the figure does
        rise, fall = (x["contrasts"]["language+decisions less language"]["belief"][prior]["after"]
                      for x in (up, down))  # fmt: skip
        assert rise["above_zero"] > fall["above_zero"] and rise["median"] > fall["median"]
    assert "TagNote:no id" not in up["caught_in_no_condition"]
    assert "TagNote:swapped" in up["caught_in_no_condition"]


def test_false_statements_are_counted_by_condition(quick):
    got = fu.report({"D": run.load("D")}, _rows(lambda x: "wrong" if x.told.answers else "id"))
    for x in got.values():
        assert x["conditions"]["free+answers"]["false"] == 1.0
        assert x["conditions"]["free+answers"]["caught"]["defects"] == 0
        assert x["conditions"]["free"]["false"] == 0.0


def test_the_pilot_reached_what_the_outcomes_count_on():
    held = fu.pilot_coverage()
    coverage.check_registration(fu.COUNTS_ON, held)
    assert held == fu.reached()
    del held["rows"]["free+answers | reads an answer"]
    with pytest.raises(coverage.UnreachedPath):
        coverage.check_registration(fu.COUNTS_ON, held)


def test_every_belief_starts_where_the_registration_says():
    from poc import belief

    rise = fu._difference([(1.0, 0.0)] * 16, [(1.0, 0.0)] * 16, tuple(
        fu.CAUGHT[c][0] for c in ("language+decisions", "language")))["stated"]["before"]  # fmt: skip
    assert rise["median"] == pytest.approx(0.06, abs=0.01)
    assert rise["interval_90"] == [pytest.approx(-0.06, abs=0.01), pytest.approx(0.26, abs=0.02)]
    assert rise["above_zero"] == pytest.approx(0.82, abs=0.01)
    assert {c: fu._prior_false(c) is fu.FALSE["told"][0] for c in fu.CONDITIONS} == {
        c: c not in ("language", "free") for c in fu.CONDITIONS
    }
    medians = {k: belief.said(belief.before(p, 16))["median"] for k, (p, _) in fu.CAUGHT.items()}
    assert medians == {
        k: pytest.approx(x, abs=0.01)
        for k, x in {"language": 0.04, "language+decisions": 0.11, "free": 0.13,
                     "free+decisions": 0.27, "free+answers": 0.20,
                     "free+decisions+answers": 0.59}.items()
    }  # fmt: skip


def test_the_contrasts_are_the_registered_ones():
    assert set(fu.CONTRASTS) == {
        ("language+decisions", "language"), ("free+decisions", "free"), ("free+answers", "free"),
        ("free+decisions+answers", "free"), ("free+decisions+answers", "free+decisions"),
        ("free+decisions+answers", "free+answers"), ("free+decisions", "language+decisions"),
    }  # fmt: skip


def test_a_check_that_reads_an_answer_counts_only_where_it_is_shown(quick):
    """Through the record's own judging and the report: the answers' contrast, both ways."""
    from tests.test_authoring_answers import READS

    def made(answers_help: bool):
        rows = []
        for job in fu.pilot_jobs():
            if job.set_name != "D" or job.arm != j.FREE:
                continue
            kept = [READS if answers_help or not job.told.answers else LINES["nothing"]["free"]]
            if not answers_help and not job.told.answers:
                kept = [LINES["id"]["free"]]
            rows.append({**dataclasses.asdict(job), "kept": kept, "refused": [], "replies": [""],
                         "malformed": None, "condition": job.condition})  # fmt: skip
        rows = [{**r, **run.judge_record(r)} for r in rows]
        rows += [r for r in _rows(lambda x: "nothing") if r["arm"] == j.LANGUAGE]
        return next(iter(fu.report({"D": run.load("D")}, rows).values()))["contrasts"]

    assert made(True)["free+answers less free"]["defects"] == 6
    assert made(False)["free+answers less free"]["defects"] == -1


def test_a_stopped_run_goes_on_and_is_judged_and_reported(tree, monkeypatch, quick):
    """On a pilot node under the follow-up's own session: ask, stop, go on, judge, report."""
    session = _ready(tree)
    todo = [x for x in fu.pilot_jobs() if x.set_name == "D"]
    asked = []

    def stand_in(job, session=None, backend=None, windows=None):
        asked.append(job.name)
        return {**dataclasses.asdict(job), "kept": [LINES["id"][job.arm]], "refused": [],
                "replies": [""], "malformed": None, "seconds": 0.1, "usage": []}  # fmt: skip

    monkeypatch.setattr(run, "ask", stand_in)
    reg.ask_step(session.store, todo[:10], session)
    reg.ask_step(session.store, todo, session)
    assert len(asked) == len(set(asked)) == len(todo)
    reg.judge_step(session.store, todo)
    got = fu.report({"D": run.load("D")}, fu.rows(session.store, todo))
    assert {len(x["contrasts"]) for x in got.values()} == {7}
    assert (tree / fu.RUNS / "judged").is_dir() and not (tree / reg.RUNS).exists()
    session.before_trial()  # its own records do not make the tree differ


@pytest.mark.slow
def test_every_measured_node_goes_through_each_condition():
    """Stand-in replies, one good and one malformed, on all 14: writing, reading and judging."""
    from poc import authoring_answers as ans

    for name in fu.PRIMARY:
        try:
            views = ans.answered(name)
        except run.o.HarnessFault:
            pytest.skip("the observed behaviour is under var/, which is not in the repository")
        for s in views.subjects.values():
            for arm, told in fu.CONDITIONS.values():
                text = "present(nothing_here)" if arm == j.LANGUAGE else LINES["nothing"]["free"]
                mark = "contract" if arm == j.LANGUAGE else "python"
                replies = iter(["no block", f"```{mark}\n{text}\n```", f"```{mark}\n```"])
                made = brief.write(s, arm, lambda p, r=replies: next(r), told)
                for x in made.final.kept:
                    assert j.judge(s, views.silent()[:3], x).verdict in (j.TRUE, j.VACUOUS)


def _measured(name: str):
    from poc import authoring_answers as ans

    try:
        return ans.answered(name)
    except run.o.HarnessFault:
        pytest.skip("the observed behaviour is under var/, which is not in the repository")


INTENT = """def intent_is_what_was_answered(inputs, params, sent, out, calls):
    if "answer" not in calls[0]:
        return None
    said = calls[0]["answer"].strip().lower()
    known = ["billing_question", "technical_support", "account_change", "general_inquiry"]
    return out["intent"] == (said if said in known else "unknown")"""


@pytest.mark.parametrize(("condition", "verdict", "caught"), [
    ("free", j.VACUOUS, 0), ("free+decisions", j.VACUOUS, 0),
    ("free+answers", j.TRUE, 4), ("free+decisions+answers", j.TRUE, 4),
])  # fmt: skip
def test_a_measured_defect_is_seen_through_an_answer_only_where_shown(condition, verdict, caught):
    """Through a record's own judging. Each defect must be shown its own case's answers: with
    another's, or none, the check would break on a body that did no wrong, or catch nothing."""
    _measured("F2")
    arm, told = fu.CONDITIONS[condition]
    job = next(x for x in fu.jobs() if x.key.startswith("ParseMessage") and x.told == told
               and x.arm == arm)  # fmt: skip
    record = {**dataclasses.asdict(job), "kept": [INTENT], "refused": [], "replies": [""],
              "malformed": None}  # fmt: skip
    (got,) = run.judge_record(record)["judged"]
    assert (got["verdict"], len(got["breaks"])) == (verdict, caught)
    named = {d.id: d.function for d in run.load("F2").defects}
    assert {named[x] for x in got["breaks"]} <= {"classify"}


def test_a_defect_that_answers_right_is_not_caught_through_an_answer():
    """The same, of the defects in how the message is read: their answers are read rightly."""
    views = _measured("F2")
    s = next(x for x in views.subjects.values() if x.node.name == "ParseMessage")
    for d in views.silent():
        for x in d.shown:
            if x.key == s.key and d.function == "entities":
                for i, view in x.silent.items():
                    ours, theirs = j.case(s, s.reference[i]), j.case(s, view)
                    assert ours["calls"] == theirs["calls"]


def _shape(value) -> str:
    if value is None:
        return "`None`"
    if isinstance(value, bool):
        return "`True`"
    if isinstance(value, str):
        return "a text"
    if isinstance(value, list):
        return "a list of texts"
    return " ".join(f'"{k}"' for k in value)


def test_each_answer_is_described_as_it_is_shown():
    seen: dict[str, set[str]] = {}
    for name in fu.PRIMARY:
        views = _measured(name)
        for s in views.subjects.values():
            for x in (x for x in s.reference if x.obs.output is not None):  # those judged
                for c in j.case(s, x)["calls"]:
                    if c["operation"] != "model":
                        seen.setdefault(c["operation"], set()).add(_shape(c["answer"]))
    assert len(seen) >= 7
    for op, shapes in seen.items():
        for part in {p for x in shapes for p in ([x] if x[0] in "`a" else x.split())}:
            assert part.strip("`") in brief.ANSWERS[op], (op, part)


def test_no_difference_leaves_the_weak_belief_even():
    same = [(1.0, 0.0)] * 8 + [(3.0, 1.0)] * 8
    priors = tuple(fu.CAUGHT[c][0] for c in ("language+decisions", "language"))
    got = fu._difference(same, same, priors)
    assert got["weak"]["after"]["above_zero"] == pytest.approx(0.5, abs=0.03)
    assert got["stated"]["after"]["above_zero"] > 0.5  # it expects a rise, and D9 says so


def test_what_the_first_reading_got_wrong_in_the_decisions_stays_right():
    """A plain check from a decision about what the channel answers is true of the node."""
    views = _measured("F2")
    s = next(x for x in views.subjects.values() if x.node.name == "SendReply")
    check = """def confirmed(inputs, params, sent, out, calls):
    said = calls[0]["answer"]
    return out == {"session_id": said["session"], "delivered": said["delivered"]}"""
    assert j.judge(s, views.silent(), j.free.admit(check)).verdict == j.TRUE


@pytest.mark.slow
def test_each_condition_reaches_at_least_what_is_registered():
    for name in fu.PRIMARY:
        _measured(name)
    assert fu.reach() == json.loads(fu.REACH.read_text())["reach"]
