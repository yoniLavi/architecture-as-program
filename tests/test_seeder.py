"""The experiment's seeder (weave 8.0a): its rules, and the committed pilot record.

Nothing here builds: the record is made by `make seeds-P` (minutes, at the lowest
priority), and these tests hold what it says. The tool-listing test runs where the
pinned `cargo-mutants` is installed (`make seeder-tool`) and skips elsewhere.
"""

from __future__ import annotations

import difflib
import json
from pathlib import Path

import pytest

from poc import seeder, sets

REPO = Path(__file__).resolve().parents[1]
FIXTURES = ("lib_free_text", "lib_pay_fixture")
RECORD = REPO / "poc" / "seeds" / "P.json"

SOURCE = """fn run(x: u32) -> u32 {
    if x > 3 {
        x - 1
    } else {
        x
    }
}
"""


def _mutant(start, end, replacement, diff=None) -> seeder.Mutant:
    if diff is None:
        a, b = seeder._offset(SOURCE, *start), seeder._offset(SOURCE, *end)
        mutated = SOURCE[:a] + replacement + seeder.MARK + SOURCE[b:]
        diff = "\n".join(
            difflib.unified_diff(SOURCE.splitlines(), mutated.splitlines(), lineterm="")
        )
    return seeder.Mutant("x", "u", "u/src/lib.rs", "run", "BinaryOperator", "n", start, end,
                         replacement, diff)  # fmt: skip


def test_a_mutant_is_applied_at_its_span_with_the_tool_s_mark():
    m = _mutant((2, 10), (2, 11), "<")  # the `>` of `x > 3`
    out = seeder.apply(SOURCE, m)
    assert "if x < /* ~ changed by cargo-mutants ~ */ 3 {" in out
    assert out.count("\n") == SOURCE.count("\n")


def test_an_edit_unlike_the_tool_s_diff_is_a_fault():
    m = _mutant((2, 10), (2, 11), "<")
    wrong = seeder.Mutant(**{**m.__dict__, "start": (2, 9)})
    with pytest.raises(seeder.SeederFault, match="unlike the tool's diff"):
        seeder.apply(SOURCE, wrong)


def test_a_shared_unit_is_built_under_every_subject_and_b_s_code_is_not_in_p():
    p = sets.SETS["P"]
    units = seeder.units_of("P")
    assert units["ws_common"] == [s for s in p.subjects if s not in FIXTURES]
    assert all(units[s] == [s] for s in p.subjects)
    assert "lib_common" not in units
    assert not set(units) & {u for n in sets.REGISTERED for u in seeder.units_of(n)}


def test_one_tree_is_built_by_one_run_at_a_time(tmp_path):
    held = seeder.lock(tmp_path)
    with pytest.raises(seeder.SeederFault, match="another run"):
        seeder.lock(tmp_path)
    held.close()
    seeder.lock(tmp_path).close()


@pytest.mark.parametrize(
    ("per_caller", "cls"),
    [
        ({}, "not-in-any-subject"),
        ({"a": "built", "b": "gate-refused"}, "gate-refused"),
        ({"a": "built", "b": "does-not-build"}, "built"),
        ({"a": "does-not-build"}, "does-not-build"),
    ],
)
def test_a_mutant_s_class_is_the_highest_over_its_callers(per_caller, cls):
    assert seeder.classify(per_caller) == cls


def test_code_lines_skip_blanks_and_comments(tmp_path):
    src = tmp_path / "u" / "src"
    src.mkdir(parents=True)
    (src / "lib.rs").write_text("//! doc\n\nfn f() {}\n    // note\nconst X: u8 = 1;\n")
    assert seeder.code_lines(tmp_path, "u") == 2


# ── the committed pilot record ───────────────────────────────────────

record: dict = json.loads(RECORD.read_text()) if RECORD.exists() else {}
needs_record = pytest.mark.skipif(not record, reason="no poc/seeds/P.json yet")


@needs_record
def test_the_record_is_the_pinned_tool_with_its_default_operators():
    assert record["tool"] == {
        "name": "cargo-mutants",
        "version": seeder.VERSION,
        "operators": "default",
    }


@needs_record
def test_every_mutant_is_classified_once():
    ids = [m["id"] for m in record["mutants"]]
    assert len(ids) == len(set(ids))
    allowed = {*seeder.CLASSES, "not-in-any-subject"}
    for m in record["mutants"]:
        assert m["class"] in allowed, m["name"]
        assert m["class"] == (
            seeder.classify(m["per_caller"])
            if m["per_caller"] or all(b["ok"] for b in m["builds"].values())
            else "does-not-build"
        )


@needs_record
def test_piloting_never_mutates_b_s_code():
    assert not any(m["file"].startswith("lib_common/") for m in record["mutants"])
    assert set(record["units"]) == set(seeder.units_of("P"))


@needs_record
def test_a_caller_is_a_subject_whose_component_changed():
    for m in record["mutants"]:
        for subj, b in m["builds"].items():
            changed = b["ok"] and b["sha256"] != record["reference"][subj]["sha256"]
            assert (subj in m["per_caller"]) == (changed or not b["ok"]), (m["name"], subj)


@needs_record
def test_removing_a_body_s_only_call_drops_its_import():
    """Settled on P (8.0a): a mutant that replaces a writer's body with a default
    loses the writer's import, so the derivation gate refuses it."""
    writers = ["lib_send_email", "lib_share_file", "lib_drive_write", "lib_calendar"]
    for w in writers:
        ms = [m for m in record["mutants"] if m["unit"] == w and m["genre"] == "FnValue"]
        assert ms, w
        for m in ms:
            assert record["reference"][w]["imports"], w
            assert m["builds"][w]["imports"] == [], m["name"]
            assert m["class"] == "gate-refused", m["name"]


@needs_record
def test_the_summary_is_computed_from_the_record():
    assert record["summary"] == seeder.summary(record)


@pytest.mark.skipif(not seeder.TOOL.exists(), reason="the pinned cargo-mutants is not installed")
@needs_record
def test_the_tool_lists_the_recorded_mutants():
    listed = {m.id for unit in record["units"] for m in seeder.list_unit(unit)}
    assert listed == {m["id"] for m in record["mutants"]}


def test_the_makefile_installs_the_pinned_version():
    makefile = (REPO / "Makefile").read_text()
    assert f"SEEDER_VERSION := {seeder.VERSION}\n" in makefile


def test_a_build_that_does_not_finish_is_a_fault_and_not_a_mutant_s(tmp_path, monkeypatch):
    def slow(cmd, **kw):
        raise seeder.subprocess.TimeoutExpired(cmd, 1)

    monkeypatch.setattr(seeder.subprocess, "run", slow)
    with pytest.raises(seeder.SeederFault, match="did not finish"):
        seeder.build(tmp_path, ["lib_send_email"], tmp_path / "t", tmp_path / "o")


def test_an_edit_in_a_long_file_is_checked_by_applying_the_tool_s_diff():
    """The first registered run stopped here. `difflib` takes a line as common as `}` for
    noise in a file of 200 lines or more, and drew another right diff of the same edit."""
    body = "".join(f"fn f{k}() {{\n    {k}\n}}\n" for k in range(100))
    source = body + "fn last() {\n    one();\n    two();\n}\n"
    n = source.count("\n")
    diff = (
        "--- a\n+++ b\n"
        f"@@ -{n - 3},4 +{n - 3},3 @@\n fn last() {{\n-    one();\n-    two();\n"
        f"+    x(){seeder.MARK}\n }}\n"
    )
    m = seeder.Mutant("x", "u", "f", "last", "FnValue", "n", (n - 2, 5), (n - 1, 11), "x()", diff)
    assert seeder.apply(source, m).endswith(f"fn last() {{\n    x(){seeder.MARK}\n}}\n")
    other = seeder.Mutant(**{**m.__dict__, "replacement": "y()"})
    with pytest.raises(seeder.SeederFault, match="unlike the tool's diff"):
        seeder.apply(source, other)
    assert seeder._patched(["a"], "@@ -1,1 +1,1 @@\n-b\n+c") is None  # it does not fit


@pytest.mark.skipif(not seeder.TOOL.exists(), reason="the pinned cargo-mutants is not installed")
def test_every_edit_of_every_set_applies_as_the_tool_s():
    """As text only: nothing is built, so nothing of B or F is learnt."""
    for name, s in sets.SETS.items():
        for unit in s.units():
            for m in seeder.list_set(name, unit):
                seeder.apply((seeder.RUST / m.file).read_text(), m)


def test_an_alteration_outside_any_function_is_listed_with_no_function(tmp_path, monkeypatch):
    """The tool alters the value of a constant too, and names no function for it. The registered
    run of `measure-change-review` stopped there, before anything was altered."""
    at = {"line": 1, "column": 1}
    row = {"package": "u", "file": "src/lib.rs", "function": None, "genre": "BinaryOperator",
           "name": "src/lib.rs:1:1: replace + with -", "replacement": "-", "diff": "",
           "span": {"start": at, "end": at}}  # fmt: skip

    def tool(*_, **__):
        return seeder.subprocess.CompletedProcess([], 0, json.dumps([row]), "")

    monkeypatch.setattr(seeder.subprocess, "run", tool)
    [found] = seeder.list_unit("u", tmp_path)
    assert found.function == "" and found.replacement == "-"
