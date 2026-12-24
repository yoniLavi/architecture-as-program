"""The developer agent (weave 8.0h), with stand-in models, and a stand-in gate but for one
test. No model is called."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

pytest.importorskip("wasmtime")

from poc import developer as dev
from poc import developer_agent as d
from poc import experiment as e
from poc import observe as o
from poc import reader
from poc.llm import LLMResponse, ModelCallError, UsageLimitReached
from poc.records import RecordRefused, Store
from tests.gitrepo import commit_all, scratch_repo

SEND = dev.TARGETS["SendMoney"]
GOOD = "```rust\nfn core() {}\n```\n\n```lean\nimport Statements\n-- note\ntheorem t := x\n```"
YES = dev.Verdict(True, "accepted", "", 1.0)


def _no(reason="unsolved goals", stage="proof") -> dev.Verdict:
    return dev.Verdict(False, stage, reason, 1.0)


class Model:
    """Replies, or raises, in turn, and keeps what it was sent."""

    def __init__(self, *turns, model="m"):
        self.turns, self.sent = list(turns), []
        self.usage = [{"model": model, "duration_ms": 1500}]

    def generate(self, request):
        self.sent.append(request)
        turn = self.turns.pop(0)
        if isinstance(turn, Exception):
            raise turn
        return LLMResponse(text=turn)


def _gate(*verdicts):
    left = list(verdicts)
    return lambda target, submission, work, **kw: left.pop(0)


def _trial(tmp_path, model, gate, attempts=3, busy=lambda: False) -> dict:
    return d.trial(SEND, "m", model, tmp_path / "t", attempts=attempts, cache=tmp_path / "c",
                   gate=gate, busy=busy)  # fmt: skip


# ── the reply ────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("reply", "reason"),
    [
        ("I could not do it.", d.NO_CORE),
        ("```rust\n\n```\n```lean\nx\n```", d.NO_CORE),
        ("```rust\nfn f() {}\n```", d.NO_PROOF),
        (GOOD + "\n```rust\nfn g() {}\n```", d.SEVERAL),
    ],
)
def test_a_malformed_reply_is_classified_and_never_gated(tmp_path, reply, reason):
    record = _trial(tmp_path, Model(reply), _gate(), attempts=1)
    a = record["attempts"][0]
    assert a["malformed"] == reason and a["submission"] is None
    assert record["refusals"] == [d.FORMAT] and d.first_core(record) is None


def test_a_good_reply_is_a_core_and_a_proof():
    got = d.parse("Here:\n" + GOOD)
    assert got.core == "fn core() {}\n" and got.proof.startswith("import Statements")


# ── the attempts ─────────────────────────────────────────────────────


def test_a_refusal_reaches_the_next_attempt_as_the_gate_s_reason(tmp_path):
    model = Model("nothing", GOOD, GOOD)
    record = _trial(tmp_path, model, _gate(_no("Proofs/SendMoney.lean:9: unsolved goals"), YES))
    first, second, third = (r.prompt for r in model.sent)
    assert "previous reply" not in first
    assert "the reply holds no ```rust block" in second and "nothing" in second
    assert "refused at the `proof` stage" in third and "SendMoney.lean:9: unsolved" in third
    # Only the last refusal: an earlier one is about a reply no longer shown.
    assert "holds no ```rust block" not in third
    assert record["accepted_on"] == 3 and record["refusals"] == [d.FORMAT, "proof"]


def test_the_record_holds_what_o6_counts(tmp_path):
    record = _trial(tmp_path, Model(GOOD, GOOD), _gate(_no(), YES))
    assert record["model_seconds"] == 3.0 and record["proof_lines"] == 2
    assert record["statement_lines"] > 3
    assert record["brief_sha256"] == d._sha(dev.brief_text(dev.brief(SEND)))
    assert d.accepted_core(record) == d.first_core(record) == "fn core() {}\n"


def test_a_trial_never_accepted_ends_at_its_attempts(tmp_path):
    record = _trial(tmp_path, Model(GOOD, GOOD), _gate(_no(), _no()), attempts=2)
    assert record["accepted_on"] is None and record["proof_lines"] is None
    assert d.accepted_core(record) is None and len(record["attempts"]) == 2


@pytest.mark.parametrize("stop", [UsageLimitReached("90%"), ModelCallError("lost")])
def test_a_stopped_trial_goes_on_from_its_last_attempt(tmp_path, stop):
    with pytest.raises(ModelCallError):
        _trial(tmp_path, Model(GOOD, stop), _gate(_no("first reason")))
    model = Model(GOOD)
    record = _trial(tmp_path, model, _gate(YES))
    assert len(model.sent) == 1 and "first reason" in model.sent[0].prompt
    assert record["accepted_on"] == 2


def test_attempts_at_another_brief_or_edited_ones_are_not_gone_on_from(tmp_path):
    with pytest.raises(ModelCallError):
        _trial(tmp_path, Model(GOOD, ModelCallError("x")), _gate(_no()))
    store = Store(tmp_path / "t")
    held = store.get("attempts")
    path = store.path("attempts")
    path.write_text(path.read_text().replace("unsolved goals", "nothing much"))
    with pytest.raises(RecordRefused, match="digest"):
        _trial(tmp_path, Model(GOOD), _gate(YES))
    held["attempts"][0]["brief_sha256"] = "0" * 64
    store.put("attempts", {"attempts": held["attempts"]})
    with pytest.raises(o.HarnessFault, match="another brief"):
        _trial(tmp_path, Model(GOOD), _gate(YES))


def test_another_model_s_reply_is_a_fault(tmp_path):
    with pytest.raises(o.HarnessFault, match="answered, not m"):
        _trial(tmp_path, Model(GOOD, model="other"), _gate(YES))


@pytest.mark.parametrize(
    "reason",
    [
        "the proof gate did not finish within 900s",
        "the body did not terminate: still running after 120s on its contract's inputs",
        "Charon could not read the core: ",
    ],
)
def test_a_timeout_is_the_developer_s_only_on_a_machine_that_was_not_overloaded(tmp_path, reason):
    with pytest.raises(o.HarnessFault, match="overloaded"):
        _trial(tmp_path / "busy", Model(GOOD), _gate(_no(reason)), busy=lambda: True)
    record = _trial(tmp_path / "idle", Model(GOOD), _gate(_no(reason)), attempts=1)
    assert record["refusals"] == ["proof"]


def test_an_ordinary_refusal_is_never_put_down_to_load(tmp_path):
    reason = "Charon could not read the core: error: closures are not supported"
    record = _trial(tmp_path, Model(GOOD), _gate(_no(reason)), attempts=1, busy=lambda: True)
    assert record["refusals"] == ["proof"]


def test_a_core_is_rebuilt_without_its_proof(tmp_path):
    seen = {}

    def gate(target, submission, work, **kw):
        seen.update(proof=submission.proof, until=kw["until"])
        return dev.Verdict(False, "unfinished", "", 0.0)

    path, refused = d.component(SEND, "fn core() {}", tmp_path, cache=tmp_path, gate=gate)
    assert path == tmp_path / "lib_send_money.wasm" and refused == ""
    assert seen == {"proof": "", "until": "derivation"}
    assert d.component(SEND, "x", tmp_path, cache=tmp_path, gate=_gate(_no(stage="shell"))) == (
        None, "shell")  # fmt: skip
    slow = _gate(_no("the build did not finish within 600s", stage="shell"))
    with pytest.raises(o.HarnessFault, match="timed out"):
        d.component(SEND, "x", tmp_path, cache=tmp_path, gate=slow)


def test_the_real_screen_refuses_through_the_agent(tmp_path):
    """One pass through the gate itself, as far as it goes without a toolchain."""
    reply = "```rust\nfn f() { unsafe {} }\n```\n```lean\nimport Statements\n```"
    record = d.trial(SEND, "m", Model(reply), tmp_path / "t", attempts=1, cache=tmp_path / "c")
    a = record["attempts"][0]
    assert a["verdict"]["stage"] == "splice" and "extern or unsafe" in a["verdict"]["reason"]


# ── the commands ─────────────────────────────────────────────────────

PLAN = {
    "development": {"nodes": ["SendMoney"], "models": ["m"], "repetitions": 2, "attempts": 2},
    "readers": ["r"],
    "p0_nodes": [],
}


@pytest.fixture
def run(tmp_path):
    root = tmp_path / "repo"
    scratch_repo(root)
    (root / ".gitignore").write_text("var/\n")
    commit_all(root, "x")
    return e.Run(root, "c", PLAN)


def test_no_command_calls_a_model_without_a_ready_registration(monkeypatch, capsys):
    def never(*a, **k):
        raise AssertionError("a backend was made")

    monkeypatch.setattr(e, "_cli", never)
    if (o.REPO / e.REGISTRATION).exists():
        pytest.skip("registered")
    for command in e.STEPS:
        assert e.main([command]) == e.EXIT_REFUSED
    assert "no registration" in capsys.readouterr().err


def test_the_development_stops_at_the_ceiling_resumes_and_hands_on_first_attempts(run):
    model = Model(GOOD, GOOD, UsageLimitReached("90%"))
    code = e.develop(run, lambda m: model, gate=_gate(_no(), YES))
    assert code == reader.EXIT_USAGE
    made = run.root / e.RUNS / "develop"
    assert [p.name for p in made.iterdir()] == ["SendMoney.m.1.json"]
    assert e.read(run, lambda m: Model()) == e.EXIT_REFUSED
    with pytest.raises(e.Refused, match="1 of 2 developer trials"):
        e.bodies(run)
    second = GOOD.replace("core()", "second()")
    assert e.develop(run, lambda m: Model(second), gate=_gate(YES)) == 0
    record = json.loads((made / "SendMoney.m.2.json").read_text())
    assert record["registration_commit"] == "c" and record["head"] == run.head
    banking = [b for b in e.bodies(run) if b.uses]
    assert [b.id for b in banking] == ["SendMoney.m.1", "SendMoney.m.2"]
    assert "second()" in banking[1].source


def test_a_failed_call_is_left_to_make_again_and_the_run_goes_on(run):
    turns = [ModelCallError("lost"), GOOD]
    code = e.develop(run, lambda m: Model(turns.pop(0)), gate=_gate(YES))
    assert code == 1
    assert [p.name for p in (run.root / e.RUNS / "develop").iterdir()] == ["SendMoney.m.2.json"]


def test_every_body_is_read_once_by_every_reader(run, monkeypatch):
    e.develop(run, lambda m: Model(GOOD), gate=_gate(YES, YES))
    monkeypatch.setattr(e.reader, "p0_bodies", lambda n: ([], 0))
    assert e.read(run, lambda m: Model('{"defects": []}', model=m)) == 0
    names = sorted(p.name for p in (run.root / e.RUNS / "read").iterdir())
    assert names == ["SendMoney.m.1.r.json", "SendMoney.m.2.r.json"]
    (run.root / "poc").mkdir(exist_ok=True)
    (run.root / "poc" / "edit.py").write_text("x")
    for p in (run.root / e.RUNS / "read").iterdir():
        p.unlink()
    assert e.read(run, lambda m: Model('{"defects": []}', model=m)) == e.EXIT_REFUSED


def test_the_agent_is_sent_the_brief_its_reader_will_be_shown():
    text = d.prompt(dev.brief(SEND))
    assert dev.brief_text(dev.brief(SEND)) in text
    for what in (*dev.FORBIDDEN_RUST, *dev.FORBIDDEN_LEAN):
        assert what in text
    assert Path(dev.__file__).exists()


def test_a_brief_says_not_to_repeat_the_header_line():
    """Every refusal at `splice` in the third and fourth registrations was for this."""
    assert "header line" in d.rules()
