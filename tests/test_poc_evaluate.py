"""The evaluation harness and — the point of it — its pins.

The harness's job is not to *report* the demonstrator's evidence but to *guard*
it. A report that renders green whatever the code does would let the central
security claim rot silently, so the tests that matter most here are the ones that
prove the guard fires: a wrong expected verdict, a rejection caught by the wrong
reason class, and an unpinned mutation must each fail the evaluation.

The corpus half needs no toolchain (the validator is stdlib-only), so it runs on
every `pytest`. The artifact half needs wasmtime for the overhead and sandbox-tier
sections and skips without it.

Covers the `evaluation` spec requirements added by `add-evaluation-harness`:
  - The demonstrator ships a reproducible evaluation artifact
  - The evaluation pins expected verdicts as a regression guard
"""

from __future__ import annotations

import json
from dataclasses import replace

import pytest

from poc.demo import SANDBOXED_NODES
from poc.evaluate import (
    ACCEPTED,
    CORPUS,
    CROSSING_BAND_MAX_MS,
    CROSSING_BAND_MIN_MS,
    DERIVED_NODES,
    NEGATIVE_CONTROLS,
    REASON_EDGE_TYPE,
    REASON_TRUST_LATTICE,
    REJECTED,
    Derivation,
    EvaluationError,
    _magnitude,
    check,
    check_controls,
    check_derivations,
    check_overhead,
    check_traces,
    derive_and_compare,
    derive_controls,
    generate,
    kinds_covered,
    main,
    render,
    run,
    run_corpus,
    run_injection,
    serialise,
)
from poc.sandbox import CAPABILITY_KINDS, TYPES, available
from poc.sandbox.bench import BenchResult
from poc.trace import validate_document
from poc.variants import UNSAFE_VARIANTS


def _corpus_with(name: str, **changes):
    """The real corpus with one case's pin altered."""
    return tuple(replace(c, **changes) if c.name == name else c for c in CORPUS)


def _bench(crossing_ms: float) -> BenchResult:
    """A benchmark result with one crossing cost. Only that field is under test,
    so the rest are plausible constants rather than a second measurement."""
    return BenchResult(
        compilation_ms=4.2,
        instantiation_ms=0.04,
        crossing_ms=crossing_ms,
        parse_invocation_ms=0.045,
        generate_invocation_ms=0.117,
        parse_crossings=1,
        generate_crossings=3,
    )


# ── The evaluation, as pinned ────────────────────────────────────────


def test_pinned_corpus_verdicts_hold():
    """The headline: every case does what it is pinned to do."""
    assert check(run_corpus()) == []


def test_the_canonical_graphs_are_accepted():
    """Half the corpus exists to keep the other half honest: a validator that
    rejected everything would catch every mutation and be worthless."""
    canonical = [o for o in run_corpus() if o.case.kind == "canonical"]
    assert canonical, "the corpus must contain the safe wirings, not only the unsafe ones"
    assert all(o.actual == ACCEPTED for o in canonical)


def test_each_mutation_is_rejected_by_its_pinned_reason():
    outcomes = {o.case.name: o for o in run_corpus() if o.case.kind == "mutation"}
    assert outcomes["bypass_pipeline"].actual == REJECTED
    assert outcomes["bypass_pipeline"].reason == REASON_EDGE_TYPE
    assert outcomes["launder_trust"].actual == REJECTED
    assert outcomes["launder_trust"].reason == REASON_TRUST_LATTICE


# ── The guard actually guards ────────────────────────────────────────


def test_a_wrong_expected_verdict_fails_the_evaluation():
    """If the pin says an unsafe wiring should assemble, the harness must object —
    otherwise it is not checking anything."""
    corrupted = _corpus_with("bypass_pipeline", expected=ACCEPTED, reason=None)
    problems = check(run_corpus(corrupted))
    assert problems, "a wrong expected verdict must be reported"
    assert "bypass_pipeline" in problems[0]


def test_a_wrong_reason_class_fails_the_evaluation():
    """The subtler guard. `launder_trust` is still *rejected* here, so a pass/fail
    pin would stay green — but it is rejected as a trust-lattice violation, and
    pinning it to a type mismatch must fail. This is what keeps the trust-lattice
    claim tested rather than merely true by coincidence."""
    corrupted = _corpus_with("launder_trust", reason=REASON_EDGE_TYPE)
    problems = check(run_corpus(corrupted))
    assert problems, "a rejection for the wrong reason must be reported"
    assert "caught by" in problems[0]


def test_an_undeclared_second_reason_class_fails_the_evaluation():
    """A mutation isolates its fault. `launder_trust` also breaks the sink rule and
    declares it; without that declaration the extra class is a divergence."""
    corrupted = _corpus_with("launder_trust", also=frozenset())
    problems = check(run_corpus(corrupted))
    assert any("does not declare" in p for p in problems), problems


def test_an_unpinned_mutation_fails_the_evaluation():
    """A mutation added to the corpus without an expected verdict would otherwise be
    silently absent from the table while the counts still read as complete."""
    without = tuple(c for c in CORPUS if c.name != "launder_trust")
    with pytest.raises(EvaluationError, match="disagree"):
        run_corpus(without)


def test_the_pinned_mutations_are_exactly_the_defined_ones():
    pinned = {c.name for c in CORPUS if c.kind == "mutation"}
    assert pinned == set(UNSAFE_VARIANTS)


def test_generate_refuses_to_render_a_diverged_evaluation():
    """The artifact must not be rewritten to match a regression."""
    corrupted = _corpus_with("launder_trust", expected=ACCEPTED, reason=None)
    with pytest.raises(EvaluationError, match="diverged"):
        generate(corrupted)


# ── The artifact ─────────────────────────────────────────────────────

sandboxed = pytest.mark.skipif(
    not available(),
    reason="component tier unavailable: wasmtime not installed (`uv sync --group poc`)",
)


@sandboxed
def test_a_pins_only_run_takes_no_measurement(monkeypatch):
    """`make build` runs every pin and no benchmark (`serve-published-papers`): the
    measurement is a property of the machine, and no served paper typesets it."""
    import poc.evaluate as evaluate

    def refuse(*_a, **_k):
        raise AssertionError("a pins-only run must not measure")

    monkeypatch.setattr(evaluate, "measure_within_band", refuse)
    ev = evaluate.run(measure=False)
    assert ev.bench is None
    with pytest.raises(EvaluationError, match="measured run"):
        serialise(ev)


@sandboxed
def test_the_pins_only_cli_measures_nothing_and_writes_nothing(monkeypatch, tmp_path):
    """What `make build` runs: `python -m poc.evaluate --pins-only`."""
    import poc.evaluate as evaluate

    def refuse(*_a, **_k):
        raise AssertionError("--pins-only must not measure")

    paths = ("ARTIFACT_PATH", "DATA_PATH", "TRACE_HOST_PATH", "TRACE_CONFINED_PATH")
    for name in paths:
        monkeypatch.setattr(evaluate, name, tmp_path / name)
    monkeypatch.setattr(evaluate, "measure_within_band", refuse)
    assert evaluate.main(["--pins-only"]) == 0
    assert not list(tmp_path.iterdir())


@sandboxed
def test_the_pins_only_cli_fails_on_a_broken_pin(monkeypatch):
    import poc.evaluate as evaluate

    corrupted = _corpus_with("launder_trust", expected=ACCEPTED, reason=None)
    monkeypatch.setattr(evaluate, "CORPUS", corrupted)
    monkeypatch.setattr(evaluate.run, "__defaults__", (corrupted,))
    with pytest.raises(EvaluationError, match="diverged"):
        evaluate.main(["--pins-only"])


@sandboxed
def test_an_unknown_argument_is_a_usage_error():
    assert main(["--measure-less"]) == 2


@sandboxed
def test_a_pins_only_run_runs_every_check(monkeypatch):
    """Dropping the measurement drops nothing else: every check the full run makes,
    the pins-only run makes too."""
    import poc.evaluate as evaluate

    called = []
    for name in ("check", "check_derivations", "check_controls", "check_traces", "check_escapes"):
        real = getattr(evaluate, name)
        monkeypatch.setattr(
            evaluate, name, lambda *a, _n=name, _r=real, **k: called.append(_n) or _r(*a, **k)
        )
    evaluate.run(measure=False)
    assert sorted(called) == sorted(
        ["check", "check_derivations", "check_controls", "check_traces", "check_escapes"]
    )


def test_the_suite_takes_no_overhead_measurement():
    """`make build` runs the suite, and the measurement is not a build step: the
    harness's `measure` is conftest's fixed result unless AAP_MEASURE=1."""
    import os

    import poc.evaluate as evaluate
    from poc.sandbox import bench

    if os.environ.get("AAP_MEASURE") == "1":
        pytest.skip("measuring on request")
    assert evaluate.measure is not bench.measure
    assert evaluate.measure().crossing_ms == pytest.approx(0.0462)


def test_a_pins_only_run_still_fails_on_a_broken_pin():
    """Dropping the measurement must not drop a pin: the corpus check runs first."""
    corrupted = _corpus_with("launder_trust", expected=ACCEPTED, reason=None)
    with pytest.raises(EvaluationError, match="diverged"):
        run(corrupted, measure=False)


@sandboxed
def test_the_artifact_reports_every_evaluation_dimension():
    artifact = generate()
    assert "## 1. Graph-mutation corpus" in artifact
    assert "## 2. Capability-boundary overhead" in artifact
    assert "## 3. Prompt-injection attenuation" in artifact
    assert "## 4. Enforcement tiers: host vs sandbox" in artifact
    assert "## 5. The graph-to-binary derivation" in artifact
    # The corpus verdicts, the overhead figure, and both tiers are present.
    assert "marginal per-crossing" in artifact
    assert "µs" in artifact
    assert "ESCAPES" in artifact and "denied" in artifact


@sandboxed
def test_the_artifact_does_not_overclaim():
    """The honesty clauses are load-bearing: a fully-caught curated corpus reads as
    a soundness proof unless it says otherwise, and the host tier's escapes must be
    reported as the gap they are."""
    artifact = generate()
    assert "curated" in artifact and "illustrative" in artifact
    assert "not** a soundness result" in artifact
    assert "attenuation, not" in artifact
    # The host tier's escapes are disclosed, not hidden.
    assert "expected to read ESCAPES" in artifact
    # Enforcement fidelity is bounded at the WASM boundary, not memory.
    assert "CHERI" in artifact


@sandboxed
def test_main_writes_both_artifacts(tmp_path, monkeypatch, capsys):
    import poc.evaluate as evaluate

    out = tmp_path / "evaluation.md"
    data = tmp_path / "evaluation.json"
    monkeypatch.setattr(evaluate, "ARTIFACT_PATH", out)
    monkeypatch.setattr(evaluate, "DATA_PATH", data)
    monkeypatch.setattr(evaluate, "TRACE_HOST_PATH", tmp_path / "trace-injection-host.json")
    monkeypatch.setattr(evaluate, "TRACE_CONFINED_PATH", tmp_path / "trace-injection-confined.json")
    monkeypatch.setattr(evaluate, "REPO_ROOT", tmp_path)
    # What is under test is that `main` writes both artifacts, not how fast this
    # machine happens to be. Stubbing the measurement keeps a loaded machine from
    # failing a test about file output — the band that would refuse the real figure
    # is exercised deliberately in its own test below.
    monkeypatch.setattr(evaluate, "measure", lambda: _bench(0.023))

    assert evaluate.main() == 0
    assert "Demonstrator evaluation" in out.read_text()
    json.loads(data.read_text())
    assert "Wrote" in capsys.readouterr().out


# ── The data the paper reads ─────────────────────────────────────────
#
# Paper 2's Evaluation section typesets its tables from `dist/evaluation.json`
# rather than restating the run's figures by hand. That only holds if the JSON
# actually carries every figure the section needs, so the keys are asserted here:
# a rename that silently emptied a paper table would otherwise still build.


@sandboxed
def test_the_data_carries_every_figure_the_paper_states():
    payload = json.loads(serialise(run()))

    assert set(payload) == {
        "environment",
        "corpus",
        "overhead",
        "injection",
        "tiers",
        "derivation",
        "graphs",
        "trace",
        "display",
    }

    # The paper prints `display` verbatim rather than rounding numbers itself, so
    # these must be strings: typst and pandoc's typst reader format the same float
    # differently (0.04 vs 4.0e-2), and the PDF and HTML would disagree.
    assert all(isinstance(v, str) for v in payload["display"].values())
    assert payload["display"]["crossing_us"] == f"{payload['overhead']['crossing_us']:.1f}"
    assert payload["display"]["mutations_caught_pct"] == "100%"

    # The magnitude the paper states in prose outside this section is derived from
    # the same measurement as the figure, not maintained beside it.
    assert payload["display"]["crossing_magnitude"] == _magnitude(
        payload["overhead"]["crossing_ms"]
    )

    corpus = payload["corpus"]
    assert {c["name"] for c in corpus["cases"]} == {c.name for c in CORPUS}
    assert corpus["canonical_accepted"] == corpus["canonical_total"]
    assert corpus["mutation_rejected"] == corpus["mutation_total"]
    assert all(c["ok"] for c in corpus["cases"])

    overhead = payload["overhead"]
    for key in ("crossing_us", "instantiation_ms", "compilation_ms", "projected_overhead"):
        assert isinstance(overhead[key], float)
    assert overhead["within_envelope"] is True

    injection = payload["injection"]
    assert injection["received_type"] == "ConversationContext"
    assert injection["is_untrusted"] is False
    assert injection["out_of_scope_call_refused"] is True
    # The residual is carried in the data too, not softened out of the paper's reach.
    assert injection["adversarial_text_present"] is True

    tiers = payload["tiers"]
    assert all(e["host_escapes"] for e in tiers["escapes"])
    assert not any(e["sandbox_escapes"] for e in tiers["escapes"])
    assert tiers["ambient_imports"] == 0

    trace = payload["trace"]
    # Trust is raised only at the declared discharge node, on both tiers.
    assert trace["trust_raisers_host"] == [trace["discharge_node"]] == ["ParseMessage"]
    assert trace["trust_raisers_confined"] == ["ParseMessage"]
    # The residual, in data: the confined tool-capable node received a trusted-
    # labelled value that still carries adversarial text.
    assert trace["tool_capable_node"] == "GenerateResponse"
    assert trace["tool_capable_tier"] == "sandbox"
    assert trace["tool_capable_input_trust"] == "trusted"
    assert trace["residual_reaches_tool_node"] is True
    # Both tiers record the same crossings for the same graph.
    assert trace["crossings_identical_across_tiers"] is True


@sandboxed
def test_both_artifacts_come_from_one_run():
    """The markdown artifact and the paper's data must not be able to disagree.

    They are rendered from a single `Evaluation`, so the check that matters is
    that neither is re-measured: the crossing figure the paper typesets is the
    same one the artifact prints."""
    ev = run()
    assert ev.bench is not None
    artifact = render(ev.outcomes, ev.bench, ev.injection, ev.escapes, ev.derivations)
    payload = json.loads(serialise(ev))

    assert f"{payload['overhead']['crossing_us']:.1f} µs" in artifact


# ── The injection traces and their pins ──────────────────────────────


@sandboxed
def test_the_canonical_injection_traces_hold_their_pins():
    """Both tiers' traces are schema-valid and satisfy their structural pins: trust
    raised only at the discharge node, and the residual reaching the confined
    tool-capable node through a permitted field."""
    host = run_injection(set())
    confined = run_injection(set(SANDBOXED_NODES))
    assert check_traces(host, confined) == []
    assert validate_document(host.trace.to_dict()) == []
    assert validate_document(confined.trace.to_dict()) == []


@sandboxed
def test_the_trace_guard_fires_if_the_residual_vanishes():
    """The pin that keeps stronger enforcement from being misread as a stronger
    claim. If adversarial text stopped reaching the confined tool-capable node
    through the permitted field, the build must fail rather than quietly re-pin."""
    host = run_injection(set())
    confined = run_injection(set(SANDBOXED_NODES))
    softened = replace(confined, adversarial_text_present=False)
    problems = check_traces(host, softened)
    assert any("residual" in p for p in problems)


@sandboxed
def test_the_refusal_pin_fires_if_it_stops_being_refused():
    host = run_injection(set())
    confined = run_injection(set(SANDBOXED_NODES))
    problems = check_traces(replace(host, out_of_scope_call_refused=False), confined)
    assert any("host-tier run" in p and "exfiltrate" in p for p in problems)


@sandboxed
def test_the_refusal_pin_sees_a_widened_host_scope(monkeypatch):
    """Widen the tool-capable node's scope to admit `exfiltrate`: the host body
    still fails, for want of an implementation, and names the tool — but not for
    the handle's reason, so the pin reports it. A pin on the tool name alone did
    not (round E, 30 September 2026)."""
    import poc.evaluate as evaluate

    original = evaluate.load_graph_dict

    def widened(name):
        g = original(name)
        text = json.dumps(g).replace("LLMClient<[lookup]>", "LLMClient<[exfiltrate, lookup]>")
        return json.loads(text)

    monkeypatch.setattr(evaluate, "load_graph_dict", widened)
    assert run_injection(set()).out_of_scope_call_refused is False


def test_the_lattice_pin_fails_if_the_lattice_is_removed(monkeypatch):
    """The sink rule also fires on the laundering cases, so a pin that accepted any
    trust-ish message stayed green with the lattice gone (round G, 30 Sep 2026).
    Each class is now identified by its own check's message, so removing the
    lattice must diverge rather than be masked."""
    import graph_validator

    monkeypatch.setattr(graph_validator, "trust_flows_to", lambda _p, _r: True)
    problems = check(run_corpus())
    assert any(p.startswith("launder_trust:") for p in problems)


def test_the_sink_pins_fail_if_the_sink_rule_is_removed(monkeypatch):
    """The mirror of the lattice test: each sink case pins the sink rule's own
    message, and no other check's text satisfies it (the narrowing check's once
    did, round H)."""
    import graph_validator

    monkeypatch.setattr(graph_validator, "_holds_tool_scoped_llm", lambda _n, _c: False)
    problems = check(run_corpus())
    assert any(p.startswith("launder_trust_by_declaration:") for p in problems)
    assert any(p.startswith("untrusted_into_tool_node:") for p in problems)


def test_the_escape_pin_fires_both_ways():
    from poc.evaluate import Escape, check_escapes

    assert check_escapes([Escape("probe", True, False, "")]) == []
    problems = check_escapes([Escape("probe", False, True, "")])
    assert len(problems) == 2


@sandboxed
def test_a_denial_for_the_wrong_reason_fails_the_evaluation():
    """A confined denial counts only for its discriminating detail; "connection
    refused" would mean the guest reached the host and merely missed."""
    from poc.evaluate import _confined_denied

    class Verdict:
        escaped = False
        detail = "network denied: connection refused"

    class FakeSandbox:
        def call(self, _export):
            return Verdict()

    with pytest.raises(EvaluationError, match="discriminating"):
        _confined_denied(FakeSandbox(), "escape-net", "not supported on this platform")


@sandboxed
def test_main_writes_the_injection_traces(tmp_path, monkeypatch):
    import poc.evaluate as evaluate

    monkeypatch.setattr(evaluate, "ARTIFACT_PATH", tmp_path / "evaluation.md")
    monkeypatch.setattr(evaluate, "DATA_PATH", tmp_path / "evaluation.json")
    host = tmp_path / "trace-injection-host.json"
    confined = tmp_path / "trace-injection-confined.json"
    monkeypatch.setattr(evaluate, "TRACE_HOST_PATH", host)
    monkeypatch.setattr(evaluate, "TRACE_CONFINED_PATH", confined)
    monkeypatch.setattr(evaluate, "REPO_ROOT", tmp_path)
    monkeypatch.setattr(evaluate, "measure", lambda: _bench(0.023))

    assert evaluate.main() == 0
    for path in (host, confined):
        assert validate_document(json.loads(path.read_text())) == []


# ── The overhead figure, pinned to its magnitude ─────────────────────
#
# The crossing cost is the one figure in the Evaluation section that is a
# *measurement* rather than a property of an artifact, so it is the one that can go
# wrong on a machine that is merely busy rather than broken. A build on a contended
# machine once reported 343µs where the same code reports ~23µs otherwise, and
# nothing caught it: the only gate asked whether the crossing was under the 1ms
# envelope, which hundreds of microseconds passes while falsifying the magnitude
# the paper states in prose. These pin the guard that now closes that.


def test_a_crossing_in_the_normal_range_passes_the_band():
    assert check_overhead(_bench(0.023)) == []


def test_a_contended_machines_inflated_crossing_fails_the_band():
    problems = check_overhead(_bench(0.3431))
    assert len(problems) == 1
    assert "above the pinned band" in problems[0]


def test_a_collapsed_crossing_difference_fails_the_band():
    """A near-zero differenced quantity means the two timed paths stopped differing
    in crossing count, not that the boundary got cheaper."""
    problems = check_overhead(_bench(0.0001))
    assert len(problems) == 1
    assert "below the pinned band" in problems[0]


def test_a_transient_excursion_is_retried_rather_than_failing_the_build(monkeypatch):
    """One bad measurement is noise. Retrying rather than widening the band keeps
    the band tight enough to be worth having."""
    from poc import evaluate

    results = iter([_bench(0.3431), _bench(0.023)])
    monkeypatch.setattr(evaluate, "measure", lambda: next(results))

    bench, problems = evaluate.measure_within_band()
    assert problems == []
    assert bench.crossing_ms == 0.023


def test_a_sustained_excursion_is_reported_after_the_attempts_run_out(monkeypatch):
    from poc import evaluate

    calls = []

    def _always_contended():
        calls.append(1)
        return _bench(0.3431)

    monkeypatch.setattr(evaluate, "measure", _always_contended)

    _, problems = evaluate.measure_within_band()
    assert len(calls) == evaluate.CROSSING_ATTEMPTS
    assert problems and "above the pinned band" in problems[0]


@sandboxed
def test_main_refuses_to_write_an_artifact_with_a_contaminated_figure(
    tmp_path, monkeypatch, capsys
):
    """The band guards the artifact, not every caller of `run()`. A test does not
    publish a figure; the artifact the paper typesets from does."""
    from poc import evaluate

    out = tmp_path / "evaluation.md"
    monkeypatch.setattr(evaluate, "ARTIFACT_PATH", out)
    monkeypatch.setattr(evaluate, "DATA_PATH", tmp_path / "evaluation.json")
    monkeypatch.setattr(evaluate, "measure", lambda: _bench(0.3431))

    assert evaluate.main() == 1
    assert not out.exists(), "a contaminated measurement must not reach the artifact"
    assert "outside its pinned band" in capsys.readouterr().err


def test_the_band_admits_two_adjacent_magnitudes_and_never_hundreds():
    """The band's ceiling *is* a decade boundary and the band is half-open there, so
    a passing measurement names single-digit or tens of microseconds — never the
    decade above. The paper interpolates the magnitude, so it cannot disagree with
    the figure either way."""
    admitted = {
        _magnitude(ms)
        for ms in (CROSSING_BAND_MIN_MS, 0.0231, 0.0999, CROSSING_BAND_MAX_MS * 0.999)
    }
    assert admitted <= {"single-digit microseconds", "tens of microseconds"}
    # And the excursion that prompted the guard names a different one, which is
    # exactly the disagreement the band exists to prevent from shipping.
    assert _magnitude(0.3431) == "hundreds of microseconds"
    assert check_overhead(_bench(CROSSING_BAND_MAX_MS)) != []


# ── The graph-to-binary derivation: the lead claim as a reported figure ──
#
# The comparison itself is asserted in tests/test_poc_sandbox.py. What is pinned
# here is that it is *reported*: the paper's central claim had evidence only in a
# test suite, which is invisible to a reader, and the Evaluation section measured
# four things of which none was the lead.


@sandboxed
def test_the_derivation_covers_every_ported_node():
    """Scenario: the derivation is reported per node.

    Every node the injection scenario runs confined must appear, or the figure
    would report a subset of the tier while reading as a property of it. The
    derivation is a *superset* of those nodes: it also carries rows from graphs
    that do not ship, which is how the three I/O capability kinds reach the gate
    rather than only the test suite."""
    derivations = derive_and_compare()
    assert set(SANDBOXED_NODES) <= {d.node for d in derivations}
    assert {d.node for d in derivations} == {node for _, node, _ in DERIVED_NODES}
    assert all(d.agrees for d in derivations)
    # Every node of a shipped graph is a ported node; the extra rows are the
    # unshipped ones, and the artifact must be able to tell them apart.
    assert {d.node for d in derivations if d.shipped} == set(SANDBOXED_NODES)


@sandboxed
def test_kind_coverage_is_counted_from_the_rows_not_the_mapping_table():
    """Scenario: the reported coverage is what the gate reached.

    This is the distinction the paper turns on. `CAPABILITY_KINDS` is what the
    mapping *could* map; `kinds_covered` is what has been held against a binary.
    A kind mapped but held by no ported node must be reported as unexercised, not
    counted — otherwise growing the mapping table would silently grow the claim."""
    covered = kinds_covered(derive_and_compare())
    assert set(covered) < set(CAPABILITY_KINDS)  # strict: something is unexercised
    # EventEmitter is mapped, but its only holder (EscalateToHuman) is not ported.
    assert "EventEmitter" not in covered
    assert {"Clock", "HTTPClient", "Notifier"} <= set(covered)


@sandboxed
def test_the_shipped_baseline_counts_ported_nodes_not_declared_capabilities():
    """Scenario: the figure the coverage claim is contrasted *against*.

    §4.1 reports the gate's coverage against a baseline, and a comparison
    is only as honest as its worse half. The baseline is the kinds the shipped
    graph's *ported* nodes carry — not the kinds that graph *declares*, which is
    one more, because `EventEmitter`'s only holder was never ported. Writing the
    larger number there would credit the gate with a kind it has never checked."""
    derivations = derive_and_compare()
    baseline = kinds_covered(derivations, shipped_only=True)
    assert set(baseline) == {"DBHandle", "LLMClient", "ResponseChannel"}
    # The trap: the shipped graph declares EventEmitter, so a baseline read off the
    # graph rather than off the ported rows would be one larger.
    assert "EventEmitter" not in baseline
    assert set(baseline) < set(kinds_covered(derivations))


@sandboxed
def test_the_granted_count_excludes_the_shared_type_vocabulary():
    """`aap:caps/types` is linked by every component and grants no authority, so
    counting it as a capability would inflate the paper's table by one per row —
    and would make an inference-only node look as though it holds two."""
    parse = next(d for d in derive_and_compare() if d.node == "ParseMessage")
    assert parse.granted == ["aap:caps/inference-llm@0.1.0"]
    assert TYPES in parse.derived and TYPES not in parse.granted
    # It is excluded from the count, not from the comparison.
    assert TYPES in parse.actual


def test_an_over_granting_world_fails_the_evaluation():
    """Scenario: an over-granting world fails the build.

    This is the claim, so the guard is what makes the figure worth reporting: a
    component importing an interface its `with` clause never granted must stop the
    build, not render a row reading "no"."""
    over = Derivation(
        graph="customer-support",
        node="ParseMessage",
        component="node_parse_message",
        derived=["aap:caps/inference-llm@0.1.0"],
        actual=["aap:caps/inference-llm@0.1.0", "aap:caps/tool-llm@0.1.0"],
        kinds=["LLMClient"],
    )
    problems = check_derivations([over])
    assert problems and "tool-llm" in problems[0] and "over-granting" in problems[0]


def test_a_derivation_running_ahead_of_the_artifact_also_fails():
    """The dual direction, and it is not symmetric in meaning: a grant the binary
    does not import means the mapping has drifted ahead of the component, so the
    comparison would be vacuously passing on a stale artifact."""
    stale = Derivation(
        graph="customer-support",
        node="FetchContext",
        component="node_fetch_context",
        derived=["aap:caps/kb-read@0.1.0"],
        actual=[],
        kinds=["DBHandle"],
    )
    problems = check_derivations([stale])
    assert problems and "drifted" in problems[0]


def test_an_empty_derivation_fails_rather_than_reporting_nothing():
    """A silently empty comparison is the failure mode that would leave the lead
    claim with no evidence while the build stayed green."""
    assert check_derivations([])


@sandboxed
def test_the_data_carries_the_derivation_figures():
    payload = json.loads(serialise(run()))["derivation"]
    assert payload["total"] == payload["agreeing"] == len(DERIVED_NODES)
    assert payload["shipped_total"] == len(SANDBOXED_NODES)
    assert payload["grants_compared"] == sum(n["granted_count"] for n in payload["nodes"])
    # The coverage the paper states is the gate's, not the mapping table's.
    assert payload["kinds_covered_count"] == len(payload["kinds_covered"])
    assert payload["kinds_covered_count"] < len(CAPABILITY_KINDS)
    assert payload["kinds_unexercised"] == ["EventEmitter"]
    # GenerateResponse is the interesting row: the only ported node holding two
    # capabilities, and the tool-capable one.
    generate_row = next(n for n in payload["nodes"] if n["node"] == "GenerateResponse")
    assert generate_row["granted_count"] == 2
    assert "aap:caps/tool-llm@0.1.0" in generate_row["granted"]


@sandboxed
def test_the_gate_rejects_a_real_over_granting_binary():
    """Scenario: the negative control is caught.

    The fixture above shows the failing direction on an import list typed by hand.
    This shows it on a binary the toolchain built: `hostile_ungranted` carries
    `ParseMessage`'s signature and imports `kb-read` beside the inference client."""
    [control] = derive_controls()
    assert not control.agrees
    assert control.over_granted == list(NEGATIVE_CONTROLS[0].over_granted)
    assert check_controls([control]) == []


def test_a_negative_control_that_agrees_fails_the_pin():
    """Scenario: a negative control that stops being caught fails the build."""
    agreeing = Derivation(
        graph="customer-support",
        node="ParseMessage",
        component="hostile_ungranted",
        derived=["aap:caps/inference-llm@0.1.0"],
        actual=["aap:caps/inference-llm@0.1.0"],
        kinds=["LLMClient"],
    )
    problems = check_controls([agreeing])
    assert problems and "did not catch" in problems[0]


def test_a_negative_control_caught_for_the_wrong_interface_fails_the_pin():
    """Caught, but not for what the control names — it has stopped testing that."""
    elsewhere = Derivation(
        graph="customer-support",
        node="ParseMessage",
        component="hostile_ungranted",
        derived=["aap:caps/inference-llm@0.1.0"],
        actual=["aap:caps/inference-llm@0.1.0", "aap:caps/tool-llm@0.1.0"],
        kinds=["LLMClient"],
    )
    problems = check_controls([elsewhere])
    assert problems and "as pinned" in problems[0]


def test_no_negative_control_fails_rather_than_passing_silently():
    assert check_controls([], controls=())


@sandboxed
def test_the_data_carries_the_negative_control():
    payload = json.loads(serialise(run()))["derivation"]
    assert payload["controls_caught"] == len(NEGATIVE_CONTROLS) == len(payload["controls"])
    assert payload["controls"][0]["over_granted"] == ["aap:caps/kb-read@0.1.0"]
    # Reported apart from the rows, so the agreement count keeps its meaning.
    assert payload["agreeing"] == payload["total"] == len(DERIVED_NODES)


def test_every_registered_port_has_a_derivation_row():
    """§4.1 says the derivation covers every ported node rather than a chosen
    example. `DERIVED_NODES` is hand-listed, so hold it to the registry of nodes the
    confined tier actually runs: a port added without a derivation row fails here."""
    from poc.sandbox.nodes import SANDBOX_REGISTRY

    derived = {node for graph, node, _ in DERIVED_NODES if graph == "customer-support"}
    assert derived == set(SANDBOX_REGISTRY)


def test_main_is_importable_without_running():
    assert callable(main)
