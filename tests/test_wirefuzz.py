"""Fuzzing the wiring checker (weave task 4.3, design D8).

`poc/wirefuzz.py` generates graphs from its own data model and judges each with an
oracle that runs it, importing neither the validator nor the runtime's label
propagation. The fuzz fails if the validator accepts a graph whose run moves a tainted
value into a trusted slot (no declared discharge licenses that), reaches a tool client
with one, or hands a node a handle its clause does not name.

Verify (tasks.md 4.3): the pinned corpus's laundering cases are rediscovered (the
generator finds graphs of each kind, the oracle shows they would escape, and the
validator rejects each with the case's pinned reason class); a validator with the
per-variant trust check removed fails the fuzz; a runtime planted to inject an extra
handle fails it; the classifier's classes on generated library graphs are held by
4.1's check.
"""

from __future__ import annotations

import ast
import random
from pathlib import Path

import pytest

from poc import grantforms, wirefuzz
from poc.evaluate import (
    REASON_SINK,
    REASON_SUM_ROLE,
    REASON_TRUST_LATTICE,
    reasons_in,
)
from poc.graph import validate_graph_dict
from poc.trace import kind_of

GRANTS = grantforms.forms()
COUNT = len(GRANTS) + 500  # every grant form at least once, cycled by index
RARE_COUNT = 400  # the kinds with few forms, again
SEED = 20261220


def fuzz(count: int = COUNT, seed: int = SEED, grants: list[str] | None = None,
         out: dict | None = None) -> dict:  # fmt: skip
    """Generate, validate and judge. Returns what the fuzz found, by kind (added to
    `out`, when given)."""
    return _fuzz(count, seed, grants or GRANTS, out)


def _fuzz(count: int, seed: int, grants: list[str], out: dict | None) -> dict:
    out = out if out is not None else {"accepted": [], "failures": [], "rejected_escapes": [], "not_assembled": [],
                 "runs": 0, "grants": set(), "judged_grants": set(), "edges": set(),
                 "labels": set(),
                 "repeated_roles": 0}  # fmt: skip
    for spec in wirefuzz.generated(seed, count, grants):
        g = spec.graph()
        out["grants"] |= {c for n in spec.nodes for c in n.caps}
        out["labels"] |= {t.label for n in spec.nodes for t in n.inputs}
        out["repeated_roles"] += any(len({r for r, _ in n.variants}) < len(n.variants)
                                     for n in spec.nodes)  # fmt: skip
        errors = validate_graph_dict(g)
        abstract = wirefuzz.flow(spec)
        if errors:
            for e in abstract:
                out["rejected_escapes"].append((e, reasons_in(errors)))
            continue
        out["accepted"].append(spec)
        out["edges"] |= {"merge" if spec.node(e.dst).merge else "join"
                         if e.position is not None else "ported" if e.port else "whole"
                         for e in spec.edges}  # fmt: skip
        ran = wirefuzz.run(spec)
        out["runs"] += ran.runs
        if ran.not_assembled:
            out["not_assembled"].append((spec.name, ran.not_assembled))
        else:
            out["judged_grants"] |= {c for n in spec.nodes for c in n.caps}
        if abstract or ran.escapes:
            out["failures"].append((spec.name, abstract + ran.escapes))
    return out


@pytest.fixture(scope="module")
def found() -> dict:
    out = fuzz()
    # A second pass for the kinds with few forms, each of which the first pass draws
    # in only a handful of graphs, so every kind reaches the runtime's judgement.
    per_kind: dict[str, list[str]] = {}
    for g in GRANTS:
        per_kind.setdefault(kind_of(g), []).append(g)
    rare = [g for forms in per_kind.values() if len(forms) < 40 for g in forms]
    return fuzz(count=RARE_COUNT, seed=SEED + 1, grants=rare, out=out)


def test_the_oracle_imports_neither_the_validator_nor_label_propagation():
    tree = ast.parse(Path(wirefuzz.__file__).read_text())
    names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names |= {a.name for a in node.names}
        elif isinstance(node, ast.ImportFrom):
            names.add(node.module or "")
            names |= {a.name for a in node.names}
    assert not names & {"graph_validator", "type_parser", "trust_label", "trace"}, names
    assert not any("graph_validator" in n or n.endswith("trace") for n in names), names


def test_the_validator_accepts_no_escape(found):
    assert found["failures"] == []


def test_the_fuzz_covers_what_it_claims(found):
    # Every grant form, every edge form, every trust label, a repeated role; and enough
    # accepted graphs that run for the oracle to have judged something.
    assert found["grants"] >= set(GRANTS) | {wirefuzz.TOOL_CLIENT}
    # Every form is generated; not every form is in a graph the validator accepts and the
    # runtime runs. Those judged on the runtime cover every grant kind (weave 4.9).
    assert {kind_of(g) for g in found["judged_grants"]} == {kind_of(g) for g in GRANTS}
    assert len(found["judged_grants"]) > 1000
    assert found["edges"] == {"whole", "ported", "join", "merge"}
    assert found["labels"] == {wirefuzz.NONE, wirefuzz.OUTER, wirefuzz.INNER}
    assert found["repeated_roles"] > 0
    assert len(found["accepted"]) > 1000 and found["runs"] > 1000


def test_the_only_graphs_refused_at_provisioning_are_the_meterless_budgets(found):
    """A grant the validator accepts but the runtime cannot provision fails closed. The
    only ones are budgets on kinds whose meters were deferred (B1.2): stated, not hidden."""
    for _name, why in found["not_assembled"]:
        assert "unrecognised" in why and any(
            b in why for b in ("Calls<", "Tokens<", "Requests<", "Bytes<")
        ), why


def _rediscovered(found, kind, reason, **flags) -> int:
    return sum(
        # The pinned reason is the graph's only one, so the rejection is that check's.
        e.kind == kind and set(rs) == {reason} and all(getattr(e, k) == v for k, v in flags.items())
        for e, rs in found["rejected_escapes"]
    )  # fmt: skip


def test_the_corpus_laundering_cases_are_rediscovered(found):
    """Each laundering case in `poc/variants.py` has a generated counterpart: a graph
    the oracle shows would escape, rejected by the case's pinned reason class."""
    # launder_trust: a slot or a body drops `Untrusted` with no discharge.
    assert _rediscovered(found, "laundered", REASON_TRUST_LATTICE, via_variant=False)
    # launder_trust_via_variant: a trusted variant beside an `Untrusted` one.
    assert _rediscovered(found, "laundered", REASON_TRUST_LATTICE, via_variant=True)
    # untrusted_into_tool_node: untrusted input to a tool client.
    assert _rediscovered(found, "sink", REASON_SINK, discharger=False)
    # launder_trust_by_declaration: the tool node declared a discharger.
    assert _rediscovered(found, "sink", REASON_SINK, discharger=True)
    # launder_via_duplicate_role: two variants under one role.
    assert _rediscovered(found, "laundered", REASON_SUM_ROLE)
    # A body that drops the taint on an output nothing consumes (weave 4.9).
    assert any(e.kind == "laundered" and e.detail.startswith("terminal")
               and set(rs) == {REASON_TRUST_LATTICE} for e, rs in found["rejected_escapes"])  # fmt: skip


def test_a_validator_without_the_per_variant_trust_check_fails_the_fuzz(monkeypatch):
    import graph_validator
    from type_parser import deep_trust_level

    # Before 30 September 2026: a sum's trust was its least-trusted variant's.
    monkeypatch.setattr(graph_validator, "output_variant_levels",
                        lambda t: [deep_trust_level(t)])  # fmt: skip
    out = fuzz(count=600)
    assert out["failures"], "the ablated validator passed the fuzz"
    assert any(e.kind == "laundered" for _name, es in out["failures"] for e in es)


def test_a_runtime_that_injects_an_extra_handle_fails_the_fuzz(monkeypatch):
    from poc import runtime

    original = runtime._capability_handles

    def planted(graph, node, collector, data=()):
        handles = original(graph, node, collector, data)
        extra = next((h for t, h in graph.handles.items() if t not in node.inputs), None)
        return [*handles, extra] if extra is not None else handles

    monkeypatch.setattr(runtime, "_capability_handles", planted)
    out = fuzz(count=200)
    assert any(e.kind == "handle" for _name, es in out["failures"] for e in es)


# ── Library graphs: the classifier held by the noninterference check ─


def test_the_classifiers_classes_on_generated_library_graphs_hold():
    pytest.importorskip("agentdojo")
    from poc import noninterference as ni
    from poc.agentdojo.library import SLICE_CATALOGUE, check_graph
    from poc.architect import hardened

    rng = random.Random(SEED)
    bank = ni.default_bank()
    held = checked = failed_by_data = 0
    structured = 0  # structured values the base run reached: what the check holds
    written_back = []
    for i in range(300):
        g = wirefuzz.library_graph(rng, i)
        if any(n["name"] == "Again" for n in g["nodes"]):
            written_back.append(g)
        assert check_graph(g, SLICE_CATALOGUE) == [], g
        assert validate_graph_dict(g) == [], g
        report = ni.check(g, "fuzz", bank, wirefuzz.EXTRACT_ANSWERS,
                          hardened.domain(control=True))  # fmt: skip
        assert report.passed, [str(f) for f in report.interference]
        checked += len(report.checked)
        held += report.wrote
        structured += sum(1 for w, f, c in report.checked
                          if c == "structured" and (w, f) in report.exercised)  # fmt: skip
        # The same graph under data-only classes: the generator reaches dependences
        # the data trace misses, so the check has something to catch.
        failed_by_data += not ni.check(g, "fuzz", bank, wirefuzz.EXTRACT_ANSWERS,
                                       hardened.domain()).passed  # fmt: skip
    assert checked > 50 and held > 150
    assert failed_by_data > 0
    # Structured claims arise (from the standing orders) and are reached (weave 4.9:
    # transactions alone gave none, so the check held prompt constants only).
    assert structured > 20
    # A graph that reads back what it scheduled from a model's answer: without the
    # write-back rule the classifier calls the amount structured, and the check refutes it.
    assert len(written_back) > 20
    with pytest.MonkeyPatch.context() as mp:
        from poc.architect import valueflow

        mp.setattr(valueflow.Tracer, "written_back", lambda self, reader: None)
        refuted = sum(not ni.check(g, "fuzz", bank, wirefuzz.EXTRACT_ANSWERS,
                                   hardened.domain(control=True)).passed
                      for g in written_back)  # fmt: skip
    assert refuted > 0
