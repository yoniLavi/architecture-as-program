"""Proved nodes' statements, generated from the graph (weave P1.2, design D20, D21).

Model-free and Lean-free: the generator, its fail-closed refusals, and one test per
entry of `statements.MISLEADING`. That a generated statement equals its independent
reference is checked in Lean (`proofs/lean/Agree.lean`, by `make proofs`), not here.
"""

from __future__ import annotations

import hashlib
import json
import re
import shutil
import struct
from pathlib import Path

import pytest

from poc import contracts
from poc import statements as S

ROOT = Path(__file__).resolve().parents[1]


def tree(tmp_path: Path) -> Path:
    """A scratch copy of what generation reads: the overlay, the binding, the graph."""
    for rel in ("proofs/overlay.json", "proofs/lean/nodes.json", "graphs/feed-triage.json",
                "graphs/triage-item.json", "graphs/customer-support.json"):  # fmt: skip
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / rel, tmp_path / rel)
    return tmp_path


def edit(path: Path, change) -> None:
    data = json.loads(path.read_text())
    change(data)
    path.write_text(json.dumps(data, ensure_ascii=False))


def compose_digest(root: Path) -> dict:
    out = S.outputs(root)
    return json.loads(out[root / "proofs" / "statements.json"])["statements"]["ComposeDigest"]


def lean_of(root: Path) -> str:
    return S.outputs(root)[root / "proofs" / "lean" / "Statements.lean"]


def test_the_committed_statements_are_current():
    """What `make proofs` checks first: the committed Lean and JSON are what the graph,
    the overlay and the binding generate now."""
    assert S.main(["check"]) == 0


def test_a_contract_edit_changes_the_statement_its_prose_and_its_hash(tmp_path):
    root = tree(tmp_path)
    before = compose_digest(root)

    def tighten(g):
        node = next(n for n in g["nodes"] if n["name"] == "ComposeDigest")
        node["ensures"] = ["len(date) == 10", "len(overview) <= 500"]

    edit(root / "graphs/feed-triage.json", tighten)
    after = compose_digest(root)
    assert after["sha256"] != before["sha256"]
    assert "out.1.overview.val.length ≤ 500" in lean_of(root)
    assert any("at most 500 code points" in p for p in after["prose"])
    assert not any("at most 600 code points" in p for p in after["prose"])


def test_an_overlay_edit_changes_the_statement_as_a_graph_edit_does(tmp_path):
    root = tree(tmp_path)
    before = compose_digest(root)
    edit(root / "proofs/overlay.json",
         lambda o: o["nodes"]["ComposeDigest"].update(budget={"LLMClient": 2}))  # fmt: skip
    after = compose_digest(root)
    assert after["sha256"] != before["sha256"]
    assert "out.2.2.length ≤ 2" in lean_of(root)
    assert any("at most 2 times" in p for p in after["prose"])


def test_a_stale_statement_is_reported(tmp_path):
    """`check` names the generated file that no longer matches (5.3 builds on this)."""
    root = tree(tmp_path)
    for path, text in S.outputs(root).items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
    edit(root / "proofs/overlay.json",
         lambda o: o["nodes"]["ComposeDigest"].update(budget={"LLMClient": 3}))  # fmt: skip
    assert S.main(["check"], root=root) == 1


def test_every_clause_has_one_prose_line_from_the_same_tree():
    overlay, binding = S.load()
    for st in S.generate_all(overlay, binding):
        prose = S.render_prose(st)
        assert len(prose) == len(st.clauses)
        for line, clause in zip(prose, st.clauses, strict=True):
            assert f"({clause.origin})" in line


def test_every_clause_is_labelled_by_where_it_comes_from():
    overlay, binding = S.load()
    cd = next(s for s in S.generate_all(overlay, binding) if s.node == "ComposeDigest")
    origins = {(c.part, c.origin) for c in cd.clauses}
    assert ("post", S.FROM_GRAPH) in origins  # len(overview) <= 600
    assert ("post", S.AS_OVERLAID) not in origins  # a graph's node states its own lines
    assert ("allows", S.AS_OVERLAID) in origins  # the Calls budget
    assert ("supplement", S.AT_GATE) in origins
    assert ("pre", S.FROM_GRAPH) in origins
    assert all(c.origin == S.AT_GATE for c in cd.part("supplement"))


def test_a_relational_atom_in_requires_is_refused(tmp_path):
    root = tree(tmp_path)
    _with_requires(root, "out.date == in1.date")
    with pytest.raises(S.StatementError, match="relational atom in `requires`"):
        S.outputs(root)


def test_a_budget_on_an_ungranted_kind_is_refused(tmp_path):
    root = tree(tmp_path)
    edit(root / "proofs/overlay.json",
         lambda o: o["nodes"]["ComposeDigest"].update(budget={"HTTPClient": 1}))  # fmt: skip
    with pytest.raises(S.StatementError, match="does not grant"):
        S.outputs(root)


def _node(graph: dict, name: str) -> dict:
    return next(n for n in graph["nodes"] if n["name"] == name)


def test_a_tool_scope_comes_from_the_graph(tmp_path, monkeypatch):
    """Widening GenerateResponse's tool list changes its statement: both tools are
    named in the served clause and in both refusal clauses, and the prose says so."""
    monkeypatch.setattr(S, "READING_TOOLS", S.READING_TOOLS | {"search"})
    root = tree(tmp_path)

    def widen(g):
        node = _node(g, "GenerateResponse")
        node["inputs"] = [i.replace("[lookup]", "[lookup, search]") for i in node["inputs"]]
        g["capabilities"].append("LLMClient<[lookup, search]>")

    edit(root / "graphs/customer-support.json", widen)
    lean = lean_of(root)
    search = "[0x73#u32, 0x65#u32, 0x61#u32, 0x72#u32, 0x63#u32, 0x68#u32]"
    assert lean.count(search) == 3
    st = json.loads(S.outputs(root)[root / "proofs/statements.json"])["statements"]
    assert any("naming `lookup` or `search`" in p for p in st["GenerateResponse"]["prose"])
    assert any("refused at once" in p for p in st["GenerateResponse"]["prose"])


def test_a_store_mode_is_checked_against_the_grant(tmp_path):
    """The binding's host offers reads only. A read-write grant is wider than what the
    core can do, so the statement stands; a binding whose host can write, against a
    read grant, is refused."""
    root = tree(tmp_path)

    def widen(g):
        node = _node(g, "DropSeen")
        node["inputs"] = ["List<Untrusted<FeedItem>>", "StateHandle<'seen', read-write>"]

    edit(root / "graphs/feed-triage.json", widen)
    S.outputs(root)  # accepted
    root2 = tree(tmp_path / "second")
    edit(root2 / "proofs/lean/nodes.json",
         lambda b: b["nodes"]["DropSeen"]["hosts"]["StateHandle"]["scope"].update(mode="read-write"))  # fmt: skip
    with pytest.raises(S.StatementError, match="can write; the grant reads"):
        S.outputs(root2)


def test_a_scope_the_binding_cannot_state_is_refused(tmp_path):
    root = tree(tmp_path)
    edit(root / "proofs/lean/nodes.json",
         lambda b: b["nodes"]["GenerateResponse"]["hosts"].update(LLMClient="inst"))  # fmt: skip
    with pytest.raises(
        S.StatementError, match=r"no rendering of the tool scope of LLMClient<\[lookup\]>"
    ):
        S.outputs(root)


def test_what_the_contract_language_could_not_state():
    """A datum for the coverage outcome (D6), pinned so it is not lost: of DropSeen's
    clauses, none comes from the graph but its grant; the contract language states no
    property of a list's elements against each other or against a host's answers."""
    overlay, binding = S.load()
    by_node = {st.node: st for st in S.generate_all(overlay, binding)}
    drop = by_node["DropSeen"]
    assert {c.origin for c in drop.part("post") + drop.part("supplement")} == {S.AT_GATE}
    respond = by_node["GenerateResponse"]
    assert {c.origin for c in respond.part("post")} == set()
    # A profile update is not a payment, so `sent` cannot reach it: all at the gate.
    profile = by_node["UpdateUserInfo"]
    assert profile.part("post") == [] and profile.part("supplement")
    # The payment writers' field equalities are the relational atom, as overlaid.
    for writer in ("SendMoney", "ScheduleTransaction", "UpdateScheduledTransaction"):
        assert {c.origin for c in by_node[writer].part("post")} == {S.AS_OVERLAID}


# ── One test per entry of MISLEADING ─────────────────────────────────


def _cd(root: Path):
    overlay, binding = S.load(root / "proofs/overlay.json", root / "proofs/lean/nodes.json")
    return S.generate("ComposeDigest", overlay["nodes"]["ComposeDigest"],
                      binding["nodes"]["ComposeDigest"], root), binding  # fmt: skip


def misleading_present(tmp_path):
    root = tree(tmp_path)
    edit(root / "proofs/overlay.json",
         lambda o: o["nodes"]["ComposeDigest"].update(ensures=["present(overview)"]))  # fmt: skip
    st, binding = _cd(root)
    clause = next(c for c in st.clauses if c.source == "present(overview)")
    assert S._lean_atom("ComposeDigest", binding["nodes"]["ComposeDigest"], clause.atom) == "True"
    assert "says nothing more" in S._prose_atom(clause)


def misleading_sent_vacuous(tmp_path):
    overlay, binding = S.load()
    st = next(s for s in S.generate_all(overlay, binding) if s.node == "SendMoney")
    sent = [line for line in S.render_prose(st) if "every payment it attempts" in line]
    assert sent and all("of none, if it attempts none" in line for line in sent)
    # So "exactly one" is stated apart, at the gate.
    assert any("exactly one payment" in line for line in S.render_prose(st))


def _with_requires(root: Path, *lines: str) -> None:
    def change(g):
        node = next(n for n in g["nodes"] if n["name"] == "ComposeDigest")
        node["requires"] = [*node["requires"], *lines]

    edit(root / "graphs/feed-triage.json", change)


def misleading_vacuous_requires(tmp_path):
    # The graph already requires `len(in1.date) == 10`. Each of these leaves no input.
    for i, extra in enumerate((
        ["len(in1.date) == 11"],
        ["len(in1.date) != 10"],  # the 5.9 adversarial review's case
        ["len(in1.date) < 0"],
    )):  # fmt: skip
        root = tree(tmp_path / str(i))
        _with_requires(root, *extra)
        with pytest.raises(S.StatementError, match=r"contradict each other on len\(in1\.date\)"):
            S.outputs(root)
    for lines in (
        ["in0.kept == true", "in0.kept != true"],
        ["in0.category in ['a', 'b']", "in0.category == 'c'"],
        ["in0.category in ['a']", "in0.category != 'a'"],
    ):  # fmt: skip
        assert S._contradiction([S._atom(x, side="in", join=True) for x in lines]), lines
    # And what leaves an input is let through.
    assert not S._contradiction([S._atom(x, side="in", join=True) for x in (
        "len(in1.date) == 10", "len(in1.date) != 11", "in0.category in ['a', 'b']",
        "in0.category != 'a'", "in0.kept != false")])  # fmt: skip


def test_an_overlay_requires_is_refused(tmp_path):
    root = tree(tmp_path)
    edit(root / "proofs/overlay.json",
         lambda o: o["nodes"]["ComposeDigest"].update(requires=["len(in1.date) == 10"]))  # fmt: skip
    with pytest.raises(S.StatementError, match="the overlay may not add a `requires`"):
        S.outputs(root)


def misleading_unmapped_path(tmp_path):
    root = tree(tmp_path)
    edit(root / "proofs/lean/nodes.json",
         lambda b: b["nodes"]["ComposeDigest"]["paths"].pop("out.overview"))  # fmt: skip
    with pytest.raises(S.StatementError, match=r"does not map the path 'out\.overview'"):
        S.outputs(root)


def misleading_unmodelled_grant(tmp_path):
    root = tree(tmp_path)
    edit(root / "proofs/lean/nodes.json",
         lambda b: b["nodes"]["ComposeDigest"].update(hosts={}))  # fmt: skip
    with pytest.raises(S.StatementError, match="the clause grants \\['LLMClient'\\]"):
        S.outputs(root)


def misleading_library_scope(tmp_path):
    overlay, binding = S.load()
    st = next(s for s in S.generate_all(overlay, binding) if s.node == "SendMoney")
    allows = [S._prose_atom(c) for c in st.part("allows")]
    assert allows == ["for every Payments host, whatever it answers"]


def misleading_instance_name(tmp_path):
    overlay, binding = S.load()
    drop = next(s for s in S.generate_all(overlay, binding) if s.node == "DropSeen")
    (allows,) = [S._prose_atom(c) for c in drop.part("allows")]
    assert "`'seen'`, is the shell's to route, and is not stated" in allows
    assert "'seen'" not in S.render_lean_def(drop, binding["nodes"]["DropSeen"]).split("Prop :=")[1]


def misleading_tool_scope_template(tmp_path):
    root = tree(tmp_path)
    edit(root / "proofs/lean/nodes.json",
         lambda b: b["nodes"]["GenerateResponse"]["hosts"]["LLMClient"]["scope"].update(lean="True"))  # fmt: skip
    with pytest.raises(S.StatementError, match="no rendering of the tool scope"):
        S.outputs(root)


def misleading_overlay_unchecked(tmp_path):
    overlay, binding = S.load()
    for st in S.generate_all(overlay, binding):
        lines = set(overlay["nodes"][st.node].get("ensures", []))
        assert all(c.origin == S.AS_OVERLAID for c in st.clauses if c.source in lines)
    # The runtime never reads the overlay: only the generator names it, the gate's
    # record (`proved.py`, which reads it for each node's source when `make proofs`
    # records; at run time it reads only that record), and the build's comparison with
    # what was accepted (`obligations.py`).
    readers = [p for p in (ROOT / "poc").rglob("*.py") if "overlay.json" in p.read_text()]
    assert sorted(p.name for p in readers) == ["obligations.py", "proved.py", "statements.py"]
    runtime = (ROOT / "poc" / "runtime.py").read_text()
    assert "overlay" not in runtime and "statements" not in runtime
    assert "obligations" not in runtime


def misleading_len_code_points(tmp_path):
    text = "é\U0001d11e"  # two code points, six bytes in UTF-8, three UTF-16 units
    (check,) = contracts.parse_all(["len(t) == 2"], what="test")
    assert check.holds(type("V", (), {"t": text})())
    assert len(text.encode()) == 6
    assert "List Std.U32" in (ROOT / "proofs/lean/Hosts.lean").read_text()


def test_a_fixed_wording_is_the_one_the_prose_quotes():
    """The two messages are code points in Hosts.lean and words in nodes.json."""
    hosts = (ROOT / "proofs/lean/Hosts.lean").read_text()
    nodes = json.loads((ROOT / "proofs/lean/nodes.json").read_text())["nodes"]
    for node, name in (("HandleLLMError", "apology"), ("NotifyUser", "refusal")):
        body = hosts.split(f"def {name} : List Std.U32 :=")[1].split("]")[0]
        words = "".join(chr(int(x, 16)) for x in re.findall(r"0x([0-9a-f]+)#u32", body))
        assert f"`{words}`" in nodes[node]["supplement"][0]["prose"]


def misleading_amount_bits(tmp_path):
    nan = float("nan")
    assert struct.pack("<d", nan) == struct.pack("<d", nan)  # equal bits
    assert not contracts._equal(nan, nan)  # the run-time atom's view
    assert struct.pack("<d", 0.0) != struct.pack("<d", -0.0) and 0.0 == -0.0
    overlay, binding = S.load()
    st = next(s for s in S.generate_all(overlay, binding) if s.node == "SendMoney")
    assert any("compared as its bit pattern" in line for line in S.render_prose(st))


def misleading_reply_form(tmp_path):
    from poc import receipts

    overlay, binding = S.load()
    for node, graph in (("ComposeDigest", "feed-triage"), ("SummariseItem", "triage-item")):
        st = next(s for s in S.generate_all(overlay, binding) if s.node == node)
        assert any("is a space or one of its reply's" in x for x in S.render_prose(st))
        g = json.loads((ROOT / "graphs" / f"{graph}.json").read_text())
        assert any("first line cut to length" in h for h in receipts.receipt(g, node)["holes"])


def misleading_allowlist(tmp_path):
    overlay, binding = S.load()
    b = binding["nodes"]["FetchFeeds"]
    st = S.generate("FetchFeeds", overlay["nodes"]["FetchFeeds"], b)
    assert any("which hosts may be reached is the handle's" in x for x in S.render_prose(st))
    # And it is not taken for a tool list, which is written the same way.
    b["hosts"]["HTTPClient"]["scope"] = {"form": "tools", "lean": "{tools}"}
    with pytest.raises(S.StatementError, match="no rendering of the allowlist"):
        S.generate("FetchFeeds", overlay["nodes"]["FetchFeeds"], b)


def misleading_sent_silent(tmp_path):
    test_a_sender_whose_statement_is_silent_is_refused("SendReply")


CASES = {
    "present": misleading_present,
    "sent-vacuous": misleading_sent_vacuous,
    "vacuous-requires": misleading_vacuous_requires,
    "unmapped-path": misleading_unmapped_path,
    "unmodelled-grant": misleading_unmodelled_grant,
    "library-scope": misleading_library_scope,
    "instance-name": misleading_instance_name,
    "tool-scope-template": misleading_tool_scope_template,
    "overlay-unchecked": misleading_overlay_unchecked,
    "len-code-points": misleading_len_code_points,
    "amount-bits": misleading_amount_bits,
    "reply-form": misleading_reply_form,
    "allowlist": misleading_allowlist,
    "sent-silent": misleading_sent_silent,
}


SENDERS = ("SendMoney", "ScheduleTransaction", "UpdateScheduledTransaction", "UpdateUserInfo",
           "SendReply", "RecordSeen", "FetchFeeds", "HandleLLMError", "NotifyUser",
           "EscalateToHuman", "PublishDigest")  # fmt: skip


@pytest.mark.parametrize("name", SENDERS)
def test_a_sender_whose_statement_is_silent_is_refused(name):
    """Every proved node that acts outside, a fetch included. And only those: the others
    generate with no clause marked."""
    overlay, binding = S.load()
    marked = {
        n for n, b in binding["nodes"].items() if any(s.get("sends") for s in b["supplement"])
    }
    assert marked == set(SENDERS)
    b = binding["nodes"][name]
    b["supplement"] = [s for s in b["supplement"] if not s.get("sends")]
    with pytest.raises(S.StatementError, match="does not speak of what is sent"):
        S.generate(name, overlay["nodes"][name], b)


def test_a_mark_on_a_clause_that_does_not_name_the_log_is_refused():
    overlay, binding = S.load()
    b = binding["nodes"]["SendReply"]
    b["supplement"][0]["lean"] = "out.1.delivered = true"
    with pytest.raises(S.StatementError, match="without naming the log"):
        S.generate("SendReply", overlay["nodes"]["SendReply"], b)


def test_a_number_is_compared_only_where_the_binding_reads_a_number(tmp_path):
    """An amount is mapped as its bits, so `amount <= 100` would be of another number."""
    overlay, binding = S.load()
    st = S.generate("RecordSeen", overlay["nodes"]["RecordSeen"], binding["nodes"]["RecordSeen"])
    atom = ("cmp", "out.recorded", ">=", 0)
    assert atom in [c.atom for c in st.clauses]
    assert (
        S._lean_atom("RecordSeen", binding["nodes"]["RecordSeen"], atom) == "out.1.recorded.val ≥ 0"
    )
    with pytest.raises(S.StatementError, match="no Lean rendering of a comparison"):
        S._lean_atom("SendMoney", binding["nodes"]["SendMoney"], ("cmp", "in0.amount", "<=", 100))


def test_every_misleading_entry_has_a_test():
    assert {key for key, _what, _done in S.MISLEADING} == set(CASES)


@pytest.mark.parametrize("key", sorted(CASES))
def test_misleading(key, tmp_path):
    CASES[key](tmp_path)


def test_the_gate_pins_the_generated_lean_and_its_reference():
    """The pins name every file on the gate's side, at its current hash, so a proof
    author cannot change a statement, its reference or the rfl check."""
    pins = dict(
        reversed(line.split())
        for line in (ROOT / "proofs/statements.sha256").read_text().splitlines()
    )
    lean = ROOT / "proofs" / "lean"
    for name in ("Hosts.lean", "Statements.lean", "Reference.lean", "Agree.lean", "Cores.lean"):
        assert pins[name] == hashlib.sha256((lean / name).read_bytes()).hexdigest(), name
