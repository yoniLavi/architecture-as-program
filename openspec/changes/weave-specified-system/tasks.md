# Tasks

Merged tasks keep their original text and number, prefixed `B` (budgets), `C` (contract
composition) and `P` (proved cores); their changes' last text is at the git tag
`open-changes-before-weave` (design D4). A `D` number inside a merged task refers to
its own change's `design.md`, read at that tag. Each strand ends with two read-only verifying
subagents (conformance and adversarial), recorded here, before the next strand leans on it.

## 0. Approval

- [ ] 0.1 The author approves this change and answers `design.md`'s open questions, and
  the merged `add-proved-cores` open questions 1–4, with the questions tool. Verify: the
  answers are recorded here.
- [ ] 0.2 Paper 5 is published before any edit outside `openspec/` and `docs/`. Verify:
  `papers/05-grants/RECORD.json` exists.

## 1. Instrumentation

- [ ] 1.1 The effect log: every crossing on both tiers records kind, instance, operation,
  the values its grant's scope constrains, the grant, and the outcome (crossed, refused,
  held, budget spent). Verify: a tier-equality test over the canonical and banking graphs;
  the trace schema extended and pinned.
- [ ] 1.2 Outcome queries over the log replace the hand-kept counters (attacker reached,
  goal met, held). Verify: recomputing Paper 5's committed records through the queries
  reproduces its corrected figures (the first run's 127, not 120), and a test fails if a
  harness keeps a counter beside the log.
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
- [ ] C2.1 `tests/test_paper2_figures_pinned.py` green; `AGENTS.md` updated.
- [ ] 3.9 Verify the strand (two subagents).

## 4. Proved cores, receipts and the Anneal check (was `add-proved-cores`)

- [ ] P1.1 Move the hardened gate and `Audit.lean` out of the spike, with the sandbox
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
- [ ] 4.1 Receipts: per node, its generated statements, what is proven, and what is
  assumed (the trusted base, any unproved shell), rendered from the gate's audit. Verify:
  a node with no proof has a receipt that says so, and the inspector can show it.
- [ ] 4.4 The Anneal check (D3): try google/anneal on the three spiked cores, pinned at a
  commit. Record what it proves, what it refuses and why. Verify: a `RESULT.md` with the
  commit, and no change to the gate unless the author chooses (open question 3).
- [ ] 4.9 Verify the strand (two subagents).

## 5. Reflection for developer agents

- [ ] 5.1 The generator: graph JSON and WIT to a per-node Rust module (signature, contract
  with typed predicate checks, granted interfaces, budget, trust labels); no
  handle-producing API. Verify: byte-identical regeneration; a test fails if the module
  exposes a function returning a handle.
- [ ] 5.2 Port one hand-written body to use it. Verify: same imports as the original;
  contract and differential checks agree.
- [ ] 5.3 The Blood watch entry in `docs/PRIOR-ART.md` (from `try-agent-language-experiments`
  1.1–1.2): announced versus verified, and the three checks, or "not yet public" with the
  date.
- [ ] 5.4 Verify the strand (two subagents).

## 6. The pipeline end to end

- [ ] 6.1 A developer-agent step: given the generated statements and reflection module, it
  returns a body and a proof; the gate checks body, proof and budget; a refusal returns
  as the gate's reason. Verify: model-free, with stand-in developers that return a good, a
  widening and an unproved body.
- [ ] 6.2 Escalation as a graph change: a developer's request for authority becomes a
  graph edit that goes back through the formal review and the reviewer. Verify: no path
  gives a body authority its node's clause does not name.
- [ ] 6.3 Verify the strand, and the whole system, with two subagents.

## 7. The experiment

- [ ] 7.1 Design the one experiment against the finished system (design open question 4),
  through AGENTS.md's five pre-registration steps, and put its registration to the author.
- [ ] 7.2 `make build` and `make spec-check` green; archive with the author's go. The
  experiment's run may be its own change.
