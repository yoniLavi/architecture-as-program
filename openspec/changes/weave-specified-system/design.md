# Design

## Context

- **What the former grants paper taught** (its tasks 2.7 (h) and 4.1). Six classes of failure reached a
  registered run: a counter that missed a handle kind, a rewrite that swapped a set, a
  classifier that classed outsider fields as structured, security zeros that held by
  construction, a harness fault mid-run, and a model that treated a trial's two graphs as
  independent. Four of the six were hand-written, per-case code missing a case. Strand 1
  exists to make those four mechanical. The former grants paper's own figures were recounted from its raw
  call logs before its DOI (`add-paper-5` 4.1a, 32 of 32 agree), a model-free miniature of
  task 1.2.
- **The spikes** (`openspec/changes/archive/2026-11-18-explore-specified-architecture`):
  S1 (budgets), S2 (contract composition), S3 and S4 (proofs via Charon/Aeneas into Lean,
  a call bound, a hardened gate). Each has a `RESULT.md`. The three implementation changes
  were proposed from them and never started. S2's real finding is that a guarantee does
  not survive a pass-through node, because the vocabulary cannot relate a node's output to
  its input; it named a relational atom as the way out.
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
- **The review of this change** (15 December 2026, accepted by the author). Inside the
  vocabulary the claim mostly holds by construction; the vocabulary is thin where the
  slice's defects lived; the claim named provenance and no strand held it; the trusted
  base omitted the compiler; the experiment was designed last, so the claim, which is
  broad, was all that bounded the build.

## Decisions

**D1. The experiment bounds the build.** Instrumentation (strand 1) and provenance
(strand 4) are built regardless: every measurement rests on the first, and the claim's
provenance clause on the second. Every other strand (budgets, composition, proofs beyond
the 1.8 probe, reflection, the pipeline) is in scope only if the experiment designed at
task 0.2 needs it, and waits otherwise. The Anneal check is dropped (D12). *(Revised 15
December 2026 on the author's answer: the earlier "or it makes a property of the claim
checkable" admitted every strand, so the experiment bounded nothing.)*

**D2. Instrumentation first.** Every later strand's run-time behaviour is verified through
the effect log and coverage reports (a proof is verified by the gate), so they are built before anything that would be measured by them. The
log's completeness is itself checked by replay (strand 1), not by review.

**D3. Aeneas primary; Anneal's receipt adopted** (the Anneal check is dropped, D12).
- S3's key result, a core correct for every `Host` (every model and knowledge base), needs
  calls to an abstract host interface, which Anneal does not model today.
- Anneal proves the native compilation; we ship wasm. A proof through Anneal is about a
  different compilation of the same source, and is stated so. Through Aeneas, too, a proof
  is about the Rust source: `rustc` and `wit-bindgen` are in the trusted base.
- So the gate keeps the Aeneas route. Anneal was to be tried as a second verifier; it is
  dropped and watched instead (D12).
- The receipt is adopted regardless: per node, generated statements, what is proven, what
  is checked, and what is assumed (the trusted base, any unproved shell).

**D4. Merged tasks keep their text.** Each merged change's tasks are carried under its
strand with its original number (`B` budgets, `C` composition, `P` proofs), so nothing
approved in them is lost or reworded.

**D5. No experiment before the pipeline is built.** Pilots inside a strand are model-free
(stand-ins, fixtures, stress passes). Any model call before task 8 needs the author's
explicit go. Designing the experiment (task 0.2) is not running it. The implementing
agent writing proofs in session (1.8, P2.2, 5.2) is building, not a run, and needs no go
(the author, 15 December 2026: "I don't want to be a blocker in any loop"); such proofs
are never evidence, and no rate, effort or success count from them is reported. Measuring
agent-written proofs belongs to the experiment alone.

**D6. The primary outcome is coverage, not catch rate inside the vocabulary.** For seeded
and agent-written defects in node bodies, the experiment measures what share the
vocabulary can state, what share the architecture-level checks then catch, and what
stating and proving it cost (statement lines, proof effort, gate refusals). A defect a
code reader finds inside the vocabulary that the checks miss is a trusted-base fault, and
is reported as such. Registering "every in-vocabulary defect is caught" as a prediction
would repeat the former grants paper's by-construction zeros. A falsifying case for that prediction exists
only as a planted fault in the trusted base, so it is registered as a check of the gate,
labelled so. **Coverage is fixed before the run** (the author, 15 December 2026). Task 0.2
must set: (i) a seeding method independent of the vocabulary (mutation operators, or
defects drawn from earlier records), so the seeder does not choose the share; (ii) a
mechanical in-vocabulary test: a statement in the vocabulary exists that the reference
body satisfies and the defective one violates, checked by the evaluator or the gate, so
no defect is labelled by hand after the run; (iii) bodies sampled before the gate, since
after it every in-vocabulary defect is already refused; (iv) a registered threshold or
contrast for coverage, so the outcome can come out the other way. **A second measure
needs no code readers.** Two bodies generated
independently and both proved against one statement are compared differentially. Where
they differ observably, the statement leaves slack, and that slack is the vocabulary's
edge, measured. This is Paper 1's "contract incompleteness" problem (Technical Note A).

**D7. Banking is the primary domain; the feed-triage graph is a candidate second one,
model-free.** The pipeline, the architect and the provenance classifier all run on
banking. But banking's motivating defects (a wrong payee read from a bill) are mostly at
the vocabulary's edge. The feed-triage graph has more properties the vocabulary can state:
bounded summaries, dedupe, request budgets. Its nodes are where S3 proved cores. Using its
graph as a fixture needs no live operation, no recorder and no feeds. The service stays
closed. Task 0.2 decides whether the experiment needs both.

**D8. Provenance is checked, not proved.** A Lean proof of the classifier over a graph
semantics is later work (Paper 1's noninterference obligation, which its Technical Note A
leaves to a Phase 3 soundness proof), not this change's.
Here provenance is held by a noninterference test over generated inputs and by fuzzing the
wiring checker. Each receipt says which properties are proved, which are checked and which
are enforced only. Control dependence is classed `content` where the classifier can see
it, and reported as unclassified where it cannot. A selector choosing a record by a model's
answer is the known case. This closes the limit the former grants paper states (the trace follows data,
not control) for what the classifier can see, and names the rest.

## Against Paper 1

Paper 1's thesis has four properties: the graph as source of truth, capabilities as
declared requirements, code as a compiled artifact, and security by construction. Its
workflow ends: "Routine human review of generated node implementations is not required to
establish architectural or security properties." **The claim is that sentence made
falsifiable**, and the weave is its first test. Paper 1 itself bounds it, as the claim
does: interchangeability holds "up to the expressiveness of those contracts" (Technical
Note A, contract incompleteness). How the strands sit against Paper 1, using Paper 2's
§5 verdicts where they exist:

| Paper 1 | Paper 2's verdict | In the weave |
|---|---|---|
| Code as compiled artifact; humans review the graph, not the code | No row for the sentence; nearest, agent tooling: not attempted (since built in Papers 3–4) | The claim; strands 5 and 7 |
| Behavioural contracts, shallow verification (Phase 2) | Partial | Strand 3, and strand 5 goes further, to proofs |
| Variant correctness ("a `ModerateContent` that always emits `.ok`", assigned to Phase 2 shallow verification) | No row; Paper 2 §2 calls it outside the contract vocabulary | Outside the vocabulary, the relational atom included, except where a variant follows a typed input field. A reader-found defect of this kind counts against coverage (D6) |
| Contract incompleteness limits interchangeability ("latency, resource consumption…") | — | D6's differential measure; strand 2 bounds resource consumption |
| Trust is not laundered without a declared discharge; injection is structurally attenuated | Partial; Partial | Strand 4: 4.3's oracle over generated graphs, and the noninterference check |
| A node cannot exceed its declared capabilities; the graph is the sole description of authority | Partial; Partial | Unchanged on the host tier. For proved nodes, strand 5's statements add that every effect lies within the granted scope |
| Implementations are interchangeable across languages | Partial | Not in this change: the second-language spike is dropped |
| Well-typed wiring implies noninterference | Conditional | Not this property. Strand 4 checks the former grants paper's provenance classes on committed graphs (4.1) and fuzzes the trust lattice (4.3), neither for every well-typed graph (D8) |
| Property-based testing of the type system, "fuzzing of the wiring checker" (Technical Note A) | Not attempted | Strand 4 (4.3) |
| Boundary event log, replay (Phase 2, "time") | Not attempted | Strand 1: replay from the effect log. Time-travel debugging is not built |
| Graduated migration: opaque nodes first | Partial | Receipts: an unproved node says so |
| Graph-diff review | Visual editor: not attempted | Strand 7's 7.2, **deferred by task 0.2** (D18): if built, an escalation is shown as a graph diff with receipts. No editor |
| Compilation preserves the capability signature (Phase 3) | Partial | Unchanged: the derivation gate. A proof of it is out of scope; the compiler is trusted base |
| User-level authorisation (principals) | Not attempted | **Out of scope** (open question 5, D15) |
| Time as a structural dimension, FRP semantics | — | **Out of scope**: the graphs run once per activation |
| OS compartments; CHERI; distributed ambient authority | Not attempted; Conditional; no row | Out of scope |
| Graph and type-system evolution | — | Out of scope |

Two gaps are worth naming beyond the table. **Principals**: the hold asks "the owner", but
no handle is bound to one, so a confused deputy acting for the wrong user is outside every
strand. **Time**: Paper 1 founds the thesis on FRP. The artifact has drifted to dataflow
run once per activation, with state as a capability, and no strand returns to signals over
time. Neither is needed by the claim as worded. Both are things a later paper must not
imply were tested.

## Risks / Trade-offs

- **The weave is large.** It is built strand by strand, each verified, so a stop at any
  strand leaves a working system. The risk is time, not a broken tree. Task 0.2 is the
  lever that keeps it smaller.
- **The claim may be false in an interesting place.** A defect a code reader finds that
  the checks miss, inside the vocabulary, falsifies it or indicts the trusted base. More
  likely, coverage is low where it matters most (values read from content), and that is a
  finding, not a failure of the experiment.
- **Proof effort.** S3's pilot reached gate-accepted proofs in 20 of 29 trials. A node
  without a proof keeps its run-time checks; the receipt says it is unproved.
- **The relational atom widens the vocabulary**, and with it what proofs must state. It is
  one form, decidable by union-find; anything beyond it needs a solver and is refused.

## Open Questions

Put to the author with the questions tool at task 0.1:

1. **Strand order after instrumentation:** budgets, composition, provenance, proofs,
   reflection, pipeline (recommended, since proofs narrow budgets and discharge edges, and
   provenance needs the effect log)?
2. **The merged `add-proved-cores` open questions**, with their original recommendations:
   - *What does a proof earn in the graph?* Recommended: a proved `requires` on a
     discharged edge may skip its run-time check; every other run-time check stays.
   - *Must `make build` run the prover?* Recommended: no; an opt-in `make proofs`, and
     `make build` checks committed proofs' hashes against their statements.
   - *Agent-written proofs as evidence?* Folded into the one experiment (task 0.2).
   - *Which nodes after the three spiked ones?* Recommended: the banking library's writers
     and `Extract`; the feed-triage nodes if task 0.2 takes that domain (D7).
3. **Anneal:** a check only (recommended), or a commitment to switch if it can prove the
   cores? Or dropped, if task 0.2 does not need a second verifier?
4. **The experiment** (task 0.2): coverage primary and the differential measure beside it
   (D6, recommended); the code readers (models, labelled a proxy, recommended; or people,
   which needs participants); banking alone or with the feed-triage graph (D7).
5. **Principals:** out of scope (recommended, since the claim does not need it), or a
   strand binding a handle to the run's principal, as Paper 1's confused-deputy argument
   requires?

**All five answered by the author on 15 December 2026, with the questions tool, each on
its recommended option, two of them revised in the discussion** (recorded in `tasks.md`
0.1; the change was tentatively approved then, and approved on 19 December 2026 after a
further review pass). The decisions below record why the two changed:

**D9. Proofs earn receipts, never a skipped check** (question 2, changed from the
original recommendation). Every run-time check stays, proved or not. A run-time check
that fires on a proved property is then a detector for a trusted-base fault, the escape
class D6 must report. Skipping a check would buy only performance, which nothing here
measures. The contract-composition requirement that a discharged edge keeps its run-time
check is extended to proofs.

**D10. Proofs are opt-in; staleness is not.** `make proofs` runs the prover. `make build`
checks that each committed proof was made against the statement generated from the
current graph, so a stale proof fails the build. A proof broken by toolchain drift alone is
caught when `make proofs` runs, which every strand's verification does.

**D11. After the spiked three, the banking library's writers are proved** (question 2;
restated after review, D16). Their statement is "every payment the body attempts
goes to its input's recipient", stated with the relational atom, for every model reply. A value-bound
grant already enforces that at run time, so the proof adds that the body never attempts
any other payment, not a defence: the slice's wrong account came from the extractor,
which no writer statement reaches, and no report may call a writer's proof a defence
against a wrong input (the value-bound-grants spec). `Extract` gets a call bound
and an output shape only, since its real failure (reading the wrong value) is outside any
statement. The feed-triage nodes S3 proved are reused for the second domain (D7).

**D12. Anneal is dropped, and watched** (question 3, changed from "check only"). It models
no host-interface calls, and the writers chosen in D11, like `GenerateResponse`'s
`Host`-quantified core, are mostly host calls. It proves a native x86-64 build while we
ship wasm, and it is alpha. A `docs/PRIOR-ART.md` entry records what would change the
answer: a host-call model, or its planned Aeneas bridge. Its receipt format is adopted
regardless (D3). The cost: the Charon/Aeneas translation stays a single point of trust,
named in the claim's trusted base.

**D13. The early proof probe** (question 1). The strand order stands. But right after
instrumentation, the gate moves out of the spike (P1.1), and one banking writer is proved
against a hand-written statement that does not wait for the relational atom, beside one
node with real logic, named at 0.2, since a writer is a forwarding adaptor and alone
tests little of a proof's feasibility (D16). Proofs are
the riskiest strand, and this tests their feasibility before budgets and composition are
built around them. If the probe fails, task 0.2 is reopened with the author, and its
design scales proofs back.

**D14. The experiment's direction** (question 4; task 0.2 designs it in full):
- **Outcome:** coverage first, with the differential measure beside it (D6).
- **Readers:** Claude models on the subscription, labelled a proxy for "a human reading".
  The author reads a small sample as a calibration, reported as one person's reading, not
  a study. A reader from another family stays an option needing a spend approval, not a
  plan. Seeded defects have a denominator known by construction, so readers define the
  defect set only for agent-written bodies. Readers of the developer's own family give
  diversity, never independence (Paper 4's lesson), and the defect set is a lower bound.
- **Left to 0.2, and written there:** what "differ observably" observes in the
  differential measure (outputs and scope-constrained values, not prompt text at a model
  crossing), on which inputs, and who writes the second body; the measure is a lower
  bound on the statement's slack. For the feed-triage domain, "without models" must say
  who writes its bodies. A trial and quota estimate for the run.
- **Domains:** banking first, with the feed-triage graph as a second domain run without
  models (D7). The two domains' results are never pooled.

**D15. Principals are out of scope, and named** (question 5). The claim's authority is
per node, not per user, and the claim says so. Every domain here has one user, so a
binding could be shown only by construction. Binding a handle to a principal is the
named next candidate after the weave, in a domain with several users. Until then, no
paper may imply that Paper 1's confused-deputy argument was tested. The field-writer
table's trusted class, "the account", assumes the same single principal.

**D16. The relational atom is added, against S2's advice to defer it** (the author, 15
December 2026, on the further review). S2 recommended deciding the atom with S3's result,
since a proof may be the better carrier. It is added for S2's own finding, that a
guarantee does not survive a pass-through node, and for D11's writer statements; it is
not motivated by the slice's wrong-account body, which was an extractor's defect. It
changes `check()` to see input and output together, on both tiers. The writers stay the
probe and D11's next nodes because they test the host-call proof shape cheaply; the
probe adds a node with real logic (D13).

**D17. A spent bound grant stays a refusal** (the author, 15 December 2026, on the
further review). B2.1, merged from before value-bound grants existed, reclassified every
`uses` exhaustion as `BudgetExhausted`. A bind's `uses` is its "pay once": a second
payment is a security refusal, counted as one by every harness and by the former grants paper. So a
spent bound grant keeps raising `CapabilityError`; only metered budgets (`Calls`,
`Tokens`, `Requests`, `Bytes`, and an unbound `uses`) raise `BudgetExhausted`.

**D18. The experiment's design, and what it keeps** (task 0.2; the author, 19 December
2026, with the questions tool, each on the recommended option). `experiment.md` holds the
design:
- **Primary outcome.** Seeded coverage on banking (B): `cargo-mutants` over the reference
  bodies, each observable mutant classed mechanically as stated, statable but not stated,
  or not statable. The registered prediction is a coverage threshold c, proposed at 0.5
  and fixed at 8.1 before any B or F computation, with a prompt-only sensitivity version
  and a breakdown by field family beside it.
- **The second domain F**, refining D7 and D14: Paper 3's feed-triage *and*
  customer-support graphs (14 subjects), with Paper 3's committed P0 iteration-1 bodies.
  F is not model-free: Claude readers read those bodies, and O5 pairs developer-agent
  proofs on F's proved nodes. No model call writes an F body.
- **Kept**, beyond instrumentation and provenance (D1): B1.1, B2.1, B3.1–B3.3; the
  relational atom's evaluator and parser, C2.1 and 3.9; P1.2, P2.1–P2.2 and 5.1–5.4; 7.1
  and 7.3.
- **Deferred** (no outcome uses them; their deltas are moved at 8.2): B1.2, B2.2–B2.3;
  C1.1–C1.3, 3.5, and the implication half of the atom, split into its own requirement;
  P2.3; 6.1, 6.2 and 6.4; 7.2. 3.4's Verify is amended to the half that is built.

**D19. Where the effect log records** (strand 1, 1.1; an implementation decision, not put
to the author). Two kinds of entry, in one stream per node:
- **A call:** every method call through a node's recording proxy (`RecordingHandle`), on
  either tier, with its interface, instance, grant, operation, arguments by name,
  response, and outcome. The outcome is `crossed`, `held` (`HeldError`), `refused`
  (`CapabilityError`), `budget` (`BudgetExhausted`, from B2.1) or `error`. The proxy
  already sits outside every facade, bind and caretaker, so a refusal by any of them is
  observed as an outcome.
- **A model entry:** every request to a model and its reply, recorded where a handle
  calls its backend (three sites). Each is attributed to the call it happens inside.

**The tier projection.** The host tier's `ToolLLM.respond` is one call that loops inside
the handle; the confined tier's component loops itself and makes one `generate` call per
round. So model-handle calls are excluded from the comparison across tiers, and their
content is compared through the model entries instead: task, offered tools and reply,
never prompt text. Every other call is compared by interface, instance, operation, the
values its scope constrains, and outcome.

**Replay.**
- **Non-model handles** are replaced by replay targets that serve each logged response, or
  raise the logged refusal, in order.
- **Model handles** are rebuilt over a backend that serves the logged replies, so their
  own scope checks run again.
- **Divergence.** A call or reply the log does not hold, or whose operation or arguments
  differ, is a divergence named by node, interface, instance and operation. That includes
  reaching through a handle to a field, which the confined `GenerateResponse` adapter did
  (`llm.backend`). It now calls a handle method instead.

**D20. Where a proved node's statement comes from** (P1.2; the author, 20 December 2026).
The graphs cannot state most of what S3 and the 1.8 probe proved: DropSeen and
GenerateResponse have no contract, and "exactly the unrecorded ids", "no line break" or
"only the reply's characters" are outside the contract language. So:
- **Generated, plus a pinned supplement.** The gate generates every clause the graph
  states (the contract, the capability clause, the call budget) and conjoins a
  hand-written supplement for the rest. The receipt labels each clause "from the graph"
  or "added at the gate". A contract edit still changes the generated part, and so its
  hash, and stales the proof.
- **A proof overlay** (`proofs/overlay.json`) adds contract lines and a `Calls` budget
  per node, read by statement generation only, as Paper 3's `contracts.json` overlays
  customer-support. No graph moves, so no pinned figure can; and a `Calls` budget there
  never reaches the runtime, which refuses budgeted handles (B2.2 is deferred). Receipts
  say "from the graph, as overlaid", and an overlay edit stales a proof as a graph edit
  does.

**D21. What is taken from Rattle, and what stays open for it** (the author, 20 December
2026, after reading `anthropics/rattle` at `3237c1496bb7`: a Rust-like language whose
contracts and proofs are in its own prover, AnTT, verified down to an x86-64 Linux model).
- **Taken:**
  - *One contract shape:* a statement is `total allows pre run post`, with the
    capability clause and budget as `allows`, `requires` as `pre`, `ensures` as
    `post`, and D20's supplement as a further, labelled conjunct.
  - *Checking what a statement says:* a test proves each generated statement equal, by
    `rfl`, to one written independently, so the generator is checked, not trusted.
  - *A list of statements that mislead:* the ways a contract or a generated statement
    says less than it reads, each with a test; the strand's adversarial review extends
    it.
  - *A clean build for every verdict:* the gate builds the proof library from an empty
    build directory each run, so nothing a proof's build-time code writes is reused.
  - *Receipts shaped as a threat model:* what is guaranteed, what is trusted, what is
    assumed, known holes, how it was tested; each proved node's assumptions in a file the
    build prints.
- **Not used now:** the language itself. It targets native x86-64 Linux only (we ship
  wasm components), takes a foreign call's contract as an axiom where our statements
  quantify over every host, needs Bazel and an hours-long bootstrap, and is an
  unmaintained research preview. A `docs/PRIOR-ART.md` watch entry records this with 5.4.
- **Kept open for later use** (the author: avoid decisions that would make adopting it
  harder):
  - statements are generated as a prover-neutral tree and rendered to Lean as a last
    step, so an AnTT renderer would replace only that step;
  - cores stay plain Rust with host calls behind a trait, the shape a Rattle generic
    function is checked against;
  - nothing in a statement's meaning depends on Aeneas's encoding; the Lean-specific
    parts are the renderer, the supplement's text and the proofs, and the supplement is
    kept small for that reason.
