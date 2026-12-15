# The weave: one system, specified at the architecture level, built before it is measured

> **Status: proposed, not approved.** Written on 15 December 2026 at the author's request,
> after a discussion of the next phase. It merges four open changes, which were proposed
> and never started: `add-resource-budgets`, `add-contract-composition-check` and
> `add-proved-cores` (all 18 November 2026), and `try-agent-language-experiments`
> (15 December 2026). Their last text is at the git tag `open-changes-before-weave`.
> Nothing is implemented before task 0.1, and nothing starts before Paper 5 is published.

## Why

**The claim** (agreed with the author, 15 December 2026; `docs/ROADMAP.md`):

> For every property the graph can state, a human reading a node's code learns nothing
> that reading the graph and its proof receipts does not already tell them. Those
> properties are what each node may touch (authority), where each value may flow
> (provenance and trust), what each node computes (its contract) and how much it may spend
> (its budget). A machine check of the graph, plus a kernel-checked proof of each node
> against statements generated from that graph, establishes each of them for every input
> and every model reply.

It is bounded, in the claim and not after it, by three things:
- **Whether the specification is adequate.** This is where the human's work moves: to the
  architecture level, which is the thesis.
- **The trusted base:** the gate, the Lean kernel, the Rust-to-Lean translation, wasmtime
  and the host handles.
- **What the vocabulary cannot state:** quality of an answer, timing, side channels, and
  the free-text residual.

**Why one change.** Papers 4 and 5 built and fixed the system while measuring it, and
each fix during a run cost a run (Paper 5's amendment, its post-run mechanism flaws, its
by-construction zeros). The author's direction: build a complete system first, then run
experiments against it, none before. The four open changes are strands of that one system,
and they depend on each other: proved call bounds narrow budgets, proved `ensures` let a
discharged edge drop its run-time check, and the instrumentation is how every strand is
measured.

**Why it gives the programme a failing baseline.** Without the gate, a defective node body
ships. The claim predicts that every defect a code reader can find, inside the vocabulary,
is also caught at the architecture level. So the one experiment at the end has something
to lower, which AgentDojo's attacks on current models did not give Papers 4 and 5.

## What Changes

Six strands, built in this order, each with its own verification before the next leans on
it:

1. **Instrumentation** (new, from Paper 5's failures). An effect log with values at every
   crossing, from which every outcome counter is computed. One table of who writes each
   field. Grant forms enumerated from the grammar, with every rewrite held by property
   tests. Coverage reports from the log.
2. **Budgets as capability scopes** (was `add-resource-budgets`, unchanged in scope).
3. **Contract composition along edges** (was `add-contract-composition-check`, unchanged).
4. **Proved cores** (was `add-proved-cores`), plus:
   - **receipts**, after Anneal's: per node, what is proven, what is assumed and what is
     not, which is the artifact a human reads instead of the code;
   - **an Anneal check**: whether google/anneal (alpha) can prove the three spiked cores,
     as an independent second verifier. Aeneas stays the primary route (design D3).
5. **Reflection for developer agents** (the useful part of `try-agent-language-experiments`):
   a per-node module generated from the graph, describing authority and never granting it.
6. **The pipeline end to end**: architect writes the graph; a developer agent writes the
   body and its proof against the generated statements; the gate checks body, proof and
   budget; escalation is a change to the graph, which goes back through review.

Then **one experiment**, designed against the finished system and held to AGENTS.md's five
pre-registration steps: seeded and agent-written defects in node bodies, code readers
against the architecture-level checks.

## Capabilities

### New Capabilities

- `experiment-instrumentation`: the effect log, the field-writer table, generated grant
  forms with property tests, and coverage.
- `resource-budgets`: as `add-resource-budgets` proposed it.
- `contract-composition`: as `add-contract-composition-check` proposed it.
- `proved-cores`: as `add-proved-cores` proposed it.

### Modified Capabilities

- `node-generation`: a generated reflection module for each node.

## Not in this change

- **The second-language spike** (`try-agent-language-experiments` 2.x): dropped. "The gate
  passes a component from another language" holds by construction, since the gate never
  reads source. The Blood watch entry (its 1.1–1.2) stays as a few lines in
  `docs/PRIOR-ART.md`, done under strand 5.
- **The reflection pilot** (its 3.3–3.5) and **the agent-proof registered run**
  (`add-proved-cores` 3.1): no experiment runs before the system is complete. Both become
  candidates for the one experiment, decided at task 7.1.
- **No paper text**, and no model run, before task 7.
- **Paper 2's figures do not move** (`tests/test_paper2_figures_pinned.py`), nor Paper 5's
  once it is published.

## Impact

- **Code:** `poc/trace.py` and the handles (the effect log), `poc/architect/valueflow.py`
  and both domains' classifiers (the field table), `scripts/type_parser.py`,
  `scripts/graph_validator.py`, `poc/handles.py`, `poc/llm.py`, `poc/sandbox/host.py`,
  `poc/attenuate.py`, `poc/sandbox/rust/` (cores split from bodies), a `proofs/` tree, and
  `Makefile` (opt-in `make proofs`).
- **Removes** four change directories, merged here; their text is at the tag.
- **End condition:** strands 1–6 built and verified, `make build` green, and the
  experiment's registration put to the author; the experiment itself may be its own change.
