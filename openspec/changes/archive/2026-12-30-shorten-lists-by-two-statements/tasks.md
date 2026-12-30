## 0. Approval

- [x] 0.1 The author approves the proposal and answers the design's open questions. Verify: the approval and its words are recorded here.
  - On 30 December 2026, by the questions tool. Asked "Do you approve the first stage?", the author chose "Yes, and build it straight after", described as: "The same, but without a stop for your decision before the language, checker and runtime are changed. Impact: faster, but if the gain shrinks when checked, as it did last time, we have built something of little use."
  - A model's answer counts like any other service's: "Yes, reported apart". Our own graphs are changed: "Yes, where they are true".
  - Not covered: a registration, a fresh sample, a paid API, and closing the entry or archiving, which come to the author.

## 1. The worth, before anything is built

- [x] 1.1 The conditions under which a kind of step uses only what its settings name, each with its source in n8n's code. Verify: every kind that entry 10 read has a condition or a reason.
  - `poc/others/moves.py`, which names the file of n8n's code for each condition of its own; those of the promises are in `promises.py`. A kind that was not read says nothing, nor does a step with a tool, a memory or a parser, which were not tried.
- [x] 1.2 The trial: the fields that no setting names are changed, and nothing given or sent may change but what is handed on. Verify: the empty Google sheet is caught; a condition made wrong on purpose fails; no network.
  - `poc/others/trial_moves.py` on cases of ours: no step uses more than is said. 80 cases by version fail to run and 13 differ by themselves, and nothing is said of either. Six conditions made wrong on purpose are each seen, and a harmless change is not.
  - With `--sample`, every set of settings of the 118 workflows of which something is said, with values of ours for all that is worked out: none uses more, and none that is said to give the answer gives another thing. Some fail to run on our values (96 by step and answer), and show nothing. The record holds counts alone.
- [x] 1.3 Both statements in the translator, and the checker's two questions in a copy used by the measurement alone. Verify: without them entry 10's record comes out the same; each has a case where it takes a step off a list and one where it must not.
  - The measurement stops unless entry 10's lists come out to the step.
- [x] 1.4 Measure what D7 lists. Verify: progress is shown; the record holds figures alone; made-up bodies in unlisted steps change nothing that is sent.
  - `poc/others/records/moves.json`. Exploratory: these workflows had been seen. Both statements with the promises: a shorter list in 43 of 118 workflows, the median 73% to 68%, the mean 69% to 65%, entries on lists 4,541 to 4,232.
  - What a step uses alone, with the promises: 25 workflows, 69%; without them 3 and 72%. What was answered alone, with the promises: 40, 69%. Without them it can be said of nothing, since it needs the promise of one result. Both but for a model's answer: 33, 69%.
  - What a step uses can be said of 872 of 1,952 steps. Of 218 it can be said that they give what was answered, in 60 workflows, and 83 of them are model steps of one workflow. That is about four statements for each entry that they take off a list beyond the promises (1,090 for 257).
  - Made-up bodies, 744 runs, of which 475 send something to the destination and 28 are stopped: 0 changed what was sent with both held, 8 with `uses` not held, 60 with answers not held. So the runtime has to hold them. The trial sees 308 of 588 lists made one step too short on purpose, so it is no proof; and it tries whether the lists follow from the statements, not whether the statements are true of n8n.
- [x] 1.5 Two read-only subagents, one counting again with separate code. Verify: every finding is recorded here with what was done.
  - The first figures were 46 workflows, 67% and 4,137. They were too good. Lists came out the same by separate code but for the two faults marked (*).
  - **A web request with no format set hands on all that came in when the answer is a file.** Mended; 107 steps can no longer be said to use only what they name. The trial had never answered with a file.
  - **A step was said to give the answer where it asks more than once** (Gmail with a sender's name, a picture on LinkedIn) or puts a setting beside it (Google Docs). Mended, 7 steps. The trial had answered with a value that was also a setting, and now never does.
  - (*) **The mend for error triggers did not see the service that an answering step reads.** Mended in `after.py`; one entry. Entry 09's and 10's figures do not move.
  - (*) **"But for a model's answer" also dropped entry 10's promises of model steps**, by a name used twice. Mended: it had been too long.
  - **The trial with made-up bodies stopped at the first wrong answer and showed little after it.** The body now makes its own calls and hands on the right answer: 28 stopped runs where there were 227. It could not see the question about who wrote to a service left out, which now has a test of its own. Its counts depended on the order of a set, which is sorted now.
  - 15 of 25 planted faults passed the tests. Twelve were planted again after new tests, and all are caught, with a harmless control that passes. A test also holds the trials' records to the conditions in `moves.py`; those that come from entry 10's mends are held by its tests.
  - Found on the way: the trial's process ended before all it had written was read.
  - Left as it is: n8n's helpers for some models ask again by themselves after a failure. The question is the same one.
- [x] 1.6 The author is told the figures, with whether they meet the yardstick of D8. Verify: recorded here.
  - They do not: 43 workflows where half would be 59, and 68% where the yardstick was 65%. The rough figures (66 and 62%) did not survive the trial. Told on 30 December 2026, first with the figures that were too good and then with these.

## 2. Building it

- [x] 2.1 The requirements for the language and the runtime are in this change. Verify: `openspec validate --strict`.
  - Three things the design had left open are D10, and are in the requirements: the key is `given`; `asked` is a list of its own for the calls that only ask; a node may not need, or have to keep, what its code is not given.
- [x] 2.2 The rule in Lean, with both cases. Verify: `make proof-of-rule`; a wrong case does not go through.
  - Three statements added: `WithoutWhatIsUsed`, `AsideClosed`, `WithoutWhoWrote`. Taking any of the three new questions out of the rule makes the proof fail. It is a model of the rule, and not of the checker.
- [x] 2.3 The language, the checker and the runtime on both tiers. Verify: each attack of D9 is refused or changes nothing; without the statements every list is as before.
  - `tests/test_two_statements.py`. At first, 17 faults were planted in the checker, the validator and the runtime, with a harmless control. Two were not seen at first (a question made of the node's own output, in a circle; the first of two answers), and each got a test. All 17 are caught now, and the control passes.
  - Without the statements, every list of our graphs is what the committed checker gives.
  - Two read-only reviews before the commit. **Three ways to a list that was too short**, each run both ways before it was mended: a node that writes to what it reads picks the order; a bind on the node that runs a graph tells its code the value (this one is older than the change); a path into a value that gets its `Untrusted` mark on the way was followed to a field called `value`. A fourth, suspected and older, is closed too: the order of a node's calls to two services.
  - **Right bodies that were stopped**: any contract line on the calls of a node that fetches a page stopped it, since its answer could not be read back from the log. New with this change, and mended.
  - A default beside a promise about an answer was accepted and could not be used. It is refused now.
  - `tests/test_two_statements_review.py` has a test for each, and for the faults that the reviewers planted and no test saw. Planted again, all that were tried are seen but one, which a second check behind it also stops.
  - Known and left, on the host tier only, where a list holds by discipline: a body may alter in place a list that another node was given too; it may pass a handle the argument `within`, which no contract sees, so that its own call is refused; and what a handle keeps of earlier calls can be read by another node that holds it.
- [x] 2.4 Our own graphs state what is true of them. Verify: the change is accepted with a reason; the lists before and after are recorded.
  - `given` on six nodes; `FetchContext` states its one read and hands on the answer. `ModerateContent` uses only the question, and cannot say so: it has to keep a line on the whole query, and its graph has no remaining types.
  - Nodes to read, before and after: what reaches the customer 7 and 6 of 13 (5 and 4 of 9 in its own graph); the audit log 13 and 12 of 13; the web 3 and 2 of 13. The other five lists are as before. No list rests on a model's answer.
  - The node that leaves the first two lists is `FetchContext`. Either statement alone would do it: the code that writes the answer is not given what was found. As it ships, no list rests on an answer: all of the gain here comes from `given`.

## 3. Close

- [x] 3.1 Entry 11, reviewed, and closed with the author's go. Verify: findings are recorded here.
- [x] 3.2 `AGENTS.md`, `docs/ROADMAP.md`, `docs/PRIOR-ART.md`, and the notes for Paper 5's plan. Verify: a supposed figure is nowhere given as a result.
- [x] 3.3 Two read-only subagents check the change; then `make build` and `make spec-check`, and archive with the author's go. Verify: both pass before and after.
  - Two reviews, of the change as committed and of the draft entry. Each count was worked out again before it was used.
  - **The headline was of more than was built.** 118 of the 218 answers are receipts for something that a service was told to do, and our language has no grant for such services. With what it can say: 69% and 37 workflows, and not 68% and 43. A row for it was added, and it equals the reviewer's own count. The entry leads with it.
  - The built checker, given both statements in all 118 workflows and one word more for a receipt, lists what the measurement lists, to the step.
  - **A page that one node posts and another fetches left the first off the list.** Mended. Our lists and the measured ones do not move.
  - **A graph was accepted that no code can satisfy**: the form of the output went by a field that the code is not given. It is refused now.
  - Entry: the "367 cases" were rows, and are 256 cases; the 950 were steps and not tries; one workflow gives 83 of the entries; the made-up bodies were held by a stand-in; what we stated is not what is needed.
  - The measurement's record now holds a mark of the conditions, as the trials' do.
  - 65,766 runs of made-up graphs with every unlisted node altered, by the reviewer: 0 sent the destination something else. Its trial is weak on stores, services and the order of calls.
  - Left: with an answer stated, another node that fetches from the site is listed, and without it is not. That errs on the safe side. A store that holds nothing at a key stops a node that promises to hand on what it answered.
  - The author's go, by the questions tool on 30 December 2026: "Lead with 69% and 37" for the headline, and "Close and archive".
  - For Paper 5's plan: the notes are the paragraph of this date in `docs/ROADMAP.md`.
