"""Closed work's tests rest while its files are unchanged, and only then (D6)."""

from __future__ import annotations

import pytest

from tests import closed_work as cw


def test_no_closed_file_has_changed():
    assert cw.changed(cw.load()) == [], (
        "a file of closed work differs: its tests have just run. If the edit is meant, run "
        "`uv run python tests/closed_work.py write` and commit the list with it"
    )


@pytest.fixture
def tree(tmp_path):
    (tmp_path / "runs").mkdir()
    for name, text in {"tool.py": "x = 1\n", "runs/a.json": "{}", "test_tool.py": "\n"}.items():
        (tmp_path / name).write_text(text)
    listed = {
        "files": {p: cw.digest(tmp_path / p) for p in ("tool.py", "runs")},
        "tests": {"test_tool.py": cw.digest(tmp_path / "test_tool.py")},
    }
    return tmp_path, listed


def test_unchanged_the_tests_rest(tree):
    root, listed = tree
    assert cw.resting(listed, set(), root) == {"test_tool.py"}


def test_a_test_asked_for_by_name_runs(tree):
    root, listed = tree
    assert cw.resting(listed, {"test_tool.py"}, root) == set()


@pytest.mark.parametrize(
    "edit",
    [
        lambda r: (r / "tool.py").write_text("x = 2\n"),
        lambda r: (r / "runs/a.json").write_text("{ }"),
        lambda r: (r / "runs/b.json").write_text("{}"),
        lambda r: (r / "runs/a.json").rename(r / "runs/c.json"),
        lambda r: (r / "test_tool.py").write_text("\n\n"),
        lambda r: (r / "tool.py").unlink(),
    ],
    ids=["a byte of a tool", "a record", "a record added", "a record renamed", "a test", "gone"],
)
def test_anything_changed_and_they_run(tree, edit):
    root, listed = tree
    edit(root)
    assert cw.changed(listed, root)
    assert cw.resting(listed, set(), root) == set()
