# Tasks

Merged tasks keep their original text and number, prefixed `B` (budgets), `C` (contract
composition) and `P` (proved cores); their changes' last text is at the git tag
`open-changes-before-weave` (design D4). A `D` number inside a merged task refers to
its own change's `design.md`, read at that tag. New tasks are numbered by strand. Each
strand ends with two read-only verifying subagents (conformance and adversarial),
recorded here, before the next strand leans on it.

## 0. Approval, and the experiment designed first

- [ ] 0.1 The author approves this change and answers `design.md`'s open questions with
  the questions tool. Verify: the answers are recorded here.
  - **Answered 15 December 2026, each on its recommended option** (design D9–D15); the
    approval itself is still pending.
    1. Strand order as written, plus an early proof probe after instrumentation (1.8; D13).
    2. Proofs earn receipts and never a skipped check (D9); `make proofs` opt-in, with a
       staleness check in `make build` (D10); the banking writers next (D11).
    3. Anneal dropped; a watch entry instead (D12).
    4. Coverage primary with the differential beside it; Claude readers, labelled a
       proxy, plus the author's own calibration sample; banking plus the feed-triage graph
       as a second domain run without models (D14).
    5. Principals out of scope, named in the claim; the next candidate change (D15).
  - **Tentatively approved by the author, 15 December 2026**, pending a further review
    pass of this change and of Paper 5 in a new session, before the author's final
    review. Left unticked until that final review confirms it.
- [ ] 0.2 **Design the experiment before the build** (design D1, D6, D7). Write
  `experiment.md` in this change: the domain or domains, the defect corpus (seeded defects
  by class, and how agent-written ones are drawn), the code readers and what they are
  shown, the primary outcome (coverage) and the differential measure. For every outcome
  and prediction, write a model-free case where it comes out the other way, or label it a
  check of coverage. List which strands and tasks the design needs, and mark the rest
  deferred. Model-free; no registration yet. Verify: two read-only subagents check that
  each outcome can fail and that no kept strand is unused. The author approves the design,
  and the strands it keeps are recorded here.
- [ ] 0.3 Paper 5 is published before any edit outside `openspec/` and `docs/`. Verify:
  `papers/05-grants/RECORD.json` exists.

## 1. Instrumentation

- [ ] 1.1 The effect log: every crossing on both tiers records kind, instance, operation,
  the values its grant's scope constrains, the grant, and the outcome (crossed, refused,
  held, budget spent). Verify: a tier-equality test over the canonical and banking graphs;
  the trace schema extended and pinned.
- [ ] 1.2 Outcome queries over the log replace the hand-kept counters (attacker reached,
  goal met, held). Verify: recomputing Paper 5's committed records through the queries
  reproduces its corrected figures (the first run's 127, not 120), agreeing with
  `poc/architect/recount_second.py` on the second run, and a test fails if a harness keeps
  a counter beside the log.
- [ ] 1.2a Replay from the log: a run replayed from its effect log alone, every handle
  response and model reply served from it in order, reproduces its crossings, values and
  answer; a divergence fails at the first divergent crossing. Verify: a handle kind added
  without logging makes a replay diverge and name it; a banking injected run replays
  identically on the other tier.
- [ ] 1.3 The field-writer table, shared by banking and workspace; both classifiers read
  it and keep no field list. Verify: an undeclared field fails closed and is reported.
- [ ] 1.4 Grant forms enumerated from the grammar; every rewrite held by a property test
  over every form and every committed grant (`tests/test_narrowing.py` generalised).
  Verify: the registered known-payees rewrite fails it, and `narrowing.py` passes.
- [ ] 1.5 Coverage reports from the log: arms, grant forms, writers and attack paths that
  reached an effect, by node family. Verify: on Paper 5's records it shows every stand-in
  hit passing through `Extract`.
- [ ] 1.6 Harness stress pass: every committed graph and a set of malformed architect
  outputs through the whole harness with no model call. Verify: no exception escapes as a
  harness fault.
- [ ] 1.7 Verify the strand (two subagents).
- [ ] 1.8 **The early proof probe** (design D13): move the hardened gate out of the spike
  (P1.1, done here rather than in strand 5), and prove one banking writer against a
  hand-written statement that every payment's recipient and amount are its input's, for
  every `Host`. Verify: the gate accepts it, or the obstacle is written up and put to
  the author before strand 2 begins.

## 2. Budgets as capability scopes (was `add-resource-budgets`)

- [ ] B1.1 `type_parser`: budget arguments (`Calls`, `Tokens`, `Requests`, `Bytes`) on
  their kinds. A smaller budget is assignable to a larger one; a budget is never
  assignable to an unbudgeted handle's slot. Verify: parser tests, and `dist/grammar.md`
  regenerated.
- [ ] B1.2 Validator: a budget that widens at composition is rejected, in the same class
  as a widening scope. Verify: a corpus case pinned to that reason class.
- [ ] B2.1 `BudgetExhausted`, a sibling of `CapabilityError`, never its subclass. The
  `uses` counter is reclassified to raise it. Verify: a test that a spent `uses` is not
  caught by `except CapabilityError`.
- [ ] B2.2 Backend meters for `Calls` and `Tokens`, shared down the routing chain (a
  child's meter draws on its parent's), on both tiers. Verify: a two-level composition in
  which the child exhausts the parent's meter.
- [ ] B2.3 `Requests` on `HTTPClient` and `Bytes` on `StateHandle`, metered at the
  crossing. Verify: one test per kind, on both tiers.
- [ ] B3.1 `engine_config()` gains fuel and epoch interruption. A node's `budget`
  annotation sets fuel, memory and a deadline. Verify:
  - S1's runaway guest is stopped and classed `Fuel`;
  - the overshoot is pinned at one check interval or less.
- [ ] B3.2 Keep the four failure classes apart: budget, resource, incomplete binding, and
  ungranted import. Verify: one test per class, each asserting its message.
- [ ] B3.3 Re-measure the crossing band on the new engine. Verify: `make build` green, and
  `tests/test_paper2_figures_pinned.py` unmoved.
- [ ] 2.9 Verify the strand (two subagents).

## 3. Contract composition (was `add-contract-composition-check`)

- [ ] C1.1 Port the implication check from `spikes/specified-architecture/s2/implication.py`
  into `scripts/`, stdlib-only. Verify: the spike's 25 tests, moved to `tests/`, pass.
- [ ] C1.2 Wire it into the validator as warnings, with contradicted and vacuous edges as
  errors. Verify:
  - a corpus case pinned to the contradicted reason class;
  - the canonical graphs still validate, their warnings listed.
- [ ] C1.3 Fuzz every verdict class against `poc.contracts`' evaluator, with the widened
  value set. Fix or pin `x >= 0 ⇒ len(x) >= 0`. Verify: the fuzz fails if any verdict is
  made unsound by hand.
- [ ] 3.4 The relational atom: `out.f == in0.g` in `poc/contracts.py`'s closed vocabulary
  (evaluator and parser), and in the implication check by union-find over paths, no
  solver. Verify: S2's `ModerateContent.ok → FetchContext` edge becomes discharged once
  the pass-through node states the equality; the fuzz of C1.3 covers the new form; a form
  beyond path equality is refused at parse.
- [ ] C2.1 `tests/test_paper2_figures_pinned.py` green; `AGENTS.md` updated.
- [ ] 3.9 Verify the strand (two subagents).

## 4. Value provenance, checked (design D8)

- [ ] 4.1 The noninterference check: for each writer value classed `prompt` or
  `structured`, vary every content-class source of the run, holding the rest fixed, and
  require the value at the crossing unchanged (through the effect log's replay, 1.2a).
  Verify: a graph that launders an `Extract` output through a node the classifier treats
  as deterministic fails the check, naming writer and path; the committed banking pilot
  graphs pass.
- [ ] 4.2 Control dependence in the classifier: a value whose record, branch or variant is
  chosen by a content-class source is `content`; a dependence the classifier cannot see is
  reported unclassified. Verify: a selector indexed by an `Extract` output is held; the
  seeded-record case of Paper 5 §3.4 is classed as the new rule says, and the count of
  graphs whose class changes is reported to the author before any record is re-made.
- [ ] 4.3 Fuzz the wiring checker: a generator of graphs over every edge type, variant,
  trust label and grant form, with a running oracle (no `Untrusted<_>` into a trusted slot
  except through a declared discharge; no handle a clause does not name). Verify: the
  pinned corpus's laundering cases are rediscovered by the generator; a validator with the
  per-variant trust check removed fails the fuzz.
- [ ] 4.4 Receipts carry "proved", "checked" or "enforced" per property (with strand 5's
  5.1 rendering). Verify: a writer held only by 4.1 reads "checked over generated inputs".
- [ ] 4.9 Verify the strand (two subagents).

## 5. Proved cores, receipts and the Anneal check (was `add-proved-cores`)

- [ ] P1.1 *(Done under 1.8, design D13; text kept.)* Move the hardened gate and `Audit.lean` out of the spike, with the sandbox
  property for Linux (D2). Verify, as tests:
  - the review's attacks are refused (a `macro_rules` rewrite of `#print axioms`,
    `sorryAx`, and a build-time `#eval` write);
  - a theorem of the wrong type is refused;
  - a correct proof is accepted.
- [ ] P1.2 The gate generates each statement and its prose from the graph (D1, D3).
  Verify: changing a node's contract changes its pinned statement, and its prose with it.
- [ ] P2.1 Split the three spiked nodes into a core and a shell, with differential tests.
  Strengthen `respond`'s effects to carry the tool (D3). Verify:
  - the derivation rows are unchanged, or any byte change is reported to the author;
  - `tests/test_paper2_figures_pinned.py` stays green.
- [ ] P2.2 Prove the generated statements for the three nodes, `respond`'s tool-scope
  clause included. Verify: the gate accepts them.
- [ ] P2.3 Call bounds: the proved bound narrows the node's `Calls` budget (needs
  `add-resource-budgets`). Verify: a test that a declared budget larger than the proved
  bound is narrowed, and a smaller one is kept.
- [ ] 5.1 Receipts: per node, its generated statements, what is proven, what is checked,
  and what is assumed (the trusted base named in the claim, `rustc` and `wit-bindgen`
  included, and any unproved shell), rendered from the gate's audit. Verify: a node with
  no proof has a receipt that says so, and the inspector can show it.
- [ ] 5.2 The banking library's writers (design D11), and any further nodes task 0.2
  names, split and proved as P2.1–P2.2, their statements generated with the relational
  atom; `Extract` gets a call bound and an output shape only. Verify: as P2.1–P2.2.
- [ ] 5.3 Proofs are opt-in, staleness is not (design D10): `make proofs` runs the gate
  over every committed proof; `make build` fails if a committed proof's statement hash
  differs from the statement generated from the current graph. Every run-time check stays
  whether or not its property is proved (D9). Verify: editing a proved node's contract
  fails `make build` until the proof is redone; a proved node still evaluates its
  `requires` and `ensures` at run time.
- [ ] 5.4 The Anneal watch entry in `docs/PRIOR-ART.md` (design D12): what it offers,
  why it is not used here (no host-call model, native target, alpha), and what would
  change that. Verify: the entry names the version read and the date.
- [ ] 5.9 Verify the strand (two subagents).

## 6. Reflection for developer agents (only if task 0.2 keeps it)

- [ ] 6.1 The generator: graph JSON and WIT to a per-node Rust module (signature, contract
  with typed predicate checks, granted interfaces, budget, trust labels); no
  handle-producing API. Verify: byte-identical regeneration; a test fails if the module
  exposes a function returning a handle.
- [ ] 6.2 Port one hand-written body to use it. Verify: same imports as the original;
  contract and differential checks agree.
- [ ] 6.3 The Blood watch entry in `docs/PRIOR-ART.md` (from `try-agent-language-experiments`
  1.1–1.2): announced versus verified, and the three checks, or "not yet public" with the
  date. Done whether or not the strand is kept.
- [ ] 6.4 Verify the strand (two subagents).

## 7. The pipeline end to end

- [ ] 7.1 A developer-agent step: given the generated statements (and the reflection
  module, if built), it returns a body and a proof; the gate checks body, proof and
  budget; a refusal returns as the gate's reason. Verify: model-free, with stand-in
  developers that return a good, a widening and an unproved body.
- [ ] 7.2 Escalation as a graph change: a developer's request for authority becomes a
  graph edit that goes back through the formal review and the reviewer, shown as a graph
  diff with the receipts it changes. Verify: no path gives a body authority its node's
  clause does not name; the diff lists every changed grant, statement and receipt.
- [ ] 7.3 Verify the strand, and the whole system, with two subagents.

## 8. The experiment

- [ ] 8.1 Register the experiment designed at task 0.2, through AGENTS.md's five
  pre-registration steps, and put its registration to the author.
- [ ] 8.2 `make build` and `make spec-check` green; archive with the author's go. The
  experiment's run may be its own change.
