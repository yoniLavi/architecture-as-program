# Design

## Context

- **What Paper 5 taught** (its tasks 2.7 (h) and 4.1). Six classes of failure reached a
  registered run: a counter that missed a handle kind, a rewrite that swapped a set, a
  classifier that classed outsider fields as structured, security zeros that held by
  construction, a harness fault mid-run, and a model that treated a trial's two graphs as
  independent. Four of the six were hand-written, per-case code missing a case. Strand 1
  exists to make those four mechanical.
- **The spikes** (`openspec/changes/archive/2026-11-18-explore-specified-architecture`):
  S1 (budgets), S2 (contract composition), S3 and S4 (proofs via Charon/Aeneas into Lean,
  a call bound, a hardened gate). Each has a `RESULT.md`. The three implementation changes
  were proposed from them and never started.
- **google/anneal** (read 15 December 2026, alpha, `0.2.0-alpha`): a Rust verifier that
  captures MIR from a pinned `rustc` and transcribes it to Lean 4, with no Aeneas or Charon
  on its core path (an Aeneas bridge is planned). Its trust model is close to our
  hardened gate: statements may use only symbols from trusted and spec modules; `sorry`,
  custom axioms and `native_decide` are refused at kernel replay; proof terms can be
  replayed in independent kernels; elaboration is sandboxed (`rustc` is not). It emits a
  **receipt** of what is proven, assumed and not. Its limits for us: an x86-64 Linux
  profile (we ship wasm), no model of calls to a host interface (only panic and abort),
  and a small verified subset of Rust. Its threat model states that adversarial spec
  weakening cannot be caught automatically, so spec review is human work.

## Decisions

**D1. The claim bounds the build.** A strand is in scope only if it adds a property the
graph can state, or makes one checkable or measurable. Everything else waits.

**D2. Instrumentation first.** Every later strand is verified through the effect log and
coverage reports, so they are built before anything that would be measured by them.

**D3. Aeneas primary; Anneal as a check and as the receipt model.**
- S3's key result, a core correct for every `Host` (every model and knowledge base), needs
  calls to an abstract host interface, which Anneal does not model today.
- Anneal proves the native compilation; we ship wasm. A proof through Anneal is about a
  different compilation of the same source, and is stated so.
- So the gate keeps the Aeneas route. Task 4.4 checks whether Anneal can prove the three
  spiked cores; if it can, a core proved both ways has two independent verifiers.
- The receipt is adopted regardless: per node, generated statements, what is proven, and
  what is assumed (the trusted base, any unproved shell).

**D4. Merged tasks keep their text.** Each merged change's tasks are carried under its
strand with its original number (`B` budgets, `C` composition, `P` proofs), so nothing
approved in them is lost or reworded.

**D5. No experiment before strand 6.** Pilots inside a strand are model-free (stand-ins,
fixtures, stress passes). Any model call before task 7 needs the author's explicit go.

## Risks / Trade-offs

- **The weave is large.** It is built strand by strand, each verified, so a stop at any
  strand leaves a working system. The risk is time, not a broken tree.
- **The claim may be false in an interesting place.** A defect a code reader finds that
  the checks miss, inside the vocabulary, falsifies it. That is the experiment's point,
  and the reason the vocabulary's boundary is stated in the claim.
- **Proof effort.** S4's pilot reached gate-accepted proofs in 20 of 29 trials. A node
  without a proof keeps its run-time checks; the receipt says it is unproved.

## Open Questions

1. **Strand order after instrumentation:** budgets, composition, proofs, reflection,
   pipeline (recommended, since proofs narrow budgets and discharge edges)?
2. **The merged `add-proved-cores` open questions**, put to the author with the questions
   tool at task 0.1, with their original recommendations:
   - *What does a proof earn in the graph?* Recommended: a proved `requires` on a
     discharged edge may skip its run-time check; every other run-time check stays.
   - *Must `make build` run the prover?* Recommended: no; an opt-in `make proofs`, and
     `make build` checks committed proofs' hashes against their statements.
   - *Agent-written proofs as evidence?* Recommended then: a registered run. Now folded
     into the one experiment (task 7.1).
   - *Which nodes after the three spiked ones?* Recommended then: the feed-triage
     service's capability holders. With that service archived, this is re-asked: the
     banking library's writers are the natural next set.
3. **Anneal:** a check only (recommended), or a commitment to switch if it can prove the
   cores?
4. **The experiment's shape** (task 7.1): code readers against the architecture-level
   checks, over seeded and agent-written defects. Decided after strand 6, not now.
