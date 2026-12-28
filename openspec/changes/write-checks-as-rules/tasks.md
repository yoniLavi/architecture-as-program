## 0. Approval

- [x] 0.1 The author approves the proposal and answers the design's five open questions. Verify: the approval and the answers are recorded here.
  *Approved by the author on 28 December 2026, all as recommended: two stages, with the author's decision between them; 10 points as the least difference worth going on for; twelve new requests, settled again from stage 1's spread; Opus 5.6 writes the checks, with at most 120 calls in stage 1, on the subscription. Stage 2 and its registration need a separate approval.*

## 1. What both stages need

- [x] 1.1 Asking checks of recorded runs, on the unseen and on the first cases. Verify: the kept checks give the recorded verdict for every alteration of both sets, and a record altered by hand is noticed.
  *Done 28 December 2026. `poc/change/replay.py`. 589 of 589 alterations on the first cases and 392 of 392 on the unseen give the recorded verdict. On the first cases the audit number that entry 05 found to differ with each start is given one fixed value on both sides; without that, two changes of customer support did not replay.*
- [x] 1.2 The rule for a tied check (R2), tried on the 91 checks that exist. Verify: its verdicts are set beside a reading of each, and every disagreement is listed.
  *Done 28 December 2026. `poc/change/rules.py`, `rules/reading.json`. The reading was made first: 31 of the 91 checks go by a first case, 3 of them in part. Entry 06's rule finds 26 of them. The new rule found all 31, and 11 more wrongly, all for the word `steps`, which is the name of a part of every case. Mended, it agrees on all 91. It was mended on these checks, so that says nothing of how it does on others.*
- [x] 1.3 The second instruction and the refusal. Verify: for one change the two prompts differ only as R1 says; a tied check is returned once and then left out.
  *Done 28 December 2026. The prompt as now, built anew, is the one of entry 05 to the byte in all eight changes. A test holds the difference between the two to the added rules.*
- [x] 1.4 The report of silence. Verify: it names `every_ticket_id_is_new` of "Out of hours notice".
  *Done 28 December 2026. It is named, on both sets of cases.*
- [x] 1.5 The second reader of false alarms, who is not told the arm. Verify: a test rebuilds the prompt from the allowed pieces.
  *Done 28 December 2026. `alarm.md`. The reader is shown the prompt as now for every check, each case once, and the checks under names that say nothing. That a check's own code may tell how it was asked for cannot be hidden.*

## 2. Stage 1, exploratory

- [ ] 2.1 Write the checks, three times under each instruction for each of the eight changes, resumable, with progress (done, total, elapsed). Verify: at most 120 calls, and every reply is kept.
- [ ] 2.2 Ask them of the recorded runs, and count P1 to P4. Verify: a recount by separate code agrees.
- [ ] 2.3 Read the checks as rules that got by the refusal and are tied all the same. Verify: listed.
- [ ] 2.4 **The author decides whether stage 2 follows** (R4). Verify: the result, by request, and the decision are recorded here.

## 3. Stage 2, if the author chooses it

- [ ] 3.1 New requests, changes, first cases and unseen cases, and both sets of checks. Verify: each change does what was asked in enough unseen cases, and what became of every request is counted.
- [ ] 3.2 The simulation again, from stage 1's spread. Verify: it is in the registration.
- [ ] 3.3 The five steps of AGENTS.md before a registration, and for each outcome whether it answers the question. Verify: each is recorded here.
- [ ] 3.4 Open notebook entry 07. **The author approves the registration.** Verify: the approval is committed before the run.
- [ ] 3.5 Run, judge and recount. Verify: the recount agrees, and results are looked at by request before any headline is given.

## 4. Write up and close

- [ ] 4.1 Entry 07, whether or not stage 2 is run, reviewed by two read-only subagents. Verify: findings dealt with; a change of claim goes to the author.
- [ ] 4.2 AGENTS.md and `docs/ROADMAP.md`. Verify: they match the entry.
- [ ] 4.3 `make build` and `make spec-check` pass, two read-only subagents verify the change, and the author gives the go. The entry is closed and the change archived.
