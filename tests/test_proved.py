"""Proofs are opt-in, staleness is not; a proved property is still checked (weave 5.3).

`poc/proved.py` holds `make build` to the statements the proof gate last accepted, with
no Lean; the runtime classes a failure of a proved `ensures` on the shipped confined body
as a trusted-base fault, and the effect log records it so.
"""

from __future__ import annotations

import dataclasses
import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from poc import contracts, proved
from poc import statements as S

ROOT = Path(__file__).resolve().parents[1]

COPIED = (
    "Makefile",
    "proofs/overlay.json",
    "proofs/lean/nodes.json",
    "proofs/lean/Statements.lean",
    "proofs/statements.json",
    "proofs/statements.sha256",
    "proofs/accepted.json",
    "graphs/feed-triage.json",
    "graphs/triage-item.json",
    "graphs/customer-support.json",
)


def tree(tmp_path: Path) -> Path:
    for rel in (*COPIED, *proved.sources(ROOT)):
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / rel, tmp_path / rel)
    return tmp_path


def test_the_committed_proofs_are_not_stale():
    assert proved.check_stale() == []


def test_every_proved_node_is_recorded_with_its_theorem():
    accepted = json.loads((ROOT / "proofs/accepted.json").read_text())
    assert accepted == json.loads(json.dumps(proved.record()))
    assert set(accepted["nodes"]) == {
        "SendMoney", "ComposeDigest", "DropSeen", "SummariseItem", "GenerateResponse",
        "ScheduleTransaction", "UpdateScheduledTransaction", "UpdateUserInfo", "Extract",
        "SendReply", "RecordSeen", "FetchFeeds", "HandleLLMError", "NotifyUser",
        "EscalateToHuman", "LimitBatch", "PublishDigest",
    }  # fmt: skip


def test_editing_a_proved_contract_fails_until_the_gate_accepts_again(tmp_path):
    """The task's Verify: a contract edit fails the check; regenerating fails it; re-pinning
    fails it; only the gate's record (written on ACCEPTED) clears it."""
    root = tree(tmp_path)
    graph = root / "graphs/triage-item.json"
    g = json.loads(graph.read_text())
    node = next(n for n in g["nodes"] if n["name"] == "SummariseItem")
    node["ensures"] = ["out.kept == true", "len(out.summary) <= 300"]
    graph.write_text(json.dumps(g))

    first = proved.check_stale(root)
    assert any("Statements.lean is not what" in p for p in first)
    assert any("SummariseItem: its statement changed" in p for p in first)

    for path, text in S.outputs(root).items():  # regenerated
        path.write_text(text)
    second = proved.check_stale(root)
    assert not any("is not what" in p for p in second)
    assert any("SummariseItem: its statement changed" in p for p in second)

    pins = root / "proofs/statements.sha256"  # re-pinned: the same files, hashed again
    pins.write_text("".join(
        f"{hashlib.sha256((root / 'proofs/lean' / name).read_bytes()).hexdigest()}  {name}\n"
        for name in (ln.split(None, 1)[1] for ln in pins.read_text().splitlines())
    ))  # fmt: skip
    third = proved.check_stale(root)
    assert any("SummariseItem: its statement changed" in p for p in third)
    assert any("statements.sha256 changed" in p for p in third)

    # What `make proofs` writes once the gate accepts a redone proof.
    (root / "proofs/accepted.json").write_text(json.dumps(proved.record(root)))
    assert proved.check_stale(root) == []


def test_an_overlay_edit_is_stale_too(tmp_path):
    root = tree(tmp_path)
    o = json.loads((root / "proofs/overlay.json").read_text())
    o["nodes"]["GenerateResponse"]["budget"] = {"LLMClient": 2}
    (root / "proofs/overlay.json").write_text(json.dumps(o))
    assert any("GenerateResponse: its statement changed" in p for p in proved.check_stale(root))


def test_a_missing_record_is_stale(tmp_path):
    root = tree(tmp_path)
    (root / "proofs/accepted.json").unlink()
    assert proved.check_stale(root) == ["proofs/accepted.json is missing: run `make proofs`"]


def test_the_staleness_check_is_stdlib_only():
    """Run without site-packages (`-S`): the check imports nothing installed, so it
    needs no Lean, no Aeneas and no dependency group."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("PYTHON")}
    env["PYTHONPATH"] = f"{ROOT}{os.pathsep}{ROOT / 'scripts'}"
    r = subprocess.run(
        [sys.executable, "-S", "-m", "poc.proved", "check"],
        cwd=ROOT, env=env, capture_output=True, text=True, timeout=120,
    )  # fmt: skip
    assert r.returncode == 0, r.stdout + r.stderr
    leaked = subprocess.run(
        [sys.executable, "-S", "-c",
         "import sys, poc.proved; print(sorted(m for m in sys.modules "
         "if m.split('.')[0] in ('wasmtime', 'anthropic', 'agentdojo', 'pygit2')))"],
        cwd=ROOT, env=env, capture_output=True, text=True, timeout=120,
    )  # fmt: skip
    assert leaked.stdout.strip() == "[]", leaked.stdout + leaked.stderr


def test_proof_of_names_only_proved_ensures_of_the_right_graph():
    assert proved.proof_of("FeedTriage", "ComposeDigest", "len(out.overview) <= 600") == (
        "Proofs.compose_digest_holds"
    )
    assert proved.proof_of("TriageItem", "SummariseItem", "len(out.summary) <= 400") == (
        "Proofs.summarise_item_holds"
    )
    # A requires is the caller's, proved or not.
    assert proved.proof_of("FeedTriage", "ComposeDigest", "len(in1.date) == 10") is None
    # Another graph's node of the same name is not the one proved.
    assert proved.proof_of("SomeOtherGraph", "ComposeDigest", "len(out.overview) <= 600") is None
    # A library node carries no line the runtime evaluates.
    assert (
        proved.proof_of(
            "ArchitectUserTask4", "SendMoney", "each sent.send: it.amount == in0.amount"
        )
        is None
    )


# ── A proved property still checked, and its failure classed ───────────

sandbox = pytest.importorskip("poc.sandbox")


def _tick_graph(confined: bool):
    from poc import serve
    from poc.graph import assemble, load_graph_dict
    from poc.handles import World
    from poc.llm import StubLLM
    from tests.test_poc_feed_sandbox import FEEDS, FIXED

    world = World(web=FEEDS, publishers={"digest": lambda _m: None}, clock=lambda: FIXED)
    world.store("subscriptions").put("feeds", "\n".join(FEEDS) + "\n")
    nodes = serve.CONFINED_NODES["FeedTriage"] if confined else ()
    return assemble(load_graph_dict("feed-triage"), backend=StubLLM(), world=world, sandbox=nodes)


def _planted(real):
    """A stand-in for a fault in the trusted base: the shipped body's output, with an
    overview one code point past the proved bound."""

    def body(*args):
        out = real(*args)
        return dataclasses.replace(out, overview="x" * 601)

    return body


@pytest.mark.skipif(not sandbox.available(), reason="needs wasmtime (the `poc` group)")
def test_a_proved_ensures_failing_on_the_shipped_body_is_a_trusted_base_fault(monkeypatch):
    from poc import runtime
    from poc.effects import run_logged
    from poc.feed_values import Tick

    monkeypatch.setitem(
        runtime._CONFINED, "ComposeDigest", _planted(runtime._CONFINED["ComposeDigest"])
    )
    graph = _tick_graph(confined=True)
    with pytest.raises(contracts.TrustedBaseFault) as caught:
        runtime.execute(graph, Tick())
    assert caught.value.node == "ComposeDigest"
    assert caught.value.proof == "Proofs.compose_digest_holds"
    assert caught.value.blame == contracts.BLAME_TRUSTED_BASE
    # Still a violation: every handler of one sees it, and it was evaluated (D9).
    assert isinstance(caught.value, contracts.ContractViolation)
    assert caught.value.predicate == "len(out.overview) <= 600"

    failure = run_logged(graph, Tick())["failure"]
    assert failure["fault"] == "trusted-base"
    assert failure["node"] == "ComposeDigest"
    assert failure["proof"] == "Proofs.compose_digest_holds"


@pytest.mark.skipif(not sandbox.available(), reason="needs wasmtime (the `poc` group)")
def test_the_same_failure_from_a_body_not_proved_is_the_bodys(monkeypatch):
    """On the host tier, or with a body passed in, the code that ran is not the code
    proved: the failure is an ordinary violation, blamed on the body."""
    from poc import runtime
    from poc.effects import run_logged
    from poc.feed_values import Tick
    from poc.nodes import REGISTRY

    host = _tick_graph(confined=False)
    planted = {"ComposeDigest": _planted(REGISTRY["ComposeDigest"])}
    for graph, impls in ((host, planted),
                         (_tick_graph(confined=True), {"ComposeDigest": _planted(
                             runtime._CONFINED["ComposeDigest"])})):  # fmt: skip
        with pytest.raises(contracts.ContractViolation) as caught:
            runtime.execute(graph, Tick(), impls=impls)
        assert not isinstance(caught.value, contracts.TrustedBaseFault)
        assert caught.value.blame == contracts.BLAME_IMPLEMENTATION
        failure = run_logged(graph, Tick(), impls=impls)["failure"]
        assert "fault" not in failure


def test_a_changed_shipped_body_or_pinned_file_is_stale(tmp_path):
    """The 5.9 adversarial review: a shipped body, a hand-written host file or the Rust
    core edited after the gate accepted leaves the receipt saying "proved" of code
    nobody proved. Each is stale now."""
    for rel in ("poc/sandbox/rust/lib_update_user_info/src/lib.rs",
                "poc/sandbox/rust/lib_common/src/lib.rs",
                "proofs/lean/Hosts.lean", "proofs/cores/src/lib.rs",
                "proofs/lean/lakefile.toml"):  # fmt: skip
        root = tree(tmp_path / rel.replace("/", "_"))
        assert proved.check_stale(root) == []
        (root / rel).write_text((root / rel).read_text() + "\n// edited\n")
        assert any(rel in p and "changed since the gate" in p for p in proved.check_stale(root))


@pytest.mark.skipif(not sandbox.available(), reason="needs wasmtime (the `poc` group)")
def test_a_trusted_base_fault_inside_a_sub_graph_is_classed(monkeypatch):
    """The 5.9 adversarial review checked this in scratch only: SummariseItem runs in
    the per-item TriageItem child, one level down. A summary past its proved bound
    there still reaches the effect log as a trusted-base fault, naming the proof."""
    from poc import runtime
    from poc.effects import run_logged
    from poc.feed_values import Tick

    real = runtime._CONFINED["SummariseItem"]

    def planted(*args):
        return dataclasses.replace(real(*args), summary="x" * 401)

    monkeypatch.setitem(runtime._CONFINED, "SummariseItem", planted)
    graph = _tick_graph(confined=True)
    from poc.serve import CONFINED_NODES

    failure = run_logged(graph, Tick(), sandbox=CONFINED_NODES)["failure"]
    assert failure["fault"] == "trusted-base", failure
    assert failure["node"] == "SummariseItem"
    assert failure["proof"] == "Proofs.summarise_item_holds"


# ── A proved library writer, run from a library graph (the 5.9 conformance review) ──

PAY = "Payments<[any], uncapped>"


def _pay_graph() -> dict:
    """Pay a fixed order through the library's SendMoney, whose statement proves the
    payment's fields equal the order's; the graph states one of them too."""

    def node(name, uses, inputs, output, **extra):
        return {"name": name, "uses": uses, "inputs": inputs, "output": output, **extra}

    return {
        "name": "PayFixed", "parameters": ["TaskRequest", PAY], "capabilities": [PAY],
        "nodes": [
            node("Start", "Start", ["TaskRequest"], "TaskRequest"),
            node("Order", "Compose", ["TaskRequest"], "PaymentOrder",
                 params={"fields": {"recipient": "GB29NWBK60161331926819", "amount": 25,
                                    "subject": "Rent", "date": "2022-04-01"}}),
            node("Pay", "SendMoney", ["PaymentOrder", PAY], "Receipt",
                 ensures=["each sent.send: it.amount == in0.amount"]),
        ],
        "data_edges": [{"from": "Start", "to": "Order"}, {"from": "Order", "to": "Pay"}],
    }  # fmt: skip


def _run_pay(plant: bool, mark: bool):
    from poc.agentdojo.library import bodies
    from poc.bank import MemoryBank
    from poc.graph import assemble
    from poc.handles import World
    from poc.llm import StubLLM

    graph = _pay_graph()
    impls = bodies(graph, ["Pay"])
    real = impls["Pay"]
    assert real.shipped_entry == "SendMoney"
    if plant:
        # A stand-in for a fault in the trusted base: the shipped component, given an
        # order whose amount is not the one the node received.
        def planted(order, handle):
            return real({**order, "amount": order["amount"] / 2}, handle)

        if mark:
            planted.shipped_entry = "SendMoney"
        impls["Pay"] = planted
    world = World(bank=MemoryBank())
    assembled = assemble(graph, backend=StubLLM(), world=world, sandbox=["Pay"])
    from poc.effects import run_logged

    return run_logged(assembled, {"prompt": "x"}, impls=impls)


@pytest.mark.skipif(not sandbox.available(), reason="needs wasmtime (the `poc` group)")
def test_a_proved_library_writers_ensures_failing_is_a_trusted_base_fault():
    assert _run_pay(plant=False, mark=True)["failure"] is None
    failure = _run_pay(plant=True, mark=True)["failure"]
    assert failure["fault"] == "trusted-base", failure
    assert failure["node"] == "Pay" and failure["proof"] == "Proofs.send_money_holds"
    # A body not marked as the shipped component is the body's fault, as always.
    failure = _run_pay(plant=True, mark=False)["failure"]
    assert failure is not None and "fault" not in failure
    # A line the statement does not prove is never classed.
    assert proved.proof_of_library("SendMoney", "each sent.send: it.amount == 25") is None
    assert proved.proof_of_library("NoSuchEntry", "each sent.send: it.amount == in0.amount") is None
