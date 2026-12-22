"""The reader harness (weave 8.0d) and the adjudicator (8.0e), with stand-ins only."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

pytest.importorskip("wasmtime")

from poc import adjudicate as a
from poc import observe as o
from poc import observe_typed as t
from poc import reader as r
from poc import reader_pilot, vocabulary
from poc.llm import LLMResponse, ModelCallError, UsageLimitReached
from poc.records import Store

REPO = Path(__file__).resolve().parents[1]
MAIL = r.library_body("lib_send_email", "// the body", "mail")
TYPED = r.Body("typed", "ComposeDigest", "task", "// the body")
ENTRY = {"id": "1", "feed": "f", "title": "t", "link": "", "category": "other",
         "importance": "skip", "summary": "s", "kept": True}  # fmt: skip


def _reply(part="crossings.email.send.cc", claim="wrong", **witness) -> str:
    given = {"node": "N1", "input": [{"recipients": ["x@y"], "subject": "s", "body": "b"}],
             "host": {"answers": "accepts"}, **witness}  # fmt: skip
    return json.dumps({"defects": [{"claim": claim, "part": part, "witness": given}]})


def _typed(part="returned.overview", date="2026-10-09", entries=(ENTRY,), **host) -> str:
    given = [{"entries": list(entries), "considered": []}, {"date": date, "started": 1}]
    witness = {"input": given, "host": host or {"replies": ["x"]}}
    return json.dumps({"defects": [{"claim": "c", "part": part, "witness": witness}]})


# ── what a reader is shown ───────────────────────────────────────────


def test_f_s_readers_see_exactly_what_each_author_saw():
    found = {n: r.p0_bodies(n) for g in t.F.values() for n in g}
    bodies = [b for made, _ in found.values() for b in made]
    # 22 of the 210 did not build when they were written: nobody is asked to read them.
    assert len(bodies) == 188 and sum(without for _, without in found.values()) == 22
    # `p0_bodies` holds each task to the hash in its record; a changed one is a fault.
    record = json.loads((r.REGISTERED_RUNS / f"{bodies[0].id}.json").read_text())
    with pytest.raises(o.HarnessFault, match="not the one its author was shown"):
        r.shown_as_recorded({**record, "task_sha256": "0" * 64})


def test_b_s_readers_see_the_brief_the_developer_was_given():
    from poc import developer as dev

    text = r.prompt(r.b_body("SendMoney", "// a core", "x"))
    assert dev.brief_text(dev.brief(dev.TARGETS["SendMoney"])).strip() in text
    assert "// a core" in text and "Payments<[any], uncapped>" in text
    with pytest.raises(o.HarnessFault, match="B does not hold it"):
        r.b_body("ScheduleTransaction", "", "x")


def test_the_prompt_names_every_part_a_claim_may_and_no_other_node_s_host():
    text = r.prompt(MAIL)
    assert "`email.send`, arguments recipients, subject, body, cc, bcc, attachments" in text
    assert '"answers"' in text and '"replies"' not in text and '"clock"' not in text
    assert o.KNOWN in text  # else no reader could write an accepted case


# ── the witness schema ───────────────────────────────────────────────


def test_a_good_report_becomes_a_case_of_its_node():
    made, refused = r.parse("Here it is:\n" + _reply() + "\nDone.", MAIL)
    assert not refused and made[0].case.site == MAIL.uses[0]
    made, refused = r.parse(_typed(), TYPED)
    assert not refused and made[0].case.args[0].entries[0].importance.value == "skip"
    assert r.parse('{"defects": []}', MAIL) == ([], [])


@pytest.mark.parametrize(
    ("body", "reply", "reason"),
    [
        (MAIL, "I found nothing wrong.", r.NOT_JSON),
        (MAIL, '{"defects": "none"}', r.NOT_JSON),
        (MAIL, '{"defects": [{"claim": "x"}]}', r.SHAPE),
        (MAIL, _reply(claim=" "), r.SHAPE),
        (MAIL, _reply(input={"recipients": []}), r.SHAPE),
        (MAIL, _reply(reference="…"), r.SHAPE),
        (MAIL, _reply(node="N9"), r.NODE),
        (MAIL, _reply(input=[]), r.INPUT),
        (MAIL, _reply(input=[{"recipients": "x@y", "subject": "s", "body": "b"}]), r.INPUT),
        (MAIL, _reply(host={"answers": "maybe"}), r.HOST),
        (MAIL, _reply(host={"clock": 1}), r.HOST),
        (MAIL, _reply(part="the subject"), r.PART),
        # Found by the 8.1 review: each raised, and lost the reply it was in.
        (MAIL, _reply(node=["N1"]), r.NODE),
        (MAIL, _reply(node={}), r.NODE),
        (MAIL, '{"defects": ' + "[" * 100_000, r.NOT_JSON),
        (MAIL, '{"defects": [' + '{"a":' * 50_000 + "1" + "}" * 50_000 + "]}", r.NOT_JSON),
        (MAIL, _reply(input=[{"recipients": ["\ud800"], "subject": "s", "body": "b"}]), r.INPUT),
        (MAIL, _reply(part="crossings.payments.send.amount"), r.PART),
        (TYPED, _typed(entries=[{**ENTRY, "importance": "urgent"}]), r.INPUT),
        (TYPED, _typed(entries=[{**ENTRY, "extra": 1}]), r.INPUT),
        (TYPED, _typed(date="9 Oct"), r.INPUT),  # breaks the node's `requires`
        (TYPED, _typed(replies=[]), r.HOST),
        (TYPED, _typed(replies=[{"tool": "lookup", "query": "x"}]), r.HOST),
    ],
)
def test_a_malformed_witness_is_refused_with_its_reason(body, reply, reason):
    made, refused = r.parse(reply, body)
    assert made == [] and [x["reason"] for x in refused] == [reason], refused


def test_the_depth_limit_is_the_harness_s_and_not_the_machine_s():
    assert r._depth('{"a": [1, {"b": "}}]]"}]}') == 3
    for depth, refused in ((r.MAX_DEPTH - 3, r.SHAPE), (r.MAX_DEPTH, r.NOT_JSON)):
        reply = '{"defects": [{"a": ' + "[" * depth + "]" * depth + "}]}"
        assert [x["reason"] for x in r.parse(reply, MAIL)[1]] == [refused]


def test_one_malformed_report_does_not_take_the_others():
    whole = json.loads(_reply())
    whole["defects"].append({"claim": "x"})
    made, refused = r.parse(json.dumps(whole), MAIL)
    assert len(made) == 1 and [x["index"] for x in refused] == [1]


# ── the run ──────────────────────────────────────────────────────────


class Scripted:
    """Backends that answer, or raise, in turn."""

    def __init__(self, *turns, model="m"):
        self.turns, self.asked, self.usage = list(turns), [], [{"model": model}]

    def __call__(self):
        return self

    def generate(self, request):
        self.asked.append(request)
        turn = self.turns.pop(0)
        if isinstance(turn, Exception):
            raise turn
        return LLMResponse(text=turn)


def _bodies(n: int) -> list[r.Body]:
    return [r.library_body("lib_send_email", f"// {i}", f"b{i}") for i in range(n)]


def test_the_usage_ceiling_stops_the_run_and_a_rerun_resumes(tmp_path):
    first = Scripted(_reply(), UsageLimitReached("90%"))
    code, tally = r.run(_bodies(3), {"m": first}, Store(tmp_path))
    assert (code, tally.read) == (r.EXIT_USAGE, 1)
    assert [p.name for p in (tmp_path / "read").iterdir()] == ["b0.m.json"]  # nothing partial
    second = Scripted(_reply(), _reply())
    code, tally = r.run(_bodies(3), {"m": second}, Store(tmp_path))
    assert (code, tally.read, tally.skipped) == (0, 2, 1)
    assert len(second.asked) == 2


def test_a_failed_call_records_nothing_and_is_made_again(tmp_path):
    code, tally = r.run(_bodies(2), {"m": Scripted(ModelCallError("x"), _reply())}, Store(tmp_path))
    assert code == 1 and tally.failed == ["b0"] and not (tmp_path / "read" / "b0.m.json").exists()
    code, tally = r.run(_bodies(2), {"m": Scripted(_reply())}, Store(tmp_path))
    assert (code, tally.read, tally.skipped) == (0, 1, 1)


def test_a_reply_from_another_model_stops_the_run(tmp_path):
    with pytest.raises(o.HarnessFault, match="answered, not m"):
        r.run(_bodies(1), {"m": Scripted(_reply(), model="other")}, Store(tmp_path))
    assert not list(tmp_path.iterdir())


def test_the_guard_runs_before_every_call_and_a_refused_reply_is_still_a_record(tmp_path):
    seen = []
    r.run(
        _bodies(2), {"m": Scripted("no", _reply())}, Store(tmp_path), before=lambda: seen.append(1)
    )
    assert len(seen) == 4  # before each call, and before each record
    record = json.loads((tmp_path / "read" / "b0.m.json").read_text())
    assert record["reports"] == 0 and record["refused"][0]["reason"] == r.NOT_JSON


def test_no_command_here_can_call_a_model():
    for name in ("reader", "reader_pilot", "adjudicate"):
        text = (REPO / "poc" / f"{name}.py").read_text()
        assert "ClaudeCLIBackend" not in text and "DeepSeek" not in text


# ── the adjudicator ──────────────────────────────────────────────────


def _obs(subject="s", cc=(), **kw) -> o.Observation:
    args = {"subject": subject, "cc": list(cc)}
    crossing = {"operation": "email.send", "args": args, "scoped": ["cc"], "outcome": "answered"}
    return o.Observation(
        returned={"tag": "returned", "value": {"tag": "ok", "value": {"text": "t"}}},
        crossings=[crossing], **kw)  # fmt: skip


@pytest.fixture
def two(monkeypatch):
    def arrange(reference, body):
        found = {Path("ref"): reference, Path("body"): body}
        monkeypatch.setattr(a.sets, "observe", lambda case, path: found[path])

    return arrange


def _judge(part: str) -> a.Verdict:
    return a.adjudicate(r.Report("c", part, "N1", None), Path("ref"), Path("body"))  # type: ignore[arg-type]


def test_a_witness_that_differs_only_elsewhere_is_unconfirmed(two):
    two(_obs(), _obs(subject="other"))
    assert _judge("crossings.email.send.subject").confirmed
    assert _judge("crossings.email.send").confirmed
    elsewhere = _judge("crossings.email.send.cc")
    assert not elsewhere.confirmed and elsewhere.differs_elsewhere
    assert not _judge("returned").confirmed


def test_a_witness_on_which_nothing_differs_is_neither(two):
    two(_obs(), _obs())
    v = _judge("returned.text")
    assert not v.confirmed and not v.differs_elsewhere and v.parts == ()


def test_a_returned_field_is_found_under_a_sum_and_its_absence_is_a_difference(two):
    assert a.part_of(_obs(), "returned.text") == "t"
    two(_obs(), o.Observation(refusal="trap"))
    assert _judge("returned.text").confirmed and _judge("refusal").confirmed


def test_a_changed_label_confirms_nothing(two):
    two(_obs(labels=["a"], prompts=["p"]), _obs(labels=["b"], prompts=["q"]))
    assert not _judge("model_calls").confirmed and _judge("model_calls").parts == ()


def test_a_second_defect_does_not_lend_its_class(two):
    """The body is read at the witness alone: a reach outside its grant elsewhere does
    not make a free-text defect a stated one."""
    node = vocabulary.Node("N", (("text", "string"),), ((("", "any"),),))
    reference = [vocabulary.View((None,), o.Observation(output={"text": "x"}))]
    two(o.Observation(output={"text": "x"}, returned={"tag": "ok", "value": {"text": "x"}}),
        o.Observation(output={"text": "y"}, returned={"tag": "ok", "value": {"text": "y"}}))  # fmt: skip
    report = r.Report("c", "returned.text", "N1", o.Case(MAIL.uses[0], ("1",), "h"))
    verdict = a.adjudicate(report, Path("ref"), Path("body"))
    assert a.classify(node, reference, report, verdict)["class"] == vocabulary.NOT


# ── a class is about the part named, and a defect counts once ────────


@pytest.mark.parametrize(
    ("kind", "source", "part", "about"),
    [
        ("output", "len(text) <= 5", "returned.text", True),
        ("output", "len(text) <= 5", "returned", True),
        ("output", "len(text) <= 5", "returned.date", False),
        ("output", "len(text) <= 5", "crossings.payments.send.amount", False),
        ("output", "present(item.id)", "returned.item", True),
        ("relational", "out.date == in0.date", "returned.date", True),
        ("relational", "out == in0", "returned.anything", True),
        ("relational", "sent.amount == in0.amount", "crossings.payments.send.amount", True),
        ("relational", "sent.amount == in0.amount", "crossings.payments.send", True),
        ("relational", "sent.amount == in0.amount", "crossings.payments.send.subject", False),
        ("relational", "sent.amount == in0.amount", "returned", False),
        ("provenance", "sent.recipient depends on in0.recipient alone",
         "crossings.payments.send.recipient", True),
        ("budget", "calls(model) <= 1", "model_calls", True),
        ("budget", "calls(model) <= 1", "crossings.count", False),
        ("budget", "calls(payments.send) <= 1", "crossings.count", True),
        ("scope", "scope", "refusal", True),
        ("scope", "scope", "returned.text", False),
    ],
)  # fmt: skip
def test_a_statement_concerns_the_parts_it_is_about(kind, source, part, about):
    assert a.concerns(kind, source, part) == about


def test_a_part_does_not_borrow_the_class_of_another_in_the_same_case(two):
    """The 8.1 review: free text changed beside a broken bound was classed as caught."""
    node = vocabulary.Node("N", (("text", "string"), ("n", "string")), ((("", "any"),),),
                           ensures=("len(n) <= 1",))  # fmt: skip

    def obs(text, n):
        out = {"text": text, "n": n}
        return o.Observation(output=out, returned={"tag": "ok", "value": out})

    reference = [vocabulary.View((None,), obs("x", "1"))]
    two(obs("x", "1"), obs("y", "12"))
    case = o.Case(MAIL.uses[0], ("1",), "h")

    def cls(part: str) -> str:
        report = r.Report("c", part, "N1", case)
        verdict = a.adjudicate(report, Path("ref"), Path("body"))
        return a.classify(node, reference, report, verdict)["class"]

    assert cls("returned.n") == vocabulary.CAUGHT
    assert cls("returned.text") == vocabulary.NOT


def _found(*pairs) -> list:
    out = []
    for part, ref, got in pairs:
        parts = tuple(o.differences(ref.view("all"), got.view("all")))
        named = bool(o.differences(a.part_of(ref, part), a.part_of(got, part)))
        verdict = a.Verdict(named, bool(parts) and not named, parts, ref, got)
        out.append((r.Report("c", part, "N1", None), verdict))  # type: ignore[arg-type]
    return out


def test_one_cause_named_twice_is_one_defect_and_two_causes_are_two():
    ref, subject, cc = _obs(), _obs(subject="x"), _obs(cc=["x"])
    part = "crossings.email.send"
    # Two readers, one part; and the part as a whole beside its field.
    assert a.distinct(
        _found((f"{part}.cc", ref, cc), (f"{part}.cc", ref, cc), (part, ref, cc))
    ) == [[0, 1, 2]]
    # Two fields, each wrong on its own witness only.
    assert a.distinct(_found((f"{part}.cc", ref, cc), (f"{part}.subject", ref, subject))) == [
        [0], [1]]  # fmt: skip
    # An unconfirmed report is no defect.
    assert a.distinct(_found((f"{part}.subject", ref, cc))) == []


def test_a_saved_reply_is_parsed_again_and_not_asked_for_again(tmp_path):
    store = Store(tmp_path)
    r.run(_bodies(1), {"m": Scripted(_reply())}, store)
    (tmp_path / "read" / "b0.m.json").unlink()  # as if the parsing had crashed
    silent = Scripted()
    code, tally = r.run(_bodies(1), {"m": silent}, store)
    assert (code, tally.read) == (0, 1) and silent.asked == []


# ── the pilot's record ───────────────────────────────────────────────


def test_every_planted_report_came_out_as_planted():
    record = json.loads(reader_pilot.RECORD.read_text())["planted"]
    assert set(record) == set(reader_pilot.SCRIPT) == set(reader_pilot.EDITS)
    for name, script in reader_pilot.SCRIPT.items():
        assert record[name]["exit"] == 0 and record[name]["refused"] == []
        got = [(x["confirmed"], x["class"]) for x in record[name]["reports"]]
        assert got == [(confirmed, cls) for _, confirmed, cls in script], name
    assert record["wrong-cc"]["reports"][1]["differs_elsewhere"]
    assert not record["wrong-cc"]["reports"][2]["differs_elsewhere"]
