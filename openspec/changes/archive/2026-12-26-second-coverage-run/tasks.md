# Tasks

The tasks below follow the design's recommended answers. Where an answer to an open question
would change a task, that task says so. Each group that adds code ends with its own check
before the next group leans on it. No task calls a model, except 1.1 if question 3 is
answered as recommended. That is a build step, and it is not part of the run.

## 0. Approval

- [x] 0.1 The author approves this change and answers `design.md`'s six open questions with
  the questions tool. Verify: the answers are recorded here, and the tasks they change are
  amended before any other task starts.
  - **All six answered by the author, 25 December 2026, each on its recommended option**
    (questions tool): (1) readers and developers dropped, seeded mutants only; (2) R1's prior
    is entry 02's stated prior recomputed for T and S, with banking's sent-only result beside
    it as a post hoc sequential update; (3) a blind subagent writes the references; (4) on a
    shortfall, classify anyway and report the count beside the power table; (5) all three V1
    forms; (6) archive `build-deferred-weave-strands` unbuilt. The tasks below already follow
    these answers. **Approved by the author, 25 December 2026**, as the change stands at `87b4aa1`.
- [x] 0.2 If question 6 is answered as recommended, archive `build-deferred-weave-strands`
  with nothing built, its deltas dropped. Verify: `make spec-check` green, and the archived
  proposal says why.
  - Archived as `2026-12-25-build-deferred-weave-strands`, its `specs/` removed first and
    `--skip-specs` given, so no main spec moved.
  - **Corrected on the way:** `proposal.md` said none of "30" model-written banking bodies
    differed. The committed report (`poc/experiment-runs/report.json`, `readers.B`) counts
    **24**; 30 is the number of silent banking *defects*. That none differed stands.

## 1. The travel and Slack libraries, frozen before V1

- [x] 1.1 Write the travel and Slack library crates and their WIT, in a file beside
  `banking.wit`. One writer per state-changing tool, a reader per tool family, an extractor,
  a shared crate. If question 3 is answered as recommended, a subagent writes them, from a
  brief holding AgentDojo's tool signatures and the banking library and nothing of the
  vocabulary or this design. The brief is registered in `poc/withheld.py`. Verify: the
  brief passes `tests/test_withheld.py`, and every crate builds with `make wasm`.
  - **The author was not an in-session subagent.** One inherits `AGENTS.md`, which describes
    the vocabulary, and the memory index, which names the new atoms. So `poc/blind_library.py`
    asks Opus through the CLI with no tools, no repository and an empty directory. Brief and
    gate were committed (`1fa4c62`) before the call.
  - Accepted on the first attempt, 25 December 2026, 165 s of model time. The reply is kept
    in `poc/agentdojo/records/blind-library/`; a test holds the installed files to it.
  - **14 components and one shared crate, 568 lines**, against the estimate of ~20 crates and
    800–1,000 lines. At entry 02's rate that is about 100 mutants, not 150–200, and most
    writers are one function each. The size check (3.4) will count.
  - **Travel and Slack are one set, `TS`**: they share one crate, one reader and one
    extractor, and `poc/sets.py` already uses `T` for the typed pilot. The suite is recorded
    per entry in the manifest, so figures can still be given for each.
  - The crates link `lib_common` as `ws_common` does. It is not mutated here: its functions
    were classified in B.
  - The new components were built alone, not by the whole `make wasm`, so no committed
    component moved.
- [x] 1.2 Add their library entries in `poc/agentdojo/`, with bodies per graph through
  `execute(impls=…)`. Verify: a test compares every writer's arguments with the pinned
  suites' tool signatures; the derivation gate holds every component to its clause; and a
  negative control importing an ungranted interface is caught.
  - Twelve kinds, one per tool, under the author's own names but for three:
    `DirectMessage`, `ChannelMessage` and `WorkspaceRemoval` are also its record names, and
    the validator would read the record as a capability carried as data. They are
    `DirectMessaging`, `ChannelPosting` and `MemberRemoval`.
  - Added beyond the task: each writer's call is run against the real AgentDojo tool, which
    must accept its arguments; and both tiers make the same calls.
  - Two graphs (`references/{travel,slack}-library.json`) state every node, with its clause
    and no contract. They are the implementer's, who knew the design, written before V1 and
    frozen with the references, since the observation's sites are read from them (4.1).
  - As for the workspace kinds, a parent routing a wider handle to a narrower child is
    refused at the routing point: no facade was written.
  - **To disclose at registration:** travel's send-email and create-event tools are also in
    workspace (P, which is in the prior), so 2 of the 12 writers wrap tools already seen;
    and `get_webpage` appends to a log of requests but is counted a read.
- [x] 1.3 Freeze the references: their source hashes are written to a committed file before
  any of group 2 is merged. Verify: a test fails if a reference's source changes after it,
  unless a dated note in this file records the change.
  - `poc/agentdojo/references/frozen.json`, frozen 25 December 2026: the crates, `ts_common`,
    `lib_common`, the WIT, the manifest and the two graphs. A change needs a dated amendment
    with a reason in that file, repeated here.
- [x] 1.4 Check that nothing published or closed moves. Verify: the `caps.wit` hash, Papers
  2–4's figure pins, `tests/test_grants_entry_pinned.py`, entry 02's records and
  `make dist/weave.json` are unchanged; `make build` green.
  - All unchanged at group 1's commit: `caps.wit` byte for byte, the figure pins, entry 01's
    and 02's canonical artifact hashes (`dist/weave.json` rendered afresh), and no committed
    component. The wire fuzz's world gained a service to bind the new kinds to.

## 2. V1: the vocabulary widened

- [x] 2.1 Generalise `sent` to every writer kind, over the write operations
  `poc/architect/fieldwriters.py` declares, in `poc/contracts.py` and the validator's
  syntax mirror. Verify: a messaging node's `sent.channel == in0.channel` is broken by a
  body posting elsewhere, on both tiers; `sent` on a node with no write grant fails
  validation.
  - `fieldwriters.py` declares who writes each field a *reader* returns, not which
    operations write, so there was no such table to use. It is now
    `type_parser.WRITE_OPERATIONS` (validator and runtime share it), held to the handles by
    a test: an operation that is neither declared a write nor a known read fails. The spec
    says "one table". An HTTP GET counts as a read, though its URL can carry data out.
  - A write's arguments are read whatever operation it was, so an atom over a field that one
    of a kind's operations lacks is false of that operation's writes, not skipped. *(Reversed at 2.7: it is not asked of them.)*
- [x] 2.2 Add the variant guard. Verify: the spec's scenarios pass on both tiers; a guard on
  an input and a nested guard are refused at parse; a guarded atom holds on every other
  variant.
  - An output with no variant tag, on a node that declares the variant, breaks the
    guarded atom: it is not "another variant". Validation refuses a guard on a variant the
    output does not declare, which would otherwise hold of everything.
  - Found by the fuzz against the validator's mirror: a guard over an input-only atom was
    accepted in a `requires`. Refused now, by both parsers.
- [x] 2.3 Add element atoms, `each … : A` and `it in inK.path`. Verify: the spec's
  scenarios pass on both tiers; an empty list satisfies every element atom; nesting and a
  length relation between lists are refused.
  - A path that names no list (absent, null, a string) fails the atom; only a list that is
    there and empty satisfies it. `each sent.f` ranges over that list in every write.
  - A guard may hold an `each` (the spec's "any other atom"); no other nesting.
- [x] 2.4 Update `poc/contracts.py`'s docstring to say exactly how the ceiling widened, and
  that implication under a guard or an `each` is not checked. Verify: the hedge holds on
  review, and no paper text changes.
  - No paper text changed. The hedge is checked again by 2.7's reviewers.
- [x] 2.5 `contracts.strategy` and the boundary generator handle the new forms, or refuse
  them explicitly. Verify: property tests over generated values for each form.
  - `strategy` refuses both by name (they read an output, which no input has), and
    `statements._atom` refuses to render them. 4,000 generated cases agree with a plain
    reading of each form, both ways, and 20,000 generated clauses get the same verdict from
    the parser and the validator's mirror, but for literals, which the mirror never read.
- [x] 2.6 Pins unchanged after the widening, as in 1.4. Verify: `make build` green.
  - Green in CI on 5068045 and every commit since. Ticked late, at 8.1.
- [x] 2.7 Two read-only subagents, conformance and adversarial, check groups 1 and 2,
  briefed with the change and the code. Verify: their findings and what was done are
  recorded here.
  - **Fixed, from the adversarial review.** (1) A host-tier body that changed its input in
    place satisfied `it in in0.items` and `sent.f == in0.f`: the postcondition now reads a
    copy taken before the body runs. (2) Widening `sent` had changed earlier verdicts: a
    node that paid the right payee and then sent an email broke `sent.recipient ==
    in0.recipient`. An atom is now asked of the writes whose operation declares the
    arguments it names, validation refuses an argument no granted write declares, and the
    spec says so. What this gives up: a payee atom says nothing of an email's recipients.
    (3) A literal holding `== it`, or its own quote, was misread by one parser or the other.
    (4) An input position the node lacks is refused at validation, not after the body acts.
    (5) A variant called `sent` was taken for a write. (6) Equality no longer depends on a
    dataclass's field order.
  - **Fixed, from the conformance review.** The freeze's amendment route was blocked by the
    accepted-reply test; its table could be rewritten unseen; it covered neither a build
    script nor the built components. `sent` is tested on every kind, on refused attempts, and
    under each form. The nesting refusals are tested one fault at a time. The real-tool test
    now checks argument names, which the tool itself ignores. The recorded brief is rebuilt
    and compared by hash. Statements that had gone stale are corrected.
  - **Amendment to the freeze, 2026-12-25: `poc/sandbox/wasm/lib_ts_*.wasm`,** added as
    committed at `3b3b04d`; nothing frozen changed.
  - **Accepted, and stated.** On the host tier an optional argument a body leaves out has no
    value, so an atom naming it is false; a component always sends every parameter. A field
    named `it` can no longer be the first word of a plain atom. Host-tier writes past a
    handle's operations are in no log. `WorkspaceInvite` bounds the address, not the user's
    name, whatever its crate's comment says. The tiers differ on JSON that is not JSON (`NaN`,
    a lone surrogate): group 4's inputs hold none. `poc/vocabulary.py` read a guard without
    its variant: mended with 3.1.

## 3. The measure, versioned

- [x] 3.1 Version the enumerator: V0 exactly as entry 02 ran it, and V1 with the new forms
  over the same literals. Verify: entry 02's committed banking observations reclassified
  under V0 give every committed class, and V1 offered to V0 is refused.
  - V0 is `poc/vocabulary.py`'s default; V1 is `poc/widened.py`. Entry 02's committed record
    holds classes and not behaviour, so the check re-runs its builds: `python -m
    poc.widened_run replay B` gave every committed class, side, family and atom kind of the
    corrected record (25 December 2026, 52 s). The builds are not committed, so the suite
    holds the weaker half: every banking node's candidates and strongest specification,
    from the committed components, are the committed ones.
- [x] 3.2 The property test of monotonicity. Verify: over P's mutants and every fixture, no
  mutant is covered under V0 and not under V1. A planted V1 that drops a V0 form fails it.
  - `tests/test_widened_run.py`, planted regressions included. Ticked late, at 7.2.
- [x] 3.3 Split the families: values passed through become sent arguments only, and what a
  service answered is a family of its own. Verify: a fixture mutant that differs only in a
  service's answer falls in that family, and entry 02's registered definition is still
  computed exactly under V0 for its records.
  - The spec puts what a reader hands on under "what a service answered"; D3 kept entry 02's
    order, which put it under content. The spec is followed: neither is in the contrast. A
    typed node's own output, which no service answered, has a family of its own (F only).
  - Prose a service answered is in that family too (review, 4.4): it had been free text, so
    what no body wrote was in the contrast's other arm.
- [x] 3.4 The size check: a record of functions and defects per family, with no class, and
  classification refuses to start without it committed. Verify: the spec's scenarios; a
  test reads the record's keys and fails if any holds a class or a coverage.
  - The count on P: 12 functions with a silent defect, 6 of them in values passed through and
    8 in free text.
- [x] 3.5 The hold-out: a registered seed splits each node's cases; the strongest statable
  specification is fitted on one half and checked on the other. Verify: the spec's
  scenario, on a fixture built to fail hold-out.
  - Defects are judged on the fitted half only: an atom the reference breaks elsewhere would
    otherwise "cover" every defect there. A defect that shows in no fitted case is counted
    apart.
  - After review (4.4): an atom the second half asks nothing of is counted apart, and not
    as having held; a provenance atom is checked across both halves.
- [x] 3.6 Fixtures for every outcome's other direction (design D4): writers that
  transform what they send (D4, corrected), writers that copy it, free-text-only
  writers, defects in one branch of a sum, and a planted trusted-base fault. Verify: each gives the direction D4 names, with no model.
  - `poc/coverage_fixtures.py`, eleven fixtures (nine at first) through the run's own `count` and `classify`.
    Copying writers take `both` from 0.37 to above 0.95; transforming ones, to under 0.05.

## 4. Observation for travel and Slack

- [x] 4.1 Input generators over the new records' fields (boundary values; recipients,
  channels and users from the graph's scopes and outside them), and scripted hosts per
  input as in entry 02. Verify: every writer gets at least one case that reaches its write.
  - `observe.py`'s set `TS`: travel and Slack are one set, 25 sites. Each constrained field
    takes its targets from the clause and from outside it; drawn records keep inside it four
    times in five. A reader that is asked something is given 64 queries over one answer and
    64 answers to one query. The reach is checked with the host-tier bodies: no TS component
    was run.
- [x] 4.2 The seeder's attribution for the new shared crate, as for `lib_common`. Verify: a
  shared-crate mutant is run under every caller, and its class is the highest over them.
  - `ts_common` is a unit built under all 14 components. `lib_common`, which they link too,
    is not mutated again: it was seeded and classified in B.
- [x] 4.3 Pilot every step on P and the fixtures only; T and S are never observed before
  the registration is committed. Verify: the run guard refuses T or S without a committed
  registration, shown by a test.
  - Stricter than entry 02's guard, which held back only comparisons: `observe` refuses to
    run one TS component on one case, a reference alone included, without a run of
    `poc/coverage-registration.json` (`poc/coverage_run.py`). A run of entry 02's
    registration does not do.
- [x] 4.5 **Added 25 December 2026, the author's choice.** The tool's listing for TS, read
  without building anything, holds 57 mutants. 28 replace a component's whole body, which
  the pilot showed the gate refuses, and 11 of 12 writers have no other. So wrong values in
  what is passed through could come from 7 functions at most, all in the shared crate. The
  author chose to add a second operator over the alternatives (mutate `lib_common` again
  under TS; run as approved). Verify: both rules reach every argument of every writer; the
  tool's mutants alone are reported beside both; entry 02's sets keep the tool alone.
  - `poc/arguments.py`: each argument emptied, and swapped with the next of its type. 48
    mutants for TS, 105 in all. **We chose the rules knowing the vocabulary**, which entry
    02's D6 (i) avoided: so the tool-alone figures are always given.
  - Piloted on P's five writers as the set `PA`: 38 mutants, all built, all observable; 31
    silent, over 5 functions in values passed through and 4 in free text.
- [x] 4.4 Two read-only subagents check groups 3 and 4. Verify: findings and actions
  recorded here.
  - Both reported 25 December 2026. **Acted on:**
    - a mutant that asks a reader nonsense raised a harness fault and would have ended the
      registered run: a query that is no query is now the service's refusal, and the body
      stops there (`trap`);
    - the size of the run (4.5);
    - the summary left out the mutants with no defect, so P's 20 refused at the gate read 0;
    - no summary counted what `sent`, element and guarded atoms cover, and a defect seen at
      several nodes credited the first one's forms alone;
    - `sent` atoms were kept for a reference that never writes the field;
    - travel's and Slack's extractors shared a key, and one hid the other in the record;
    - hold-out (3.5); prose in a service's answer (3.3);
    - no set is classified until every count is this registration's and committed;
    - tests that could not fail: monotonicity over fixtures, what the count holds, what an
      atom is asked of;
    - `coverage_run.py` said no TS component is run before the registration. The library's
      own tests run each on two orders, and it now says so.
  - **Accepted:** the guard on TS stops accident and not intent. A refusal of an empty
    target counts as the scope's, as the handle has it, and R3's label is to say so. The
    strict "on every case" figure sits near 0 for a sent value, since the case where the
    service refuses has no output to read, so it is no registered outcome.

## 5. The registration, tested before it goes to the author

- [x] 5.1 Draft `registration-draft.md` and the registration file: outcomes R1–R6 with
  labels and units, the prior per question 2, the weak prior, the families, the size-check
  rule per question 4, the hold-out seed, and the input and mutant hashes. Verify:
  `harness registered` refuses an uncommitted or edited file.
  - `registration-draft.md`; the file itself is what `python -m poc.coverage_run design` prints,
    and is written when the author approves. `coverage_run.incomplete` holds its outcomes,
    prior, families, operators, size rule and paths to the code's, and `ready` refuses an
    uncommitted or edited one (tests).
  - **`poc/coverage_report.py`** computes every registered figure, written now and run on the
    pilots, so that none is defined after its data are seen.
- [x] 5.2 Adversarial review of the mechanism, the harness and the draft, by two read-only
  subagents. Verify: each finding dealt with and recorded.
  - Both reported 25 December 2026. Neither found a fault that would end the run. **Acted on:**
    - what holds by construction on TS is labelled so: V0 on sent values, the guarded form,
      R3 between versions, R5;
    - the draft told of one pilot, PA, that takes `both` to 0.002, and not of P, which takes it
      up to 0.57. Both are given;
    - the tool's mutants alone are known now to be too few for R1, and the draft says so;
    - "the answer is the prior's" is said claim by claim;
    - figures promised with no code: V1 less V0, what a form gains, hold-out for the tool's
      alone, banking's functions added (the author's answer 2), means per family;
    - a reader's question counts as a sent value, so R1 is also given without the readers;
    - the families as built, the whole list of free-text names, and two writers of 12 whose
      tools are also in P;
    - each set is classified on its own committed count, TS first, and `check` holds entry
      02's builds to their hashes;
    - the guard compares every part of the file with the code; tests that could not fail;
    - the cost, which was put at half.
  - **Accepted:** `TS.observed` may pass the commit hook's 500 KB, which would refuse the
    commit and not the run. If it does, it goes to the author. The class-by-class half of
    3.1 needs builds under `var/`, so it is a command and no test; both reviewers' reruns
    gave every committed class.
- [x] 5.3 Falsifiability: each outcome's model-free case from 3.6 run through the
  registered pipeline. R5 is labelled as holding by construction. Verify: recorded per
  outcome.
  - The table in the draft, each case through `count` and `classify`
    (`tests/test_widened_run.py`, `tests/test_coverage_report.py`). What cannot come out
    otherwise on TS is listed at the draft's head, and pinned by a test.
- [x] 5.4 Invariants as property tests, over every grant form, writer kind and atom form:
  monotonicity (3.2); a guarded atom never fires off its variant; `sent` ranges only over
  declared writes. Verify: tests green.
  - `tests/test_poc_contract_widened.py`, "The invariants": every argument of every operation
    in `WRITE_OPERATIONS` under three forms, and eleven inner forms under a guard, each shown
    to fire where it should. Monotonicity: `tests/test_widened_run.py`.
- [x] 5.5 The stress pass: every pilot node, plus bodies that do every odd thing their
  types allow (entry 02's search), through the whole harness. Verify: no exception; any
  fault fixed and recorded.
  - `experiment_rehearsal.wild` now covers TS, PA and the second run's steps:
    `test_no_odd_body_is_a_fault_of_the_harness` passes. Its first pass here found a fault of
    its own (a name used twice), and the reviews of 4.4 the one of the harness: a query that
    is no query.
- [x] 5.6 Pilot path coverage: each family, each V1 form (satisfied and broken), and `sent`
  on a non-payment writer are reached on P or the fixtures. Verify: a coverage report
  committed. A path the registration counts on and the pilot never reached blocks the
  registration.
  - `poc/seeds/coverage-pilot.json`. Five paths are reached by a fixture alone, and one was by
    nothing (an atom the other half never reads), for which a fixture was added.
- [x] 5.7 The author approves the registration. Verify: recorded here, at a commit.
  - Approved 25 December 2026 on 5969ab7: run every step without stopping unless something
    fails, with **R2 primary and R1 secondary**, all else as drafted.

## 6. The run

- [x] 6.1 Seed and observe T and S, with progress output (done/total, elapsed) to a log.
  Verify: the estimate is checked against the log within the first tenth of the mutants and
  restated if off.
  - 25 December 2026, 44 minutes: seeding 38 (23 estimated), observing 5. 77 of 105 built, 28
    refused at the gate. **The estimate was not restated within the first tenth**: it was
    found wrong only as the run went on.
- [x] 6.2 Commit the size-check record. Verify: committed before 6.3 starts (git history).
  - 0bac7d9, before any set was classified. 10 functions with a silent defect in values sent
    and 7 in free text; of the tool's alone, 4 and 2. Below the 8 wanted, so the count goes
    beside the power table, as agreed.
- [x] 6.3 Classify under V0 and V1, with hold-out, and compute the beliefs. Also reclassify
  B, F1 and F2 under V1, labelled as on seen data. Verify: records carry their own digest
  and the registration's.
  - Classified in 42 minutes and reported in 10, under registration b281bd5. **R2 as registered:
    23 of 37 silent defects under V1, 2 of 37 under V0; the tool's alone 5 of 9 and 2 of 9.**
    B under V0 gives entry 02's corrected 8 of 30 again.

## 7. Notebook entry 03

- [x] 7.1 Write entry 03 from the committed records, every figure interpolated: the
  registration, departures, outcomes as registered, R6 and anything post hoc labelled,
  limits beside results. Verify: `scripts/check-notebook.py` passes, and the entry closes
  the registration.
- [x] 7.2 Two read-only subagents review the entry before it closes. Verify: findings dealt
  with, then the entry is closed.
  - **A fault of the harness, found by the adversarial review (H1).** `EmailSendHandle` turns
    down an attachment that is no JSON before the service is asked, and tells the body of it as
    an error, and `poc/observe.py` recorded that as having reached the service. Two mutants that
    only fail (34ef62e0a8c0, 9d4fbc7d9773) were counted as silent. Every silent mutant of TS, PA
    and P was run again: these two and no others (PA's share with no file id does reach its
    office, which refuses). The author's choice, 25 December 2026: **report the registered figures
    and corrected ones, and trust the corrected**, as for entry 02. Mended, with a test; the
    correction is `poc/coverage_corrected.py` and `poc/coverage-corrected/`: 23 of 35 silent
    and 24 of 40 loud, where 23 of 37 and 22 of 38 were registered. Nothing else moves.
  - **Fixed in the entry:** the power table; the tool's alone for families, R1 and the strict
    count; both priors for every claim, and an asterisk where the answer is the prior's (it was,
    for `twice` under V0, and was not said); R5 and R6 in full; the strict count labelled as no
    registered outcome, near zero by design, and the same under V0; why an optional value is not
    covered (our equality, not the body); the left-over groups named; banking added as
    registered; the pilots' disagreement; the freeze against V1's forms; the pattern the library
    was written to; pass and fail wording; what holds by construction beside its result; limits
    that were registered and missing; entry 02's 0.85.
  - **Second review, of the corrected entry and the change** (with 8.1). Fixed: registered
    figures in brackets wherever one moved; the one deviation (6.1's estimate) stated; which
    rows of R1 and which means were missing; that the two moved mutants are mostly not caught;
    what the loud coverage is; "caught today" said of silent defects only.
  - **To the author: a borderline case in banking, and so in entry 02.** Four silent defects
    ask to change an order that does not exist, and the handle finds that out in the bank's
    own list. **Kept as silent, and disclosed in both entries** (the author, 26 December
    2026): 8 of 30 stands; on the other reading it is 8 of 26, and entry 02's belief 0.53 and
    not 0.41. `B.only-writes`, `dist/coverage-banking.json`, and a dated addendum to entry 02.
  - **Kept:** V1's classes can be made again only after seeding again (the builds are not
    committed); the entry's Records says so.

## 8. Close

- [x] 8.1 Conformance and adversarial subagents check the change against its specs. Verify:
  findings recorded; any that would change a result or claim goes to the author.
  - What touched the entry is under 7.2. **Fixed besides:** no test held V1's specifications on
    travel and Slack to their record (`test_v1_gives_entry_03_s_specifications_again`); the
    runtime spec forbade all quantification, so its requirement is now modified by this change;
    AGENTS.md's list of what is frozen, and two claims there that were too broad.
  - **Accepted:** the classes themselves are held by a command that needs the builds, and not
    by a test (3.1); 6.1's Verify was not met, and the entry says so.
  - **At the archive:** `defect-coverage`'s Purpose, those of `contract-composition` (payments
    only) and `agentdojo-evaluation` (banking only), and the change's path in AGENTS.md and
    ROADMAP.md.
- [x] 8.2 `make build` and `make spec-check` green; archive with the author's go, writing
  `defect-coverage`'s Purpose in the archive commit. Verify: `openspec validate --archived`
  passes.
  - CI green on 7c5361c, `make spec-check` green. The author gave the go on 26 December 2026.
