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
        "outside": len(g["obligations"]["outside"]),
    }


def test_a_need_is_held_as_weakly_as_the_weakest_promise_it_rests_on():
    """At most 20 items comes from LimitBatch, which is proved. Take the proof away, and the
    same need, still implied, rests on a check in the run."""
    need = "len(in0) <= 20"
    assert one(rows(FT), "TriageItem", "need").how == rep.CHECKED
    assert one(rows(FT), "TriageItem", "property", need).how == rep.CHECKED
    proved = rep.proved_lines(LIVE[FT]) | {"LimitBatch": set()}
    weaker = rows(FT, proved=proved)
    assert one(weaker, "TriageItem", "need").how == rep.ENFORCED
    assert one(weaker, "TriageItem", "property", need).how == rep.ENFORCED


def test_a_proof_counts_only_once_its_own_needs_are_met_by_proofs():
    """ComposeDigest is proved for a date of ten characters. StartRun's promise of one is
    kept by the run alone, so what follows from ComposeDigest's date is no better."""
    graphs = copy.deepcopy(LIVE)
    need = "len(date) == 10"
    node = next(n for n in graphs[FT]["nodes"] if n["name"] == "PublishDigest")
    node["requires"] = [need]
    proved = rep.proved_lines(LIVE[FT])
    assert need in proved["ComposeDigest"]
    assert one(rows(FT, graphs, proved=proved), "PublishDigest", "need").how == rep.ENFORCED
    proved["StartRun"] = {need}
    assert one(rows(FT, graphs, proved=proved), "PublishDigest", "need").how == rep.CHECKED


def test_a_proof_given_a_need_says_how_the_need_is_held():
    row = one(rows(FT), "ComposeDigest", "promise", "overview")
    assert row.how == rep.PROVED
    assert "given `len(in1.date) == 10`, itself enforced in the run" in row.why


def test_an_exempt_node_gives_the_reason_and_is_not_held():
    row = one(rows(FT, exempt={f"{FT}.PublishDigest": "it renders text"}), "PublishDigest", "sends")
    assert row.how == rep.UNHELD and "it renders text" in row.why


def test_a_guarantee_the_contracts_do_not_imply_is_not_held():
    graphs = copy.deepcopy(LIVE)
    next(n for n in graphs[FT]["nodes"] if n["name"] == "LimitBatch")["ensures"] = []
    assert one(rows(FT, graphs), "TriageItem", "property", "20").how == rep.UNHELD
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
    assert "exactly one" in text or "sends one notification" in text
    assert "SupportPlatform" not in text  # it states no obligations, so nothing is claimed
