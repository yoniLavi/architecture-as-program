"""How much code the steps on a list hold, in the example of Paper 5 (add-paper-5 4.1).

A list names steps, and a step may be long or short. This counts the lines of the plain Python
bodies of customer support, without blank lines, comments and docstrings, and says which of them
are on the list for the customer. `python -m poc.example_lines` writes `example_lines.json`.
"""

from __future__ import annotations

import ast
import inspect
import json
import textwrap
from pathlib import Path

from .nodes import REGISTRY

GRAPH = Path(__file__).resolve().parent.parent / "graphs" / "customer-support.json"
KEPT = Path(__file__).with_name("example_lines.json")
CUSTOMER = "ResponseChannel<user-session>"


def lines(body: object) -> int:
    """Lines that hold code: of the function itself, and not of what it calls."""
    tree = ast.parse(textwrap.dedent(inspect.getsource(body)))  # type: ignore[arg-type]
    for n in ast.walk(tree):
        if isinstance(n, ast.FunctionDef) and ast.get_docstring(n) is not None:
            n.body = n.body[1:] or [ast.Pass()]
    return len(ast.unparse(tree).splitlines())


def count() -> dict:
    graph = json.loads(GRAPH.read_text())
    listed = graph["decided_by"][CUSTOMER]
    each = {n["name"]: lines(REGISTRY[n["name"]]) for n in graph["nodes"]}
    return {"each": each, "listed": sum(each[n] for n in listed), "all": sum(each.values())}


if __name__ == "__main__":
    KEPT.write_text(json.dumps(count(), indent=1) + "\n")
    print(KEPT.read_text())
