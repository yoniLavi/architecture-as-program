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
  - 15 of 25 planted faults passed the tests. Twelve were planted again after new tests, and all are caught, with a harmless control that passes. A test also holds each record to the conditions as they are.
  - Found on the way: the trial's process ended before all it had written was read.
  - Left as it is: n8n's helpers for some models ask again by themselves after a failure. The question is the same one.
- [x] 1.6 The author is told the figures, with whether they meet the yardstick of D8. Verify: recorded here.
  - They do not: 43 workflows where half would be 59, and 68% where the yardstick was 65%. The rough figures (66 and 62%) did not survive the trial. Told on 30 December 2026, first with the figures that were too good and then with these.

## 2. Building it

- [ ] 2.1 The requirements for the language and the runtime are in this change. Verify: `openspec validate --strict`.
- [ ] 2.2 The rule in Lean, with both cases. Verify: `make proof-of-rule`; a wrong case does not go through.
- [ ] 2.3 The language, the checker and the runtime on both tiers. Verify: each attack of D9 is refused or changes nothing; without the statements every list is as before.
- [ ] 2.4 Our own graphs state what is true of them. Verify: the change is accepted with a reason; the lists before and after are recorded.

## 3. Close

- [ ] 3.1 Entry 11, reviewed, and closed with the author's go. Verify: findings are recorded here.
- [ ] 3.2 `AGENTS.md`, `docs/ROADMAP.md`, `docs/PRIOR-ART.md`, and the notes for Paper 5's plan. Verify: a supposed figure is nowhere given as a result.
- [ ] 3.3 Two read-only subagents check the change; then `make build` and `make spec-check`, and archive with the author's go. Verify: both pass before and after.
