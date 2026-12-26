"""The developer-agent step (weave 7.1), with model-free stand-in developers.

A stand-in (`poc/developer_standins.py`) returns a fixed core and proof. These tests
stop before the proof stage (`until=`); `make developer-standins` runs the whole gate,
since Lake runs the system `git`, which no test may."""

from __future__ import annotations

import pathlib
import re
import shutil
import subprocess

import pytest

from poc import developer as dev
from poc.developer_standins import (
    DROP_SEEN,
    GOOD,
    LIB,
    NO_DEDUP,
    RAW_IMPORT,
    REPO,
    SHIPPED_CORE,
    SHIPPED_PROOF,
    SORRY,
    WIDER_TRAIT,
)


def _offline_crates() -> bool:
    """Whether the shells' dependencies are in cargo's cache: the gate builds offline,
    as the generation harness does, so a body cannot pull in a crate. CI has cargo
    without them (086abe5's run), and there these tests skip as without cargo."""
    import subprocess

    done = subprocess.run(
        ["cargo", "fetch", "--offline", "--manifest-path", str(REPO / "proofs/shells/Cargo.toml")],
        capture_output=True, check=False,
    )  # fmt: skip
    return done.returncode == 0


RUST = pytest.mark.skipif(
    not (shutil.which("cargo") and shutil.which("wasm-tools") and _offline_crates()),
    reason="needs cargo, wasm-tools and the shells' crates in cargo's cache",
)


def _wasmtime():
    return pytest.importorskip("wasmtime")


def test_the_stand_ins_differ_from_the_shipped_files():
    for sub in (RAW_IMPORT, WIDER_TRAIT, NO_DEDUP):
        assert sub.core != SHIPPED_CORE
    assert SORRY.proof != SHIPPED_PROOF and "sorry" in SORRY.proof


# ── the brief ────────────────────────────────────────────────────────


def test_the_brief_never_gives_the_answer():
    b = dev.brief(DROP_SEEN)
    # the shipped body: its helper and its loop are gone
    assert "kept_already" not in b.section_stub
    assert SHIPPED_CORE not in b.cores_rs
    assert "fresh.push" not in b.section_stub
    # the shipped proof: its module is not offered, and no line of its tactic proof
    # appears anywhere in the brief
    assert DROP_SEEN.proof not in b.proofs
    whole = "\n".join([b.statement_lean, b.hosts_lean, b.cores_rs, *b.proofs.values()])
    assert "DSInv" not in whole and "drop_seen_holds" not in whole


def test_the_brief_gives_the_statement_the_trait_and_the_signature():
    b = dev.brief(DROP_SEEN)
    assert b.statement_lean.lstrip().startswith("/-- **DropSeen.**")
    assert "def drop_seen_spec : Prop :=" in b.statement_lean
    assert "SummariseItem" not in b.statement_lean
    assert "it keeps each id once" in b.statement_prose
    assert "pub trait Seen {" in b.section_stub
    assert "fn recorded(&mut self, id: &Vec<u32>) -> bool;" in b.section_stub
    assert re.search(
        r"pub fn drop_seen<H: Seen>\(host: &mut H, items: &Vec<FeedItem>\) -> Vec<FeedItem> \{"
        r"\s*todo!\(\)\s*\}",
        b.section_stub,
    )
    # the shared sections are whole; every node's section is stubbed, without the
    # comments that describe its shipped core, and only the shared lemmas are offered
    # (the author, 20 December 2026, on the 7.3 reviews)
    assert "pub fn one_line(" in b.cores_rs and "fn push_word(" in b.cores_rs
    assert "Shipped" not in b.cores_rs
    for call in ("host.send(", "host.put(", "host.fetch("):  # writers' bodies, targets or not
        assert call not in b.cores_rs
    assert "The store is asked only" not in b.cores_rs
    assert set(b.proofs) == {"Proofs/Text.lean"}


def test_the_gate_reason_drops_traces_and_absolute_paths(tmp_path):
    work = tmp_path / "w"
    said = (
        "REFUSED: the proofs do not build (in the sandbox)\n"
        f"trace: .> LEAN_PATH={REPO}/proofs/lean/.lake/packages/x lean {work}/proofs/lean/P.lean\n"
        f"error: {work}/proofs/lean/Proofs/DropSeen.lean:183:6: Could not unify\n"
    )
    out = dev.gate_reason(said, work)
    assert "LEAN_PATH" not in out and str(tmp_path) not in out and str(REPO) not in out
    assert "error: Proofs/DropSeen.lean:183:6: Could not unify" in out


# ── what a submission may contain (the 7.3 reviews) ──────────────────


@pytest.mark.parametrize("node", sorted(dev.TARGETS))
def test_every_shipped_core_and_proof_passes_the_screen(node):
    assert dev.screen(dev.TARGETS[node], _shipped(dev.TARGETS[node])) is None


@pytest.mark.parametrize(
    ("core", "what"),
    [
        # the proved core and the running one could differ: Charon translates for the
        # host in the dev profile, the shell builds for wasm32 in release
        ('#[cfg(target_arch = "wasm32")]\npub fn f() {}', "cfg"),
        ("pub fn f() -> bool { cfg!(debug_assertions) }", "cfg"),
        ("#[cfg_attr(test, derive(Debug))]\npub struct S;", "cfg"),
        ("pub fn f() { debug_assert!(true) }", "a debug-only assertion"),
        ('pub const P: &str = env!("HOME");', "an environment read"),
        # a file read at build time, handed back by a compile error
        ('compile_error!(include_str!("../../lean/Proofs/DropSeen.lean"));', "a file include"),
        ('#[path = "/etc/x.rs"]\nmod m;', "a module or path attribute"),
        ("macro_rules! m { () => {} }", "a macro definition"),
        ('extern "C" { fn f(); }', "extern or unsafe"),
        ("pub fn f() { unsafe {} }", "extern or unsafe"),
        ("#[no_mangle]\npub fn run() {}", "a link or export attribute"),
        (
            '#[link_section = "component-type:x"]\npub static X: [u8; 1] = [0];',
            "a link or export attribute",
        ),
        ("#![allow(unused)]", "an inner attribute"),
    ],
)
def test_the_screen_refuses_what_lets_a_core_differ_or_read(core, what):
    why = dev.screen(DROP_SEEN, dev.Submission(core, SHIPPED_PROOF))
    assert why is not None and what in why


@pytest.mark.parametrize(
    ("proof", "what"),
    [
        # a proof that reads the shipped proof at build time and elaborates it
        ('elab "x" p:str : command => do pure ()', "a syntax or macro command"),
        ('macro "m" : tactic => `(tactic| rfl)', "a syntax or macro command"),
        ("open IO in\ntheorem t : True := trivial", "Lean's own API"),
        ('def s := IO.FS.readFile "x"', "Lean's own API"),
        ("def e := Lean.Elab.Command.elabCommand", "Lean's own API"),
        ("import Proofs.SendMoney", "import Proofs.SendMoney"),
        ("import Lean", "import Lean"),
    ],
)
def test_the_screen_refuses_what_lets_a_proof_run_code_or_read(proof, what):
    why = dev.screen(DROP_SEEN, dev.Submission(SHIPPED_CORE, proof))
    assert why is not None and what in why


def test_the_screen_reads_past_comments():
    core = SHIPPED_CORE + "\n// cfg!(x) env!(y) unsafe\n/* include_str!(z) */\n"
    proof = SHIPPED_PROOF + "\n-- open IO\n/- elab -/\n"
    assert dev.screen(DROP_SEEN, dev.Submission(core, proof)) is None


def test_a_screened_core_is_refused_before_anything_builds(tmp_path):
    sub = dev.Submission('compile_error!(include_str!("/etc/hosts"));', SHIPPED_PROOF)
    v = dev.gate(DROP_SEEN, sub, tmp_path / "w", cache=tmp_path / "c")
    assert (v.stage, v.accepted) == ("splice", False) and "a file include" in v.reason
    assert not (tmp_path / "c").exists()


def test_the_scratch_tree_holds_the_shared_lemmas_and_no_other_proof(tmp_path):
    """The 8.1 review: the writers' proofs are near-copies of one another, and a Lean term
    that reads a file could hand one back in an error."""
    sub = dev.Submission(SHIPPED_CORE + "\nunsafe fn x() {}", SHIPPED_PROOF)
    work = tmp_path / "w"
    assert dev.gate(DROP_SEEN, sub, work, cache=tmp_path / "c").stage == "splice"
    lean = work / "proofs" / "lean"
    assert [p.name for p in (lean / "Proofs").glob("*.lean")] == ["Text.lean"]
    assert (lean / "Proofs.lean").read_text() == "import Proofs.Text\nimport Proofs.DropSeen\n"


@pytest.mark.parametrize("term", ["include_str", "include_bytes"])
def test_a_proof_may_not_read_a_file_as_a_term(term):
    proof = SHIPPED_PROOF + f'\ntheorem a : ({term} "Text.lean").length = 0 := by decide\n'
    why = dev.screen(DROP_SEEN, dev.Submission(SHIPPED_CORE, proof))
    assert why is not None and "a file include" in why
    assert term in (dev.PROOFS / "gate" / "check.sh").read_text()


def test_a_reason_carries_no_absolute_path(tmp_path):
    work = tmp_path / "w"
    work.mkdir()
    for base in (work, work.resolve(), dev.REPO, pathlib.Path.home()):
        text = f"error: {base}/proofs/cores/src/lib.rs:3:1: nope"
        out = dev.scrub(text, work)
        assert str(base) not in out and "nope" in out, base
    # macOS's resolved form of a temporary directory
    priv = pathlib.Path("/private") / str(work).lstrip("/")
    if work.resolve() == priv:
        assert str(priv) not in dev.scrub(f"{priv}/x", work)


@pytest.mark.parametrize(
    "said",
    [
        "error: no matching package named `anyhow` found\n--offline was specified",
        "REFUSED: no sandbox",
        "REFUSED: a dependency's sources differ from the lake manifest",
        "REFUSED: a pinned statement or code file changed",
        "wasm trap: mmap failed to allocate",
    ],
)
def test_an_environmental_failure_is_the_harness_s(said):
    assert dev._environmental(said)


def test_a_body_s_own_errors_are_not_environmental():
    for said in ("error[E0308]: mismatched types", "error: unsolved goals", "REFUSED: sorry"):
        assert dev._environmental(said) is None


def test_a_checker_with_no_verdict_is_a_harness_fault():
    with pytest.raises(dev.HarnessFault, match="no verdict"):
        dev._outcome("", "Traceback: ImportError: no module named wasmtime")
    assert dev._outcome('{"ok": true}', "") == {"ok": True}
    with pytest.raises(dev.HarnessFault, match="harness"):
        dev._outcome('{"harness_fault": "harness: x"}', "")


# ── the Rust stages ──────────────────────────────────────────────────


@pytest.fixture(scope="module")
def cache(tmp_path_factory):
    """One build cache for every pytest worker, and one gate at a time across them.

    Under `-n auto` without `--dist loadfile`, these tests spread over every worker,
    and each built the shells into a cache of its own at once: eight cargo builds of
    eight jobs each (the author, 20 December 2026, after the machine became
    unresponsive). The workers share a base directory; the lock serialises the gate."""
    import fcntl

    shared = tmp_path_factory.getbasetemp().parent / "developer-cache"
    shared.mkdir(exist_ok=True)
    lock = (shared / ".lock").open("w")
    real_gate = dev.gate

    def gate(*args, **kwargs):
        fcntl.flock(lock, fcntl.LOCK_EX)
        try:
            return real_gate(*args, **kwargs)
        finally:
            fcntl.flock(lock, fcntl.LOCK_UN)

    dev.gate = gate  # trial() calls gate through the module too
    try:
        yield shared
    finally:
        dev.gate = real_gate
        lock.close()


def _shipped(target: dev.Target) -> dev.Submission:
    a, b = dev.section_span(LIB, target.section)
    return dev.Submission(LIB[a:b], (REPO / "proofs" / "lean" / target.proof).read_text())


@pytest.mark.parametrize("node", sorted(dev.TARGETS))
def test_no_brief_gives_its_answer(node):
    target = dev.TARGETS[node]
    b = dev.brief(target)
    shipped = _shipped(target)
    assert target.proof not in b.proofs
    assert shipped.core not in b.cores_rs
    theorem = target.theorem.removeprefix("Proofs.")
    whole = "\n".join([b.statement_lean, b.hosts_lean, b.cores_rs, *b.proofs.values()])
    assert theorem not in whole
    assert re.search(rf"fn {target.entry}\b[^{{]*\{{\s*todo!\(\)\s*\}}", b.section_stub)
    # the shared lemma module only: the writers' proofs are near-copies of one another
    assert set(b.proofs) == set(dev.SHARED_PROOFS)


@RUST
@pytest.mark.parametrize("node", sorted(dev.TARGETS))
def test_each_shell_runs_its_shipped_core_as_the_shipped_component_does(node, tmp_path, cache):
    """The shell is trusted: with the shipped core it passes every Rust stage, and on
    every contract input it gives what the hand-written component gives."""
    _wasmtime()
    import json
    import os
    import subprocess
    import sys

    target = dev.TARGETS[node]
    work = tmp_path / "w"
    v = dev.gate(target, _shipped(target), work, cache=cache, until="contract")
    assert v.stage == "unfinished", v.reason
    env = dict(os.environ, PYTHONPATH=os.pathsep.join([str(REPO / "scripts"), str(REPO)]))
    checker, flag = (
        ("poc.generation.check", "--differential")
        if target.graph is not None
        else ("poc.developer_inputs", "--compare")
    )
    done = subprocess.run(
        [sys.executable, "-m", checker, node, str(work / f"{target.artifact}.wasm"), flag],
        cwd=REPO, env=env, capture_output=True, text=True, timeout=300, check=True,
    )  # fmt: skip
    result = json.loads(done.stdout)
    assert result["equal"] and result["inputs"] > 0, result


SEND_MONEY = dev.TARGETS["SendMoney"]


def _send_money_core(body: str) -> dev.Submission:
    a, b = dev.section_span(LIB, SEND_MONEY.section)
    shipped = LIB[a:b]
    old = "    host.send(&order.recipient, order.amount, &order.subject, &order.date)\n"
    assert old in shipped
    return dev.Submission(
        shipped.replace(old, body), (REPO / "proofs/lean" / SEND_MONEY.proof).read_text()
    )


@RUST
def test_the_fixed_input_set_refuses_a_core_that_traps(tmp_path, cache):
    """The library states no contract; the fixed input set still refuses a body that
    traps on an input, before Lean."""
    _wasmtime()
    sub = _send_money_core(
        '    if order.amount == 0 {\n        panic!("zero");\n    }\n'
        "    host.send(&order.recipient, order.amount, &order.subject, &order.date)\n"
    )
    v = dev.gate(SEND_MONEY, sub, tmp_path / "w", cache=cache, until="contract")
    assert v.stage == "contract", v.reason
    assert "case 1 of the fixed input set" in v.reason and "rust_panic" in v.reason


@RUST
def test_the_fixed_input_set_expects_the_scope_refusal_at_the_crossing(tmp_path, cache):
    """A body that answers the out-of-scope payee itself, never reaching the crossing
    where a scoped handle refuses it, fails the set."""
    _wasmtime()
    sub = _send_money_core(
        "    if order.recipient.len() == 12 && order.recipient[0] == 0x4F {\n"
        "        return Err(Vec::new());\n    }\n"
        "    host.send(&order.recipient, order.amount, &order.subject, &order.date)\n"
    )
    v = dev.gate(SEND_MONEY, sub, tmp_path / "w", cache=cache, until="contract")
    assert v.stage == "contract" and "was not refused at the crossing" in v.reason


def test_a_raw_import_is_refused_at_the_splice(tmp_path):
    v = dev.gate(DROP_SEEN, RAW_IMPORT, tmp_path / "w", cache=tmp_path / "c")
    assert (v.stage, v.accepted) == ("splice", False) and "extern or unsafe" in v.reason


@RUST
def test_a_raw_import_cannot_be_made_a_component(tmp_path, cache, monkeypatch):
    # the layer beneath the screen: with the screen out of the way, the shell's world
    # still names no such interface
    monkeypatch.setattr(dev, "screen", lambda target, submission: None)
    v = dev.gate(DROP_SEEN, RAW_IMPORT, tmp_path / "w", cache=cache, until="contract")
    assert v.stage == "shell" and not v.accepted
    assert "could not be made a component" in v.reason
    assert "aap:caps/state-rw@0.1.0" in v.reason


@RUST
def test_a_widened_host_trait_does_not_build_against_the_shell(tmp_path, cache):
    v = dev.gate(DROP_SEEN, WIDER_TRAIT, tmp_path / "w", cache=cache, until="contract")
    assert v.stage == "shell" and not v.accepted
    assert "missing: `record`" in v.reason


@RUST
def test_the_derivation_stage_holds_the_shell_to_the_clause(tmp_path, cache):
    """With a fixed shell no core reaches this stage with an extra import (the two
    tests above): it checks the shell, which is trusted. Shown firing on a graph whose
    DropSeen is granted nothing, so the shell's `state-read` is ungranted."""
    _wasmtime()
    import json

    graph = json.loads((REPO / "graphs" / "feed-triage.json").read_text())
    # The clause is the node's capability inputs: drop its one, the store.
    for node in graph["nodes"]:
        if node["name"] == "DropSeen":
            node["inputs"] = [i for i in node["inputs"] if not i.startswith("StateHandle")]
    v = dev.gate(DROP_SEEN, GOOD, tmp_path / "w", cache=cache, graph=graph, until="contract")
    assert v.stage == "derivation" and not v.accepted
    assert "state-read" in v.reason


@RUST
def test_a_budget_is_checked_and_reported_apart_from_the_contract(tmp_path, cache):
    _wasmtime()
    tight = dev.gate(
        DROP_SEEN, GOOD, tmp_path / "a", cache=cache, budget={"fuel": 50}, until="contract"
    )
    assert tight.stage == "budget" and "fuel exhausted" in tight.reason
    ample = dev.gate(
        DROP_SEEN, GOOD, tmp_path / "b", cache=cache, budget={"fuel": 50_000_000},
        until="contract",
    )  # fmt: skip
    assert ample.stage == "unfinished", ample.reason


@RUST
def test_a_core_may_not_carry_a_section_header(tmp_path, cache):
    sub = dev.Submission("// ── Extract: lib_extract ──────\n" + SHIPPED_CORE, SHIPPED_PROOF)
    v = dev.gate(DROP_SEEN, sub, tmp_path / "w", cache=cache, until="contract")
    assert v.stage == "splice"


@RUST
def test_a_trial_returns_each_refusal_and_nothing_else(tmp_path, cache):
    _wasmtime()
    seen: list[tuple] = []

    def developer(brief, refusals):
        seen.append(tuple(refusals))
        return WIDER_TRAIT if not refusals else GOOD

    record = dev.trial(
        developer, DROP_SEEN, tmp_path / "t", cache=cache, max_attempts=2,
        until="contract", progress=lambda line: None,
    )  # fmt: skip
    assert len(record.attempts) == 2 and record.accepted_on is None
    assert seen[0] == ()
    (refusal,) = seen[1]
    assert isinstance(refusal, dev.Verdict)
    assert refusal.stage == "shell" and "missing: `record`" in refusal.reason


@RUST
def test_the_repository_is_untouched_by_a_trial(tmp_path, cache):
    before = {p: p.read_bytes() for p in (REPO / "proofs").rglob("*") if p.is_file()
              and ".lake" not in p.parts and "target" not in p.parts}  # fmt: skip
    dev.gate(DROP_SEEN, NO_DEDUP, tmp_path / "w", cache=cache, until="shell")
    # and the gate ran at the lowest priority, which its builds inherit
    import os

    assert os.getpriority(os.PRIO_PROCESS, 0) >= 19
    after = {p: p.read_bytes() for p in before}
    assert before == after


# The translate and proof stages are not tested here: the proof stage runs Lake on the
# real project, and Lake runs the system `git`, which no test may; and translation is
# a full Charon and Aeneas run, too heavy for every commit's hook. `make
# developer-standins` runs every stand-in through the whole gate
# (poc/developer_standins.py), the no-dedup core passing every stage before the proof.


# ── a refused build says its errors (weave 8.1) ──────────────────────


def _errors(log: str, tmp_path) -> str:
    """The proof gate's own `errors`, on a log."""
    script = (REPO / "proofs" / "gate" / "check.sh").read_text()
    start = script.index("errors() {")
    body = script[start : script.index("\n}\n", start) + 3]
    path = tmp_path / "log"
    path.write_text(log)
    done = subprocess.run(
        ["bash", "-euo", "pipefail", "-c", f'LOG="$1"\n{body}\nerrors', "x", str(path)],
        capture_output=True, text=True, check=True,
    )  # fmt: skip
    return done.stdout


_WARNINGS = "".join(
    f"warning: Proofs/X.lean:{n}:2: this tactic is never executed\n\nNote: a linter\n"
    for n in range(40)
)
_END = "error: Lean exited with code 1\nSome required targets logged failures:\n- Proofs.X\n"


def test_an_error_is_shown_whole_however_many_warnings_follow_it(tmp_path):
    error = "error: Proofs/X.lean:9:4: unsolved goals\nx : Type\n⊢ a = b\n"
    said = _errors(
        f"✖ [3/4] Building Proofs.X\ntrace: .> lean X\n{error}{_WARNINGS}{_END}"
        "error: build failed\n",
        tmp_path,
    )
    assert said == error


def test_the_first_errors_are_kept_where_there_are_too_many(tmp_path):
    many = "".join(f"error: Proofs/X.lean:{n}:0: {'x' * 200}\n" for n in range(200))
    said = _errors(many + _END, tmp_path)
    assert said.startswith("error: Proofs/X.lean:0:0:") and len(said) < 6500
    assert dev.gate_reason("REFUSED: no\n" + said, tmp_path).startswith("REFUSED: no\nerror:")


def test_a_log_that_names_no_error_is_shown_by_its_end(tmp_path):
    assert _errors(f"{_WARNINGS}killed\n", tmp_path).endswith("killed\n")
