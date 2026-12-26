# Tasks

## 0. Approval

- [x] 0.1 The author approves the proposal and answers the design's five open questions. Verify:
  the answers are recorded here, with the date.
  - **Answered 26 December 2026.** (1) Redesign, then run, where the
    review had recommended going straight to change review. (2) Feed triage and customer support
    primary, travel, Slack and banking secondary and apart. (3) AgentDojo's purpose text, and a blind
    agent's where there is none, approved by the author. (4) Opus 5.6 and Sonnet 5.6, each alone.
    (5) The share of false statements leads, with defects caught beside it.
  - The artifacts were rewritten to match (c81aadf), and **the author approved the redesigned change on
    26 December 2026**. That covers the harness and the pilot; the measured run waits on 4.7.

## 1. The brief and the arms

- [ ] 1.1 The brief for a node: purpose, signature, records with optional fields marked,
  parameters, grants (D1). Verify: a test builds it for every node of the chosen sets and the
  pilots, and each has a purpose from the source the author chose; `Respond`'s holds its template.
- [ ] 1.1a The purposes a blind agent writes, for the nodes that wrap no tool (D1). Verify: what it was
  shown is recorded and passes the withheld check; the author approves the texts, and any
  change to one is recorded here.
- [ ] 1.2 The language arm's prompt, its reference to the language, and the parse and repair
  loop. Verify: every form V1 has is in the reference and parses; a refusal carries the parser's
  message; a third refusal ends the attempt.
- [ ] 1.3 The free arm's prompt and its checker (D8). Verify: tests refuse an import, a
  double-underscore attribute, an unlisted call and an endless loop, and pass a check for each
  thing the values hold.
- [ ] 1.4 A view for each arm, and for the agent of 1.1a, in `poc/withheld.py`. Verify: `tests/test_withheld.py` holds every
  brief, and a planted passage of a body and of a specification each fail it.

## 2. The judge

- [ ] 2.0 Observe the references and mutants of `F1`, `F2`, `TS` and `B` again, from the builds under
  `var/seeder/`, each held to its recorded hash. Verify: every class in the committed records comes
  out again; a missing or changed build stops the step.
- [ ] 2.1 True, false, vacuous and caught, for a statement in the language and for a free check,
  over those observations (D3). Verify: fixtures for each outcome; the reference's strongest
  specification, given as a contract, catches exactly entry 03's covered defects.
- [ ] 2.2 Both rules through the same judge (D4). Verify: the rule gives the proposal's table, 34
  statements, none false, and 19 of 35, 5 of 30 and 0 of 44 caught; with optional fields let in, 7 and 9
  more statements, all false. The free rule's figures are recorded before any model is asked.
- [ ] 2.3 False only where an input is absent, counted apart. Verify: a fixture where nothing is sent
  for it, one where an empty list is, and one false for another reason.
- [ ] 2.4 The report: S1 to S5 and the unforgiving figure, for all defects and the tool's alone,
  per model. Verify: tests on hand-made classes, each outcome shown coming out both ways.

## 3. Pilot

- [ ] 3.1 Stand-ins for a writer that matches names, one that is always false, one that is
  vacuous, and one that replies nonsense, through the whole harness. Verify: no exception, and
  each lands where it should.
- [ ] 3.1a Two pilot nodes that classify, filter or compose, with bodies, cases and mutants (D7).
  Verify: neither copies a measured node, and each has silent defects that the rule does not catch.
- [ ] 3.2 Settle both prompts on the pilot nodes with real calls. Verify: every version tried, and why it
  changed, is recorded; no measured node is asked about.
- [ ] 3.3 Measure the time and the usage per call. Verify: an estimate for the run, with how it was
  measured, is in the registration draft.

## 4. Registration (AGENTS.md's five steps)

- [ ] 4.1 Draft it: nodes, primary and secondary, models by full ID, hashes of prompts and purposes,
  what a run of this size can teach about S1, outcomes with labels and units,
  priors with reasons, what holds by construction, and what each result would mean.
- [ ] 4.2 Two read-only subagents, conformance and adversarial, review mechanism, harness and draft.
  Verify: findings and what was done are recorded here.
- [ ] 4.3 Falsifiability: a model-free case for each outcome coming out the other way.
- [ ] 4.4 Invariants as property tests: a false statement never catches; adding a true statement
  never lowers a catch; both arms are judged on the same cases.
- [ ] 4.5 The stress pass: malformed replies and odd checks through the whole harness. Verify: no
  exception.
- [ ] 4.6 Pilot path coverage: every outcome, refusal and form the registration counts on was
  reached. Verify: a committed coverage report.
- [ ] 4.7 The author approves the registration. Verify: recorded here, at a commit.

## 5. The run

- [ ] 5.1 Ask both arms about every node, resumable, with progress (done, total, elapsed) to a
  log. Verify: the estimate is checked within the first tenth and restated if off.
- [ ] 5.2 Judge and report. Verify: every record carries its digest and the registration's.

## 6. Notebook entry 04

- [ ] 6.1 Write it from the records, every figure interpolated, with the registration, deviations
  and limits beside the results. Verify: `scripts/check-notebook.py` passes.
- [ ] 6.2 Two read-only subagents review it before it closes. One reads every false statement
  against its purpose (D3) and re-judges a sample of the others. Verify: findings dealt with, then the entry is closed.

## 7. Close

- [ ] 7.1 Conformance and adversarial subagents check the change against its specs. Verify:
  findings recorded; any that would change a result or a claim goes to the author.
- [ ] 7.2 `make build` and `make spec-check` green; archive with the author's go, checking
  `contract-authoring`'s Purpose against what was built. Verify: `openspec validate --archived`
  passes.
