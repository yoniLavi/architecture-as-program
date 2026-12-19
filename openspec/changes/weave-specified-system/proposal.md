# The weave: one system, specified at the architecture level, built before it is measured

> **Status: approved by the author, 19 December 2026** (tentatively 15 December, final
> after the further review pass; `tasks.md` 0.1). Written on 15 December 2026 at the author's request,
> after a discussion of the next phase. It merges four open changes, which were proposed
> and never started: `add-resource-budgets`, `add-contract-composition-check` and
> `add-proved-cores` (all 18 November 2026), and `try-agent-language-experiments`
> (15 December 2026). Their last text is at the git tag `open-changes-before-weave`.
> Its open questions were answered by the author the same day (design D9–D15). Revised
> the same day after a critical review, which the author accepted: the claim is
> scoped to what it can establish, the experiment is designed first, a provenance strand
> is added, and Paper 1's thesis is checked against the strands (design, "Against Paper
> 1"). Nothing is implemented before task 0.1, and nothing outside `openspec/` and `docs/`
> starts before `add-lab-notebook` is implemented and archived (revised 18 December
> 2026: the author folded the draft Paper 5, *Bound to the Value*, into this change's
> paper, which reclaims the ordinal 5, and then decided that experiments close with lab
> notebook entries that no paper cites; the draft becomes notebook entry 01, and in new
> writing it is the former grants paper).

## Why

**The claim** (agreed with the author, 15 December 2026; `docs/ROADMAP.md`):

> For every property the graph can state, a human reading a node's code learns nothing
> that reading the graph and its receipts does not already tell them. Those properties
> are what each node may touch (authority), where each value may flow (provenance and
> trust), what each node computes (its contract) and how much it may spend (its budget).
> A machine check of the graph, plus a kernel-checked proof of each node against
> statements generated from that graph, establishes authority, contract and budget for
> every input and every model reply, for the nodes on the confined tier. Provenance is
> checked over generated inputs, and is not proved in this change (design D8).

It is bounded, in the claim and not after it, by five things:
- **Whether the specification is adequate.** This is where the human's work moves: to the
  architecture level, which is the thesis.
- **The trusted base:** the graph's machine check (the validator, `type_parser` and the
  derivation gate in `poc/sandbox/interfaces.py`), the statement and prose generator, the
  proof gate and its sandbox, the Lean kernel, the Rust-to-Lean translation (Charon and
  Aeneas, and Aeneas's Lean library, which the gate's audit does not re-check), `rustc`
  and `wit-bindgen` compiling the proved source to the shipped wasm, wasmtime, and the
  host handles; for provenance, also the classifier and its field table. Every node's
  unproved shell is outside the proof, held only by differential tests, and its receipt
  says so. Host-tier nodes (the library's pure `Start`, selectors and `Compose`) are held
  by host discipline only.
- **What the vocabulary cannot state:** quality of an answer, timing, side channels, and
  the free-text residual.
- **Who reads.** "A human reading" is the claim. An experiment whose code readers are
  models measures a proxy for it, and says so. Readers from the developer's own model
  family give diversity, never independence, and a defect neither they nor the checks
  find is invisible to the measure.
- **On whose behalf.** Authority is per node, not per user: no handle is bound to a
  principal, so a confused deputy acting for the wrong user is outside the claim (design
  D15).

**Inside the vocabulary the claim mostly holds by construction.** If a property is stated
and proved, reading the code adds nothing about it, and an escape could only be a fault in
the trusted base. So the finding worth having is **coverage**: of the defects that code
readers find, what share the vocabulary can state at all, and what stating and proving it
costs. That is the experiment's primary outcome (design D6). The weave widens the
vocabulary where review showed it was thinnest. The contract language gains one
relational form, so a guarantee survives a pass-through node and a payment can be tied to
its input (S2's finding).

**Why one change.** Papers 4 and 5 built and fixed the system while measuring it, and
each fix during a run cost a run (the former grants paper's amendment, its post-run mechanism flaws, its
by-construction zeros). The author's direction: build a complete system first, then run
experiments against it, none before. The strands depend on each other: proved call bounds
narrow budgets, proved `ensures` let a discharged edge drop its run-time check, and the
instrumentation is how every strand is measured. **The experiment is designed first and
run last.** Its design (task 0.2) bounds the build: instrumentation and provenance are
built regardless, and any other strand it does not need waits (design D1).

**Why it gives the programme a failing baseline.** Without the gate, a defective node body
ships. So the one experiment at the end measures something that can come out low: the
share of the defects code readers find that the vocabulary can state at all (design D6).
AgentDojo's attacks on current models gave Papers 4 and 5 nothing comparable.

## What Changes

Task 0.2 designs the experiment before any strand is built, to the depth of AGENTS.md's
falsifiability step. It fixes the domain or domains, the defect corpus, who the code
readers are, and, for each outcome, a model-free case where it comes out the other way.
Then seven strands, built in this order, each verified before the next leans on it:

1. **Instrumentation** (new, from the former grants paper's failures). An effect log with values at every
   crossing, from which every outcome counter is computed. **Replay from the log**: a run
   replayed from its log alone must reproduce it, so a crossing the log missed is found by
   divergence rather than by review (this is also Paper 1's boundary event log). One table
   of who writes each field. Grant forms enumerated from the grammar, with every rewrite
   held by property tests. Coverage reports from the log.
2. **Budgets as capability scopes** (was `add-resource-budgets`, unchanged in scope,
   except that a spent bound grant stays a refusal, design D17).
3. **Contract composition along edges** (was `add-contract-composition-check`), plus **one
   relational atom form** (`out.f == in0.g`), decided by union-find over paths, still
   without a solver.
4. **Provenance as a checked property** (new; the claim names provenance, and no strand
   held it). A noninterference check: vary every content-class source and require every
   prompt- or structured-class writer value to stay unchanged. The classifier learns
   control dependence (a selector choosing by content). The validator is fuzzed over
   generated graphs against a running oracle, and the classifier's classes on the same
   graphs are held by the noninterference check (Paper 1's "fuzzing of the wiring
   checker", a Phase 1 item in its Technical Note A; Paper 2's "Not attempted"). A Lean
   proof of the classifier is not in scope; the receipt says "checked", never "proved".
5. **Proved cores** (was `add-proved-cores`), plus:
   - **receipts**, after Anneal's: per node, what is proven, what is checked, what is
     assumed and what is not. This is the artifact a human reads instead of the code;
   - **the banking library's writers proved** after the spiked three, for "the body
     never attempts any other payment" (a bind already enforces the payment at run time;
     no defence against a wrong input is claimed), with an early feasibility probe right
     after instrumentation on one writer and one node with real logic (design D11, D13,
     D16);
   - **every run-time check kept**, proved or not, so a check that fires on a proved
     property exposes a trusted-base fault (design D9).
   google/anneal is not tried; a watch entry records what would change that (design D12).
6. **Reflection for developer agents** (the useful part of `try-agent-language-experiments`),
   kept only if task 0.2 needs it (it did not: deferred, design D18): a per-node module generated from the graph, describing
   authority and never granting it.
7. **The pipeline end to end**: architect writes the graph; a developer agent writes the
   body and its proof against the generated statements; the gate checks body, proof and
   budget; escalation is a change to the graph, which goes back through review, shown to
   the reviewer as a graph diff with its receipts (escalation deferred by task 0.2, design
   D18; the developer step is kept).

Then **the one experiment**, as designed at 0.2 and held to AGENTS.md's five
pre-registration steps.

## Capabilities

### New Capabilities

- `experiment-instrumentation`: the effect log, replay from it, the field-writer table,
  generated grant forms with property tests, and coverage.
- `resource-budgets`: as `add-resource-budgets` proposed it.
- `contract-composition`: as `add-contract-composition-check` proposed it, plus the
  relational atom.
- `value-provenance`: the noninterference check, control dependence, the fuzzed wiring
  checker, and the proved-or-checked rule for receipts.
- `proved-cores`: as `add-proved-cores` proposed it, plus two requirements: a proof never
  removes a run-time check (design D9), and a stale proof fails the build (D10).

### Modified Capabilities

- `node-generation`: a generated reflection module for each node (conditional on 0.2).

## Not in this change

- **The second-language spike** (`try-agent-language-experiments` 2.x): dropped. "The gate
  passes a component from another language" holds by construction, since the gate never
  reads source. The Blood watch entry (its 1.1–1.2) stays as a few lines in
  `docs/PRIOR-ART.md`, done under strand 6 or on its own.
- **The reflection pilot** (its 3.3–3.5) and **the agent-proof registered run**
  (`add-proved-cores` 3.1): no experiment runs before the system is complete. Both are
  candidates for the one experiment, decided at task 0.2.
- **Live operation of the feed-triage service.** It stays closed and the recorder stays
  stopped. Its graph may be used as a second, model-free domain if task 0.2 chooses it
  (design D7).
- **From Paper 1's thesis, recorded as out of scope** (design, "Against Paper 1"): binding
  a handle to a principal, time and the FRP semantics of signals, OS compartments and
  CHERI, distributed ambient authority, graph and type-system evolution, and a proof of
  the graph-to-wasm compilation.
- **No paper text before task 8**, and no model run before it without the author's
  explicit go (design D5).
- **Paper 2's figures do not move** (`tests/test_paper2_figures_pinned.py`), nor the
  former grants paper's evidence (`dist/grants.json`, `tests/test_grants_entry_pinned.py`),
  from which this change's paper may restate figures (it never cites the entry).
- **The paper itself.** Paper 5 is written after the experiment, probably in a change
  of its own, and only if the results give it an argument (`add-lab-notebook`:
  experiments do not imply papers). It draws on notebook entries, this change's and the
  former grants paper's (entry 01), cites none of them, and restates in its own text
  whatever it relies on. Its design decides what that is. It meets AGENTS.md's rule
  that an abstract and introduction stand alone.

## Impact

- **Code:** `poc/trace.py` and the handles (the effect log and replay),
  `poc/architect/valueflow.py` and the former grants paper's two classifiers, banking and workspace (the
  field table, control
  dependence), `poc/contracts.py` and the implication check (the relational atom),
  `scripts/type_parser.py`, `scripts/graph_validator.py`, `poc/handles.py`, `poc/llm.py`,
  `poc/sandbox/host.py`, `poc/attenuate.py`, `poc/sandbox/rust/` (cores split from
  bodies), a `proofs/` tree, a graph generator under `tests/`, and `Makefile` (opt-in
  `make proofs`).
- **Removes** four change directories, merged here; their text is at the tag.
- **End condition:** the strands that task 0.2 keeps are built and verified, `make build`
  is green, and the experiment's registration is put to the author; the experiment itself
  may be its own change.
