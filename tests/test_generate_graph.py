"""The drawing in which the nodes to read for one destination are marked (add-paper-5, 1.4)."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GRAPH = ROOT / "graphs" / "customer-support.json"
TO = "ResponseChannel<user-session>"


def test_the_marked_nodes_are_those_that_the_graph_states(tmp_path):
    out = tmp_path / "marked.typ"
    subprocess.run([sys.executable, str(ROOT / "scripts" / "generate-graph.py"), "--to-read", TO,
                    str(GRAPH), str(out)], check=True)  # fmt: skip
    graph = json.loads(GRAPH.read_text())
    drawn = {n["name"]: next(x for x in out.read_text().split("\n") if f"*{n['name']}*" in x)
             for n in graph["nodes"]}  # fmt: skip
    marked = {n for n, line in drawn.items() if "fill:" in line}
    assert marked == set(graph["decided_by"][TO])
    assert 0 < len(marked) < len(drawn)
