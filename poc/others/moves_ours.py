"""Our own lists without and with the two statements (shorten-lists-by-two-statements 2.4).

    python -m poc.others.moves_ours     # → poc/others/records/moves-ours.json

Entry 11 reads the record and not the live graphs, which may change after it is closed."""

from __future__ import annotations

import copy

import contract_language as cl
import deciding
from graph_obligations import load_shapes

from poc import obligations

from .sample import RECORDS, write

RECORD = RECORDS / "moves-ours.json"
WAYS = {"neither": (False, False), "what a node uses": (True, False),
        "what was answered": (False, True), "both": (True, True)}  # fmt: skip


def keeping(graph: dict, uses: bool, answers: bool) -> dict:
    """The graph, with those of the two statements that are asked for."""
    out = copy.deepcopy(graph)
    for node in out["nodes"]:
        if not uses:
            node.pop("given", None)
        if not answers and "ensures" in node:
            node["ensures"] = [s for s in node["ensures"] if not _on_an_answer(s)]
    return out


def _on_an_answer(source: str) -> bool:
    return cl.parse(source).answer or "asked" in source


def lists() -> list[dict]:
    """For each destination: of how many nodes, and how many are listed each way."""
    graphs, shapes = obligations.live_graphs(), load_shapes()
    checkers = {
        way: deciding.Checker({k: keeping(g, *held) for k, g in graphs.items()}, shapes)
        for way, held in WAYS.items()
    }
    rows = []
    for to in checkers["both"].destinations():
        found = {way: c.ask(to) for way, c in checkers.items()}
        c = checkers["both"]
        # The system is the same each way: what runs what, and who holds a grant.
        whole = c.system({at[0] for at, _ in c.holders(to)} | {a[0] for a in found["both"].nodes})
        rows.append({
            "to": list(to),
            "nodes": sum(at[1] not in graphs and at[0] in whole for at in c.node),
            "listed": {way: len(f.nodes) for way, f in found.items()},
            "left": sorted(at[1] for at in set(found["neither"].nodes) - set(found["both"].nodes)),
            "rests on an answer": bool(found["both"].answers),
        })  # fmt: skip
    return rows


def main() -> None:
    write(RECORD, {"destinations": lists()}, indent=1)


if __name__ == "__main__":
    main()
