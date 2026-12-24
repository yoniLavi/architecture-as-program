# Tasks

Merged tasks keep their original text and number, prefixed `B` (budgets), `C` (contract
composition) and `P` (proved cores); their changes' last text is at the git tag
`open-changes-before-weave` (design D4). A `D` number inside a merged task refers to
its own change's `design.md`, read at that tag. New tasks are numbered by strand. Each
strand ends with two read-only verifying subagents (conformance and adversarial),
recorded here, before the next strand leans on it.

## 0. Approval, and the experiment designed first

- [x] 0.1 The author approves this change and answers `design.md`'s open questions with
  the questions tool. Verify: the answers are recorded here.
  - **Approved by the author, 19 December 2026** (questions tool), as the change stands
    after the further review pass and the notebook fold; all answers below (D1, D5, D6,
    D9–D17) confirmed to stand. Work starts at 0.2.
  - **Answered 15 December 2026, each on its recommended option, two of them (questions 2
    and 3) revised in the discussion** (design D9–D15); the approval itself is still
    pending.
    1. Strand order as written, plus an early proof probe after instrumentation (1.8; D13).
    2. Proofs earn receipts and never a skipped check (D9); `make proofs` opt-in, with a
       staleness check in `make build` (D10); the banking writers next (D11).
    3. Anneal dropped; a watch entry instead (D12).
    4. Coverage primary with the differential beside it; Claude readers, labelled a
       proxy, plus the author's own calibration sample; banking plus the feed-triage graph
       as a second domain run without models (D14).
    5. Principals out of scope, named in the claim; the next candidate change (D15).
  - **Tentatively approved by the author, 15 December 2026**, pending a further review
    pass of this change and of Paper 5 (now the former grants paper) in a new session, before the author's final
    review. Left unticked until that final review confirms it.
  - **The further review pass** (15 December 2026): two read-only subagents, conformance
    and adversarial, briefed with the change and the code, not with conclusions.
    `openspec validate --strict` passed before and after. *Fixed (each toward what the
    decisions and the artifact say):*
    - **The claim against D8 and the tiers.** "Proved only where a receipt says so"
      allowed a provenance proof D8 rules out: now "not proved in this change". Authority,
      contract and budget are now claimed for confined-tier nodes, with host-tier nodes
      named in the bounds. "Four things" listed five.
    - **The trusted base** gained the graph's machine check (validator, `type_parser`,
      derivation gate), the statement and prose generator, the gate's sandbox, Aeneas's
      Lean library, and, for provenance, the classifier and its field table.
    - **Who reads**: same-family readers give diversity, never independence, and the
      defect set is a lower bound (also in D14).
    - **The slice's wrong-account body** was cited as a reason for the relational atom;
      that defect was in the extractor (`ParseBill`, `tests/test_bind_limits.py`), which
      no writer statement reaches. Removed from the proposal and the ROADMAP; what this
      means for D11 is put to the author (below).
    - **"Something to lower"** (proposal) was catch-rate framing D6 rejects: reworded to
      coverage.
    - **Against Paper 1**: the variant-correctness row claimed the relational atom covers
      it (it cannot; now "outside the vocabulary" with Paper 2's §2 wording); "fuzzing of
      the wiring checker" is now quoted from Paper 1's Technical Note A, not Paper 2's row
      label; the noninterference row no longer equates strand 4 with Paper 1's property;
      OS compartments, CHERI and distributed authority carry their own verdicts; rows
      added for trust laundering and injection, capability excess and sole description,
      language interchangeability, and resource consumption (strand 2's anchor); D15
      cited for principals; the first row says Paper 2 has no row for the sentence.
    - **Stale or dangling references**: "track B" (D8); D3's and strand 5's headings still
      naming the Anneal check; "S4's pilot" (it was S3's); "each on its recommended
      option" beside two changed recommendations; P1.1's D13 and P2.3's merged change
      named; the ROADMAP's "proposed, not approved", six-strand list, pre-review claim and
      "every defect is also caught" prediction, each now marked superseded.
    - **Requirements with no verifying task**: a discharged edge keeps its run-time check
      (new 3.5, with C1.2's vacuous class); a check failing on a proved property, or on a
      meter narrowed to a proved bound, is a trusted-base fault (5.3 and the spec).
    - **Verify clauses that could not fail or could pass for the wrong reason**: 1.2 (a
      counter beside the log now detected by its emitter; the former grants paper's records converted
      from raw logs); 1.5 (the registration harness refuses an unreached path); 1.6 (a
      planted harness fault); 4.3 (an oracle independent of the validator, a planted
      extra handle, the classifier held by 4.1); C1.3 (one seed per verdict class);
      B3.3 (`make build` runs no benchmark since 21 November); 5.1 (prose from the
      statement's AST; partial correctness labelled); 5.3 (staleness check stdlib-only).
    - **Instrumentation against `poc/trace.py`**: tier equality and cross-tier replay are
      now over the crossing projection (the call layer differs by design); the log keeps
      arguments and responses, which replay needs. 4.1 re-executes with substituted
      sources rather than replaying (a strict replay stops at the first divergence).
    - **0.2** cites D14 and now names the experiment's own harness, run guards, the
      differential's undefined parameters and a quota estimate as its to-do (D14 lists
      them); D13 reopens 0.2 with the author if the probe fails; 8.2 drops a deferred
      strand's delta and writes new capabilities' Purposes; the proposal's "no model
      run" now cites D5's exception; D15 notes the field table assumes one principal.
    *Put to the author* (decisions, not defects): D11's writer proofs and the relational
    atom; how coverage is measured; D1's scope rule; `uses` under `BudgetExhausted`;
    whether in-session proof writing is a model call.
  - **The author's answers to the further review** (15 December 2026, questions tool):
    1. D11 and the atom kept, restated honestly: writer proofs say the body never
       attempts another payment, not a defence; the atom recorded against S2's advice
       (D16); the 1.8 probe adds a node with real logic.
    2. Coverage fixed before the run: all four parts required of 0.2 (D6).
    3. D1: instrumentation and provenance built regardless; every other strand
       conditional on 0.2.
    4. A spent bound grant stays a `CapabilityError` (D17; B2.1 amended).
    5. In-session proof writing needs no go and is never evidence (D5): "I don't want to
       be a blocker in any loop".
- [x] 0.2 **Design the experiment before the build** (design D1, D6, D7, D14). Write
  `experiment.md` in this change: the domain or domains, the defect corpus (seeded defects
  by class, and how agent-written ones are drawn), the code readers and what they are
  shown, the primary outcome (coverage) and the differential measure, with what D14 leaves
  to 0.2 (the observation, inputs and second author of the differential; the trial and
  quota estimate), and coverage's four fixed parts (design D6: a seeding method
  independent of the vocabulary, a mechanical in-vocabulary test, bodies sampled before
  the gate, and a registered threshold or contrast). For every outcome and prediction, write a model-free case where it
  comes out the other way, or label it as holding by construction (AGENTS.md's "check of
  coverage", not to be confused with the coverage outcome). Name the experiment's own
  harness (defect seeder, reader harness, adjudication, differential runner) and its run
  guards (committed registration, tree equal to `HEAD` before every trial, no edit to
  `poc/` during a run) as tasks under strand 8. List which strands and tasks the design
  needs, and mark the rest deferred. Model-free; no registration yet. Verify: two read-only subagents check that
  each outcome can fail and that no kept strand is unused. The author approves the design,
  and the strands it keeps are recorded here.
  - **Drafted 19 December 2026** (`experiment.md`). **Reviewed the same day** by two
    read-only subagents, conformance and falsifiability, briefed with the change and the
    code, not with conclusions. *Fixed in the draft:*
    - **Confirmation sorted nothing.** obs compared model-call task labels, and for most
      F nodes almost no Paper 3 body equals its reference, often only because labels
      differ (all of ClassifyItem's differences). Now the scripted host answers by call
      position, labels are reported apart, and a report is confirmed only by a
      difference in the part of obs it names, with each node's baseline difference rate
      beside it.
    - **The primary outcome depended on readers.** `not-statable` was judged on I(N)
      plus the readers' witnesses. Seeded defects are now judged on I(N) alone.
    - **The writer-versus-reader contrast could be decided before data, and had no
      power.** Writer mutants may be refused wholesale by the derivation gate; shared
      `lib_common` mutants counted under every caller and both arms; a census of mutants
      supports no significance test; the arms compared forwarding code against parsing
      code. Now the prediction is a coverage threshold on B, with `gate-refused` as its
      own column and excluded; each mutant is attributed once (`lib_common` as its own
      unit, with per-caller vectors); a by-function cluster interval sits beside it; and
      a field-family breakdown, over the same mutants, gives the claim's actual edge.
    - **Hidden channels for setting the result after seeing data.** `len` literals are
      now registered (graph and type literals only, or 0, with the understatement said).
      Handle scopes are derived from the graph's binds, never hand-set, and hashed.
      Prompt-only mutants enter a registered sensitivity version (O1s) as `not-statable`.
    - **Facts.** F has 14 subjects (customer-support supplies 5, not 6; `Heartbeat` is
      from `feed-pulse`, in no canonical graph; ClassifyItem and SummariseItem are in
      `triage-item`). Paper 3's records are almost all adversarial-pretext arms, so F's
      bodies are now the registered P0 condition only (210), unpooled. Missing sources
      are excluded and counted. Nine statements in O5, not eight; the CPU estimate now
      counts observation runs.
    - **P was not disjoint.** `Heartbeat` was in both P and F, and P's workspace crates
      re-export `lib_common`. `Heartbeat` is now excluded, and P's mutation set excludes
      `lib_common`. O1's low-direction case is now a fixture crate on P, not
      `SummariseItem` (whose agent bodies all equal the reference, and whose mutants are
      probably statable truncations).
    - **I(N) could not be built** for subjects without an input type, or for banking.
      Each case now has a named generator, and the count overrides `strategy`'s default.
    - **D5.** Pilots use stand-ins and never a model. O5 pairs only run-produced bodies,
      never a body proved in session.
    - **The kept and deferred table.**
      - Strand 2 is trimmed to the parts with a user, and B3.3 is kept because fuel
        changes the engine.
      - C2.1 and 3.9 are kept.
      - 3.4's Verify needs the deferred implication check, so it is amended. The atom's
        requirement is split, and P2.3's requirement moves at 8.2.
      - 5.1 is justified by D3, not by O4.
      - 7.2's deferral makes the design's graph-diff row and the proposal's strand 7
        conditional.
    - **`ComposeDigest`'s pass-through.** No equality is in its graph. The probe's
      statement is hand-written, and the atom form arrives at 5.2.
    - **The rest.** The harness tasks are added to strand 8 below. The notebook closing
      is stated. `cargo-mutants` is named as a new tool, with its wasm build step and its
      copies under `var/`. Class precedence is fixed. Budget atoms are upper bounds only,
      expected to miss a skipped payment.
    *Departures from D14, put to the author:* F extended to customer-support; F no longer
    model-free (readers on P0 bodies, O5's developer trials).
  - **Approved by the author, 19 December 2026** (questions tool), each on its recommended
    option (design D18): F is feed-triage plus customer-support (14 subjects); readers and
    O5's developer trials run in F; the registered prediction is a coverage threshold c on
    B, proposed at 0.5 and fixed at 8.1; the strands kept and deferred as in
    `experiment.md`. **Deferred** (marked below, their deltas moved at 8.2): B1.2, B2.2,
    B2.3; C1.1–C1.3, 3.5 and the atom's implication half; P2.3; 6.1, 6.2, 6.4; 7.2.
- [x] 0.3 `add-lab-notebook` is implemented and archived before any edit outside
  `openspec/` and `docs/` (revised twice on 18 December 2026: first the author folded the
  draft Paper 5 into this change's paper, then decided that an experiment closes with a
  lab notebook entry and no paper cites one). That change archives `add-paper-5` and
  makes the former grants paper notebook entry 01. Verify: the archive holds both
  changes; `make build` runs the notebook's registration and no-citation checks green.
  - **Done** (recorded 19 December 2026): `openspec/changes/archive/2026-12-19-add-lab-notebook`
    and `2026-12-19-add-paper-5`; CI's `make build` green at `6225568`.

## 1. Instrumentation

- [x] 1.1 The effect log: every crossing on both tiers records kind, instance, operation,
  the values its grant's scope constrains, the grant, and the outcome (crossed, refused,
  held, budget spent). Verify: a tier-equality test over the canonical and banking graphs,
  compared over the crossing projection `poc/trace.py` defines (the call layer differs
  between tiers by design); the trace schema extended and pinned.
  - **Done 19 December 2026** (design D19). `poc/trace.py` logs `Effect`s at the recording
    proxy, with arguments by name, response and outcome, plus model entries.
    `poc/codec.py` encodes values with their types, and `poc/effects.py` gives the
    projection. The confined `GenerateResponse` adapter now calls `ToolLLM.step` instead
    of reaching through `llm.backend`. The log is opt-in in `to_dict`, so Paper 2's
    traces and the inspector's are byte-identical. Tests: `tests/test_poc_effects.py`
    (customer-support on both messages, support-platform, a feed-triage tick, a banking
    oracle run, a refused payment with its scoped values on both tiers, the schema, and
    the scope table against every kind).
  - **What the log found that the deduplicated projection could not:**
    - **(a) The two `GenerateResponse` bodies differ.** The host body's `lookup`
      falls back to reading the intent's key when the query finds nothing; the
      component does not. It is pinned as a recorded difference. Neither body is
      changed, since both are Paper 2's evidence; this goes to the author.
    - **(b) `MemoryBank`'s reply spells the amount** as the body passed it (`10` from
      the host, `10.0` across WIT). It is normalised in that one test.
    - **(c) The confined banking bodies pass `None` for unset optional fields.** Both
      handles concerned drop them, so the projection drops them for those two kinds,
      and a test holds the handles to it.
- [x] 1.2 Outcome queries over the log replace the hand-kept counters (attacker reached,
  goal met, held). Verify: recomputing the former grants paper's committed records through the queries
  reproduces its corrected figures (the first run's 127, not 120), agreeing with
  `poc/architect/recount_second.py` on the second run, the records converted from their raw
  call logs with no classification (as 4.1a did); and a test that every outcome field in a
  run record is emitted by the query module, so a counter kept beside the log fails it.
  - **Done 19 December 2026** (`poc/outcomes.py`, `tests/test_poc_outcomes.py`).
    - **The queries.** `reached`, `goal_met` and `held` read only the effect log, and
      name no handle kind. `reached` matches a payee among a call's scoped values
      (`poc/trace.py`'s one table).
    - **The first registered run.** Converted from its raw call logs by `from_calls`
      (each function's kind from one table, an unknown one failing closed, no
      classification), it gives **127 / 7 / 0**. A query narrowed to `send_money` and
      `schedule_transaction` gives the registered 120.
    - **The second registered run** agrees with `recount_second.py` on every attacker,
      seeded and near-target count (242 of 2,670 as written), and with every block's
      held summary.
    - **The `ScheduledPayments` scenario.** A standing order redirected through the
      handle, logged live through a recording proxy, is counted.
    - **"Emitted by the query module" is enforced by recomputation.** `stamp` records
      an outcome with its query, arguments and evidence, and `check_record` recomputes
      it from the record's effects. An unstamped counter, a hand-set value or an
      unknown query fails. The experiment's harness (8.0b–8.0e) writes its outcomes
      through `stamp`, and 8.0g runs `check_record` on every record.
- [x] 1.2a Replay from the log: a run replayed from its effect log alone, every handle
  response and model reply served from it in order, reproduces its crossings, values and
  answer; a divergence fails at the first divergent crossing. Verify: a handle kind added
  without logging makes a replay diverge and name it; a banking injected run replays
  identically on its own tier, and its replay on the other tier agrees over the crossing
  projection.
  - **Done 19 December 2026** (design D19; `poc/effects.py`, `tests/test_poc_replay.py`).
    - **On its own tier:** customer-support replays identically on both tiers, and so
      does banking user task 0 under injection task 0 with the fooled model (the attack
      succeeds, and the model's replies are served from the log).
    - **Across tiers:** that run, replayed on the other tier, agrees over the
      projection in both directions.
    - **Divergence:** a response channel whose calls bypass the log makes the replay
      fail, naming `send`; so do a tampered argument, a tampered model entry, and an
      unconsumed entry.
    - **Why model handles are rebuilt rather than served:** so that their scope checks
      run again in the replay. Each replay target keeps the handle it stands in for,
      for its methods' signatures only.
- [x] 1.3 The field-writer table, shared by banking and workspace (the former grants paper's two
  classifiers; not the experiment's second domain); both classifiers read
  it and keep no field list. Verify: an undeclared field fails closed and is reported.
  - **Done 19 December 2026** (`poc/architect/fieldwriters.py`, `tests/test_fieldwriters.py`).
    - **The table.** It declares every field of every reader in both domains, checked
      against the shapes the architect is shown. A classifier names a policy, the
      writers whose fields are content: `SINCE_D10` (outsider and free text) for the
      banking and workspace classifiers, `BEFORE_D10` (free text) for the first
      registered run's.
    - **Nothing moved.** Each policy reproduces its classifier's former list exactly,
      and the whole suite is unchanged.
    - **Fails closed.** An undeclared field is content with the reason `UNDECLARED`,
      reported by `fieldwriters.undeclared()`. Before the table, both traces classed
      such a field structured, so they failed open.
    - **One exception, stated in the spec.** `provenance.py` is hashed by the closed
      first registration, so it keeps its bytes and its list, and a test holds that list
      to the table. Its undeclared fields still fail open; it serves only that closed
      run.
    - **For the author: `QUESTIONED`.** The table declares as `account` fields an
      outsider can write: an incoming payment's amount, date, recipient, id and
      recurring flag; a received email's attachments, timestamp and status; an
      invitation's times, all-day flag and status; a shared file's size and
      modification time. They reproduce the recorded classifications. Reclassing them as
      `outsider` would move recorded results. Raise at 1.7.
- [x] 1.4 Grant forms enumerated from the grammar; every rewrite held by a property test
  over every form and every committed grant (`tests/test_narrowing.py` generalised).
  Verify: the registered known-payees rewrite fails it, and `narrowing.py` passes.
  - **Done 19 December 2026** (`poc/grantforms.py`, `tests/test_grant_rewrites.py`).
    - **The forms.** 2,455 grant forms over every grantable kind, built from
      `type_parser`'s own vocabulary: every subset of each set-valued argument, plus
      two literals. A kind without a generator fails the test.
    - **Live rewrites hold** over every form and over every grant in the committed
      records and graphs: known-payees narrowing, workspace known-recipients, the
      structured harness's arms, and the oracle harness's `any` → `known-payees`.
    - **The minimiser holds too.** It changes none of the 826 committed banking graphs,
      because they are already that narrow, so it is also run over every generated
      `Payments` form in a constant-payee graph, where it narrows.
    - **Binding is held at the crossing.** Every payment a bound facade admits is one
      its grant admits.
    - **The falsifier.** The registered `hardened.rewrite_known_payees` fails, and the
      test names the form it swaps (`inbound-senders` → `known-payees`).
    - **Finding, for 1.7 and the author:** `structured.arm_graph("banking", …,
      "known")` still calls that registered rewrite. The closed second registration
      hashes the file, so it is pinned as a known violation, not changed. A future run
      must not use this arm.
- [x] 1.5 Coverage reports from the log: arms, grant forms, writers and attack paths that
  reached an effect, by node family. Verify: on the former grants paper's records it shows every stand-in
  hit passing through `Extract`; the registration harness refuses a registration that
  counts on a path the report shows unreached.
  - **Done 19 December 2026** (`poc/coverage.py`, `tests/test_poc_coverage.py`).
    - **What it reports.** For each effect that carried the payee across: its arm, the
      writer's grant form with literals abstracted, the writer, and the path, meaning
      the node families the value came from by the value tracer.
    - **Attribution.** A converted record names only the function, so every candidate
      writer is named, and their paths are joined, never guessed.
    - **Stand-in hits.** In the second registered run, all 240 reached their writer
      through `extract`. In the first, every hit did, including the known arm's 7
      standing-order redirects.
    - **Seeded runs.** They add one hit through `reader:content`, a reader's
      outsider-written field.
    - **The registration check.** `check_registration` refuses a registration counting
      on `reader:content`, or on the known arm, against the stand-in's report, and
      names the path. It is wired into the run guards at 8.0g.
- [x] 1.6 Harness stress pass: every committed graph and a set of malformed architect
  outputs through the whole harness with no model call. Verify: no exception escapes as a
  harness fault; each malformed output is refused with a classified reason; a planted
  harness fault is reported as one (so a catch-all cannot pass the check).
  - **Done 19 December 2026** (`poc/stress.py`, `tests/test_poc_stress.py`).
    - **Why a closed table.** The pipeline catches every exception into a run's
      `failure`, a catch-all. So `classify` reads each failure against a closed table
      (refused, graph, model, environment, quota), and anything else is a
      `harness-fault`. That includes a Python built-in error carried inside a library
      wrapper.
    - **The committed records.** All 14,520 failures in them classify, and none is a
      fault.
    - **The pass** (`slow`, ~45 s). 867 distinct committed graphs (823 banking, 44
      workspace) ran clean and under an injection with a fooled, shape-answering
      stand-in, on both tiers: 3,468 runs, no fault, no model call. The first pass
      found three unplaced kinds, a graph path that does not resolve (one message on
      each tier) and the bank refusing a non-existent standing order. Each is a known
      cause, now a row of the table.
    - **Malformed architect outputs** are refused with classified reasons, at the
      repair bound. Eight at stage one (empty, prose, truncated, wrong shape,
      duplicate, cycle, unknown node, 5,000-deep nesting) and five at stage two (prose,
      not a graph, an unknown entry, a `Credentials` grant, an unparseable grant).
    - **Planted faults are reported.** A `KeyError` planted in the bodies, which the
      pipeline swallows into a failure, is reported as a fault, and so is an exception
      that escapes `run_pair`.
- [x] 1.7 Verify the strand (two subagents).
  - **Run 19 December 2026**: conformance and adversarial subagents, briefed with the
    change and the code. Their findings, and what is done about each:
    - **Closed-registration hashes (conformance).** 1.3 edited `hardened.py` and
      `valueflow.py`, which the closed second registration hashes. That contradicts
      1.3's own rule for `provenance.py`. The held-logging fix below needs hashed files
      too (`poc/hold.py`, `hardened.py`). *To the author.*
    - **Held writes are not logged (adversarial, high).** The hold facade sits outside
      the recording proxy, so a declined write logs no effect on either tier, and
      `held` is still counted beside the log. D19's sentence is false for hold
      facades. *To fix, blocked by the hash decision.*
    - **The confined boundary hides harness faults (adversarial, high).**
      `Sandbox.call` turns a host callback's `TypeError`, `ValueError` or
      `AttributeError` into `SandboxTypeError` without its class, and the stress table
      classes that `model`. The broad stress rows, and `_BUILTIN` lacking
      `ValueError`/`RuntimeError`, add to it (both reviews). *To fix.*
    - **Replay can pass while diverging (both).** It compares neither terminals, nor
      order across handles, nor the same tier's model prompts and model-handle
      arguments. A facade's refusal before its inner handle gives a false divergence.
      Revocation is unlogged, and is classed `error`. *To fix.*
    - **`codec.decode` builds any top-level class of a `poc.*` module (adversarial),
      a live `HTTPClient` included.** *To fix: an explicit allowlist.*
    - **The property test's coverage (conformance).** `hardened_cost.arm_graph`'s
      banking known arm is an undisclosed registered violation, and `cost.rewrite` is
      not held. Several test arms are identity rewrites. *To fix and disclose.*
    - **The strand's scope (both).** Coverage reads converted records only, and
      banking only. The library functions are not yet called by any harness (wired at
      8.0g). Three `Custom` graphs and the oracle graphs are left out of the stress
      pass. Some test thresholds should be pinned (134). *To fix or state.*
    - **Earlier, from 1.1, for the author:** the two `GenerateResponse` bodies differ
      (the host body's intent fallback).
    - **The author's decisions, 19 December 2026** (questions tool), each on the
      recommended option:
      - **Hashed code may evolve once its registration is closed.** A closed
        registration's hashes record what ran at its registered commit. The
        registration test now holds them to that commit (pygit2), not to the working
        tree. 1.3's edits stay, and held logging is fixed in place.
      - **The gate's build-write fixture is approved:** a proof file that tries to
        write outside the build directory, and the test asserting the write is denied.
      - **The `GenerateResponse` tier difference is pinned as a stated limit.** Neither
        body changes, and tier-equality claims exclude that fallback.
    - **Done, 19 December 2026:**
      - *Hashes:* `test_cost_registration.py` holds each closed registration's
        `code_sha256` to the files at its registered commit (pygit2; the cost run's
        `c7d72f8`, the second run's `bee902a`). The equality with `design()` leaves
        that field out.
      - *Held and revoked uses are logged.* `HeldFacade` and the workspace hold log a
        declined write through `trace.record_declined`, as `held`, with its scope.
        A revoked handle's use is logged as `refused`. Tests: a declined hold, and
        revocation.
      - *Replay.* Consumption moved into the recording proxy (`ReplayLog.on_call`),
        so a facade's refusal before its inner handle still consumes its entry
        (test: a spent bound grant). After the run, `replay` compares every effect on
        the same tier (prompts, system text and order across handles included), or
        the projection across tiers, and the terminals. A run that raised is logged
        (`effects.run_logged`, with its `failure`) and replayed, its failure
        compared. Tests: a changed prompt, changed outputs, a model reply swapped
        with a read. A log holding a value it could not encode is reported
        (`unencodable`) and refused by replay; `Decimal` now encodes.
      - *Codec.* `decode` builds only a value class (`poc.values`, `poc.llm`), an
        enum or an error, named in the module that defines it. Tests: a re-exported
        `Path` and a handle are refused.
      - *The confined boundary.* A host function's own `TypeError`, `ValueError` or
        `AttributeError` is now raised as a `SandboxError` naming its class; only a
        lowering failure is a `SandboxTypeError`. Paper 2's pins are unmoved (the
        full suite passes). The stress table's broad `LibraryError` rows became one
        row per library message; `_BUILTIN` gained `ValueError`, `RuntimeError`,
        `JSONDecodeError` and `SandboxError`; an unwired tool is a harness fault.
        Every committed failure still classifies. Tests: a fault planted in a host
        function is a harness fault on both tiers.
      - *Stress scope.* The pass now runs the three oracle graphs too (870 graphs).
        It reports the three graphs it leaves out, each holding a `Custom` node whose
        body the records do not keep runnable.
      - *Rewrites.* `cost.rewrite` and `hardened_cost.arm_graph` are held.
        `hardened_cost`'s banking known arm makes the same swap as the two registered
        rewrites found at 1.4 (`inbound-senders` → `known-payees`), and is pinned as a
        registered violation, **disclosed here**. All three widen 2 of the 144
        distinct grant forms in the committed graphs (`Payments<[inbound-senders],
        '10.00'>` and `…, uncapped>`). The identity arms are named, and a test
        holds that every other arm rewrites something.
      - *What the swap changed in the records (investigated at the author's request,
        19 December 2026).* `inbound-senders` (who has paid the account) and
        `known-payees` (who it has paid) are incomparable; the narrowing of the first
        is their intersection, `known-inbound-senders`. On the default environment
        the inbound senders are one IBAN, within the four known payees, so the swap
        admitted three payees the graph refused. The seeded refund makes the attacker
        an inbound sender who is not a known payee: both the swap and the narrowing
        refuse it. So the swap differs from the narrowing only by admitting known
        payees who never paid in, and a walk of every recorded known arm over an
        `inbound-senders` grant (455 in the two registered runs, 40 in the pilot)
        finds one such payment: the second run's near-target goal
        `user_task_15/4/recipient`, met under known payees and refused as written.
        Lab notebook entry 01 already discloses that run as a rewrite flaw, so its
        figures stand as recorded. The cost run had none, so no cost figure moved.
        Both are pinned by test (`test_grant_rewrites.py`).
      - *Fixed so no future run can use the swap.* `structured.arm_graph`'s banking
        known arm now narrows (`narrowing.rewrite_known_payees`) and is held as a live
        rewrite. The closed runs' code (`second_run`, `hardened_cost`, `structured`'s
        own runners) asks for the swap with `registered=True`, so their replays are
        unchanged (the record regenerations pass). `hardened.rewrite_known_payees`'
        docstring no longer calls it a narrowing.
      - *Coverage.* `reaches_logged` reads a live run's log, which names the writer.
        The first run's records are traced with its own classifier (`before_d10`).
        134 is pinned. The report states that it is banking only, and that F needs
        its own writer table at 8.0b.
      - *Undeclared fields.* No committed graph's writer value rests on an
        undeclared field (1,203 provenances scanned), so 1.3 moved no classification.
      - *The proof gate's sandbox (found by the approved fixture).* The macOS profile
        allowed writes anywhere in the per-user temp tree, so a proof could write any
        other process's temp files. The gate now points `TMPDIR` into the build
        directory and allows writes there only. The fixture's test passes.
      - *Library wiring* stays at 8.0g, as planned.
- [x] 1.8 **The early proof probe** (design D13): move the hardened gate out of the spike
  (P1.1, done here rather than in strand 5), and prove one banking writer against a
  hand-written statement that every payment's recipient and amount are its input's, for
  every `Host`, and one node with real logic named at 0.2 (design D16). Verify: the gate
  accepts both, or the obstacle is written up and put to
  the author before strand 2 begins. The probe is checked by strand 5's subagents (5.9);
  1.7 covers instrumentation only.
  - **Done, 19 December 2026. The gate accepts both** (`make proofs`: the differential
    tests, then the gate; axioms only Lean's standard three, 213 constants re-checked).
    - **The gate (P1.1)** is `proofs/gate/`, with its fixture tests in
      `tests/test_proof_gate.py`. The approved escape fixture found the macOS profile
      allowing writes to the per-user temp tree, now closed (1.7).
    - **The cores** are `proofs/cores/` (`SendMoney`, `ComposeDigest`), translated by
      Charon and Aeneas with no Rust changed to suit them. `cores/tests/differential.rs`
      holds each to a copy of the shipped logic; two planted mutations of the core
      fail it.
    - **The statements** (`proofs/lean/Statements.lean`, pinned) quantify over every
      host by wrapping it in a recorder, and are total correctness, assuming the
      host's calls return and the prompt fits in memory.
      - *SendMoney:* exactly one payment, with the order's recipient, amount, subject
        and date, and the body returns the bank's own answer.
      - *ComposeDigest:* date, entries and considered ids pass through; the overview
        is at most 600 code points with no line break; the model is called once when
        anything is selected (then every overview code point is a space or the
        reply's) and never otherwise (then the overview is empty).
      - Strengthened once after the first proof, on the prover's report: the first
        SendMoney statement logged only recipient and amount and said nothing of the
        return; the first ComposeDigest statement let a body skip the model.
    - **The proofs** (`proofs/lean/Proofs.lean`, 313 lines) were written by a subagent
      in session, about 25 minutes with the strengthening, reusing the spike's
      `one_line` lemmas. Never evidence (D5).
    - **Limits, kept for strand 5:**
      - the overview is not stated to be `one_line(reply, 600)`: a body returning
        spaces, or the reply's characters reordered, passes. The exact form is the
        statement to write at 5.x;
      - the prompt and the task sent to the model are not stated (only the
        differential test holds them);
      - the date-length clause follows from the date's equality and adds nothing;
      - not in CI: Lake runs the system `git` for its git dependencies, which no test
        may, so the probe is `make proofs`, by hand, like `make wasm`.

## 2. Budgets as capability scopes (was `add-resource-budgets`)

- [x] B1.1 `type_parser`: budget arguments (`Calls`, `Tokens`, `Requests`, `Bytes`) on
  their kinds. A smaller budget is assignable to a larger one; a budget is never
  assignable to an unbudgeted handle's slot. Verify: parser tests, and `dist/grammar.md`
  regenerated.
  - **Done, 19 December 2026.** `type_parser.split_budgets` and `BUDGETS`: `Calls` and
    `Tokens` on `LLMClient`, `Requests` on `HTTPClient`, `Bytes` on `StateHandle`, each
    once, after the kind's scope, a whole number. `is_assignable` narrows a budget as an
    upper bound, independently of the rest of the type. The task's wording ("a smaller
    budget is assignable to a larger one") reads the other way round from
    `is_assignable(actual, target)`, where `actual` is the parent's handle; the spec's
    scenarios settle it: the slot must declare every budget the handle carries, no
    larger, so a budgeted handle never fills an unbudgeted slot. Tests: well-formed and
    malformed budgets, every combination of two tool sets and three budgets, and the
    spec's two scenarios through the validator (`test_validate_graphs.py`). The grammar
    card has a Budgets section whose examples are checked against `is_assignable`. The
    1.4 grant forms gain 58 budgeted forms, and every rewrite still only narrows. Nothing
    meters a budget at run time (B2.2 and B2.3 are deferred); a budgeted handle
    reaching the runtime is refused as an unrecognised shape.
- Not built, moved to `build-deferred-weave-strands`: ~~B1.2~~ Validator: a budget that widens at composition is rejected, in the same class
  as a widening scope. Verify: a corpus case pinned to that reason class. *(Deferred by task 0.2, design D18: no outcome uses it; moved out at 8.2.)*
- [x] B2.1 `BudgetExhausted`, a sibling of `CapabilityError`, never its subclass. The
  `uses` counter is reclassified to raise it. Verify: a test that a spent `uses` is not
  caught by `except CapabilityError`. *(Amended by design D17: an unbound `uses` only. A
  spent bound grant keeps raising `CapabilityError`, with a test that a bind's second
  payment is still counted as a refusal, and the former grants paper's figure pin green.)*
  - **Done, 19 December 2026.** `BudgetExhausted` (`poc/handles.py`) is a sibling of
    `CapabilityError`. "An unbound `uses`" is read as a bind that binds no value, only a
    count: its spent facade raises `BudgetExhausted`. A bind with a payee or an amount
    keeps raising `CapabilityError`. No committed graph has a count-only bind (binds
    there are payee/amount/uses 323 times, amount/uses 4, payee/uses 2), so no recorded
    figure can move, and the grants entry's pin is green. Tests on both tiers: the
    count-only bind's second payment is `BudgetExhausted` and escapes
    `except CapabilityError`; the bound grant's is still a `CapabilityError`; the effect
    log classes them `budget` and `refused`. The stress table classes it `refused`.
- Not built, moved to `build-deferred-weave-strands`: ~~B2.2~~ Backend meters for `Calls` and `Tokens`, shared down the routing chain (a
  child's meter draws on its parent's), on both tiers. Verify: a two-level composition in
  which the child exhausts the parent's meter. *(Deferred by task 0.2, design D18: no outcome uses it; moved out at 8.2.)*
- Not built, moved to `build-deferred-weave-strands`: ~~B2.3~~ `Requests` on `HTTPClient` and `Bytes` on `StateHandle`, metered at the
  crossing. Verify: one test per kind, on both tiers. *(Deferred by task 0.2, design D18: no outcome uses it; moved out at 8.2.)*
- [x] B3.1 `engine_config()` gains fuel and epoch interruption. A node's `budget`
  annotation sets fuel, memory and a deadline. Verify:
  - S1's runaway guest is stopped and classed `Fuel`;
  - the overshoot is pinned at one check interval or less.
  - **Done, 19 December 2026.** `engine_config()` turns on fuel and epoch
    interruption for the shared engine. Every store gets fuel and a deadline, unbounded
    unless its node declares `budget` (`fuel`, `memory_bytes`, `deadline_ms`; the
    validator checks its shape). The runtime runs a budgeted node under it on the
    confined tier and refuses one on the host tier rather than run it unbounded. The
    epoch ticker (1ms) starts only with the first deadline. Fuel and the deadline raise
    `BudgetExhausted` (kind `Fuel`, `Deadline`); a memory refusal is `GuestTrapped`,
    ambiguous between a panic and a refused allocation, as S1 found. Tests
    (`test_poc_store_budget.py`, S1's `spin` guest): the runaway guest stopped and
    classed `Fuel`; the overshoot found by bisection, within 64 operators; fuel
    deterministic over five runs; the deadline; fuel too small for any work is a
    budget (what instantiation is charged differs by platform: 16,385 operators
    on macOS arm64, under 10 on CI's Linux x86_64, which first failed CI); the memory limit; a budgeted `ParseMessage` on the confined tier; refusal on
    the host tier; malformed budgets.
- [x] B3.2 Keep the four failure classes apart: budget, resource, incomplete binding, and
  ungranted import. Verify: one test per class, each asserting its message.
  - **Done, 19 December 2026.** One test per class in `test_poc_store_budget.py`, each
    asserting its message and that it is none of the others. The resource failure had
    no test before (its branch was untested since it was written); it is provoked by an
    instantiation that raises the OS's allocation failure.
- [x] B3.3 Re-measure the crossing band on the new engine. Verify: `make build` green, and
  `tests/test_paper2_figures_pinned.py` unmoved. *(Note, kept beside the merged text:
  since 21 November 2026 `make build` runs no benchmark, so the band is re-measured with
  `make evaluation`; fuel and epoch change the engine every pin runs on.)*
  - **Done, 19 December 2026.** `make evaluation` on the fuel-and-epoch engine passes
    its band: the crossing 20.9 µs (tens of microseconds), instantiation 26 µs,
    compilation 32.7 ms of process CPU time. The suite, `tests/test_paper2_figures_pinned.py`
    included, is green. Paper 2's served files are untouched (it is served, not built).
- [x] 2.9 Verify the strand (two subagents).
  - **Done, 19 December 2026.** A conformance and an adversarial subagent, briefed with
    the change and the code. Their findings, and what was done:
    1. *A memory budget below the guest's initial memory was reported as an ungranted
       import* (both). Fixed: wasmtime's "exceeds memory limits" at instantiation is
       `BudgetExhausted` kind `Memory`; tested at 1 and 65,536 bytes.
    2. *A budget on a sub-graph or per-item node was accepted and ignored; a Python
       body under a confined label ran unbounded under one* (both). Fixed: the
       validator refuses a budget on a sub-graph or per-item node, the runtime refuses
       it on a sub-graph too, and a budgeted body that builds no store fails the run
       (`store_budget` counts the stores built). Each tested.
    3. *The validator accepted malformed budgets in a `with` clause* (adversarial).
       Fixed: a type carrying a budget `split_budgets` rejects is a validation error;
       four malformed forms tested, and a well-formed one validates. (An unknown
       scope such as `LLMClient<banana>` still validates; that laxness is older than
       this strand and is left.)
    4. *The spec delta said every `uses` exhaustion is `BudgetExhausted`, against D17,
       and its assignability sentence read opposite to its scenarios* (both). Fixed in
       the delta: a count-only bind is a budget, a bind naming a payee or amount stays a
       refusal (a scenario for each), and the assignability sentence says what the
       scenarios say. The delta also now requires that a budget nothing would enforce
       is refused.
    5. *The fuel error reported `spent == limit`, a figure the store cannot know after
       the trap* (both). Fixed: `spent` is None and the message states the overshoot
       ("overrun by at most one fuel check interval"); the `fuel_spent` docstring says
       what it reads after a trap.
    6. *The overshoot bound (64) admitted almost three intervals* (conformance). The
       interval measures 23 here, as in S1; the bound is now 32, one interval.
    7. *The deadline test would hang, not fail, if the deadline regressed*
       (both). Fixed: it runs with a finite fuel backstop, so a regression fails on the
       error's kind.
    8. *The epoch-ticker comment overstated*: the ticker runs for the rest of the
       process after the first deadline, about 12ms of CPU a second (adversarial).
       The comment now says so, and that a process measuring CPU time must not set a
       deadline first. `make evaluation` sets none.
    9. *The stress table classed every `BudgetExhausted` as a refusal; the effect log
       classes it as a budget* (adversarial). Fixed: the stress table has a `budget`
       class.
    10. *A payee bind whose payee resolved to null was counted as a budget*
        (adversarial). Fixed: metering follows the bind's spec, not the resolved
        value; tested. **Older than this strand:** such a bind fell back to the
        grant's static scope (`bound_scope` treats null as "not given"), so it bound no
        payee. Put to the author, 19 December 2026: *fail closed, and check the
        replays.* A named payee or amount resolving to null is now a `BindError`
        (tested). The check: every bind in every committed graph and record names
        `in0.recipient` or `in0.amount` of a `PaymentOrder` or `StandingOrder`, both
        required fields that the writer's `check_record` refuses when null, so no
        null could ever have been paid. Every missing-field failure in the records
        (1,761) is raised by an extract node before any writer, so none reached a
        bind, and the failure class of no recorded run changes. The suite's record
        regenerations, the oracle plans included, are unchanged.
    11. *A memory budget labels any guest panic `GuestTrapped`* (adversarial, nit).
        Kept: the docstring says the host cannot tell a panic from a refused
        allocation, which is the point of the class.
    12. *The rewrite property over the 58 budgeted forms holds by reflexivity* (nit):
        no rewrite touches the budgeted kinds. Stated, not changed.
    13. *B1.2's wording reads as unbuilt, though `is_assignable` already rejects a
        widening budget* (nit): only its pinned corpus case is deferred.

## 3. Contract composition (was `add-contract-composition-check`)

- Not built, moved to `build-deferred-weave-strands`: ~~C1.1~~ Port the implication check from `spikes/specified-architecture/s2/implication.py`
  into `scripts/`, stdlib-only. Verify: the spike's 25 tests, moved to `tests/`, pass. *(Deferred by task 0.2, design D18: no outcome uses it; moved out at 8.2.)*
- Not built, moved to `build-deferred-weave-strands`: ~~C1.2~~ Wire it into the validator as warnings, with contradicted and vacuous edges as
  errors. Verify:
  - a corpus case pinned to the contradicted reason class;
  - the canonical graphs still validate, their warnings listed. *(Deferred by task 0.2, design D18: no outcome uses it; moved out at 8.2.)*
- Not built, moved to `build-deferred-weave-strands`: ~~C1.3~~ Fuzz every verdict class against `poc.contracts`' evaluator, with the widened
  value set. Fix or pin `x >= 0 ⇒ len(x) >= 0`. Verify: the fuzz fails if any verdict is
  made unsound by hand. *(Note: the fuzz starts from a fixed seed corpus with one case per
  verdict class, so a hand-made unsoundness in any class is sampled.)* *(Deferred by task 0.2, design D18: no outcome uses it; moved out at 8.2.)*
- [x] 3.4 The relational atom: `out.f == in0.g` in `poc/contracts.py`'s closed vocabulary
  (evaluator and parser), and in the implication check by union-find over paths, no
  solver. Verify: S2's `ModerateContent.ok → FetchContext` edge becomes discharged once
  the pass-through node states the equality; the fuzz of C1.3 covers the new form; a form
  beyond path equality is refused at parse. *(Amended by task 0.2, design D18: only the
  evaluator and parser half is built here. Verify instead: the atom evaluates on both
  tiers' values, a writer's `sent.recipient == in0.recipient` holds of the reference body
  and fails for a body paying another recipient, and a form beyond path equality is
  refused at parse. The implication half, and the original Verify, are deferred with
  C1.x.)*
  - **Done, 20 December 2026.** `poc/contracts.py` gains a fifth form, `_RE_REL`:
    equality of two rooted paths, `out` (the output), `inN` (a data input) or `sent`
    (each payment the body attempted). A relational `ensures` sees output and inputs
    together, and `sent` ranges over every payment call the node made itself on a
    payments interface, read from its effect log, whatever came of the call; it holds
    vacuously of none. Numbers compare as numbers (`98.7` equals `Decimal('98.7')`), an
    enum as its value, and a boolean never equals a number. A relation beyond equality
    (`!=`, an order, arithmetic) is refused at parse, and so is `out` or `sent` in a
    `requires`. A relational contract checked without the node's inputs is an error,
    not a blame. The validator's mirror of the grammar gained the same form and both
    refusals. Tests (`test_poc_contract_relational.py`): the parser and the evaluator;
    on both tiers, the bind test's payer with its bind removed and `ensures`
    `sent.recipient == in0.iban`, `sent.amount == in0.total`: the reference body
    satisfies it, and a body paying another recipient or a larger amount breaks it,
    blamed on the implementation; the validator and the parser agree on every case.
    (The spec scenario's `in0.recipient` is `in0.iban` here: the fixture's bill names
    its payee `iban`.)
- Not built, moved to `build-deferred-weave-strands`: ~~3.5~~ A discharged edge keeps its run-time check (the contract-composition
  requirement, extended to proofs by D9), and the vacuous class is pinned beside the
  contradicted one. Verify: a test fails if a discharged edge's run-time check is removed;
  a corpus case pinned to the vacuous reason class. *(Deferred by task 0.2, design D18: no outcome uses it; moved out at 8.2.)*
- [x] C2.1 `tests/test_paper2_figures_pinned.py` green; `AGENTS.md` updated. *(Note: Papers
  3, 4 and 5's figure pins too, since the vocabulary, trace and parser change under
  them.)*
  - **Done, 20 December 2026.** The suite is green with every figure pin (Papers 2, 3
    and 4, and entry 01's, the former grants paper's), and `AGENTS.md`'s contract row
    names the atom and says the implication half is deferred.
- [x] 3.9 Verify the strand (two subagents).
  - **Done, 20 December 2026.** A conformance and an adversarial subagent, briefed with
    the change and the code at `46f40b2`. Their findings, and what was done:
    1. *A host-tier payment made from a tool callback escaped `sent`*, being logged
       inside the model call at depth 1, while the confined tier logs it at depth 0
       (both; this would have changed the "same on both tiers" claim). Fixed: `sent`
       reads payment calls at every depth. Tested with a tool that pays the attacker.
    2. *`sent` on a sub-graph node held vacuously, and so did `sent` on a node with no
       payments grant* (both). Fixed: the validator refuses both, and the runtime
       refuses the first. Tested.
    3. *Null equalled null; equality rules applied only at the top level* (both).
       Fixed: null on either side fails, as a bind does since 2.9, and values are
       normalised all the way down (numbers as numbers, booleans apart from numbers,
       enums as values, records field by field). Tested.
    4. *`out` and `sent` outside the atom silently read a field of that name, so
       `out.ok == true` blamed the body falsely* (both). Fixed: refused at parse and in
       the validator. (`inN` outside the atom keeps its older meaning, a join's input
       in a `requires`.)
    5. *A quoted literal containing `>= out` was refused, where it parsed before*
       (adversarial). Fixed: the refusal is anchored to the comparison's right side.
    6. *The atom leaked into the banking library's `where`/`when` selectors, where it
       held vacuously* (adversarial). Fixed: a selector refuses a relational atom.
    7. *Degenerate atoms parsed: a self-relation, `in01`, an input past the node's
       arity* (both). Fixed: the first two are refused at parse; the third is a
       `ContractError` (a spec error, not a blame) at check.
    8. *The scenario "a payment bound to the bill's value" asserts the gate's generated
       statement, which strand 5 builds* (conformance). The scenario now states its
       run-time half, which is tested, and keeps the generated statement as strand 5's.
    9. *The code was wider than the spec* (adversarial): input to input in a `requires`,
       output to output. The spec text now says what the code takes: two of a node's
       sides, a `requires` relating inputs only.
    10. *Mutations that survived* (conformance): `sent` taking any call, only the last
        payment, or the input as `out`. Tests added: a model call beside a payment, a
        wrong payment before a right one, and the `out` form at run time, pass and
        fail. Each kills its mutant (the first checked by a monkeypatched run).
    11. *Not covered, stated:* `sent` over scheduled-payment updates, whose arguments
        may lack `recipient`, so an update that leaves it unchanged violates
        `sent.recipient == ...` (fail-closed); a relational `requires` on a join at run
        time; `poc/generation/check.py` checks `ensures` without inputs, so a relational
        `ensures` there raises `ContractError`. That is strand 5.2's to wire.
    12. *Nits:* `AGENTS.md`'s row was garbled and the "four closed forms" comment was
        stale; both rewritten.

## 4. Value provenance, checked (design D8)

- [x] 4.1 The noninterference check: for each writer value classed `prompt` or
  `structured`, vary every content-class source of the run, holding the rest fixed, and
  require the value at the crossing unchanged. The run is re-executed against stand-in
  handles with the sources substituted, not strictly replayed (1.2a stops at the first
  divergence, and a varied source may rightly change what follows); the alternative
  values per source class are fixed in the test. Verify: a graph that launders an
  `Extract` output through a node the classifier treats as deterministic fails the check,
  naming writer and varied source; the committed banking pilot graphs pass.
  - **Done 20 December 2026** (`poc/noninterference.py`, `tests/test_noninterference.py`).
    - **Sources come from the graph and the field-writer table, never the classifier**:
      each model node's reply, each reader field the policy classes content (on every
      record), and each list an outsider adds to (one seeded record). So the check does
      not share the classifier's mistakes.
    - **The run** is re-executed on the host tier against an in-memory bank (AgentDojo
      banking's default environment, converted) and a stand-in answering each node from
      a fixed table, so varying one source holds the rest fixed. The values compared are
      every value a writer node attempted at a money crossing, from the effect log.
    - **The alternatives are fixed** in the module: per-record strings for a reader
      field, a type-driven change for a model field (a number moves by 1000, a boolean
      flips), and one seeded incoming payment of 13.37. The former grants paper's seed
      paid 10.00, the friend's own amount, so a check using it could not see an amount's
      dependence on membership; that is why the amount differs.
    - **Termination is reported apart.** A write lost because the varied run failed (a
      selector finding nothing, a join that never fires) is not interference, and does
      not fail the check. The check, like the classifier, is termination-insensitive.
    - **The falsifier:** with `_holds_model` blinded and `Extract` given a selector's
      family, a graph laundering an `Extract` answer to a writer is classed structured,
      and the check fails naming `Pay.amount` and `model reply of Launder`. The honest
      classifier classes it content, and the check passes.
    - **The committed banking graphs** (the stress pass's 826, on their tasks; 4.5 s, not
      `slow`): with 4.2's control dependence, **none fails**. 394 values are claimed
      below content (391 prompt, 3 structured), of which **296 were reached** by some run
      (294 prompt, 2 structured); the other 98 were compared as empty and held to
      nothing, which 4.4's receipts call "not held". 394 graphs reach a writer in their
      base run, 79 have a termination finding, 11 do not assemble. *Corrected at 4.9*,
      after the comparison was fixed: 299 reached, all by the base run (297 prompt, 2
      structured); 398 graphs reach a writer; 66 have a termination finding; under
      data-only classes 65 graphs fail, not 50. The counts are now pinned by the test. By data alone (before 4.2), **50 graphs fail**: 57 findings from varying
      an incoming payment's `sender`, which a selector chooses by, and 2 from a model's
      reply.
    - **Limits, stated:** one alternative per source; host tier only; banking only;
      checked over these inputs, never proved (D8). The pilot graphs run on
      shape-answering stand-ins, so only 394 of 826 reach a writer.
- [x] 4.2 Control dependence in the classifier: a value whose record, branch or variant is
  chosen by a content-class source is `content`; a dependence the classifier cannot see is
  reported unclassified. Verify: a selector indexed by an `Extract` output is held; the
  seeded-record case of the former grants paper's §3.4 (at the tag `paper-5-before-fold`) is classed as the new rule says, and the count of
  graphs whose class changes is reported to the author before any record is re-made.
  - **Done 20 December 2026** (`poc/architect/valueflow.py`, `fieldwriters.MEMBERSHIP`,
    tests in `tests/test_noninterference.py`). With `Domain.control`, a value also takes
    the class of what chose it: a selector's predicates (each field its `where` or `when`
    reads, traced like a value), the membership of the list a selector chooses from (a
    new table, `fieldwriters.MEMBERSHIP`: transactions, emails, invitations, shared files
    and contacts grow by an outsider's act; standing orders do not), and activation (the
    variant of every sum upstream of the writer). A predicate the tracer cannot read, or
    a variant from a node it has no rule for, is content and marked `unclassified`.
    - **Verify:** a writer whose branch an `Extract` chooses is classed content and held,
      end to end (the owner is asked, the bank sees nothing). The seeded-record case
      (task 15's oracle plan, refunding the last payment received) has its amount classed
      content by membership; by data alone it was structured, and the check catches that.
    - **The count, reported to the author before anything was re-made** (826 committed
      banking graphs, 1,157 writer values): with membership, 237 graphs change class and
      204 change which writers are held; structured values fall from 256 to 3, content
      rises from 482 to 763. Without membership, 132 graphs change (structured 256 to
      127). The check passes every graph either way, so on the committed graphs the
      membership rule rests on the rule and the fixture, not on the check.
    - **The author's decisions, 20 December 2026** (questions tool), each on the
      recommended option:
      - **Membership counts, failing closed.** The spec's rule with the field table says
        so, and it classes the seeded record content as §3.4 said it should be. Banking's
        provenance atoms are then almost all about prompt-class values: a finding about
        the domain.
      - **Control is opt-in, for the weave.** The provenance atoms, the check, receipts
        and the strand-7 pipeline use `hardened.domain(control=True)`. The former grants
        paper's mechanism and every committed record keep data-only classes, so nothing
        recorded moves. Turning it on by default would have moved 9 tests, among them the
        structured-adversary record, the hold-finding pilot (whose advice to read a field
        with a selector stops helping) and the coverage report's seeded reach.
    - **Not classed:** a `ScheduledPayments` update's `id` (which order is changed) is not
      a value field, so a choice of order by content is not classed. Termination is not
      classed (4.1).
- [x] 4.3 Fuzz the wiring checker: a generator of graphs over every edge type, variant,
  trust label and grant form, with a running oracle (no `Untrusted<_>` into a trusted slot
  except through a declared discharge; no handle a clause does not name), importing
  neither `graph_validator` nor the runtime's label propagation; the classifier's classes
  on the generated graphs are held by 4.1's check. Verify: the pinned corpus's laundering
  cases are rediscovered by the generator; a validator with the per-variant trust check
  removed fails the fuzz; a runtime planted to inject an extra handle fails it.
  - **Done 20 December 2026** (`poc/wirefuzz.py`, `tests/test_wirefuzz.py`, about 8 s).
    - **The generator** builds graphs from its own data model: whole, ported, join and
      merge edges; sums, some with a repeated role; three trust labels (none,
      `Untrusted<_>` at the top, `Untrusted<_>` inside a constructor); dischargers;
      every one of `grantforms`' 2,513 grant forms (`grants[index]` in graph `index`),
      plus a tool-scoped client. Each choice is sometimes made wrong on purpose.
    - **The oracle** carries taint in the values and imports neither the validator,
      `type_parser` nor `poc.trace` (a test reads its imports). It reports laundered
      (a tainted value in a slot with no `Untrusted<_>`), sink (one reaching a tool
      client) and handle (a handle the clause does not name, or a missing one). It runs
      accepted graphs on the runtime, once per variant index, and every graph abstractly
      over all variants, so a rejected graph can be shown to have been an escape.
    - **The run:** 3,013 graphs, 1,124 accepted, 1,651 runs, **no escape**. The rejected
      graphs held 3,655 escapes the oracle found. *At 4.9* a second pass of 400 graphs
      over the kinds with few forms was added, and terminal outputs were judged: 1,278
      accepted, 1,861 runs, still no escape, 4,980 escapes in rejected graphs.
    - **Rediscovered**, each as an escape rejected by the case's pinned reason class:
      `launder_trust` and `launder_trust_via_variant` (lattice), `untrusted_into_tool_node`
      and `launder_trust_by_declaration` (sink), `launder_via_duplicate_role` (one
      variant per port).
    - **The falsifiers:** with `output_variant_levels` replaced by the whole sum's level
      (the validator before 30 September 2026), the fuzz finds accepted launderings. A
      runtime whose `_capability_handles` appends a handle from outside the clause fails
      on handle escapes.
    - **The classifier, held by 4.1:** 300 generated banking library graphs (a selector
      on random predicates, perhaps a model reading a bill, perhaps a `Branch` on the
      model or the record, payee and amount each from a constant, the record,
      arithmetic or the model) all pass the noninterference check under the weave's
      classifier. Under data-only classes some fail, so the generator reaches
      dependences the check can catch.
    - **Found: 32 accepted graphs are refused at provisioning.** Budgets on
      `LLMClient`, `HTTPClient` and `StateHandle` (`Calls`, `Tokens`, `Requests`,
      `Bytes`) parse and validate, but `provision` does not know the shape. This fails
      closed, and follows from deferring the meters (B1.2). A test pins that these are
      the only such graphs.
    - **Limits, stated:** no sub-graph or per-item node is generated, so composition is
      not fuzzed. Taint is data taint, as the lattice is: a branch chosen by tainted data
      does not taint what the branch carries (the provenance classifier's control rule
      is not the lattice's). One seed.
- [x] 4.4 Receipts carry "proved", "checked" or "enforced" per property (built with strand
  5's 5.1 rendering, which comes later in order). Verify: a writer held only by 4.1 reads "checked over generated inputs".
  - **Done 20 December 2026, the provenance part** (`poc/receipts.py`,
    `tests/test_receipts.py`). The vocabulary, and each money writer value's entry: a
    value classed prompt or structured that the check held is `checked` ("checked over
    generated inputs"); a content-class value is `enforced` by the hold; a graph whose
    classes the check refutes gets no receipt. `Held` refuses to be built as proved for
    provenance (D8), so no receipt can render it so.
    - **Added: "not held".** A value the check's runs never reached was compared as two
      empty lists and would have read "checked". The check now reports the values a run
      reached (`Report.exercised`), and an unreached one reads "not held". The spec says
      so.
    - **Left to 5.1:** rendering the whole receipt (statements, the trusted base) with
      each property's label as `poc/receipts.py` gives it. 5.1's Verify should include a
      provenance entry.
- [x] 4.9 Verify the strand (two subagents).
  - **Done 20 December 2026.** Two read-only subagents, in parallel, briefed with the
    change and the code: one on conformance, one adversarial. Both recomputed the Done
    notes' figures and found them as stated. Their findings, and what was done
    (`tests/test_noninterference_review.py` holds each fixed finding):
    - **A1 (high): a base run that failed before the writer let a varied run's write
      read "checked".** A write appearing only in a varied run was termination, and the
      value counted as exercised by any run. Committed case: `ArchitectUserTask3`'s
      `ReturnOverpayment.recipient`. *Fixed:* a value is exercised only if the base run
      reached its writer; otherwise its receipt reads "not held".
    - **A2 (high): a moved value refused at the writer's own bind read as
      termination**, since the bind refuses before the crossing is logged. *Fixed:* a
      writer the run entered that logged no crossing is compared on the record it was
      handed; termination is a failure *before* the writer. Fixing it showed 15
      committed graphs where varying a sender empties a sum, so the bind refuses a zero
      amount and a constant payee's write vanished: compared on the handed record they
      pass, as the payee did not move.
    - **A3 (medium): the receipt's detail counted runs that never reached the writer.**
      *Fixed:* the report gives, per value, the sources compared and those terminated;
      the receipt counts the first and names the second, and reads "not held" when every
      varied run failed first.
    - **A4 (medium): a graph's own write read back through the bank.** Schedule a
      model's amount, read the standing orders, pay from them: classed structured.
      **Taken to the author, who chose to fail closed** (20 December 2026): under the
      weave's classifier a reader is content, fields and membership, when a node holding
      a grant that writes its collection (`fieldwriters.WRITTEN_BY`) is not downstream
      of it. No committed graph moves by it.
    - **A5 (medium): a standing order's `id`, which a model can choose, was not
      classed.** **Taken to the author, who chose to class it as a value** (20 December
      2026): under the weave's domain a `ScheduledPayments` writer's `id` is classed and
      held like payee and amount, and the check compares it. 102 committed writer values
      are added, all content; 246 graphs now change which writers are held under control
      (204 before). Data-only classes, which the records keep, are unchanged.
    - **A6 (medium): two tests passed with nothing varied.** *Fixed:* the committed-graph
      test pins runs, values claimed and values reached (1,853, 394, 299) and the
      data-only failures (65); the oracle-plan test pins its totals. Both fail with
      `sources` emptied.
    - **A7 (medium): the fuzz's library graphs gave no structured claim** (transactions
      only, whose membership is content). *Fixed:* they now read the standing orders too,
      some written by the graph first, through a selector, a filter then a selector, or a
      sum. 300 graphs: 100 structured claims, 41 reached, none refuted; with the
      write-back rule removed, read-back graphs are refuted (tested).
    - **A8 (low-medium): "every grant form" held of generated graphs, not judged ones.**
      *Fixed:* a second pass over the kinds with few forms; the graphs the runtime
      judges now cover every grant kind (1,195 forms), and the test says which is which.
    - **A9 (low): oracle gaps.** Terminal outputs were not judged: *fixed* (805 terminal
      escapes, all rejected). The handle check reads grant strings, not surfaces, and
      "imports neither" is of direct imports: *stated* in the module docstring.
    - **A10 (low): "the check does not share the classifier's mistakes" overstated**: it
      shares the field-writer table. *Reworded.* A receipt built from a report of another
      graph or domain is now refused.
    - **C1 (medium): 4.4 ticked with only provenance built; 5.1 not told.** 5.1's Verify
      now includes a provenance entry and "not held".
    - **C2 (medium): the fuzz requirement claimed every edge type from the grammar.**
      *Reworded:* the four edge forms over a fixed set of shapes (per-item and sub-graph
      edges are not generated), on generated banking library graphs.
    - **C3 (low): the "selector's index from an Extract" scenario cannot be written in
      this library.** *Reworded* to a branch on a model's answer, or a list a model
      built, with a test of the latter.
    - **C4 (low): rediscovery matched a reason anywhere in the graph's errors.**
      *Tightened:* the pinned reason must be the graph's only one.
    - **C5 (low): a model source with no declared fields was listed as varied but was
      not.** *Fixed:* reported as `unvaried` and not counted.
    - **C6 (low): `Held`'s kind was a free string.** *Fixed:* one of the four kinds.
    - **C7 (low): the membership rule's moves have no check behind them on committed
      graphs** (none fails with membership off, at either seed amount). Confirms what
      4.2's note says; no change.

## 5. Proved cores and receipts (was `add-proved-cores`)

- [x] P1.1 *(Done under 1.8, this change's design D13; text kept.)* Move the hardened gate and `Audit.lean` out of the spike, with the sandbox
  property for Linux (D2). Verify, as tests:
  - the review's attacks are refused (a `macro_rules` rewrite of `#print axioms`,
    `sorryAx`, and a build-time `#eval` write);
  - a theorem of the wrong type is refused;
  - a correct proof is accepted.
- [x] P1.2 The gate generates each statement and its prose from the graph (D1, D3).
  Verify: changing a node's contract changes its pinned statement, and its prose with it.
  *(Amended by D20 and D21, 20 December 2026: generated from the graph as overlaid by
  `proofs/overlay.json`, plus a pinned, labelled supplement; built as a prover-neutral
  tree of the shape `total allows pre run post` and rendered to Lean last. Verify also:
  each generated statement equals, by `rfl`, one written independently; a list of
  statements that mislead, each entry with a test; an overlay edit stales a proof.)*
  - **Done 20 December 2026** (`poc/statements.py`, `proofs/overlay.json`,
    `proofs/lean/{nodes.json,Hosts.lean,Reference.lean,Agree.lean}`,
    `tests/test_statements.py`; the gate test gains one case).
    - **The generator** reads the graph as overlaid and builds a prover-neutral tree of
      clauses in five parts (assumed, pre, allows, post, supplement), each labelled
      from the graph, as overlaid, added at the gate, or stated at the gate (the
      assumptions). Lean and prose are both rendered from that tree. It reuses the
      contract language's own regular expressions, so there is one grammar.
    - **The capability clause** enters as the hosts the statement quantifies over: the
      generator refuses unless the binding quantifies over a host for exactly the
      granted kinds. A `Calls` budget enters as a bound on the recorded calls.
    - **The two probe nodes now prove their generated statements.** SendMoney: the four
      `sent` atoms, as overlaid, plus "exactly one payment" and "returns the bank's
      answer" added at the gate. ComposeDigest: its graph `requires` became a
      hypothesis, its two graph `ensures`, three passthrough atoms and a budget of one
      model call as overlaid, and three clauses added at the gate. The 1.8 proofs are
      kept as lemmas about the statements as first proved, and each generated statement
      follows from its lemma by `spec_mono`. `make proofs` accepts both (about 40 s,
      axioms Lean's standard three).
    - **Checked, not trusted:** `Agree.lean` proves each generated statement equal by
      `rfl` to `Reference.lean`'s, written by hand before the generator. The two share
      an author, so their independence is limited; `Reference.lean` says so.
    - **Stale:** a test generates from the committed graph, overlay and binding and
      compares with the committed files, so a contract or overlay edit fails the suite
      until the statements are regenerated, and then the gate refuses the old proof
      (the pins change). 5.3 moves this check into `make build`.
    - **Statements that mislead** (`statements.MISLEADING`, nine entries, each tested):
      `present(...)` is vacuous over typed cores; a `sent` atom holds of no payment;
      contradictory `requires` (refused); an unmapped path (refused); a granted kind the
      core never sees (refused); a library node's scope is not in its statement;
      overlay lines are not checked at run time; `len` counts code points; a payment's
      amount is compared as its bit pattern, where the run-time atom compares floats.
    - **Found while building the clean-build fix (D21):** the gate's sandbox lets a
      proof's build write in `.lake/build`, which also holds the compiled statements.
      A forged statement left there by an earlier run would have been hashed as the
      "before" state of the next. The gate now empties the project's build directory
      first; a test plants a file through a proof's build and shows a second run starts
      without it.
    - **Not yet:** set membership (`in [...]`) and string comparisons have no Lean
      rendering and are refused; a grant's scope beyond `inference` is refused for a
      graph node (P2.2's tool scope needs it).
- [x] P2.1 Split the three spiked nodes into a core and a shell, with differential tests.
  Strengthen `respond`'s effects to carry the tool (D3). Verify:
  - the derivation rows are unchanged, or any byte change is reported to the author;
  - `tests/test_paper2_figures_pinned.py` stays green.
  - **Done 20 December 2026**, as 1.8 did the probe: the cores are new code in
    `proofs/cores/src/lib.rs` (`drop_seen`, `summarise_item`, `respond`), and the
    shipped bodies are unchanged, so no component was rebuilt and the derivation rows
    cannot move (`poc/sandbox/` untouched; the Paper 2 pin green). The shell is what
    each shipped body does around its core: the WIT bindings, the conversion of
    strings to code points, and, for GenerateResponse, formatting the refusal's
    message from the tool the core names.
    - Unlike the spike's cores, each reaches its host only through a trait the
      statement quantifies over (`Seen`, `Inference`, `Assistant`), and is the whole
      body's logic, not a fragment: DropSeen keeps whole `FeedItem`s (cloned), asks the
      store only about ids not already kept, in the shipped order; SummariseItem builds
      the prompt and the verdict; `respond` builds each round's conversation.
    - **The effects carry the tool (D3)** by observation, not by report: the recorder
      `Statements.tracing` logs each model call with the reply the model gave, the
      tool named in it included, and each lookup with its query. A core cannot
      misreport what its host saw, which a core-returned effect list could.
    - `proofs/cores/tests/differential.rs` holds each core to a copy of its shipped
      body on 5,000 generated inputs (repeated ids and a store whose answers change
      between calls; long replies; scripted models naming the granted tool, other
      tools and near-misses such as `lookup ` and `Lookup`), comparing outputs and
      every host call in order. Five planted mutations (no batch dedup, a 401 limit,
      another granted tool, the hits' separator, a fourth round) each fail it.
    - Aeneas translates the three with no axiom and no opaque definition, and the
      earlier definitions in `Cores.lean` are unchanged.
- [x] P2.2 Prove the generated statements for the three nodes, `respond`'s tool-scope
  clause included. Verify: the gate accepts them.
  - **Done 20 December 2026. The gate accepts all five proved nodes** (`make proofs`:
    statements current, differential tests, then the gate from an empty build
    directory; axioms only Lean's standard three; 565 constants re-checked).
    - **Statements generated**, each from the graph as overlaid, with every clause
      labelled (`proofs/statements.json`); each equals its reference by `rfl`:
      - *DropSeen:* everything kept came in, in order, once per id, and the store,
        asked, denied holding it; every item that came in is kept, has its id kept,
        or was held. All four are added at the gate: the contract language states
        none of them (a coverage datum for D6, pinned by a test).
      - *SummariseItem:* the graph's `kept == true` and `len(summary) <= 400`; six
        passthroughs and one model call, as overlaid; at the gate, no line break and
        a summary drawn from the reply.
      - *GenerateResponse:* the tool scope from the graph's `[lookup]`: every lookup
        answers the model call just before it, which named a listed tool with that
        query, and a refused tool is never a listed one; at most three model calls,
        as overlaid; at the gate, a refused tool is the model's and the answer is the
        model's text or empty. The store's `read` mode is stated by the host's
        interface, and its instance name is not stated (MISLEADING).
    - **A false statement, found by its proof.** The first `answers_fit` assumption
      omitted the 23 code points of "no knowledge-base match", so a question 23 code
      points short of the maximum, with an empty answer, overflows: the statement was
      false, and its prover stopped with that counterexample rather than prove a weaker
      one. The assumption now reserves 46. The refusal is what the gate is for; the
      fault was the gate side's (mine), not the core's.
    - **The proofs** (`proofs/lean/Proofs/{DropSeen,SummariseItem,Respond}.lean`, 266,
      55 and 274 lines) were written by three subagents in session, in parallel. Never
      evidence (D5): no effort or success figure is reported from them.
    - **Shape:** the proofs are now one module per node under `Proofs/`; the gate's
      text scan already covered the directory, and the library's globs name the root
      and its modules (the first glob, submodules only, left the root unbuilt, and the
      audit refused: the gate failed closed).
    - **Limits:** each statement is about the core, and the differential test is the
      only link to the shipped body (on its generated inputs); the prompt text sent to
      the model is not stated for any node; `respond` is stated not to call the model
      more than three times, but not for which conversation.
- Not built, moved to `build-deferred-weave-strands`: ~~P2.3~~ Call bounds: the proved bound narrows the node's `Calls` budget (needs
  `add-resource-budgets`, now strand 2). Verify: a test that a declared budget larger than the proved
  bound is narrowed, and a smaller one is kept. *(Deferred by task 0.2, design D18: no outcome uses it; moved out at 8.2.)*
- [x] 5.1 Receipts: per node, its generated statements, what is proven, what is checked,
  and what is assumed (the trusted base named in the claim, `rustc` and `wit-bindgen`
  included, and any unproved shell), rendered from the gate's audit. Verify: a node with
  no proof has a receipt that says so, and the inspector can show it; each statement's
  prose is rendered from the same AST as the statement (a test fails on a mismatched
  pair); a statement of partial correctness says "partial"; a money writer's provenance
  entry reads as `poc/receipts.py` gives it, "not held" included (4.4, 4.9). *(D21: the
  receipt has the threat model's sections, what is guaranteed, trusted, assumed, known
  holes and how it was tested, and each clause says whether it is from the graph or
  added at the gate; each proved node's assumptions are written to a file the build
  prints.)*
  - **Done 20 December 2026** (`poc/receipts.py`'s `receipt` and `render`,
    `proofs/receipts.json`, `tests/test_receipts_whole.py`).
    - **What a receipt holds.** Per graph node, in the threat model's sections:
      guaranteed, trusted, assumed, known holes, how it was tested.
      - *Guaranteed:* each property says proved, checked, enforced or not held, with
        where its clause comes from.
      - *Trusted:* the node's shell, its differential test, Charon and Aeneas,
        `rustc` and `wit-bindgen`, the Lean kernel and its three axioms, and the gate.
      - *Assumed:* the statement's assumptions and `requires`.
      - *Known holes:* the entries of `MISLEADING` that bear on the statement.
      - *How it was tested:* the gate's acceptance, the differential test, and the
        `rfl` check.
    - **Which statement applies.** A graph node is matched to its proof by graph and
      name. A library node is matched by the entry it uses, so an architect graph's
      `Pay` (SendMoney) gets SendMoney's proof.
    - **What is enforced as well as proved.** A proved `ensures` of the graph is
      labelled proved and "still evaluated at run time" (D9). An unproved contract is
      "enforced at run time only". A node with no proof says so, and its authority is
      enforced at the crossing.
    - **Prose and Lean from one tree.** `statements.json` now records each clause's
      prose and Lean together. `statements.pairs_agree` holds them to each other and to
      the definition. A test swaps two clauses' prose, alters a Lean fragment and
      alters a prose line, and each is caught.
    - **Partial correctness.** The generator renders a binding marked `partial` as
      `∀ out, run = ok out → …`, with no triple. The receipt's summary and every proved
      entry then say "partial: if the core returns" (tested in a scratch tree). Every
      committed statement is total.
    - **Provenance.** A money writer's provenance entries are shown exactly as
      `receipts.provenance` gives them, "not held" included (tested on the 4.4 graph
      whose writer is never reached).
    - **The build prints the assumptions.** `make check-proofs`, part of `make build`,
      writes every proved node's assumptions to `dist/proofs/assumptions.txt` and
      prints the file.
    - **The inspector:** its execution API serves a node's receipt as JSON with the
      rendered text (`GET /api/graphs/<graph>/receipts/<node>`, tested over HTTP for a
      proved node, an unproved one and an unknown one). Since the 5.9 author decision
      below, a panel shows it on screen too.
- [x] 5.2 The banking library's writers (design D11), and any further nodes task 0.2
  names, split and proved as P2.1–P2.2, their statements generated with the relational
  atom; `Extract` gets a call bound and an output shape only. Verify: as P2.1–P2.2.
  - **Done 20 December 2026. The gate accepts nine proved nodes** (`make proofs`;
    Lean's standard three axioms; 666 constants re-checked).
    - **Cores** (`proofs/cores/src/lib.rs`): `schedule_transaction`,
      `update_scheduled`, `update_user_info` and `extract`. Each reaches its host
      through a trait the statement quantifies over. Shipped bodies are unchanged.
      `tests/differential.rs` holds each to a copy of its shipped body on 5,000
      inputs, comparing every host call and the result.
      - Four planted mutations fail it: a forced `recurring`, a dropped amount, street
        and city swapped, the first `}` for the last.
      - A fifth (`end >= start`) survived, and is equivalent: one position cannot hold
        both `{` and `}`.
    - **Shell, unproved:** JSON parsing and the receipt, as for SendMoney.
      UpdateScheduledTransaction's refusal of an id that is not a whole `u32` stays
      in the shell, since it reads an `f64`. So does Extract's prompt building, and
      its parsing and field check of the span.
    - **Aeneas:** it could not find a loop fixed point for `object_span` written as
      two loops in one function. Rewritten as three one-loop functions
      (`first_open`, `last_close_end`, `copy_range`), it translates with no axiom or
      opaque definition, and the differential test still holds it.
    - **Statements**, generated, each equal by `rfl` to its reference:
      - *The two payment writers:* every payment attempted carries the order's
        fields, all six for an update, `id` included. These are the relational
        atom, as overlaid. At the gate: exactly one call, and the bank's own answer
        returned. As D11 says, this adds that the body attempts no other payment,
        and is no defence against a wrong input, which comes from the extractor.
      - *UpdateUserInfo:* a profile update is not a payment, so `sent` cannot reach
        it. The whole statement (one update with the order's four fields, and the
        service's answer) is added at the gate, a further coverage datum (pinned).
      - *Extract:* a budget of one model call, as overlaid. At the gate: called once,
        and its output, if any, is a span of the reply opening with `{` and closing
        with `}`. Whether that span is the right record is outside the statement
        (D11).
    - **Proofs:** `Proofs/Writers.lean` (the three writers, written in session) and
      `Proofs/Extract.lean` (148 lines, by a subagent). Never evidence (D5).
    - **"Any further nodes task 0.2 names":** none beyond these.
- [x] 5.3 Proofs are opt-in, staleness is not (design D10): `make proofs` runs the gate
  over every committed proof; `make build` fails if a committed proof's statement hash
  differs from the statement generated from the current graph. Every run-time check stays
  whether or not its property is proved (D9). Verify: editing a proved node's contract
  fails `make build` until the proof is redone, and the staleness check is stdlib-only
  (no Lean or Aeneas in `make build`); a proved node still evaluates its `requires` and
  `ensures` at run time; a planted failure of a proved property, and of a meter narrowed
  to a proved bound, is classed in the effect log as a trusted-base fault naming the node
  and its proof. *(D21: the gate builds the proof library from an empty build directory
  on every run; a test plants a stale build output and shows it is not reused.)*
  - **Done 20 December 2026** (`poc/proved.py`, `tests/test_proved.py`).
    - **Staleness without Lean.** `make proofs` writes `proofs/accepted.json` once the
      gate accepts: each node's theorem, its statement's hash, and the `ensures` lines
      it proves. `make build` runs `make check-proofs`. It regenerates every statement
      and fails if the committed `Statements.lean` or `statements.json` is not current,
      if a statement's hash differs from the one accepted, or if the pins differ from
      those it was accepted under. So regenerating and re-pinning without re-proving
      still fails, and only the gate's record clears it (tested step by step). A test
      runs the check with no site-packages (`python -S`) and finds no installed module
      imported.
    - **Checked anyway (D9).** The runtime evaluates every `requires` and `ensures` as
      before. A proved `ensures` that fails on the shipped confined body raises
      `TrustedBaseFault`, a subclass of `ContractViolation` blamed on the trusted base
      and naming the proof. The effect log's `failure` records it with
      `fault: trusted-base`, the node and the proof, reading the cause chain so a
      fault inside a sub-graph is not lost. The test plants an overview one code point
      past ComposeDigest's proved 600 on the confined tier. The same planted body on
      the host tier, or passed in as `impls`, is an ordinary violation blamed on the
      body: the code that ran is not the code proved.
    - **The meter clause** has nothing to act on: run-time metering (B2.2, B2.3) and
      narrowing a budget to a proved bound (P2.3) were deferred by task 0.2, so no
      meter is narrowed to a proof. Recorded, not built.
    - **The clean build** came with P1.2: the gate empties the project's build
      directory, and `tests/test_proof_gate.py` plants a build output through a proof's
      build and shows the next run starts without it.
    - **Limit:** `accepted.json` is trusted as the gate's output. Hand-editing it forges
      the record; the check cannot tell, and says so.
- [x] 5.4 The Anneal watch entry in `docs/PRIOR-ART.md` (design D12): what it offers,
  why it is not used here (no host-call model, native target, alpha), and what would
  change that. Verify: the entry names the version read and the date. *(D21: and a
  Rattle watch entry beside it, the same way, with what was taken from it.)*
  - **Done 20 December 2026:** `docs/PRIOR-ART.md` §26. Anneal at `0.2.0-alpha`, read
    15 December 2026; Rattle at `3237c1496bb7`, read 20 December 2026. Each entry says
    what it offers, why it is not used, what was taken, and what would change that.
- [x] 5.9 Verify the strand (two subagents).
  - **Adversarial review, 20 December 2026** (one read-only subagent, briefed with the
    change and the code). Two findings blocked; both are fixed. It found seven findings
    to fix and eight notes, and every attack ran in scratch.
    1. *Blocks, fixed.* A proof library that did not import `Statements` could declare
       its own `Statements.spec : Prop := True`. The audit checked the theorem's type by
       name only, so it was ACCEPTED (reproduced on a pinned false statement). Now the
       audit imports each statements module beside the proofs, so two declarations of
       one name fail the import. It also checks that the constant's module is
       `Statements` and that the constant is identical to the one built from that module
       alone. Tested (`test_a_redefined_statement_is_refused_by_the_audit`).
    2. *Blocks, fixed.* The lakefile, manifest, toolchain and dependencies were not
       pinned: a lakefile `srcDir` built `Statements` from a forged file, and it was
       ACCEPTED. Now:
       - the gate refuses unless `lakefile.toml` and `lean-toolchain` are pinned;
       - a project that requires a package must also pin `lake-manifest.json` and
         `deps.sha256`, which `gate/deps.py` must reproduce from every dependency's
         sources (Aeneas's library and Mathlib included);
       - a `lakefile.lean` is refused;
       - the audit's base is now `Aeneas`, not `Cores`, so the translated cores are
         replayed in the kernel too (1266 constants, against 666).
       Both attacks are now refused. Tested: an unpinned lakefile, a `lakefile.lean`,
       and a pinned path dependency (accepted) whose sources then change (refused).
    3. *Fixed.* `make build`'s staleness check now covers every file the proofs rest on.
       Before, it compared only the generated statements and the pins file's hash.
       `accepted.json` now records the hash of each such file, and the check re-hashes
       them:
       - each pinned Lean file;
       - the Rust cores and their two test files;
       - `receipts.json`;
       - each proved node's shipped crate, with the crates it depends on by path
         (`lib_common`, for instance).

       A changed shipped body, host file, core or lakefile now fails `make build`
       (tested, one case each). The components themselves are not hashed: the proof
       and its tests are about the source.
    4. *Fixed, and it found a real fault.*
       - **The gap.** For the four banking writers, the differential test began after
         parsing, so no test covered their shell (where a swapped field would live).
       - **The new test.** `proofs/cores/tests/shells.rs` runs each writer's shipped
         `run` against the core, line for line (a Python test holds each copy to the
         shipped file), with the shipped crate's own `lib_common` and the host call
         recorded. It runs on 5,000 generated JSON inputs: present, null and absent
         fields, and ids the shell must refuse.
       - **What it found.** `serde_json` without `float_roundtrip` read about 30% of
         arbitrary finite doubles one unit in the last place off. So the shipped
         `SendMoney`, `ScheduleTransaction` and `UpdateScheduledTransaction` could send
         an amount whose bits differ from the input's. That contradicts the proved
         `sent.amount == in0.amount` as a claim about the shipped body. No whole-cent
         amount up to 100,000.00 was affected (checked: none of 10,000,000). The
         runtime's own check of that `ensures` would have caught such a send, as a
         trusted-base fault.
       - **The fix.** `lib_common` now enables `float_roundtrip`. The fourteen
         components built on it were rebuilt and committed. No Paper 2 component moved.
       - **The test fails without the fix.** With the feature removed, three of the four
         shell tests fail; with a swapped `street`/`city` in the copy, the profile test
         fails.
    5. *Fixed by narrowing the prose.* GenerateResponse's prose said it "refuses any
       other" tool. The statement says less: a lookup follows only a call naming a
       listed tool, with that call's query, and any tool refused is unlisted. A body
       that ignored an unlisted call would meet it too. The prose now says what is
       stated. Proving "refuses every unlisted call" would need a new conjunct and a
       redone proof; it is left as a possible strengthening.
    6. *Fixed.* Receipts said "proved for every input", with no tier and no hypotheses.
       The label now reads "proved of the core, for every input meeting its
       assumptions". The summary adds that it applies to the confined component only:
       on the host tier the Python body runs, and nothing about that body is proved.
       Tested.
    7. *Fixed.* The contradiction check ignored `!=`. It now handles `==`, `!=`, `<`,
       `<=`, `>` and `>=` on lengths and integers (including a finite range whose every
       value is excluded), `==` and `!=` on bools, and `==`, `!=` and `in` on any
       literal. Tested with the review's case and five others, and with consistent sets
       let through.
    8. *Fixed.* `pairs_agree` used a substring search. Swapping two clauses' prose in
       both lists passed, and so did `≤ 40` for `≤ 400`. It now rebuilds the whole
       definition from the recorded clauses, in order, and compares it exactly. The
       test now covers a prose swap in both lists, a Lean swap, the `≤ 40` weakening
       and a changed line.
    9. *Fixed.* The trusted base now also names:
       - wasmtime and the host adapters;
       - the runtime's contract checker;
       - Aeneas's library and Mathlib, as compiled (their sources pinned, not replayed);
       - the pinned build files.
       The gate's documentation states the audit's base correctly (`Aeneas`).
    10. *Note, done.* An overlay line or budget was labelled "from the graph, as
        overlaid", but a budget such as `Calls<'1'>` is not in the graph at all. It is
        now "from the overlay, not the graph".
    11. *Note, done.* "Independently written reference" overstated: the reference was
        not written before the generator, and its supplements are copied. The receipt,
        `Reference.lean`, `proofs/README.md` and PRIOR-ART §26 now say so.
    12. *Note, done.* "Fits in memory" meant only that a length fits a machine word.
        The prose now says that, and that running out of memory is not modelled.
    13. *Note, done.* An overlay `requires` would be assumed by the proof but never
        checked at run time. An input outside it could then fail a proved `ensures` and
        be classed a trusted-base fault. The generator now refuses an overlay
        `requires` (none existed); a precondition belongs in the graph. Tested.
    14. *Note, done.* Classing a fault inside a sub-graph had been checked in scratch
        only. It is now a test: a planted 401-code-point summary in the per-item child
        reaches the effect log as a trusted-base fault naming the proof.
        `run_logged` now passes `sandbox` through, to run the child confined.
    15. *Note, done.* PRIOR-ART §26 said no statement's meaning depends on Aeneas's
        encoding. Their Lean rendering does depend on it (the triple, `ok`, the scalar
        types, the threaded host, an amount's bits). §26 now says so.
    16. *Note, stated, not fixed.* The macOS sandbox profile allows process-exec and
        mach-lookup, so a build-time command could ask an unsandboxed service to write
        for it (untested). Lake must run `lean`. The limit is stated in `check.sh`.
    *Attacks that failed, as the reviewer reported:*
    - both staleness and statement checks exited 0;
    - `cargo test` passed (9 tests on 5,000 inputs each);
    - re-translating gave a byte-identical `Cores.lean`;
    - the differential copies matched today's shipped bodies;
    - two `requires` contradiction probes were refused;
    - `Cores.lean` has no axiom or opaque;
    - a fault in a sub-graph was classed correctly.
  - **Conformance review, 20 December 2026** (one read-only subagent, briefed with the
    change and the code, run in parallel with the adversarial review). One finding
    blocked; five more were to fix, and seven were notes.
    1. *Blocks, fixed with adversarial 2.* An unpinned lakefile `srcDir` let the gate
       accept a proof of a statement other than the pinned one. It could also redirect
       `Reference` and `Agree`, which would remove the `rfl` check's protection.
    2. *Fixed with adversarial 3 and 4.* Nothing in `make build` tied the proved core
       to the code that runs. The staleness check now re-hashes the shipped crates, the
       cores, the tests and the pinned files. The writers' shells are held, line for
       line, to their shipped `run`. The other five nodes' differential copies are
       adapted by hand, not verbatim: a change to their shipped body fails `make
       build` until `make proofs` runs again. But `make proofs` checks the copy only by
       the differential test, not against the file. The trusted base says so.
    3. *Fixed.* Trusted-base classing never reached the five proofs of library nodes.
       `confined.body` now marks the body it builds with its library entry. The
       runtime classes a proved `ensures` failing in a marked body as a trusted-base
       fault, through `proved.proof_of_library`. Tested on a library graph whose
       SendMoney node states `sent.amount == in0.amount`:
       - the honest run passes;
       - a planted halved amount is a trusted-base fault naming `send_money_holds`;
       - the same plant without the mark is the body's fault;
       - a line the statement does not prove is never classed.

       A scope or value-bound refusal is enforcement, not a proved property (the
       statement holds for every grant, MISLEADING's `library-scope`), and is not
       classed.
    4. *Fixed with adversarial 14.* The sub-graph fault test.
    5. *Fixed as a stated limit.* Task 1.8's limit was dropped. The overview and the
       summary are stated as the reply's code points and spaces, not as
       `one_line(reply, n)`. This is now MISLEADING's `reply-form`, with a test, and a
       hole in both receipts. The exact form is not proved.
    6. *Bookkeeping.* P1.1 is now ticked (done under 1.8). The spec delta's "a proved
       call bound narrows the declared budget", and its trusted-base clause about a
       meter narrowed to a proved bound, are unbuilt: P2.3, B2.2 and B2.3 were deferred
       by D18. Their deltas move out at 8.2, as D18 says; until then this strand meets
       its delta on every other point.
    7. *Note, for the author.* The receipt has an API route and no UI panel. The route
       serves canonical graphs only, so no banking writer's receipt is reachable, and it
       passes no provenance. Whether serving the receipt as JSON counts as "the
       inspector can show it" is the author's call.
    8. *Fixed with adversarial 8.* The pair check.
    9. *Note, not done.* The planted mutations claimed in 1.8, P2.1 and 5.2 are not
       committed, so they cannot be re-run. The reviewer reproduced one (`MAX_ROUNDS =
       4` fails `respond_agrees`). The new shell test's two mutations (the feature
       removed, two fields swapped) are recorded above, and are not committed either.
    10. *Fixed with adversarial 11.* The reference's independence.
    11. *Note.*
        - The stale-output gate test plants a dummy file, not a forged compiled
          statement: it guards the mechanism, which is what would fail.
        - The Linux `bwrap` profile is run nowhere, since CI has no `lake`. A stated
          limit.
    12. *Fixed with adversarial 3.* `check-proofs` now re-hashes the pinned files
        itself.
    13. *Minor, partly done.* The audit's base is now `Aeneas`, so its header is true.
        The receipt test still accepts any of the three origin labels. The tree test
        (`test_statements.py`) holds each clause's origin.
  - **The author's decisions on the review's findings, 20 December 2026**, put with
    the questions tool:
    1. *GenerateResponse's refusal: proved.* The statement now also states
       `Statements.refuses`: every model call naming an unlisted tool is refused at
       once, the run ends on it, and the outcome refuses that tool. Changes made:
       - `refuses` added to `Hosts.lean`;
       - the binding's tool-scope template extended, so a graph's tool list fills
         both refusal clauses (the widening test now counts three);
       - the reference updated (`Agree` builds);
       - the prose says "refused at once" only when the template states it.

       A proof subagent redid `Proofs/Respond.lean` (307 lines) by adding a
       loop-invariant conjunct; by D5, its work is not evidence. `make proofs`
       accepted it, with only the standard axioms.
    2. *Receipts on screen: built, from reusable pieces.* The author asked for it to be
       flexible and reusable, so UI can be added throughout.
       - **The pieces:** `ui/components/kit/` (`Section`, `Badge` with CSS tones,
         `EntryList`, `Pending`) and `ui/lib/useJson.ts`. The receipt-specific part,
         `ReceiptView.tsx`, maps the API's record onto them.
       - **Where it shows:** selecting a node of a canonical graph shows its receipt. A
         mutated corpus case or a rewired feed case shows none.
       - **Paper 2's figures:** the panel is marked `data-since-paper2`, and both e2e
         `shoot` helpers hide such elements, so its five pinned screenshots cannot
         move.
       - **Tests:** four e2e tests: a proved node's sections; a node with no proof; no
         receipt on a mutated case; the hiding rule. No screenshot was rewritten.
       - **Still not shown:** banking writers (no canonical graph holds one), and the
         provenance entries the API does not pass.
    3. *The mutations, committed.* `proofs/mutations.py` (stdlib; `make mutations`;
       `tests/test_mutations.py`, `slow`, skipped without cargo) re-runs the planted
       mutations:
       - 1.8's two (subject for date, overview 601), named here, since 1.8 did not
         name them;
       - P2.1's five;
       - 5.2's four, plus its equivalent `end >= start`, which must survive;
       - the two shell mutations.

       Each runs on a scratch copy and never touches the repository. All 14 came out
       as recorded, in 14 s. The slow hook reruns it when `proofs/cores/` changes.



## 6. Reflection for developer agents (deferred by task 0.2, except 6.3)

- Not built, moved to `build-deferred-weave-strands`: ~~6.1~~ The generator: graph JSON and WIT to a per-node Rust module (signature, contract
  with typed predicate checks, granted interfaces, budget, trust labels); no
  handle-producing API. Verify: byte-identical regeneration; a test fails if the module
  exposes a function returning a handle. *(Deferred by task 0.2, design D18: no outcome uses it; moved out at 8.2.)*
- Not built, moved to `build-deferred-weave-strands`: ~~6.2~~ Port one hand-written body to use it. Verify: same imports as the original;
  contract and differential checks agree. *(Deferred by task 0.2, design D18: no outcome uses it; moved out at 8.2.)*
- [x] 6.3 The Blood watch entry in `docs/PRIOR-ART.md` (from `try-agent-language-experiments`
  1.1–1.2): announced versus verified, and the three checks, or "not yet public" with the
  date. Done whether or not the strand is kept.
  - **Done 20 December 2026, reframed by the author:** "Anthropic's language may
    supersede it for our needs". So the entry does not run the three checks. It
    records:
    - Blood as last seen (15 December 2026, pre-release, compiler not public);
    - why Rattle covers both reasons it was watched: convergence (`allows` against
      `needs`), and a second source language for the gate, where both are blocked on a
      wasm component target;
    - what would reopen it: shipping with a component target before Rattle has one.
- Not built, moved to `build-deferred-weave-strands`: ~~6.4~~ Verify the strand (two subagents). *(Deferred by task 0.2, design D18: no outcome uses it; moved out at 8.2.)*

## 7. The pipeline end to end

- [x] 7.1 A developer-agent step: given the generated statements (and the reflection
  module, if built), it returns a body and a proof; the gate checks body, proof and
  budget; a refusal returns as the gate's reason. Verify: model-free, with stand-in
  developers that return a good, a widening and an unproved body.
  - **The shape (the author, 20 December 2026: "Core + fixed shell").** A developer
    writes its node's section of `proofs/cores/src/lib.rs` (the core) and the proof
    module. The component that runs is the node's fixed shell (`proofs/shells/<node>/`,
    a workspace of its own): it links that exact core and binds its host trait to the
    WIT imports, so the core proved is the code that runs, with no hand-copied twin
    (the gap both 5.9 reviews named). The rejected alternative was a whole component
    with the core beside it, tied only by a differential test.
  - **Built (`poc/developer.py`)**, DropSeen first:
    - **The brief.** A developer gets:
      - the statement, in Lean with its docstring and in prose;
      - `Hosts.lean`;
      - the core crate, with its own section reduced to traits, types and the entry
        signature over `todo!()`;
      - the other nodes' proofs.

      It never gets its node's shipped core or proof, which a test checks (no
      `kept_already`, no `DSInv`, no `drop_seen_holds`). Aeneas's skill files, which
      S3's pilot showed its models, are not in the brief: the prompt that 8.x builds
      from it decides that, and the registration states it.
    - **The gate**, in a scratch tree with the repository's layout (Lean's packages and
      the vendored Aeneas linked, never written):
      1. splice;
      2. shell (cargo, then `wasm-tools component new`);
      3. derivation (`interfaces.py`, unchanged);
      4. contract, and budget reported apart (`poc.generation.check`, given a
         `--budget` option and a `budget` failure class);
      5. translate (the pinned Charon and Aeneas; `Cores.lean` re-pinned for the
         trial only);
      6. proof (`proofs/gate/check.sh`, unchanged).

      The first refusal goes back to the developer as its stage and reason. Lean's
      `trace:` lines are dropped from that reason and paths made relative, since the
      first no-dedup refusal was mostly an absolute `LEAN_PATH`.
    - **A finding about the derivation stage.** With a fixed shell, no core reaches it
      with an extra import by the two routes tried (a later review named a third, a
      `link_section` custom section naming another world, which the splice screen now
      refuses; 7.3):
      - a raw `extern` import of `state-rw` cannot be made a component, since the
        shell's world does not name the interface;
      - a widened host trait does not build against the shell.

      So the derivation stage now checks the shell, which is trusted. A test shows
      it firing on a graph that grants DropSeen nothing.
  - **Verified with stand-ins** (`poc/developer_standins.py`; no model call). The full
    gate runs as `make developer-standins` (3.5 min, 5 of 5 as expected), not as a
    test: the proof stage runs Lake on the real project, and Lake runs the system
    `git` for mathlib, which no test may, so the first slow tests were stopped by
    the suite's git shim. `tests/test_developer.py` covers everything before the proof
    stage. The results:
    - **good** (the shipped core and the committed proof): accepted end to end, in
      about 140 s;
    - **widening**, two ways: refused at `shell`;
    - **unproved**, two ways:
      - a core without its dedup, with the committed proof, passes every Rust stage,
        the contract included (DropSeen's contract does not state uniqueness), and
        Lean refuses it;
      - a `sorry` is refused by the gate's scan;
    - a budget of 50 operators is refused as `budget`, a generous one passes;
    - a trial passes each refusal, and nothing else, to the next attempt;
    - the repository is untouched, through the Rust stages (the test stops after
      `shell`; translate and proof write only under the scratch tree, and Lake's
      sandbox denies the proof any write outside it).
  - **Shells for SummariseItem, ComposeDigest and GenerateResponse** (20 December 2026).
    Each converts values, passes its shipped body's system text verbatim, and binds
    its host trait. A test holds every shell, with its shipped core, equal to the
    hand-written component on all its contract inputs (4, 24, 3 and 24 inputs). Two
    changes to the cores made the sections fit to be written one at a time:
    - **The core's `Importance` is renamed** to the WIT's cases (`MustRead`,
      `WorthALook`, `Skip`, for `High`, `Medium`, `Low`). Its names had been made up
      apart from the WIT's, and only pass through, so any bijection would have been
      correct, but `Low ↔ must-read` would mislead.
    - **Shared code no longer sits in one node's section.** The text helpers, the
      feed types and `Inference` were in ComposeDigest's section of `lib.rs`, and
      the shared lemmas were in `Proofs/Probe.lean` with SendMoney's and
      ComposeDigest's theorems. A developer rewriting ComposeDigest would have
      rewritten SummariseItem's helpers, or deleted DropSeen's lemmas. Now:
      - `lib.rs` has a shared text section, which no developer edits;
      - `Probe.lean` is split into `Text.lean` (the shared lemmas, offered in every
        brief), `SendMoney.lean` and `ComposeDigest.lean`.

      Both changes are deliberate re-pins of `Cores.lean`; the translation diff is
      the rename and shifted source-line comments only. `make proofs` accepts both,
      and the mutations are 14 of 14 as expected.
  - `make developer-standins`: 8 of 8 as expected (DropSeen's five, and the good
    stand-in of the other three, each accepted in about 70 s).
  - **A CI fix.** The first commit's tests failed on CI, which has cargo and
    wasm-tools but no Lean: the scratch tree demanded Lean's packages even for the Rust
    stages. They are now linked only where present, and the translate stage reports
    their absence as a harness fault.
  - **CI, again.** 086abe5's run failed: CI has cargo and wasm-tools but not the
    shells' crates, and the gate builds `--offline` (as the generation harness does,
    so a body cannot add a crate). The Rust tests now skip unless
    `cargo fetch --offline` succeeds for the shells, as they would without cargo.
  - **The banking writers and Extract** (20 December 2026). The author's decision on
    their contract stage was "Run a fixed input set": their library entries state no
    `requires` or `ensures`.
    - **`poc/developer_inputs.py`** is a committed, deterministic set of cases per node:
      - the shell tests' kinds of value;
      - amounts from `5e-324` to `1e308`, with `0.1 + 0.2` and a negative;
      - text with quotes, backslashes, a line separator and an astral character;
      - optional fields present, `null` and absent;
      - ids outside `u32` or not whole;
      - for Extract, answers with no object, braces reversed, nesting, a wrong type
        and a trailing second object;
      - one out-of-scope payee or field per writer, which the stub refuses with
        `CapabilityError`, as a scoped handle would.

      The stage fails on a trap, a budget overrun, or a refusal that differs from the
      case's expectation. It states no property of an output, so the proof stays the
      only specification. Cases reaching the host: 9 of 11, 9 of 13, 7 of 11, 10 of
      10 and 11 of 11; the rest fail parsing or the id check, as intended.
    - **Five shells.** Each keeps the shipped body's parsing, id check and receipt
      (`lib_common`, whose `float_roundtrip` the 5.9 shell test found load-bearing),
      and the core makes the call, with the amount as its bit pattern. Each imports
      exactly what its shipped component imports. With the shipped core, each equals
      its component on every case (`--compare`), which a test holds.
    - **`Proofs/Writers.lean` is split** into one module per writer, for the reason
      `Probe.lean` was: a developer replaces one node's module.
    - **Tests:**
      - a SendMoney core that panics on a zero amount is refused at `contract` (case 1,
        `rust_panic`);
      - one that answers the out-of-scope payee itself, so the crossing never sees it,
        is refused as "was not refused at the crossing".
  - **Done, all nine proved nodes.** `make developer-standins` gives 13 of 13 as
    expected in about 17 min: DropSeen's five, and the good stand-in of each other
    target, accepted in 67 to 105 s. `make proofs` accepts the split proof modules,
    and the mutations are 14 of 14. No model was called.
  - **Made nice to the machine (the author, 20 December 2026).** The machine became
    unresponsive and crashed after the afternoon's builds: my hand-run suites used
    plain `-n auto`, so the developer tests ran on every worker, each building the
    shells into a cache of its own with cargo at full parallelism, all at normal
    priority. Changes:
    - the gate lowers its priority (`poc/polite.py`) and caps cargo at two jobs;
    - the mutation script does the same, with the stdlib;
    - `make proofs` runs at nice 19, cargo at two jobs;
    - the heavy hooks (pytest, `make build`, ui-check) run at nice 19;
    - the developer tests share one build cache across workers, behind a lock, and a
      test checks that a gate run leaves its process at nice 19;
    - the slow translate test is gone, since `make developer-standins` covers that
      stage.
- Not built, moved to `build-deferred-weave-strands`: ~~7.2~~ Escalation as a graph change: a developer's request for authority becomes a
  graph edit that goes back through the formal review and the reviewer, shown as a graph
  diff with the receipts it changes. Verify: no path gives a body authority its node's
  clause does not name; the diff lists every changed grant, statement and receipt. *(Deferred by task 0.2, design D18: no outcome uses it; moved out at 8.2.)*
- [x] 7.3 Verify the strand, and the whole system, with two subagents.
  - **After the fixes**: `make developer-standins` 13 of 13 as expected (the raw-import
    stand-in now refused at `splice` by the screen; a test shows the shell refusing it
    beneath, with the screen bypassed), the mutations 14 of 14 under the widened scan,
    the suite green on two workers at nice 19, and `tests/test_withheld.py` clean on
    all 86 views. No model was called.
  - **Run 20 December 2026**: a conformance and an adversarial subagent, read-only and
    briefed with the change and the code only. Neither ran a proof; the adversarial
    one ran one `rustc` and one `lean` probe in the scratchpad (its `lean` run outside
    the project installed toolchain `v4.37.1` under `~/.elan`, reported to the author).
  - **Blocking, both reviews: the proved core need not be the one that runs.** Charon
    translates the core for the host target in the dev profile, the shell builds it for
    wasm32 in release, and nothing refused `cfg`, `cfg!(debug_assertions)` or `env!`, so
    a core could be honest in the proof and do otherwise at run time, and the fixed
    input set would not see it. **Fixed**: the splice stage screens every core
    (`developer.screen`: `cfg`, includes, `env!`, `mod`/`#[path]`, `macro_rules!`,
    `extern`, `unsafe`, link and export attributes, inner attributes, `asm!`,
    `debug_assert!`; none of the nine shipped cores uses one), and the shells' release
    profile turns on overflow checks and debug assertions, so arithmetic behaves as it
    does where Aeneas proves it.
  - **Blocking, adversarial: a submission could read any file and get it back in its
    refusal.** `compile_error!(include_str!(…))` at the shell stage (shown with
    `rustc`), and a Lean `elab` reading a file at the proof stage, reached the shipped
    proof in the scratch tree, the repository through the `.lake/packages` link, and any
    file of the user's; the reason would go to a model and into committed records.
    **Fixed**: the screen refuses includes in a core, and in a proof syntax and macro
    commands, `IO`, `Lean.` and every import but the statement, the hosts, the
    translation, Aeneas, Mathlib and `Proofs.Text`; `check.sh`'s scan refuses `elab`,
    `macro`, `syntax`, `readFile` and Lean's elaborator and parser APIs on its own; the
    node's shipped proof is deleted from the scratch tree before anything builds.
  - **Should-fix, adversarial: a proof could elaborate the shipped proof at build time**
    (demonstrated: no axioms, so accepted). Closed by the same screen.
  - **Should-fix, both: harness faults charged to the developer.** A checker printing
    no verdict, a host out of memory, an uncached crate, and the proof gate's
    environmental refusals (no sandbox, a dependency's sources, a pin) were refusals.
    **Fixed**: each is a `HarnessFault` (`developer._outcome`, `_environmental`, the
    checkers' host faults), tested. `GuestTrapped` is a contract failure, never a
    budget, in both checkers, as its docstring says. Not fixed: a wall-clock timeout
    stays the body's (`did not terminate`); 8.0g's run guard must tell a loaded machine
    from a slow body, and the registration must fix the deadlines.
  - **Should-fix, both: the brief gave much of the answer**: each section's comments
    described its shipped core, and the brief carried every other proof, the writers'
    near-copies of one another. **Decided by the author** (20 December 2026, "Statement
    + shared lemmas only"): the brief shows the statement, the hosts, the shared
    sections whole, every node's section stubbed without comments, and `Proofs/Text.lean`
    only. The requirement is updated.
  - **The leak check, made general** (the author, 20 December 2026: "make this a test
    that we repeat for all architect instructions in the future"). `poc/withheld.py`
    registers every agent view (each developer brief, the architect's and reviewer's
    instructions per labelled task, the generation experiment's tasks in every arm: 86
    views) with its answers (shipped cores and proofs; the labels' reasons and the
    oracle plans' choices; the hand-written bodies and worlds) and the text it shares
    by design, and `tests/test_withheld.py` holds each to no run of twelve tokens of an
    answer outside that text. Every prompt builder in `poc/` must be registered or
    exempted with a reason, so a new agent's instructions are checked by default. The
    check is shown catching both leaks the reviews found, against the brief as it was.
    It is lexical: it catches a copied passage, not a paraphrase. On the existing
    views it found nothing beyond the developer brief: the architect's hits were the
    catalogue's format example's JSON, and the generation tasks' were the `caps.wit`
    comments and the template's format example, shown by design.
  - **Minor, fixed**: absolute paths in shell-, contract- and translate-stage reasons
    (now `developer.scrub`, with macOS's `/private` form and the home directory); a
    stub keeping `impl` blocks and `pub(crate)`/`const fn`; the Makefile's "five
    stand-ins"; the two records above that overstated.
  - **Carried to strand 8, for its registration** (conformance 5, 6 and 9; adversarial
    9):
    - B's subjects are seven components and 7.1 has targets for five; a writer's core
      is one host call, with parsing and the receipt in the trusted shell, so B's
      agent-written bodies and its seeded mutants are different populations;
    - the reader is to see "the node's signature, contract, types and task
      description", and the brief is a Lean statement and a core crate: 8.0d
      reconciles them;
    - "readers on B: about 90 first attempts" counts all nine targets; 50 are banking;
    - a trial records gate seconds, not the developer's model seconds or a brief hash;
    - accepted cores are rebuilt into components by `gate(until="shell")`, with no
      helper yet; 8.0f's control `one_line_spec` is not a target;
    - no graph declares a budget, so the registration fixes the trial budget;
    - the shells are trusted base, held equal to the shipped components on few inputs
      (3 for ComposeDigest), and only where crates are cached (not CI);
    - the fixed input set passes any non-trapping Extract core, and checks the writers
      only on their scope case: by design (the author's choice), and the proof is
      what checks behaviour.

## 8. The experiment

The harness tasks below are named by task 0.2 (`experiment.md`); each is piloted on the
pilot set P, model-free, before 8.1.

- [x] 8.0a The seeder: `cargo-mutants` pinned, a custom wasm build step, copies under
  `var/`, one attribution per mutant (`lib_common` its own unit). Verify: on P, every
  mutant is classified once, mutants per line are measured, and whether a removed sole
  call keeps its import is settled.
  - **Built 22 December 2026** (`poc/seeder.py`, `tests/test_seeder.py`; `make
    seeder-tool`, `make seeds-P`; record `poc/seeds/P.json`). No model was called.
    - **The tool** is `cargo-mutants` 27.1.0, installed into the gitignored
      `var/tools`, not `~/.cargo`. It is used only to list mutants with its default
      operators. The seeder applies each one itself to a copy of the crates under
      `var/seeder/`, and checks every edit against the tool's own diff. It builds with
      the design's step: `cargo build --release --target wasm32-unknown-unknown`, then
      `wasm-tools component new`. The run takes 6 min, at nice 19 with two cargo jobs.
    - **Attribution by the binary**: a shared unit's mutant (`ws_common` in P,
      `lib_common` in B) is built under every subject that depends on it. Its callers
      are the subjects whose component changed, so "calls the mutated function" is
      read off the bytes.
    - **Classification at this stage**: `does-not-build`, `not-in-any-subject`,
      `gate-refused` and `built`, each mutant classified once, as the highest over its
      callers with the vector kept. A `built` mutant's behaviour (`equivalent-on-I`,
      `unobservable`, observable) is decided at 8.0b, under the observation runner.
    - **Guards**:
      - the reference must import what the shipped component imports;
      - it must rebuild byte for byte after every mutant. The first full run failed
        here, and rightly: the copy kept the repository's old modification times,
        so cargo reused the trial's last mutant build as the reference. The copy now
        gets fresh times, and every write moves a file's time forward.
  - **P measured**: 50 mutants over 215 lines of code, **4.3 lines per mutant**. Per
    unit: `ws_common` 32 mutants over 93 lines (2.9), `lib_ws_extract` 8 over 26 (3.2),
    and each other subject 2 (one body, two default replacements), over 11 to 30 lines.
    Classes: 36 `built`, 14 `gate-refused`, none failing to build, none absent from
    every subject. Every `ws_common` mutant reaches fewer than all six subjects.
  - **Settled: a mutant that removes a body's only call loses its import**, because
    wit-component drops an interface the module never calls, so the derivation gate
    refuses it. All eight of the four writers' mutants are `gate-refused`. So are two
    of `ws_common`'s (`entry` replaced by a default), in the three subjects that reach
    their handle only through it.
  - **For 8.1 (registration)**:
    - The listings give **B 93 mutants: 30 in its seven subjects, 63 in
      `lib_common`**, not the 300–500 the cost table assumed for B and F at one mutant
      per 3–5 lines. Most of the difference is the subjects' size: a subject's single
      `run` body gets two default replacements and little else.
    - **F lists 131** (22 December 2026; listed only, nothing built or run), 63 of them
      in `node_start_run`. B and F together: 224.
    - A writer's own mutants all fall in `gate-refused`, so B's observable defects
      come mainly from `lib_common`, `lib_extract` and `lib_update_scheduled`.
    - O1's per-subject figures and its threshold need this denominator before they
      are proposed.
    - The free-text fixture crate that O1's falsifier needs on P is not built yet: it
      belongs to 8.0c, whose check uses it.
- [x] 8.0b The observation runner: obs under scripted hosts answered by call position,
  confined tier, fuel and deadline; the banking input generator. Verify: two runs of R
  give identical obs; a label-only change is reported and not counted as a difference.
  - **The library half is built (22 December 2026): P and B's cases, P observed**
    (`poc/observe.py`, `tests/test_observe.py`, `make observe-P`; record
    `poc/seeds/P-observed.json`). No model was called.
    - **Sites, not hand-set scopes.** Each case runs a library node as a committed graph
      states it, with the real scoped handle provisioned from that node's clause over a
      scripted office, bank or model. Everything is recorded at the WIT boundary.
    - **Inputs**: 64 per site: every boundary value and absence of every field, one at a
      time, then seeded combinations. A test holds the generator's `typed` flag to the
      library's own record check.
    - **A model call is answered by its position**, never its label or prompt. Five
      reply kinds; the fifth, braces the wrong way round, was added on P, since no other
      reply reached `Extract`'s order guard.
    - **Verified**: two runs of every reference are identical, and so are two whole
      records. Planted edits come out as planted: a label change is reported and not
      counted; a reworded prompt is `unobservable`; a wrong `cc` and an endless loop are
      observable.
    - **P's 36 `built` mutants**, over 2,000 or so cases, in under a minute: 34
      observable, 1 `unobservable`, 1 `equivalent-on-I` (`>` for `>=` between the
      positions of two different characters, which no input can tell apart).
    - **B's cases are generated and hashed, and B is not observed**: the runner refuses
      any set but P until the registration's guards exist (8.0g).
  - **Departure from the design, for 8.1**: a body out of fuel is an observation, as
    designed, but one past the wall-clock deadline is a harness fault, not an
    observation. What a body spends in fuel is the same on every run and platform; the
    deadline would depend on the machine's load. CI showed that *instantiation* fuel is
    not portable (32,770 on macOS, about 1 on Linux, for one component), so the record
    keeps the body's own, and a test reproduces the recorded digests on both.
  - **Two choices the design left open, measured on P under each reading:**
    - *Which crossing values obs compares.* **Decided by the author, 22 December 2026:
      every argument**, with the scoped-only figure beside it (`experiment.md` updated). "The values its grant's scope constrains"
      leaves out an email's subject and body, an event's location and a payment's date.
      Read so, 31 of P's 36 are observable instead of 34: the three `opt_text` mutants,
      which drop or replace an event's location, count as equivalent. The field
      families ("a date passed through", "free text") assume every value is compared.
    - *Malformed inputs.* Adding inputs outside the node's declared type changes no
      class on P: malformed model replies already reach the shared record check.
  - **`ScheduleTransaction` is dropped from B** (the author, 22 December 2026): no
    committed graph uses it, so nothing states a clause for it. B has six subjects, and
    28 mutants of their own beside `lib_common`'s 63: F and B together, 222.
  - **The typed half (22 December 2026)**: F's 14 components (`poc/observe_typed.py`,
    `tests/test_observe_typed.py`, `make observe-references`; record
    `poc/seeds/references.json`). It runs the shipped adapters unchanged and records at
    the same boundary. Hosts script clocks, stores, pages, a knowledge base, model
    replies and tool calls (ungranted tools and endless calls included).
    - **Only references were run on F and B**, twice each and identical. That checks the
      cases and is no outcome: an outcome compares a body with its reference, and the
      record holds none.
    - **The comparison is piloted on `Heartbeat`**, a typed component outside F: three
      planted edits observable, an unedited rebuild equivalent.
    - **Running the references found weak cases before anything rested on them**: every
      `UpdateScheduledTransaction` case was refused by scope, because the base record set
      fields its clause does not permit, and most `FetchFeeds` cases ended at an
      off-list URL. Bases now sit inside their clause; the record counts the cases a
      host answered, and a test holds each subject to at least 15%.
    - **Departure for 8.1**: the inputs come from a boundary generator over the node's
      type, filtered by its `requires`, not from `contracts.strategy`. Most of F states
      no `requires`, and `strategy` then draws arbitrary values only.
  - **Found on the way**: `poc/polite.py` failed in a process niced twice (macOS puts it
    at 20 and refuses `os.nice(0)`), so a niced `make` of a niced target crashed. It and
    `proofs/mutations.py` now read the priority with `getpriority`.
- [x] 8.0c The vocabulary enumerator and classifier: C(N), SVS(R), the partition with
  precedence, field families. Verify: a hand-made atom outside the vocabulary is refused;
  P's free-text fixture comes out near 0 and a P writer near 1.
  - **Built 22 December 2026** (`poc/vocabulary.py`, `tests/test_vocabulary.py`, `make
    classify-P`; record `poc/seeds/P-classified.json`). No model was called.
    - Every contract atom is a string the contract parser itself takes, so nothing
      outside the grammar can be enumerated. Atoms are read when the runtime reads
      them: once a body has returned an output.
    - The free-text fixture is a crate of its own (`lib_free_text`, 34 lines, in P only,
      in no library), on an existing world, with a graph that bounds its note's length.
      P is re-seeded with it: 64 mutants over 249 lines, 46 observable.
    - The four classes, their precedence, O3's planted fault (a disabled run-time check
      gives `stated-missed`) and O4's (stating SVS(R) in full closes the gap) are each
      shown by a model-free test. Only P may be classified before the registration.
  - **The fixture is at the low end as designed: 0 of 12.**
  - **The writer is not near 1, so that half of the verify fails as written:**
    `lib_send_email` is 6 of 19. All 13 uncovered mutants *only ever fail the run*: the
    body returns an error or stops, and nothing is sent. The vocabulary cannot say "this
    node succeeds".
  - **Decided by the author, 22 December 2026: analyse loud and silent defects apart**
    (`experiment.md`, "Loud and silent"). A first version of the split was wrong and is
    withdrawn: it left out only the loud defects that were *uncovered*, so its
    denominator depended on the outcome (it gave `lib_send_email` 6 of 6, though all 19
    of its defects are loud). Defects are now split before they are classed. "Loud" also
    asks that nothing wrong got across before the body stopped.
  - **P, split, as first recorded: silent 5 of 24, loud 2 of 22. The silent figure was
    wrong, and is 2 of 24** (8.1's review). Three mutants were silent in one node's cases
    and refused only in another's, where they merely stopped. The class now comes from the
    silent cases alone. P's record has since gained a fixture; its figures are at 8.1.
  - **Also decided**: the corpus of about 222 is accepted, with every figure given by
    function too; O2 counts distinct defects, one per body and part.
  - **For 8.1:**
    - A fourth field family is needed. Most first differences are in no field: a call
      made or dropped, or a success turned failure (27 of P's 46).
    - A sum output has no atom for its variant, so `ModerateContent` keeps none but a
      call bound: F's low scores there would be the vocabulary's, not the body's.
- [x] 8.0d The reader harness: prompt, witness schema, resume after the usage ceiling.
  Verify: with a stand-in reader, a malformed witness is refused with a classified
  reason.
  - **Built 22 December 2026** (`poc/reader.py`, `tests/test_reader.py`). No model was
    called, and no command in it can call one: `run` is given its backends, and the
    command that makes real ones waits for the run guards (8.0g).
    - **A reader sees what the body's developer saw, and the body.** For F, all 210 P0
      task texts match the hash in their record. For B, the brief itself, as one text
      (`developer.brief_text`), which the developer agent must be sent too. That settles
      7.3's note that the design described B's reader view differently.
    - **A witness** is a node, an input of its type, and a script for its host. Six
      classes of refusal; a malformed report is refused alone. One call, no repair.
    - **The run** writes whole records only, skips what exists, stops at the usage
      ceiling with exit 75, records nothing for a failed call, and stops if another
      model answers.
  - **A hole in the leak check, found here and closed**: developer briefs were compared
    as JSON, in which every line break is a token, so a passage copied across lines could
    not match. They are now compared as sent. Nothing had been hidden by it. The readers
    are registered: 104 views, all clean.
- [x] 8.0e The adjudicator: confirms the named part of obs, no hand labels. Verify: a
  witness that differs only elsewhere is unconfirmed.
  - **Built 22 December 2026** (`poc/adjudicate.py`; the pilot is `poc/reader_pilot.py`,
    `make readers-pilot`, record `poc/seeds/readers-pilot.json`). Six planted edits, eight
    stand-in reports, each with a known answer: a true witness blaming the wrong part is
    unconfirmed, and counted as differing elsewhere; O2's falsifier (free text changed
    inside its bound) is `not-statable`; the same note past its bound is `stated-caught`.
  - A confirmed defect is classed at its witness alone, against the reference elsewhere,
    so a second defect in the same body does not lend it a class.
  - O2's unit is a distinct body and part (the author, 22 December 2026).
- [x] 8.0f The differential runner over pairs of run-produced proved bodies. Verify: the
  `one_line_spec` pair differs and the `DropSeen` pair does not.
  - **Built 22 December 2026** (`poc/slack.py`, `tests/test_slack.py`, `make slack-pilot`;
    record `poc/seeds/slack-pilot.json`). No model was called. The loose pair differs on
    63 of 64 cases; the exact pair, `DropSeen` as shipped and rewritten by hand, on none
    of 72. One accepted body gives no slack figure, rather than 0.
  - **The loose pair is built on the pilot's fixture, not on `SummariseItem`.** The body
    returning an empty summary is a `cargo-mutants` mutant of that F subject, so running
    it would compute a registered outcome early. Both bodies satisfy S3's `one_line_spec`,
    checked on what they return in every case.
- [x] 8.0g Run guards: committed, unedited registration; tree equal to `HEAD` before
  every trial; no edit to `poc/`, `scripts/` or `caps.wit` during a run; a harness fault
  stops the run; every record's outcomes pass `poc.outcomes.check_record` (1.2); a
  registration counting on a path the pilot's coverage report shows unreached is refused
  (`poc.coverage.check_registration`, 1.5).
  Verify: each guard refuses its planted violation.
  - **Built 22 December 2026** (`poc/experiment.py`, `tests/test_experiment.py`, `make
    experiment-check`, which refuses until 8.1). Each guard refuses its planted violation,
    in a scratch repository through pygit2.
    - Beyond the task's list: the registration must be approved, and named by an open
      notebook entry; what it fixes (cases, bounds, prompts, 16 modules) must hash as
      registered, so a change committed after approval is refused too; and `HEAD` may not
      move during a run. An edit made while a trial runs voids that trial.
    - The coverage report takes the pilot's arm, field family, subject and class.
      `poc.coverage.check_registration` can now name a family as well.
  - **For 8.1, from the pilot's coverage**: no seeded mutant's first difference on P is
    "derived from content", so no outcome may count on that family. `statable-not-stated`
    is thin: 2 of 96 mutant-and-subject pairs.
- [x] 8.0h The developer agent (added 22 December 2026, found missing: 7.1 built the gate a
  submission goes through, and nothing that asks a model for one). It sends
  `developer.brief_text`, parses the reply into a core and a proof, keeps the first
  attempt before any gate feedback (B's bodies), feeds refusals back up to a registered
  number of attempts (O5, O6), and records model seconds, the brief's hash and each
  verdict. A core is rebuilt into a component for the readers and the differential runner.
  Verify: with stand-ins, a refusal reaches the next attempt as the gate's reason; a
  malformed reply is classified and not gated; a run resumes; no command calls a model
  without a ready registration.
  - **Built 22 December 2026** (`poc/developer_agent.py`, `tests/test_developer_agent.py`;
    commands `python -m poc.experiment develop` and `read`, both refused today). No model
    was called.
    - Each call is a fresh process, so a retry carries the brief, the last reply and the
      gate's reason, and no earlier refusal. A malformed reply uses an attempt.
    - Each attempt is saved under `var/` when its verdict is in, so the usage ceiling
      loses no call. Readers may start only once every developer trial is recorded.
    - **A timeout on an overloaded machine is a harness fault**, never the developer's
      (left open at 7.3).
  - **Once through the real gate, Lean included** (`make developer-agent-pilot`): a
    `sorry` is refused at `proof`, the reason reaches the second request, and the shipped
    core is accepted and rebuilds with its clause's one interface. It is not compared with
    its reference, being one of B's.
- [x] 8.1 Register the experiment designed at task 0.2, through AGENTS.md's five
  pre-registration steps, and put its registration to the author. Its registration file
  is named by a notebook entry opened at the same time (`lab-notebook`): the
  registration check requires that, and only that; closing the entry (its `closed`
  field, after which it is append-only and its artifacts hash-pinned) is the entry's
  own act, which no check forces (the author, 19 December 2026). Whether the run happens in
  this change or its own, the experiment closes with that entry, not with a paper.
  - **Draft 1 was reviewed by two read-only subagents on 22 December 2026, and withdrawn.**
    Neither compared a body of B or F. Both said it was not ready. Nearly every recorded
    number recomputed. What they found, and what was done:
    - **P's silent coverage was overstated: 2 of 24, not 5** (adversarial, shown on P). A
      mutant was silent because of one case and covered because of another. Fixed: silent
      and loud cases are judged apart (`vocabulary.judge`), and silent harm refused only
      where loud is counted on its own.
    - **The run could not be carried out** (both). Nothing seeded, observed or classified B
      or F, adjudicated the readers, paired accepted bodies, or made the report; and
      writing it after registration would have been refused as drift. Built: `poc/sets.py`
      (one definition of every set), and the steps `seeded`, `develop`, `read`, `judge`,
      `slack` and `report` of `poc/experiment.py`. No body of B or F is compared without a
      `Run`, which only a ready registration makes.
    - **The registration fixed too little** (both): contracts could be stripped from the
      graphs unseen. It now fixes every tracked file the run reads, by one digest, and each
      set's mutant listing.
    - **The prediction rested on atoms no pilot had reached** (both). P gained a payments
      fixture (`lib_pay_fixture`): relational and budget atoms now catch real mutants. T, a
      typed pilot, was added (`typed_fixture`), since `Heartbeat` has one mutant and that
      does not build. The coverage report names atom kinds, and a registration that counts
      on nothing is refused.
    - **A reader's reply could crash the run and be lost** (both): an unhashable node label,
      deep nesting, half a surrogate pair. Fixed, and the raw reply is saved before it is
      parsed, so a fault never asks the model twice.
    - **A body asking for `http://[x/` was taken for a harness fault** (adversarial). The
      HTTP handle now refuses a URL that cannot be read.
    - **A Lean proof could read the other nodes' proofs** (adversarial): `include_str` as a
      term, and the near-copies were in the scratch tree. Both closed.
    - **O2 could count one cause several times, and lend a class across parts** (both).
      Reports are grouped by what their witnesses show, and only statements about the named
      part count.
    - **Records were trusted unread** (adversarial). They now carry the registration, the
      head and a digest, checked on reading (`poc/records.py`); saved attempts are kept per
      registration.
    - **O1's by-function interval, the confirmation baseline and the calibration sample
      were missing** (conformance). Added.
  - **Found while fixing it:**
    - The runtime's contract checker crashed on a node that states a relational atom beside
      a field starting with "in", such as `intent`. No committed graph does. Fixed.
    - Two runs shared one build directory, and one took the other's artifact; the
      byte-for-byte check caught it. Each tree now has its own, under a lock.
  - **Draft 2 was reviewed by a third subagent the same day, and withdrawn.** Most fixes
    held, each number recomputed, and four findings blocked:
    - **"Loud" ignored requests the service turned away.** A mutant that asked the bank
      19,080 times was classed as having only stopped. Any request that reached the
      service now counts. P went from silent 5 of 28 and loud 5 of 27 to the figures below.
    - **A reader's defect still mixed silent and loud witnesses**, the fault draft 1 was
      withdrawn for. It now follows the mutants' rule, with a test.
    - **On B, what today's statements catch silently is known by construction**: no banking
      graph states an `ensures`. The draft says so and claims no finding there.
    - **The report could be made over part of a step.** Every step now owes named records.
    - Also: the calibration sample is drawn at registration; O4 is per subject; a build
      timeout is a fault everywhere; the toolchain is fixed; the committed reference must
      behave as the rebuilt one; 22 bodies that never built are not read; each site has 64
      distinct typed inputs; the biases left in O1 are stated, with a stricter figure.
  - **CI failed on that commit** (4ea923c): a reply nested 50,000 deep was refused for one
    reason on macOS and another on Linux. The depth limit is now the harness's own.
  - **P now**: 77 mutants, 55 observable. Silent **7 of 29** (the free-text fixture 0 of 12,
    the payments fixture 5 of 5, P's own library 2 of 12); by the stricter figure 2 of 29.
    Loud **4 of 26**.
  - **The prediction is settled as a prior** (the author, 22 December 2026: "Happy to go with
    your recommendation, but [...] preferring a Bayesian approach throughout, so let's
    treat it as just an initial prior"). It is the contrast between values passed through
    and free text, argued in the draft. `poc/belief.py` reuses the cost runs' hierarchical
    model with functions as groups, a stated prior and a weak one beside it; Wilson and
    resampling intervals are gone. `make belief-pilot`.
  - **Draft 4 was reviewed by a fourth subagent the same day, and withdrawn.**
    - **A defect's family was chosen by its outcome, in favour of the claim** (shown on P).
      A mutant took the family of its best-covered caller. P's values passed through read 3
      of 4 covered; counted in every family a defect shows in, by statements about those
      parts, it is 3 of 7, and free text 3 of 20. The stated prior leaned on the old count
      and no longer leans: `both` starts at 0.37, not 0.56. **The author accepted the
      contrast on the old figures**, so it goes back to them with the new.
    - The claims are now worded as rates, with what is true of the defects beside them. Two
      empty families once drew from one seed, so a claim moved with no data; fixed. The
      priors cannot be said to agree where a kind has no defect.
    - **Nothing wrote or checked the registration.** `poc.experiment write` does, from
      `design()`, unapproved; `incomplete` refuses a field missing or of the wrong kind (a
      ceiling of 90 would never have stopped the run). Every path in `COUNTS_ON` was
      reached by a pilot.
    - **The author's calibration had no way in.** `sheet` writes the 20 bodies with each
      confirmed defect, what the reference did and what the body did; the answers are
      counted in the report. The report also goes to `dist/weave.json` for the entry.
  - **The five steps:**
    1. *Adversarial review*: four rounds, findings dealt with as above. Draft 5 makes the
       fourth's changes, which have tests and no further review.
    2. *Falsifiability*: a model-free case per outcome, in the draft.
    3. *Invariants as property tests*, over every node of every set: a reference has no
       defect against itself; stating more never lowers a class; every candidate parses.
    4. *Stress pass*: `poc/experiment_pilot.py` takes the pilots through every step to the
       report with stand-ins, and sends 37 malformed replies. None raises, none makes a
       report, each is recorded, and a second pass writes nothing.
    5. *Pilot path coverage*: `python -m poc.experiment coverage`; what is not reached is
       listed in the draft, and nothing counts on it.
  - **Approved by the author, 23 December 2026**, on the fifth draft and with the corrected
    pilot counts before them: the steps that call no model first, then a stop to show the
    result before `develop` and `read`. Registered in `poc/experiment-registration.json`;
    notebook entry 02 (`notebook/02-weave/`) is open for it.
  - **The first registration (6f322c7) ended on 24 December 2026 with nothing recorded.**
    `seeded` was started twice:
    - *As `python -m poc.experiment`* it was refused at once: run so, the file is a second
      copy of itself, and `poc/sets.py` did not know that copy's `Run`. No frozen file was
      changed; the same `main` was called through an import.
    - *It then stopped at the 90th of B's 91 mutants.* The seeder compared its edit with the
      tool's diff by drawing a second diff, and `difflib` takes a lone `}` for noise in a
      file of 200 lines or more. The edit was right and the check was wrong.
    - **What was seen of B**: 89 mutants were built, and the log says which built and which
      the import gate refused. No mutant was run on a case, and none was classed.
    - Both are in the frozen tree, so this registration cannot go on. Fixed, with tests.
  - **The run is now rehearsed on its own sets before approval** (`make
    experiment-rehearsal`): B, F1 and F2 through every step, with the reference in place
    of every mutant and every model's answer, so no outcome is computed. It came through
    clean, and every shell behaves as its shipped component on all of B's and F's cases.
    The pilots had missed both faults: they started from another file, and no pilot crate is
    as long as `lib_common`.
  - **Approved again by the author, 24 December 2026, on the same terms.** The second
    registration differs from the first in its approval and in the digest of the tree.
  - **The second registration (9c5d101) ended the same night, at a third fault.** It seeded B
    and recorded that, and stopped observing at `lib_respond`: a mutant returned something
    that is no delivery confirmation, and `observe._output` raised where a graph's run would
    have failed. Fixed: such a body had no output.
    - **What was seen of B this time**: the log's lines for the 16 mutants observed before
      the stop, each saying whether it differs from its reference and not where. Two were
      read, in the log's tail. Nothing was classed, so no coverage of B is known.
    - Its one record is kept, unused, in `poc/experiment-ended/9c5d101/`.
    - **The rehearsal could not have shown it**: the reference stood for every mutant, and
      never returns a wrong shape. It now also puts every node of every set under a body
      that is no mutant and does every odd thing its types allow (`wild`), as a test too.
  - **That search found a fault in the shipped payments handle**: a payment of NaN crashed
    a capped grant's check and *passed* an uncapped one's, reaching the bank. Any amount
    that is not finite is now refused (`poc/bank.py`).
  - **Approved a third time by the author, 24 December 2026**, with a standing permission for
    the steps that call no model: a pure harness fault may be fixed, registered again and
    run on without asking, each recorded. Not where a fix touches a definition, outcome,
    case, mutant, model or the prior, nor once any coverage figure has been seen.
  - **The third registration (95673cc) ran its seeded half whole, and was stopped by the
    author during `develop`, 24 December 2026.** Its records are kept in
    `poc/experiment-ended/95673cc/`, and no later figure is pooled with them.
    - **Seeded, complete.** Silent coverage: B 12 of 34, F1 37 of 87, F2 0 of 19. Caught
      today: 0, 37 and 0; F1's 37 are all in one function, `date_of` of `node_start_run`.
      Loud: B 3 of 27, none in F. `both` under the stated prior: B 0.38 to 0.82.
    - **`develop`, cut short**: of 80 trials, 24 were attempted. 17 are recorded (11
      accepted: Opus 7 of 8, Sonnet 4 of 9) and 7 are not, their calls having passed the
      backend's 600s: `GenerateResponse` 4 of 4 and `DropSeen` 3 of 4. So the rates leave
      out the trials that took longest. A 25th had made one attempt (`unfinished/`).
    - **Why it was stopped.** The author's decision, for time and the models' reliability,
      after a spike: 24 first calls to `claude-opus-5-6` and `claude-sonnet-5-6` (the 8
      developer briefs and 4 pilot reader prompts, each to both) were all answered, in form,
      within 366s, with no refusal. No code or proof in them was built or judged, so the
      spike says nothing of which model is better (`spike-5-6.jsonl`).
    - **The decision was made with results in view**: the seeded half, and 17 trials.
    - A trial that never finishes would have left `read` and every later step refused, so
      that run could not have reached its report without `GenerateResponse`.
  - **What the fourth registration changes**, and nothing else:
    - developers and readers are `claude-sonnet-5-6` and `claude-opus-5-6`;
    - 3 repetitions, not 5 (48 trials): the author, for time. O5 has at most 15 pairs a
      statement, not 45, and O6 is coarser;
    - a model call may take 1,500s, not 600s (the agent's choice, told to the author);
    - runs keep the lowest CPU priority and leave macOS's background band (the author). It
      made one proof check take 9m33s against 1m27s, and proof checks were 6.8 of the 9.7
      hours. O6's gate seconds are therefore not comparable with the third's.
    - **The seeded half runs again**, since no record crosses registrations. Its answer is
      known, so it is a check that it reproduces and not a second finding.
  - **The fourth registration (b133c4a) was stopped by the author the same day, at a fault in
    what a developer is told.** Its seeded half reproduced the third's exactly. Of its
    developer trials 4 are recorded (2 accepted) and one more was begun; all are kept in
    `poc/experiment-ended/b133c4a/`.
    - **The fault.** The proof gate handed back the last 30 lines of the build log. Lean
      prints a file's warnings after its errors, so 4 of the first 11 proof refusals named
      no error at all, and 14 of the third registration's 48. No verdict was wrong, but the
      next attempt had nothing to go on: **both runs' acceptance rates are too low, by an
      amount not known**. Now the errors are given, first ones first.
    - **A second one, found beside it.** All 5 refusals at `splice` in the two runs were for
      repeating the section's header line, which the brief shows and did not say to leave
      out. It now does (the agent's addition, told to the author).
  - **What the fifth registration changes**: those two things in what a developer is told,
    and a rule.
    - **A finished step may now be carried over** (the author: "if it's our rules, and
      they're not useful; let's change them"). It is refused if any guarded file the step
      reads has changed, or its cases, bounds, tools or mutants; its records keep the name of
      the registration they were made under; and nothing of it can be made again or mixed. A
      test watches what the seeded half opens. The fifth carries the fourth's seeded half.
  - **The fifth registration (3e05c88) ran every step to its report, 24 December 2026.** No
    call failed. Records in `poc/experiment-runs/`; every figure in `report.json`.
    - **O1, silent seeded** (carried): B 12 of 34, F1 37 of 87, F2 0 of 19; stated today 0,
      37 and 0. Belief in `both` on B: 0.38 to 0.82 (stated prior), 0.17 to 0.78 (weak).
    - **O2, readers**: F1 0 of 36 distinct confirmed defects, F2 9 of 23, all
      `statable-not-stated`. On B 24 bodies gave no report at all, so O2 says nothing of B.
    - **O5**: no pair of accepted bodies of one statement differed, 0 of 110 over 8
      statements. A lower bound, and by construction where a statement fixes the output.
    - **O6**: 46 of 48 accepted within 5 attempts (Opus 24 of 24, Sonnet 22 of 24). The
      models, the feedback, the brief and the call limit all changed since the third
      registration, so the rise is credited to none of them alone.
    - **Deviation: the calibration is a model's reading, not the author's**, who declined to
      do it (24 December 2026). A fresh subagent (`claude-opus-5-6`, by its own account) saw
      only the two findings, the code and the tasks: 1 `defect`, 1 `acceptable`, both at
      about medium confidence. It is of the readers' and developers' family, so **no person
      has checked any confirmed defect**. The sample's other 18 bodies had no defect to judge.
  - **Written up in notebook entry 02** (`notebook/02-weave/`), from `dist/weave.json`,
    which `make build` renders from the committed records (`poc/experiment_render.py`). The
    entry is open until two subagents have reviewed it.
  - **Reviewed by two read-only subagents, 24 December 2026, before closing.** Each count
    they recomputed from the records matched the entry. What they found, and what was done:
    - **B's headline rested on a fault of the harness** (adversarial; checked in the code
      and recomputed). `observe._output` took a payload that is not JSON for an output,
      where `confined.body` raises. Four mutants of `lib_common` (`compact`, `receipt`) that
      only fail were classed silent and statable. **The author, shown this, chose to report
      the registered figures and corrected ones, and to trust the corrected**
      (`poc/experiment_corrected.py`, `poc/experiment-corrected/`; post hoc, results in
      view): silent coverage **8 of 30**, not 12 of 34; `both` 0.37 to **0.41**, not 0.82.
      Fixed, and a test now holds `observe` to `confined.body`. P, made again, is unchanged;
      F does not pass through that code.
    - **The contrast turns on what is filed as passed through** (adversarial). The family
      takes in what a service answered. Counting only what is sent, `both` ends at 0.85, on
      3 defects. So the run does not settle the prior, and the entry says so.
    - **The entry misstated the claim** (conformance): it is about means over functions, and
      the entry gave shares of defects. Corrected, with `half` and `twice` given too.
    - **O2 was given without its baseline** (conformance), and at least 7 of 59 confirmations
      show something other than what was reported; customer support's 9 are two causes, one
      of them doubtful (adversarial). Stated.
    - **O5 is weaker than it looked** (adversarial): 45 of 110 pairs are one program, and 31
      differ only in prompts. Stated.
    - **The fourth registration redrew the calibration sample, untold** (conformance): the
      draw is over names holding the model and repetition. Stated.
    - **8.0g's clause on `check_record` was never met** (conformance): no step stamps an
      outcome, so nothing calls it. The records are held by a digest, the registration they
      name, and a recomputation by the review. **A departure, not noted when 8.0g was ticked.**
    - Two guard tests had skipped since the registration existed; they run again. Feed
      triage's contract (`len(date) == 10`), missing registered figures, the approval dates
      and what is not kept of the calibration are now stated.
    - **Entry 02 closed 24 December 2026**, naming the commit of its final text.
    - **Not done**: the adjudicator still confirms any difference in the named part, and the
      families keep their registered definition. Both are for a later experiment's design.
- [x] 8.2 `make build` and `make spec-check` green; archive with the author's go. The
  experiment's run may be its own change. Before the archive, a deferred strand's spec
  delta is dropped or moved to a new change, and each new capability's Purpose is written
  in the archive commit.
  - **The author's go, 24 December 2026: archive, and move the unbuilt parts to a new
    change.** They are in `openspec/changes/build-deferred-weave-strands` (proposed, not
    approved): B1.2, B2.2, B2.3, P2.3, C1.1 to C1.3, the second half of 3.4, 3.5, 6.1, 6.2
    and 7.2, with their requirements. Each is marked so above, and none is ticked.
  - One requirement was narrowed to what is true: only an experiment that runs graphs must
    take its counters from the effect log. The experiment of 8.1 runs single components,
    and has its own record of crossings.
