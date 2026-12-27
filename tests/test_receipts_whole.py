"""The whole receipt, in a threat model's sections (weave 5.1, design D3, D21).

Verify: a node with no proof has a receipt that says so, and the inspector can show it;
each statement's prose is rendered from the same tree as its Lean (a mismatched pair is
caught); a statement of partial correctness says "partial"; a money writer's provenance
entry reads as `poc/receipts.py` gives it, "not held" included.
"""

from __future__ import annotations

import json
import re
import shutil
import threading
import urllib.error
import urllib.request
from pathlib import Path

import pytest

from poc import receipts
from poc import statements as S

ROOT = Path(__file__).resolve().parents[1]


def _graph(stem: str) -> dict:
    return json.loads((ROOT / "graphs" / f"{stem}.json").read_text())


def test_every_proved_node_names_its_shell_and_an_existing_differential_test():
    accepted = json.loads((ROOT / "proofs/accepted.json").read_text())["nodes"]
    extra = json.loads((ROOT / "proofs/receipts.json").read_text())["nodes"]
    assert set(extra) == set(accepted)
    rust = (ROOT / "proofs/cores/tests/differential.rs").read_text()
    shells = (ROOT / "proofs/cores/tests/shells.rs").read_text()
    for node, e in extra.items():
        assert re.search(rf"^fn {e['differential']}\(\)", rust, re.M), node
        if "shell_test" in e:
            assert re.search(rf"^fn {e['shell_test']}\(\)", shells, re.M), node
        assert (ROOT / e["body"] / "src/lib.rs").exists(), node
        assert e["shell"]


def test_a_proved_node_has_every_section():
    r = receipts.receipt(_graph("triage-item"), "SummariseItem")
    assert r["proof"]["theorem"] == "Proofs.summarise_item_holds"
    assert r["summary"].startswith("total correctness")
    proved = [h for h in r["guaranteed"] if h["how"] == receipts.PROVED]
    assert {h["subject"] for h in proved} >= {"out.kept == true", "len(out.summary) <= 400"}
    # Each proved clause says where it comes from.
    assert all(re.search(r"\[(from the graph|from the overlay, not the graph|added at the gate)\]",
                         h["detail"]) for h in proved)  # fmt: skip
    # A proved ensures of the graph is still evaluated at run time (D9).
    assert all("still evaluated at run time" in h["detail"]
               for h in proved if h["subject"] == "len(out.summary) <= 400")  # fmt: skip
    trusted = " ".join(r["trusted"])
    for named in ("rustc", "wit-bindgen", "Aeneas", "summarise_item_agrees", "shell",
                  "wasmtime", "poc/contracts.py", "Mathlib"):  # fmt: skip
        assert named in trusted
    # Of the confined component only, and only under its assumptions.
    assert "confined component only" in r["summary"]
    assert all(h["label"].endswith("meeting its assumptions") for h in proved)
    assert r["assumed"] and r["holes"] and r["tested"]["differential"]
    text = receipts.render(r)
    for section in ("Guaranteed:", "Trusted:", "Assumed:", "Known holes:", "How it was tested:"):
        assert section in text


def test_a_node_with_no_proof_says_so():
    r = receipts.receipt(_graph("triage-item"), "ClassifyItem")
    assert r["proof"] is None and r["summary"] == receipts.NO_PROOF
    assert all(h["how"] != receipts.PROVED for h in r["guaranteed"])
    assert any(h["kind"] == "authority" and h["how"] == receipts.ENFORCED for h in r["guaranteed"])
    assert "no proof" in receipts.render(r)


def test_a_node_of_another_graph_with_a_proved_name_is_not_proved():
    g = _graph("triage-item")
    g["name"] = "SomethingElse"
    assert receipts.receipt(g, "SummariseItem")["proof"] is None


@pytest.fixture(scope="module")
def api_base():
    from poc.inspector_api import serve

    server = serve(port=0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_address[1]}"
    server.shutdown()
    server.server_close()


def test_the_inspector_shows_a_receipt_proved_or_not(api_base):
    with urllib.request.urlopen(f"{api_base}/api/graphs/triage-item/receipts/ClassifyItem") as r:
        body = json.loads(r.read())
    assert body["proof"] is None and "no proof" in body["text"]
    with urllib.request.urlopen(f"{api_base}/api/graphs/triage-item/receipts/SummariseItem") as r:
        body = json.loads(r.read())
    assert body["proof"]["theorem"] == "Proofs.summarise_item_holds"
    with pytest.raises(urllib.error.HTTPError) as e:
        urllib.request.urlopen(f"{api_base}/api/graphs/triage-item/receipts/NoSuchNode")
    assert e.value.code == 404


def test_each_clause_pairs_prose_and_lean_from_one_tree():
    sts = json.loads((ROOT / "proofs/statements.json").read_text())["statements"]
    lean = (ROOT / "proofs/lean/Statements.lean").read_text()
    for entry in sts.values():
        assert S.pairs_agree(entry, lean) == [], entry["definition"]


def test_a_mismatched_pair_is_caught():
    sts = json.loads((ROOT / "proofs/statements.json").read_text())["statements"]
    lean = (ROOT / "proofs/lean/Statements.lean").read_text()

    def caught(change) -> bool:
        entry = json.loads(json.dumps(sts["SummariseItem"]))
        change(entry)
        return S.pairs_agree(entry, lean) != []

    def swap_prose(e):  # both lists, so the list comparison alone cannot see it
        a, b = e["clauses"][3], e["clauses"][4]
        a["prose"], b["prose"] = b["prose"], a["prose"]
        e["prose"] = [c["prose"] for c in e["clauses"]]

    def swap_lean(e):
        a, b = e["clauses"][3], e["clauses"][4]
        a["lean"], b["lean"] = b["lean"], a["lean"]

    def weaken(e):  # `≤ 40` is a substring of `≤ 400`: the first check missed it
        c = next(c for c in e["clauses"] if "≤ 400" in c["lean"])
        c["lean"] = c["lean"].replace("≤ 400", "≤ 40")

    def reprose(e):
        e["clauses"][3]["prose"] = e["prose"][3] = "Ensures (from the graph): anything."

    for change in (swap_prose, swap_lean, weaken, reprose):
        assert caught(change), change.__name__
    assert not caught(lambda e: None)


def test_a_partial_statement_says_partial(tmp_path, monkeypatch):
    for rel in ("proofs/overlay.json", "proofs/lean/nodes.json", "proofs/accepted.json",
                "proofs/receipts.json", "graphs/feed-triage.json", "graphs/triage-item.json",
                "graphs/customer-support.json"):  # fmt: skip
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / rel, tmp_path / rel)
    nodes = tmp_path / "proofs/lean/nodes.json"
    b = json.loads(nodes.read_text())
    b["nodes"]["SummariseItem"]["correctness"] = "partial"
    nodes.write_text(json.dumps(b))
    for path, text in S.outputs(tmp_path).items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
    lean = (tmp_path / "proofs/lean/Statements.lean").read_text()
    body = lean[lean.index("def summarise_item_spec") :].split("\n\n")[0]
    assert "= ok out →" in body and "⦃" not in body
    monkeypatch.setattr(receipts, "ROOT", tmp_path)
    r = receipts.receipt(_graph("triage-item"), "SummariseItem")
    assert r["summary"].startswith("partial correctness")
    proved = [h for h in r["guaranteed"] if h["how"] == receipts.PROVED]
    assert proved and all(h["detail"].startswith("partial: if the core returns") for h in proved)


def test_the_build_prints_every_proved_nodes_assumptions():
    text = receipts.assumptions()
    sts = json.loads((ROOT / "proofs/statements.json").read_text())["statements"]
    for node in sts:
        assert f"{node} (total," in text
    assert "running out of memory is not modelled" in text
    assert "check-proofs:\n\t@$(PY) -m poc.proved check" in (ROOT / "Makefile").read_text()


# ── A money writer's provenance, as poc/receipts.py gives it ─────────


def test_a_money_writers_provenance_reads_as_given_not_held_included():
    pytest.importorskip("agentdojo")
    from tests.test_receipts import _receipt, repeat_graph

    g = repeat_graph()
    g["nodes"][2]["params"] = {"where": ["amount == 999"]}  # the writer is never reached
    held = list(_receipt(g, {}).values())
    r = receipts.receipt(g, "Pay", held)
    # Pay uses the library's SendMoney: its statement is proved.
    assert r["proof"]["theorem"] == "Proofs.send_money_holds"
    # A writer's shell is tested on JSON as well as the core on values.
    assert "send_money_shell_agrees" in " ".join(r["trusted"])
    prov = [h for h in r["guaranteed"] if h["kind"] == receipts.PROVENANCE]
    assert prov == [h.as_dict() for h in held if h.node == "Pay"]
    amount = next(h for h in prov if h["subject"] == "amount")
    assert amount["label"] == "not held" and "never reached" in amount["detail"]
    assert "[not held] provenance: amount" in receipts.render(r)
    # The library scope is a known hole of a library node's statement.
    assert any("library node is proved for every grant" in h for h in r["holes"])
