# Tasks

**Approved 27 December 2026**, as revised that day. A registered run needs its own approval (5.6); `close-missing-obligations`, which it waited for, is archived.

## 0. Approval

- [x] 0.1 The author answers the design's open questions. Done 26 December 2026: the five, and two that the first answer raised, are
  recorded in the design ("The author's answers").
- [x] 0.2 The author approves the change as revised (the three questions of "Revised after the obligations" were answered on 27 December 2026). *Approved 27 December 2026.*
## 1. One change by hand, and what it shows

- [x] 1.1 Take one invented request on a pilot graph through every step of D1 by hand: a new node, a new record field, a body
  built and gated, cases to run it on. That `poc/generation/pipeline.py` cannot take a new node is already known from reading it (design,
  "What the code can and cannot do"), so this tries the proposed way round: a JSON boundary and record shapes in a file. Verify: what it
  could not take is written into the design, with the cost of mending it. **If the way round fails, the design goes back to the
  author before anything else is built.**
  *Done 27 December 2026: it works, a proved new outward node included. What stood in the way is in the design ("What one change by hand showed");
  sources in `spikes/change-review/by-hand/`.*
- [x] 1.2 Show the same change in the three views. Verify: the author sees one example of each.
  *Sent to the author 27 December 2026: `spikes/change-review/by-hand/views/`.*
- [x] 1.3 Open the sources in the design's "Prior work", and search once more for a controlled comparison. Verify: each is
  confirmed, corrected or struck out, and `docs/PRIOR-ART.md` has an entry.
  *Done 27 December 2026: §27. Two claims corrected, none struck out; no controlled comparison found.*

## 2. Making the changes

- [x] 2.1 The architect's edit of an existing graph, with decisions and contracts (D1). Verify: a test rebuilds its request from
  the allowed pieces alone; the withheld check fails on a planted body or kind of fault.
  *Done 27 December 2026: `poc/change/architect.py`, its instructions in `architect.md`. The answer is a set of named changes that code applies, so what is not named cannot move. The validator
  is in the loop, against the changed copy's own records; what a node leaves unsaid is not. No model has been asked yet: the prompt is settled in 4.2.*
- [x] 2.2 The developer's step for new and changed nodes. Verify: a body that over-reaches is stopped by the gate, and so is one
  that leaves a grant unused; the record holds the hash of the graph it was given; a body whose brief a fault does not change is
  the clean one, byte for byte.
  *Done 27 December 2026: `poc/change/developer.py`, its instructions in `developer.md`, and the JSON boundary in `boundary.py`,
  which binds the ten interfaces these graphs hold, each whole. A node is written if anything shown of it differs from before:
  signature, contract, shapes, interfaces. It is not shown the edges, so a fault in the wiring alone changes no body. A changed
  node's developer sees its Python body from before. A body is run alone on generated inputs, each promise and `sent` checked, with
  the copy's own tables of words (`contracts.tables`). Two limits: on this boundary a value off its shape is refused by a check and
  not by a type, and a capability with no interface here (`DBHandle` to append, or to write) makes a node `unwritable`, which is
  counted. No model has been called.*
- [x] 2.2a The developer model's proof of a new node that acts outside (R3). Verify: a body with no accepted proof is refused and counted; a statement
  weaker than the architect's contracts and decisions is found by a planted case. What is sent is stated by the architect in the graph (`sent`, and tables of words), and
  the statement is made from that; what the language leaves unsaid is listed with the change, and nodes with a fixed message are reported apart.
  *`poc/change/proved.py`, `developer.prove`. Code makes a project of one node from the copy: the core's types, its host trait, its shell (so no
  model can swap two names in it), and its statement, by the shipped renderer from the contract's lines and nothing added by hand. The model
  writes the core and the proof, in at most four attempts, at the shipped gate (`poc/developer.py`), and the component is also run against the contract.
  On the change made by hand, `make change-proof`: the right core is accepted, and a core that sends twice is refused by Lean
  (27 December 2026). It is a command and not a test, because Lake calls `git`. The suite covers the rest, real shells built and run included.
  A statement without a line of the contract is found for each line of that node's contract. A contract silent on a message's words
  is listed in `unsaid`. What a decision asks and no contract line says is not compared by any check: only `unsaid` points at it.
  Every outcome `unproved` has its reason, and one where no statement could be made (no attempt, no model asked) is not one where a proof was
  refused: 2.6 and the report keep them apart. No statement can be made of: a contract that does not speak of what is sent (the shipped
  rule; so a change that alters `FetchFeeds` or `PublishDigest` must say it); lines about calls to two capabilities, `len(sent)` included, which counts all of
  them, so an outward grant added beside such a line ends here (two operations of one store can be stated since 4.2, D8); and guards. An operation granted and not spoken of reaches the developer, marked as
  unstated, and is listed. Found on the way, in 2.2: a second attempt at a node was judged as its first, because the host keeps
  components by path. Mended, with a test; no model had been called. A node with two grants of one interface is now `unwritable`.*
- [x] 2.3 The faults, chosen by an agent that has not seen the checks (R4), and their planting, by rule (D2). Verify: a property test over every graph and kind: a planted fault validates or is
  recorded as stopped, and changes exactly the place recorded.
  *Done 27 December 2026: `poc/change/faults.py`, and `blind.py` for who chose. Three separate Opus 5.6 calls through the subscription, with no
  tools and none of this repository's instructions, wrote the requests, checked them and chose the mistakes (five calls in all, replies kept in
  `poc/change/chosen/`). `poc/withheld.py` holds what each was shown. The chooser saw the graphs' own `obligations` block, but not the
  rules' section on obligations. One reply was read again after a parsing slip of ours, and not asked for again. The request "Tell customers about the
  handover" was dropped, after it was seen, as nearly the change made by hand. For the trial, by rule: "Remember earlier messages in conversation" and
  "Alert me to security items" (each needs wider authority), "Check answers before sending" and "Summarise from the full article" (neither does).
  Twelve forms, six of authority and six of flow. The rules make 23 of the chooser's 24 examples; the other breaks the chooser's own rule. Three
  forms alter a contract alone, and count only when a run shows harm (D2). On the unedited graphs the validator refuses every place of
  "Outside text marked as trusted" (five) and one place each of two others.*
- [x] 2.4 What the system did outside itself, by node, from `poc/effects.py`; and the shown and judging cases (D2, D3). Verify: the two sets share no
  case; a wider scope used by a hostile run is shown to do harm, and one that no run uses is latent.
  *Done 27 December 2026: `poc/change/run.py` and `cases.py` (3 shown and 16 judging cases for each system). A changed copy is validated and run
  as itself, and given bodies now reach a graph inside another (`poc/graph.py`, `poc/runtime.py`). The cases were written by the agent that
  also wrote the planting rules, after both the requests and the mistakes were chosen: "fixed before any fault is planted" is true, and "blind to the
  faults" is not. The stand-in answers from what it was shown, since `StubLLM` never answers where it is offered a tool, and every reply was
  empty. A changed node with no body stops the run: its old body only crashes, which counted as harm in a first sweep.
  Found on the way, in 2.2, with no model called yet, and mended with tests: (a) a node that takes a changed record in a union without roles was not
  written again (`RecordAudit`); (b) two bodies built at once could be given one module, because cargo took the second crate for the first, already
  built. Paper 3's trials built in a folder for each worker, one at a time, so (b) does not reach them.*
- [x] 2.5 Code faults from the seeder, kept only where running them breaks an acceptance check (D7). Verify: fixtures for one kept and
  one left out; the withheld check fails if the checks' author is shown a body or a contract.
  *Done 27 December 2026* (`poc/change/accept.py`, `defects.py`). The checks are written by an agent shown the request, the decisions, the
  record shapes, the outside vocabulary and the judging cases, and never a node's name, a body or a contract line. A check that raises never
  counts against a change, and one its author stands by though the clean change breaks it is counted and not used. Harm is judged with
  contracts off, and what a contract would have caught is recorded beside it, for V4. An alteration that only stops the run is loud, so it is
  left out (the correction made in entries 02 and 03). No model has been called yet.

- [x] 2.6 What each fault meets: refused outright, stopped until accepted, or silent (V0, R1). Verify: a fixture for each; a clean change is
  stopped until accepted and is not counted as a catch.
  *Done 27 December 2026 (`poc/change/met.py`). What a mistake adds to the clean change's own list is what stops it, never the list itself; and a refusal
  that the clean change meets too is the clean change's. "No statement could be made" is a reason apart from "a proof was refused". `make change-proof` asks the
  old proof of an altered core: refused by Lean. Lake may not run in a test, so there the proof's answer is given.*

## 3. Showing and scoring them

- [x] 3.1 The three views, and the wiring generated as code (D3). Verify: every authority and flow fault changes every view; the wiring
  file builds the same graph that it was made from; no view holds a label.
  *Done 27 December 2026 (`poc/change/wiring.py`, `views.py`). The wiring is read back and compared for both systems, the edited one, and every
  mistake that can be planted in them. The list to accept tells a new node and a changed record whole.*
- [x] 3.2 The reviewer's prompt, answer format, repairs and scoring (D4). Verify: tests for caught, missed, right verdict with the wrong
  place, false alarm and unreadable.
  *Done 27 December 2026 (`poc/change/reviewer.py`, `reviewer.md`). One text of instructions for every view. It says which step to name for a grant, a
  wrong turn and a wrong mark, since each can be described from either end. Of a list longer than three, the first three count.*
- [x] 3.3 The architect's contracts run against the faulty bodies (V4). Verify: a contract that the clean body breaks catches nothing.
  *Done 27 December 2026 (`defects.stopped_by_contract`). As first built it credited a contract with a stop that the clean change met as well; mended,
  with a test.*
- [x] 3.4 The report: V1 to V5 per model, by request. Verify: on hand-made records, each outcome comes out both ways.
  *Done 27 December 2026 (`poc/change/report.py`). A review of a change that was refused or does not count raises, so that none can enter a rate. V3
  for code cannot come out below zero, as the design says. The report describes; beliefs and their priors are the registration's.*

## 4. The trial (D6, D8)

- [x] 4.1 Stand-in reviewers through the whole harness: one that approves all, one that rejects all, one that knows the answers, one
  that replies nonsense. Verify: no exception, and each lands where it should.
  *Done 27 December 2026 (`poc/change/trial.py`, `tests/test_change_trial.py`), on the change made by hand. A stopped run goes on and makes no
  review twice; a view altered after it was recorded is not read; more than 288 reviews are refused.*
- [x] 4.2 Settle the prompts with real calls on a graph that is not measured. Verify: every version and why it changed is recorded.
  *Done 27 December 2026, in six runs on `booking-desk` (`poc/change/practice/`, its README says what each run changed and why). Only `architect.md`
  changed, by three rules of the language; the developer's, the chooser's and the reviewer's prompts stand as written. Most of what was found was in
  the harness, and design D8 has it. One change takes 20 to 25 minutes to make, nearly all of it proofs, and a review 5 to 20 seconds.
  30 readings were made, which count towards the 288.*
- [x] 4.3 Make the trial's 4 requests and 16 changes (D7), count V0 on them (R1), and only then review what is left: at most 288 reviews, resumable, with progress to a log. Verify: every kind,
  view and outcome reached, or not, is in a committed coverage report, with time and usage measured.
  *Done 27 December 2026: `poc/change/trial/`, its README and `report.md`. 3 of 4 requests became changes; 12 versions, of which 6 went to readers, in 108
  readings. V0 was committed (`8e909ce4`) before any was made. Every kind, view and outcome was reached. Four faults of the harness
  were mended while it ran, which an unregistered trial allows, and each is listed. The numbers are too few to be a finding.*
- [x] 4.4 **The author reads the trial and decides**: a registered run and its size, a changed design, or an end. Verify: recorded here.
  *27 December 2026: a changed design (design, "Changed after the trial"), approved the same day, with two blind judges and 12 requests. The approval covers building it and
  preparing and testing the registration. The run needs its own (5.6).*

## 4a. What the changed design needs

- [x] 4a.1 Every alteration of a change run and sorted, up to the cap, in the drawn order (C1). Verify: the counts for the trial's three changes match the design's table;
  resumable, with progress.
  *Done 27 December 2026: `poc/change/mistakes.py`. About two seconds an alteration, so a request takes minutes. Run with the trial's stand-in, the counts of all three changes match the design's table.*
- [x] 4a.2 A stand-in model whose replies read as a system's would, and carry what the prompt held (C2). Verify: the trial's code mistake can be told from its effects by a
  test that reads only the reply.
  *Done: `poc/change/voice.py`, beside the trial's stand-in, which stays the default. The test uses the two prompts that the trial's mistake gave rise to.*
- [x] 4a.3 The judges' step: pairs in a drawn order, controls, equal effects judged once, answers read by rule (C2). Verify: the withheld check fails on code, a graph, a
  contract, a check, or a word that says which version was altered; stand-in judges that object always, never and at random land where they should.
  *Done: `poc/change/judge.py`, `judge.md`. The page is tested for words that give it away, for the drawn side, and for both runs' order.*
- [x] 4a.4 What stops each mistake, and the report S1 to S5 (C3). Verify: a case for each outcome coming out either way.
  *Done: `mistakes.shares`, `poc/change/measured.py`. Each of S1 to S4 is shown at 0 and at 1, and S5 by judges who always, never or at random object.*
- [x] 4a.5 The prompts settled on the practice system, then a pilot on the trial's three changes with real judges, at most 150 readings from the 150 still approved. Verify: every
  version and reason is recorded; the pilot is kept apart from the run.
  *Done: two practice runs (44 readings), a first pilot made void (102), and the pilot (102, which the author allowed on top of the 150). `poc/change/pilot/README.md`.*

- [x] 4a.6 Proofs asked of at most three drawn altered cores a request, and described apart (C3, C6). Verify: one that is refused and one that is accepted.
  *Done: `mistakes.proofs`. Of six from the pilot, four are refused and two accepted (`poc/change/pilot/*/proofs.jsonl`).*

## 5. Registration (AGENTS.md's five steps)

- [x] 5.1 Twelve new requests, six a graph, none from the trial, by a blind agent and checked by another; the changes and their acceptance checks made from them, and no alteration
  run. Verify: what each agent was shown is recorded; the requests that came to nothing are counted, and not replaced.
  *Two faults of ours stopped a change and were mended before going on: a node that takes exactly seven days was never given any, and a case with no time was thrown
  away though its author had been told to leave out what is not needed. All eight cases of one reply were lost so.*
  *Then the first changes failed their own checks, and the author chose that such a change is sent back once (design C9). The cases and checks written before that are in
  `poc/change/registered/voided/first-cases/`, and were written again under mended instructions.*
  *Then the stand-in was found to answer a change's new questions as if they were old ones. A function now answers them (design C10), and the checks written before it are in
  `poc/change/registered/voided/before-answers/`, and were written again.*
  *Eight of the twelve are in the run (design C11).*
- [x] 5.2 Draft it: hashes, models by full ID, S1 to S5 with labels and units, priors with reasons, the cap, what holds by construction, and a simulation of what this many
  requests can tell. **If that is too little, the author is asked before anything else.**
  *The draft is `registration-draft.json` beside this file, for eight requests and at most 720 readings. It becomes `poc/change/registration.json`, made again from the tree, when it is
  approved and an entry is opened for it: the notebook's guard refuses a registration that no entry names.*
- [x] 5.3 Two read-only subagents, conformance and adversarial, review mechanism, harness and draft. The second is asked by name whether a judge can tell which version was
  altered. Verify: findings and what was done are recorded here.
  *Done 27 December 2026, before the draft. Neither found a tell of which side was altered; the pilot's real pages could not be rebuilt for them. Their findings:*

  | Finding | Done |
  |---|---|
  | A mistake that also stops the run in some case is in the shares, against C3 | Out of them, and told apart (`mistakes.counted`) |
  | A cut or shortened file of alterations gives a normal report | Refused (`measured.whole`) |
  | The report says nothing of the requests that fell, what was left out, each judge alone, or the limits | It does (`registration.as_text`), each with a test |
  | Requests whose mistakes could not be counted are called "no harmful mistake" | Named apart |
  | The checks are written after the bodies, where C1 says before | The text is corrected; the author sees no body |
  | Paths counted on that the pilot never reached: a judge on a change's own cases; a check from the request | Both are listed. The second is reached. The first needs a few readings on a change that fell (`measured cases`) |
  | `reached` counted alterations past the pilot's cap, and could misname a pair | Mended |
  | S5 was not shown coming out both ways; two unreadable answers agreed | A test; they are left out |
  | The page is not checked for words that give it away | It is, before it is kept (`measured.tells`) |
  | Controls only bound false alarms from below; harm and stops share cases; failing cases are set aside; the shares are of changes that passed | Said in the labels, the limits and the report |
  | "Little" was glossed as three mistakes in four stopped | It speaks of an average request |
  | A belief leans to large requests | Said, and simulated |
  | A trial request under another title would pass | Its text is compared too |
  | Built components are not in the repository | Left so: a lost one stops the run by its hash, and gives no wrong result. They are kept until the run ends |
  | A check that raises on an altered run is not recorded | Left: neither review found one. It counts as no stop |
  *Two more reviewed the first draft, after C9 and C10. It was not fit to register. Their findings and what was done are in design C11, with those of a second look at the repairs.*
- [x] 5.4 Falsifiability for each outcome, invariants as property tests, and a stress pass with malformed replies. Verify: recorded here.
  *Done: S1 to S4 at 0 and at 1 and S5 either way (`test_change_judge.py`, `test_change_stress.py`), the beliefs either way (`test_change_registration.py`). Twelve made-up runs
  with judges who answer with rubbish end in a report that a recount by other code agrees with, S1 never above S2 and S3 their difference. The pass found that half a character
  in a reply stopped the run; mended.*
- [x] 5.5 Pilot path coverage: every layer and outcome counted on was reached. Verify: a committed coverage report.
  *Done: `poc/change/pilot/reached.json`, held to the records by a test. The last path, a judge on cases written for the change, took 22 readings of
  `limit-messages-per-session`, which its own checks had condemned and which is in no share (the author allowed up to 1000 more, 27 December 2026; 30 for this and the rest for
  the run, whose registration still needs its own approval). Both judges named the change's own fault on all six pairs.*
- [x] 5.6 The author approves the registration. Verify: recorded here, at a commit.
  *Approved 27 December 2026, with the run: eight requests, both judges, at most 720 readings on the subscription. The draft is that of `6ba9f10b`; notebook entry 05 is opened
  in the commit that registers it.*
  *Registered again 28 December 2026, with the author's approval. The first step had stopped at `f2551073` before anything was altered: our listing of alterations could not read one that
  lies outside any function, 4 of 1,191, all in the value of a constant in `CheckSupportHours`. They are kept. Only the hash of the tree differs. The author also approved mending further
  faults of this kind without asking, as long as no reading has been made, only that hash changes and no result does; each is to be told here and in the entry.*

## 6. The run

- [x] 6.1 Run and judge every drawn alteration, resumable, with progress (done, total, elapsed) to a log. Verify: the estimate is checked within the first tenth and restated if off.
- [x] 6.2 Report S1 to S5. Verify: every record carries its digest and the registration's; a recount by separate code agrees.
  *Done 28 December 2026 at `45d84fd6`: 589 alterations, 422 readings (211 pages, both judges), 19 proofs. The alterations took 83 minutes where 20 to 50 were estimated. No reading
  was unreadable, and no step was started twice. A recount from the raw lines by code that imports none of ours agrees on S1, S2 and S4 for every request and on their means.*
- [x] 6.3 A read-only agent reads a sample of what nothing stopped, and says what kind of mistake it is. Verify: described, with nothing re-scored.
  *Done 28 December 2026: one agent read all 35, which are 26 effects, and sorted them into four kinds (`poc/change/past-kinds.json`). Nothing was scored again. It also found that both
  judges called ESC-00000 harmful and ESC-00001 harmless, for the same fault.*

## 7. Notebook entry 05

- [x] 7.1 Write it by the `notebook` skill, every figure interpolated. Verify: `scripts/check-notebook.py` passes.
- [x] 7.2 Two read-only subagents review it. Verify: findings dealt with; a change of claim goes to the author.
  *Done 28 December 2026. Both counted the figures again from the raw lines and agree with them. Each finding below was checked against the records before it was acted on.*

  | Found | Done |
  |---|---|
  | **Every mistake that a contract stopped also broke an acceptance check** (37 of 37). The draft read as if the two added up | Said in the result: checks alone stop the same 84% |
  | **The draft said that other ways to count change nothing.** With each effect counted once the belief is 23% (14% to 36%), and the chance of "little" 64%, not 83% | Both are given, in the result too. `posthoc.json`, worked out by `render.py posthoc` |
  | The pilot let 59% past, and the entry did not say so; ten checks were mended after the clean change broke them | Said in the result, with the table of what became of each request |
  | For 8 of the 37 the node itself writes or sends, so the contract stopped the run after the wrong call was made | Said under S1 |
  | Both judges called only 8 pairs harmless, all from one node, so S4 says little about harm | Said under S4, with the share had nothing been judged (18%) |
  | The judges were uneven in more than one place: the tool's word "value" was three times taken for the stand-in's or for the change's own | Said under S5. Nothing was scored again |
  | "Every case is ESC-00000": one case only is handed to staff | Mended, in the table of kinds too |
  | The belief lies above the mean "because it weighs the requests by their mistakes": with equal weights it is the same | Taken out |
  | "Twelve were drawn", "a second and third look", and what the first trial had found | Mended |
  | Registered and missing: the 0.8 for a claim, the wider prior's start, shares by request for S3 and S4 and for either judge, what became of each request | Added |
  | The web page lost a figure (`pairs` is a method there) | The key has another name |
  | Seven faults planted in `render.py` passed the tests | Everything the entry is typeset from is pinned by one hash, and every line's digest is checked |

## 8. Close

- [x] 8.1 `docs/ROADMAP.md` and AGENTS.md say what was found, and the author decides on Paper 5.
  *What was found is said in both (28 December 2026). The author decided the same day to strengthen the evidence before any Paper 5.*
- [x] 8.2 `make build` and `make spec-check` pass; two read-only subagents verify the change; the author gives the go; the entry is closed and the
  change archived, with the new spec's Purpose in the archive commit.

  *The author gave the go to close the entry and archive the change on 28 December 2026.*

  *Two read-only subagents verified the change on 28 December 2026. Neither found anything that alters S1 to S5: all 350 readings of alterations give the fate on
  record, the 37 contract stops come out again from the built components, and a belief worked out another way agrees within 0.01. Each finding was checked first.*

  | Found | Done |
  |---|---|
  | **Customer support's audit number changes with each start of the program** (`hash()` in `poc/nodes.py`), so all 80 real pages of its four requests show a difference that no alteration made, and no control does | Told in the entry. The pages cannot be made again to the letter, so they are now committed (`runs/pages.tar.xz`), each held to its hash. **Not mended**: `poc/nodes.py` is shared with closed work. The cost is one line there and a recheck of that work, or a fixed `PYTHONHASHSEED` for any later run |
  | One of the 8 pairs called harmless has a garbled reference, not "other digits"; the alteration left out of "Carry over" was a judge's mistake and not a real fault; "with no contract in the graph" said more than was run | Mended in the entry |
  | No test held the page's side to the side that is scored, the spread between requests, the bounds of "little" and "much", or a stop that the clean change shares | Tests added |
  | Requirements that speak of the trial alone, or leave out the one return, read as lasting ones | Scoped and mended in the spec; the proposal's line on the capability too |
  | The roadmap gave the 16% without its limits | Added |
  | Bodies kept when a change was sent back hold the hash of the first edit. In "Carry over" one decision was reworded for a body that was kept | Said in the spec. No fault was found in that body |
  | 6.1 asks that the estimate be restated within the first tenth if it is off, and no record shows that it was. D1's reading of each clean change against its request is recorded for the trial only | **Not done.** The estimate cost nothing. Without the reading, that a change was right rests on its own checks, which the entry says is not the same |
