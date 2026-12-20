"""The developer-agent step (weave 7.1), with model-free stand-in developers.

A stand-in (`poc/developer_standins.py`) returns a fixed core and proof. These tests
stop before the proof stage (`until=`); `make developer-standins` runs the whole gate,
since Lake runs the system `git`, which no test may."""

from __future__ import annotations

import re
import shutil

import pytest

from poc import developer as dev
from poc.developer_standins import (
    _A,
    _B,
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
    # the rest of the crate is whole: another node's core is there to read
    assert LIB[:_A] in b.cores_rs and LIB[_B:] in b.cores_rs
    assert {"Proofs/Text.lean", "Proofs/UpdateUserInfo.lean"} <= set(b.proofs)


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
    # a shared lemma module is offered; another node's proof module is too
    assert "Proofs/Text.lean" in b.proofs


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


@RUST
def test_a_raw_import_cannot_be_made_a_component(tmp_path, cache):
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

    assert os.nice(0) == 19
    after = {p: p.read_bytes() for p in before}
    assert before == after


# The translate and proof stages are not tested here: the proof stage runs Lake on the
# real project, and Lake runs the system `git`, which no test may; and translation is
# a full Charon and Aeneas run, too heavy for every commit's hook. `make
# developer-standins` runs every stand-in through the whole gate
# (poc/developer_standins.py), the no-dedup core passing every stage before the proof.
