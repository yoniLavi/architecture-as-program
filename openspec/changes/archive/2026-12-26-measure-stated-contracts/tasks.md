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

- [x] 1.1 The brief for a node: purpose, signature, records with optional fields marked,
  parameters, grants (D1). Verify: a test builds it for every node of the chosen sets and the
  pilots, and each has a purpose from the source the author chose; `Respond`'s holds its template.
  *Done 26 December 2026.* `poc/authoring_brief.py`, `tests/test_authoring_brief.py`.
- [x] 1.1a The purposes a blind agent writes, for the nodes that wrap no tool (D1). Verify: what it was
  shown is recorded and passes the withheld check; the author approves the texts, and any
  change to one is recorded here.
  *Done 26 December 2026.* `poc/authoring_purposes.py`, one call to Opus 5.6. The author had no time to approve the
  texts by hand and asked for a subagent in their stead, so this approval is **delegated**, by a
  reviewer that had read the bodies. It approved 14 as written and changed 3, by deletion or rewording, because
  they said something false of the reference: PublishDigest, RecordSeen, GenerateResponse. The
  originals and reasons are in `poc/authoring/purposes.json`. The changes can only lower the share
  of false statements, on 3 of the 14 primary nodes; the entry says so. It also found that two
  bodies ignore something a fair requirement could ask for (GenerateResponse the gathered
  knowledge, PublishDigest the notifier's answer), which D3's reading of false statements needs.
- [x] 1.2 The language arm's prompt, its reference to the language, and the parse and repair
  loop. Verify: every form V1 has is in the reference and parses; a refusal carries the parser's
  message; a third refusal ends the attempt.
  *Done 26 December 2026.* The prompt, `authoring_judge.statement` and `authoring_brief.write`.
- [x] 1.3 The free arm's prompt and its checker (D8). Verify: tests refuse an import, a
  double-underscore attribute, an unlisted call and an endless loop, and pass a check for each
  thing the values hold.
  *Done 26 December 2026.* `poc/authoring_free.py`, `tests/test_authoring_free.py`.
- [x] 1.4 A view for each arm, and for the agent of 1.1a, in `poc/withheld.py`. Verify: `tests/test_withheld.py` holds every
  brief, and a planted passage of a body and of a specification each fail it.
  *Done 26 December 2026.* `_authoring_views` in `poc/withheld.py`; every view also fails when its own answers are
  appended.

## 2. The judge

- [x] 2.0 Observe the references and mutants of `F1`, `F2`, `TS` and `B` again, from the builds under
  `var/seeder/`, each held to its recorded hash. Verify: every class in the committed records comes
  out again; a missing or changed build stops the step.
  *Done 26 December 2026.* `poc/authoring_views.py`: every committed class came out again in all four sets and in
  `P` and `PA`.
- [x] 2.1 True, false, vacuous and caught, for a statement in the language and for a free check,
  over those observations (D3). Verify: fixtures for each outcome; the reference's strongest
  specification, given as a contract, catches exactly entry 03's covered defects.
  *Done 26 December 2026.* The ceiling catches exactly entry 03's covered defects in all four sets
  (`poc/authoring/baselines.json`).
- [x] 2.2 Both rules through the same judge (D4). Verify: the rule gives the proposal's table, 34
  statements, none false, and 19 of 35, 5 of 30 and 0 of 44 caught; with optional fields let in, 7 and 9
  more statements, all false. The free rule's figures are recorded before any model is asked.
  *Done 26 December 2026.* As the proposal says; SendReply (F2) has one more rule statement, true, which catches
  nothing. The free rule: 29 of 35 (TS), 6 of 30 (B), none on the primary nodes.
- [x] 2.3 False only where an input is absent, counted apart. Verify: a fixture where nothing is sent
  for it, one where an empty list is, and one false for another reason.
  *Done 26 December 2026.* `tests/test_authoring_judge.py`.
- [x] 2.4 The report: S1 to S5 and the unforgiving figure, for all defects and the tool's alone,
  per model. Verify: tests on hand-made classes, each outcome shown coming out both ways.
  *Done 26 December 2026.* `poc/authoring_report.py`, `tests/test_authoring_report.py`.

## 3. Pilot

- [x] 3.1 Stand-ins for a writer that matches names, one that is always false, one that is
  vacuous, and one that replies nonsense, through the whole harness. Verify: no exception, and
  each lands where it should.
  *Done 26 December 2026.* `tests/test_authoring_report.py`.
- [x] 3.1a Two pilot nodes that classify, filter or compose, with bodies, cases and mutants (D7).
  Verify: neither copies a measured node, and each has silent defects that the rule does not catch.
  *Done 26 December 2026.* `poc/authoring_pilot.py`: RouteTicket and OverdueInvoices, 18 silent defects, none caught
  by either rule. Their bodies are Python and not components, since the judge reads only what a
  body did; nothing about confinement rests on them. Heartbeat (`T`) is dropped as a pilot: its
  record types exist in WIT alone, so a brief cannot state them.
- [x] 3.2 Settle both prompts on the pilot nodes with real calls. Verify: every version tried, and why it
  changed, is recorded; no measured node is asked about.
  *Done 26 December 2026.* 32 contracts a version (8 pilot nodes, both arms, both models).
  **v1** (`poc/authoring/pilot/v1-a25e768c55`): 12 of its 166 true-or-false statements were false, most of them
  about what a model's answer would hold; the brief had not said that an answer is not in the node's
  hands. **v2** says so, to both arms: 6 of 157. What is left is the writer's (a fixed address asked of a
  model's answer) but for two: the workspace handle also lets the owner's own address through,
  which the brief does not say and no measured node has. **v3** (`v3-8f00dadda0`, the
  one kept) corrects what the adversarial review found untrue or unsaid in v2, and was not made
  for its figures: 1 of 158 false, none of the language arm's 66.
- [x] 3.3 Measure the time and the usage per call. Verify: an estimate for the run, with how it was
  measured, is in the registration draft.
  *Done 26 December 2026.* 600 contracts at the pilot's rate (32 in 115 s, four at a time): about 36 minutes; 5 to 20 points of the weekly window, about 10.

## 4. Registration (AGENTS.md's five steps)

- [x] 4.1 Draft it: nodes, primary and secondary, models by full ID, hashes of prompts and purposes,
  what a run of this size can teach about S1, outcomes with labels and units,
  priors with reasons, what holds by construction, and what each result would mean.
  *Done 26 December 2026.* `registration-draft.md` and `poc/authoring_registration.py`.
- [x] 4.2 Two read-only subagents, conformance and adversarial, review mechanism, harness and draft.
  Verify: findings and what was done are recorded here.
  **Adversarial review, 26 December 2026: "do not register yet".** Fixed before the registration:
  A1, `CustomerQuery`'s constant field made `out.query == in0` false of a body that copies the query, in
  the language arm alone (now removed from the values and paths of both arms; no baseline catch moved); A2, a
  refusal named that constant to the author; A3, the free prompt said calls come in order and absent
  arguments are always `None`, and neither was so; A4, neither arm was told that inputs are any
  values of their types; A5, the checker did not read type annotations, which run (now refused); A6,
  S1 pooled a node's repetitions where its unit says they are averaged; A7, the limit on a case was wall
  time (now CPU time, and a check that runs over is asked once more). Part B went into the draft's limits;
  the tests of part C were mended. The prompt changed, so the pilot was run again (3.2).
  **Conformance review, the same day: "do not register yet".** Fixed: the usage ceiling now holds across
  contracts and not within one; a reply from another model stops the run; the leak check no longer
  passes a purpose written here; the figures without the two travel nodes that D7 promises are made;
  and tests now fail for each of the one-line changes that its 23 mutations found unguarded (groups, rules, `strictly`,
  `tool`, the ceiling, the priors, what the registration fixes). Loud defects are left out, and D3 says so.
- [x] 4.3 Falsifiability: a model-free case for each outcome coming out the other way.
  *Done 26 December 2026.* `tests/test_authoring_report.py`: S1 to S5, the ceiling, the rule and the priors' agreement, each both ways.
- [x] 4.4 Invariants as property tests: a false statement never catches; adding a true statement
  never lowers a catch; both arms are judged on the same cases.
  *Done 26 December 2026.* `tests/test_authoring_judge.py`, over every statement of both computing pilots' strongest specifications, and seven pairs said in both arms.
- [x] 4.5 The stress pass: malformed replies and odd checks through the whole harness. Verify: no
  exception.
  *Done 26 December 2026.* 13 odd replies, over every pilot and measured node, in both arms, through writing and judging: no exception.
- [x] 4.6 Pilot path coverage: every outcome, refusal and form the registration counts on was
  reached. Verify: a committed coverage report.
  *Done 26 December 2026.* `poc/authoring/pilot-coverage.json`, by version of the prompt. A false statement of the language was reached under v1 and v2 only.
- [x] 4.7 The author approves the registration. Verify: recorded here, at a commit.
  *Approved by the author on 26 December 2026*, whole, on the draft at 5dcb3ec: 600 contracts, both groups of nodes.

## 5. The run

- [x] 5.1 Ask both arms about every node, resumable, with progress (done, total, elapsed) to a
  log. Verify: the estimate is checked within the first tenth and restated if off.
  *Done 26 December 2026.* 600 contracts in about 29 minutes, at 228733a. Checked at 178 of 600: ahead of the estimate. About one point of the weekly window, where ten were expected.
- [x] 5.2 Judge and report. Verify: every record carries its digest and the registration's.
  *Done 26 December 2026.* Committed at 520a992: `poc/authoring-runs/`.

## 6. Notebook entry 04

- [x] 6.1 Write it from the records, every figure interpolated, with the registration, deviations
  and limits beside the results. Verify: `scripts/check-notebook.py` passes.
  *Done 26 December 2026.* `notebook/04-contracts/`, from `poc/authoring_render.py`; `tests/test_authoring_render.py` holds every registered figure to the report.
- [x] 6.2 Two read-only subagents review it before it closes. One reads every false statement
  against its purpose (D3) and re-judges a sample of the others. Verify: findings dealt with, then the entry is closed.
  *Done 26 December 2026.* Three agents. *One read all 16 false statements*: 8 contradict the brief, 8 it does not settle, none it asks for; 4 rest only on cases the real service would not produce; no verdict of a sample of 55 misjudged (`poc/authoring/false-readings.{json,md}`). The entry stays open until the author has seen the change of claim in 7.1.

## 8. The follow-up run (before entry 04 closes)

*Asked for by the author on 26 December 2026, in place of closing the entry: "Add a follow-up first". They
chose an agent that reads the code as the source of the decisions, answers shown to free checks, and both sides
asked again.*

- [x] 8.1 The decisions, by an agent shown the bodies and briefs only. Verify: saved as handed back; the
  withheld check finds no passage of a body in any prompt; a reviewer checks them against the code.
- [x] 8.2 Answers for a free check, replayed and not observed. Verify: a test holds them to what the shipped
  components hear, for every primary node.
- [x] 8.3 The six conditions, their registration, guards and report. Verify: a prompt without the additions is
  the first run's to the byte; each outcome comes out both ways on stand-ins.
- [x] 8.4 A pilot on made-up nodes alone, one of which reads a model's answer. Verify: every condition reached a
  true statement and a catch, and a check that reads an answer caught something.
- [x] 8.5 Two read-only subagents review the draft before it is put to the author. Verify: findings dealt with.
  *Done 26 December 2026; neither called a model.* The five steps of AGENTS.md:
  1. *Reviews.* **Conformance** found no fault in the harness (its own code agreed with `report()` on stand-ins
     for all 504 contracts, and the first run is untouched). It found T1's prior given for one function and not
     16, false statements not counted on, and one function's 62 defects not disclosed. **Adversarial** found two
     decisions from which a correct check would be judged false (`SendReply`, `PublishDigest`), and three with an
     untrue edge or wording: all five reworded, with the first wording kept in the file. It found that T1 has a
     floor and a low ceiling, now registered beside it, and that the stated priors lean to a rise where there is
     none, so the weak one is given first. Both found new wiring that no test held.
  2. *Falsifiability.* On stand-ins, T1 rises and falls, the answers' contrast rises and falls, false statements
     come out in one condition and not another, and equal sides leave the weak belief even. On the measured nodes
     T1 can hardly fall, which the registration says.
  3. *Invariants.* A replayed answer is what the shipped component heard, on every case of all 14 nodes; a prompt
     without the additions is the first run's; a measured defect is seen through an answer only where shown.
  4. *Stress.* All 14 nodes in all six conditions, with a malformed reply first; a stopped run goes on.
  5. *Pilot.* 72 contracts on three made-up nodes reached every path counted on. No false statement was reached
     where the decisions were told (0 of 219): put to the author with the registration.

  *Found while doing this:* entry 04 said that 34 of the 44 defects outside the date routine need an answer that
  no check is shown. It is 23. Corrected there, in design D9 and in AGENTS.md.
- [x] 8.6 The author approves the registration. Verify: committed, and entry 04 names it.
  *Approved 26 December 2026 ("Approve and run"), with the pilot's gap put in the question: no false statement was
  reached where the decisions were told.*
- [x] 8.7 Ask, judge and report. Verify: the estimate is checked within the first tenth.
  *Done 26 December 2026, under `75c3abe`.* 504 contracts in 29 minutes (32 estimated; checked at 27 of 504), 19
  repaired, none refused or malformed, the weekly window at 7% throughout. Every caught and false figure of the
  report was computed again from the records by separate code, and agrees.
  *T1:* 42 of 106 defects against 1, for either model: 15 points more. *T2:* told 87 (62%), shown answers 67.3 and
  66.7, both 106. *T3:* none false where told; 5.3% and 5.6% where shown answers and not told.
- [x] 8.8 Entry 04 holds both runs, reviewed again where it changed. Verify: `scripts/check-notebook.py`.
  *Done 26 December 2026.* A read-only reviewer recomputed every main figure, judged 60 records again and ran 894
  told statements on fresh cases: no figure changed. *The entry's explanation was wrong again and was rewritten:*
  42 is not near the language's limit (a line from the decisions reaches a fifth function, 62 defects); "no told
  statement was false" holds up to the year 10000 and was partly built in; beliefs by condition, what no condition
  catches and several registered limits were missing. *Five tables had no rows on the web page*, since pandoc
  flattens one level: mended, and the build now fails on a table with a header and no rows.
  **For the author:** no registered result changed; how the language's share is read did.

## 7. Close

- [x] 7.1 Conformance and adversarial subagents check the change against its specs. Verify:
  findings recorded; any that would change a result or a claim goes to the author.
  *Done 26 December 2026.* *Conformance:* the run followed its registration, and S1 to S4 recomputed from the records agree. *One wrong side figure:* `authoring_report.without` keeps the dropped nodes' cases in the strict count, so each is one too low for "secondary, without the pilot's tools". The report and its code are left as registered; the entry gives the corrected figures. Registered figures and limits missing from the entry were added, overstated sentences mended, and a test added that holds the entry's data to the report.
  *Adversarial:* no fault in the harness that moves a registered figure (328 records judged again, none differing). *The entry's explanation was wrong and was rewritten:* the ceiling is what entry 03's statements reach and not the language's limit (`date >= '1970-01-01'` catches 47); the withheld date format explains the count and little of the mean; 34 of the 44 other defects lie in how an answer is read, which no check is shown; 73 of 295 statements could not be false. Found while following this up: the graph's own `len(date) == 10` catches 37 of 106. Tests that pinned too little were mended.
  *Corrected later that day:* 23 of the 44, not 34. The count had taken whole nodes, and so ten defects in how `ParseMessage` reads the customer's own message, and one that the output shows.
  **For the author:** no registered result changed; the reading of S2 did.
- [x] 7.2 `make build` and `make spec-check` green; archive with the author's go, checking
  `contract-authoring`'s Purpose against what was built. Verify: `openspec validate --archived`
  passes.
  *Done 26 December 2026, with the author's go ("Close and archive"). The Purpose was read against what was built, and holds; the follow-up's condition was added to it.*
