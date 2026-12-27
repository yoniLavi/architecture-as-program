#!/usr/bin/env python3
"""CLI wrapper around graph_validator.validate_files.

Usage:
    python3 scripts/validate-graphs.py                 # validate graphs/
    python3 scripts/validate-graphs.py path/to/*.json  # validate explicit files

Exits non-zero if any graph has errors.
"""

import json
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
# Put scripts/ on sys.path so graph_validator can import type_parser
# when this wrapper is invoked directly.
sys.path.insert(0, str(_HERE))

import contract_composition as cc  # noqa: E402
from graph_validator import validate_files  # noqa: E402

# A need on what the graph itself is given.
NO_EDGE = "of the graph's own input"


def unsettled(files: list[Path]) -> list[str]:
    """The needs that no contract before them settles, for a reader. No error: the runtime
    checks each as it arrives. A need at a graph's own input has nothing before it, and one
    between two inputs is of no one edge; both are listed (state-what-is-sent, D4)."""
    graphs = {g["name"]: g for g in (json.loads(f.read_text()) for f in files)}
    return [
        f"{name}: {f.node} needs {f.contract!r}"
        f"{f' from {f.source}' if f.source else f', {f.why or NO_EDGE}'}: {f.verdict}"
        for name, graph in graphs.items()
        for f in cc.check(graph, graphs)
        if f.verdict in (cc.OPEN, cc.UNDECIDED)
    ]


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)

    if argv:
        files = [Path(a) for a in argv]
    else:
        root = _HERE.parent
        graph_dir = root / "graphs"
        files = sorted(p for p in graph_dir.glob("*.json") if p.name != "schema.json")

    if not files:
        print("No graph JSON files found.")
        return 0

    errors = validate_files(files)
    if errors:
        print("Graph validation failed:", file=sys.stderr)
        for e in errors:
            print(f"  {e}", file=sys.stderr)
        return 1

    print(f"Validated {len(files)} graph file(s).")
    if left := unsettled(files):
        print("Needs that no contract before them settles, checked when the graph runs:")
        for line in left:
            print(f"  {line}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
