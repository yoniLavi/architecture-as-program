"""The published contract lines, respelt, mean in the live language what they meant in the old
one (state-what-is-sent, D5). Held on generated values, for every line of the published graphs
and of Paper 3's overlay."""

from __future__ import annotations

import itertools
import json
from types import SimpleNamespace

import pytest

from poc import contracts as live
from poc.as_published import contracts as old
from poc.as_published import respell
from poc.graph import PUBLISHED_GRAPHS_DIR, REPO_ROOT

VALUES = [None, "", "a", "x" * 10, "x" * 400, "x" * 401, "x" * 512, "x" * 513, "unknown",
          "x" * 4000, "x" * 4001, "x" * 100001, -1, 0, 3, True, False, [], ["a"] * 12, ["a"] * 13]  # fmt: skip


def _lines():
    graphs = {p.stem: json.loads(p.read_text()) for p in PUBLISHED_GRAPHS_DIR.glob("*.json")}
    graphs = {k: g for k, g in graphs.items() if "nodes" in g}
    for stem, g in graphs.items():
        for n in g["nodes"]:
            yield from _of(f"{stem}.{n['name']}", g, n, n)
    overlay = json.loads((REPO_ROOT / "poc/generation/contracts.json").read_text())
    for stem, nodes in overlay.items():
        for name, lines in nodes.items():
            g = graphs.get(stem, {"capabilities": [], "nodes": []})
            n = next((n for n in g["nodes"] if n["name"] == name), {"inputs": ["T"]})
            yield from _of(f"overlay {stem}.{name}", g, n, lines)


def _of(where, graph, node, lines):
    join = len([i for i in node["inputs"] if i not in graph["capabilities"]]) > 1
    for kind, side in (("requires", None if join else "in0"), ("ensures", "out")):
        for line in lines.get(kind) or []:
            yield pytest.param(line, side, id=f"{where}: {line}")


def _holding(path: list[str], value):
    """A value with `value` at `path`; `...` for a path that is not there."""
    for name in reversed(path):
        value = {} if value is ... else {name: value}
    return value


@pytest.mark.parametrize("line, side", _lines())
def test_a_respelt_line_means_what_it_did(line, side):
    predicate = old.parse(line)
    new = respell.line(line, side)
    path = predicate.paths[0].split(".")
    if new is None:  # `present`: of every field that is there
        assert all(predicate.holds(_holding(path, v)) for v in VALUES if v is not None)
        return
    seen = set()
    for value in [*VALUES, ...]:
        subject = _holding(path, value)
        if side is None:
            whole = SimpleNamespace(**{k: subject[k] for k in subject})
            inputs = tuple(subject.get(f"in{i}", {}) for i in range(2))
            was, now = predicate.holds(whole), live.Sides(inputs)
        elif side == "in0":
            was, now = predicate.holds(subject), live.Sides((subject,))
        else:
            was, now = predicate.holds(subject), live.Sides((), out=subject)
        assert live.holds(live.parse(new), now) is was, (value, new)
        seen.add(was)
    assert seen == {True, False}, "the values must tell the line's two sides apart"


def test_respelling_leaves_everything_else_as_it_was():
    for p in PUBLISHED_GRAPHS_DIR.glob("*.json"):
        g = json.loads(p.read_text())
        if "nodes" not in g:
            continue
        before, after = json.dumps(g), respell.graph(g)
        assert json.dumps(g) == before
        for a, b in itertools.zip_longest(g["nodes"], after["nodes"]):
            assert {k: v for k, v in a.items() if k not in ("requires", "ensures")} == {
                k: v for k, v in b.items() if k not in ("requires", "ensures")
            }
        assert {k: v for k, v in g.items() if k != "nodes"} == {
            k: v for k, v in after.items() if k != "nodes"
        }


def test_what_the_published_graphs_never_said_is_refused():
    with pytest.raises(ValueError, match="no live spelling"):
        respell.line("sent.text == in0.text", "out")


def test_a_plain_text_that_would_gain_a_hole_is_refused():
    with pytest.raises(ValueError, match="holes"):
        respell.line('title == "{in0.a}"', "out")
    assert respell.line("len(items) <= 2", "out") == "len(out.items) <= 2"
