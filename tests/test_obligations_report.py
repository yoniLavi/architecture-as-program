"""The report on what each graph is held to, and how (close-missing-obligations 5.3)."""

from __future__ import annotations

import copy

import pytest

from poc import obligations as ob
from poc import obligations_report as rep

LIVE = ob.live_graphs()
CS, FT, TI = "CustomerSupport", "FeedTriage", "TriageItem"


def rows(name: str, graphs: dict | None = None, exempt: dict | None = None, **kw) -> list[rep.Row]:
    graphs = graphs or LIVE
    return rep.rows(graphs[name], graphs, exempt or {}, **kw)


def one(found: list[rep.Row], node: str, kind: str, says: str = "") -> rep.Row:
    [row] = [r for r in found if (r.node, r.kind) == (node, kind) and says in r.says]
    return row


def test_each_way_of_being_held_has_a_case():
    found = rows(FT)
    assert one(found, "PublishDigest", "sends").how == rep.PROVED
    assert one(found, "PublishDigest", "property").how == rep.CHECKED
    assert one(found, "SelectItems", "promise").how == rep.ENFORCED
    assert one(found, "(input)", "outside").how == rep.UNHELD
    assert one(found, "FetchFeeds", "outside").how == rep.CHECKED
    assert one(rows(CS), "(input)", "outside").how == rep.CHECKED


@pytest.mark.parametrize("name", [CS, FT, TI])
def test_every_obligation_of_the_graph_has_one_line(name):
    g = LIVE[name]
    found = [(r.node, r.kind, r.says) for r in rows(name)]
    assert len(found) == len(set(found))
    lines = [(n["name"], kind, s) for n in g["nodes"]
             for clause, kind in (("ensures", "promise"), ("requires", "need"))
             for s in n.get(clause, [])]  # fmt: skip
    assert set(lines) == {f for f in found if f[1] in ("promise", "need")}
    count = {k: sum(f[1] == k for f in found) for k in ("sends", "property", "outside")}
    assert count == {
        "sends": len(ob.outward(g, LIVE)),
        "property": len(g["obligations"].get("properties", [])),
        "outside": len(g["obligations"]["outside"])
        + sum(i.startswith("HTTPClient") for n in g["nodes"] for i in n["inputs"]),
    }


def test_a_need_is_held_as_weakly_as_the_weakest_promise_it_rests_on():
    """At most 20 items comes from LimitBatch, which is proved. Take the proof away, and the
    same need, still implied, rests on a check in the run."""
    assert one(rows(FT), "TriageItem", "need").how == rep.CHECKED
    proved = rep.proved_lines(LIVE[FT]) | {"LimitBatch": set()}
    weaker = rows(FT, proved=proved)
    assert one(weaker, "TriageItem", "need").how == rep.ENFORCED


def test_a_proof_counts_only_once_its_own_needs_are_met_by_proofs(monkeypatch):
    """ComposeDigest is proved for a date of ten characters. StartRun's promise of one is
    kept by the run alone, so what follows from ComposeDigest's date is no better."""
    graphs = copy.deepcopy(LIVE)
    need, promise = "len(in0.date) == 10", "len(out.date) == 10"
    node = next(n for n in graphs[FT]["nodes"] if n["name"] == "PublishDigest")
    node["requires"] = [need]
    proved = rep.proved_lines(LIVE[FT])
    assert promise in proved["ComposeDigest"]
    assert one(rows(FT, graphs, proved=proved), "PublishDigest", "need").how == rep.ENFORCED
    proved["StartRun"] = {promise}
    monkeypatch.setattr(rep, "_link", lambda _: "as if it were proved")
    assert one(rows(FT, graphs, proved=proved), "PublishDigest", "need").how == rep.CHECKED


def test_a_proof_is_worth_no_more_than_the_need_it_assumes(monkeypatch):
    row = one(rows(FT), "ComposeDigest", "promise", "overview")
    assert row.how == rep.ENFORCED
    assert "proved given `len(in1.date) == 10`, which only the run enforces" in row.why
    monkeypatch.setattr(rep, "_link", lambda _: "as if it were proved")
    proved = rep.proved_lines(LIVE[FT], LIVE) | {"StartRun": {"len(out.date) == 10"}}
    assert one(rows(FT, proved=proved), "ComposeDigest", "promise", "overview").how == rep.PROVED


def test_each_proved_line_says_what_ties_the_proof_to_the_component():
    found = rows(FT)
    assert "is built from" in one(found, "LimitBatch", "promise", "len(out)").why
    assert "differential test" in one(found, "PublishDigest", "sends").why


def test_an_outward_node_neither_proved_nor_exempt_is_not_held():
    graphs = copy.deepcopy(LIVE)
    next(n for n in graphs[FT]["nodes"] if n["name"] == "SelectItems")["inputs"].append(
        "Notifier<'digest'>"
    )
    row = one(rows(FT, graphs), "SelectItems", "sends")
    assert (row.how, row.why) == (rep.UNHELD, "neither proved nor exempt")


def test_a_need_implied_on_one_edge_of_two_is_not_met():
    """A merge delivers by either edge, so the open one decides."""
    promise, need = {"ensures": ["len(out.text) <= 5"]}, {"requires": ["len(in0.text) <= 5"]}
    g = {
        "name": "G",
        "parameters": ["A"],
        "capabilities": [],
        "nodes": [
            {"name": "S", "inputs": ["A"], "output": "x: B | y: B"},
            {"name": "P", "inputs": ["B"], "output": "C", **promise},
            {"name": "Q", "inputs": ["B"], "output": "C"},
            {"name": "M", "inputs": ["C"], "output": "D", "merge": True, **need},
        ],
        "data_edges": [
            {"from": "S.x", "to": "P"},
            {"from": "S.y", "to": "Q"},
            {"from": "P", "to": "M"},
            {"from": "Q", "to": "M"},
        ],
    }
    key = ("M", "len(in0.text) <= 5")
    assert key not in rep._met(g, {})
    g["nodes"][2].update(promise)
    assert key in rep._met(g, {})


def test_a_need_kept_only_by_the_run_is_no_fact_for_a_later_one():
    """N's own need would imply the next one's, and nothing but the run keeps it."""
    line = "len(in0.text) <= 5"
    g = {
        "name": "G",
        "parameters": ["A"],
        "capabilities": [],
        "nodes": [
            {"name": "S", "inputs": ["A"], "output": "B"},
            {"name": "N", "inputs": ["B"], "output": "B", "requires": [line],
             "ensures": ["out.text == in0.text"]},
            {"name": "T", "inputs": ["B"], "output": "D", "requires": [line]},
        ],
        "data_edges": [{"from": "S", "to": "N"}, {"from": "N", "to": "T"}],
    }  # fmt: skip
    proved = {"S": set(), "N": {"out.text == in0.text"}, "T": set()}
    assert ("T", line) in rep._met(g, {})
    assert rep.met_by_proofs(g, {}, proved) == set()


def test_an_exempt_node_gives_the_reason_and_is_not_held():
    row = one(rows(FT, exempt={f"{FT}.PublishDigest": "it renders text"}), "PublishDigest", "sends")
    assert row.how == rep.UNHELD and "it renders text" in row.why


def test_a_node_that_runs_a_graph_of_its_name_is_not_called_proved():
    child = {
        "name": "NotifyUser",
        "parameters": [],
        "capabilities": [],
        "nodes": [],
        "data_edges": [],
    }
    graphs = {**LIVE, "NotifyUser": child}
    assert one(rows(CS, graphs), "NotifyUser", "sends").how == rep.UNHELD
    assert "NotifyUser" not in [p["node"] for p in rep.proofs(LIVE[CS], graphs)]


def test_a_need_the_contracts_do_not_imply_is_held_in_the_run():
    graphs = copy.deepcopy(LIVE)
    next(n for n in graphs[FT]["nodes"] if n["name"] == "LimitBatch")["ensures"] = []
    assert one(rows(FT, graphs), "TriageItem", "need").how == rep.ENFORCED


def test_no_line_calls_a_check_of_the_graph_a_proof():
    for kind in ("need", "property", "outside"):
        with pytest.raises(ValueError, match="never proved"):
            rep.Row(FT, "X", kind, "", rep.PROVED, "")
    data = rep.report()
    for g in data["graphs"].values():
        for r in g["rows"]:
            if r["how"] == rep.CHECKED:
                assert "tested and not proved" in r["why"]
            if r["how"] == rep.PROVED:
                assert "on the host tier" in r["why"]


def test_the_report_names_what_is_trusted_by_declaration_only():
    reads = " ".join(s for n in (CS, FT, TI) for s in rep.by_declaration(LIVE[n]))
    for words in ("FetchContext reads DBHandle", "DropSeen reads StateHandle",
                  "ParseMessage may raise trust", "ClassifyItem may raise trust"):  # fmt: skip
        assert words in reads


def test_the_rendered_report_carries_each_statement_and_its_link():
    text = rep.render(rep.report())
    for g in (CS, FT, TI):
        for p in rep.proofs(LIVE[g]):
            assert f"**{p['node']}** (`{p['theorem']}`)" in text and p["link"]
    assert "each sent.emit: it.event ==" in text and "it sends one notification if" in text
    assert "SupportPlatform" not in text  # it states no obligations, so nothing is claimed


def test_the_report_says_what_the_graph_leaves_unsaid_of_each_call():
    """And shows a clause added at the gate as such, not as the graph's."""
    said = {s["node"]: s for n in (CS, FT) for s in rep.sending(LIVE[n], LIVE)}
    assert set(said) == {n for g in (CS, FT) for n in ob.outward(LIVE[g], LIVE)}
    reply = said["SendReply"]
    assert reply["says"] == ["len(sent) == 1", "each sent.send: it.text == in0.text"]
    assert reply["unsaid"] == [] and reply["by_hand"] == []
    digest = said["PublishDigest"]
    assert digest["says"] == [] and digest["unsaid"] and digest["by_hand"]
    text = rep.render(rep.report())
    assert "The graph says nothing of it." in text and "Added by hand at the gate" in text


def test_a_line_taken_away_is_reported_as_unsaid():
    graphs = copy.deepcopy(LIVE)
    node = next(n for n in graphs[CS]["nodes"] if n["name"] == "SendReply")
    count, text = node["ensures"]
    for left, word in (([text], "how many"), ([count], "text")):
        node["ensures"] = left
        [reply] = [s for s in rep.sending(graphs[CS], graphs) if s["node"] == "SendReply"]
        assert any(word in u for u in reply["unsaid"]), reply["unsaid"]
