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

- [x] 2.1 Write the checks, three times under each instruction for each of the eight changes, resumable, with progress (done, total, elapsed). Verify: at most 120 calls, and every reply is kept.
  *Done 28 December 2026. 51 calls: 48 writings, and three that came back. 534 checks, 276 as now and 258 as rules. Every reply is under `poc/change/rules/written/`.*
- [x] 2.2 Ask them of the recorded runs, and count P1 to P4. Verify: a recount by separate code agrees.
  *Done 28 December 2026. `poc/change/rules/stage-one.json`; 59 calls in all. A recount from the raw lines and readings by separate code gives the same four means. Of the 120 mistakes, as a mean over requests and writings, **as now lets 27.5% past on the unseen cases and as rules 26.6%: 0.9 points less**. On the first cases 18.4% and 21.3%. False alarms: 50 and 28 (first, unseen) as now, 24 and 13 as rules; the reader found the system wrong in none. Silent on every first case: 7 checks as now, 28 as rules.*
- [x] 2.3 Read the checks as rules that got by the refusal and are tied all the same. Verify: listed.
  *Done 28 December 2026. By the rule none is tied. With texts that were put together out of parts joined again, five hits are left, all `.pdf` or a phrase of the stand-in's, and none a particular item. Large numbers in them are parts of dates.*
- [x] 2.4 **The author decides whether stage 2 follows** (R4). Verify: the result, by request, and the decision are recorded here.
  *Decided 28 December 2026: "Close with entry 07 (Recommended)". Mending the two faults and asking again, and going on to stage 2, were offered and not taken. The question said that rules helped in two requests; it is three (by 17, 19 and 25 points), and hurt in two.*
  *What the author was told, and what is recorded beside the result:*
  - *By request it goes both ways. In the three where entry 05's checks were tied it is 44% as now and 29% as rules (the whole of that is in two: "Carry over" 31% to 12%, "Queue must-read papers" 25% to 0; "Check security items" 76% and 73%). In the other five it is 18% and 26%.*
  - *Three writings under one instruction differ more than the instructions do: 36%, 25% and 21% as now, 30%, 26% and 23% as rules.*
  - *A fault of ours: the added rule says that a text found only in the cases is refused. Read as written this takes in `steps` and `<item>`, which every case has, though the check for ties does not refuse them. 41 of the 258 checks as rules put such words together out of parts to be safe, against none of 276.*
  - *In "Weekly look back" three writings of six look for the digest among replies and not among notices. The author is told of both kinds and not which one the digest uses. In the two as rules, 7 and 6 checks are silent for it; 19 of 22 mistakes get past in all three. Without that request it is 26% as now and 22% as rules.*
  - *By the table of R4 this is the second row: a smaller difference, so close.*

## 3. Stage 2, if the author chooses it

*Not chosen (2.4): none of 3.1 to 3.5 was done. They stand here as what was planned.*

- 3.1 (not done) New requests, changes, first cases and unseen cases, and both sets of checks. Verify: each change does what was asked in enough unseen cases, and what became of every request is counted.
- 3.2 (not done) The simulation again, from stage 1's spread. Verify: it is in the registration.
- 3.3 (not done) The five steps of AGENTS.md before a registration, and for each outcome whether it answers the question. Verify: each is recorded here.
- 3.4 (not done) Open notebook entry 07. **The author approves the registration.** Verify: the approval is committed before the run.
- 3.5 (not done) Run, judge and recount. Verify: the recount agrees, and results are looked at by request before any headline is given.

## 4. Write up and close

- [x] 4.1 Entry 07, whether or not stage 2 is run, reviewed by two read-only subagents. Verify: findings dealt with; a change of claim goes to the author.
  *Done 28 December 2026. Two read-only subagents, one for conformance and one adversarial. Both recomputed the figures and found them right: all 534 checks asked again gave the records exactly, and so did the replay of entry 05's checks (981 alterations). Neither found a fault that moves the result, and both say that closing follows from R4. No figure in the draft was changed. What was found, each checked before it was acted on:*
  - *"Out of hours notice": the draft said a report of silence would have shown the fault. It would have shown one in the change (every night ticket has the same number), and a mended check stops one of the six mistakes. Rewritten.*
  - *A third fault of the same kind as the digest's channel: the author is not told where a ticket's number stands. Added.*
  - *"Check security items": the cause given covers four sets of six and nine mistakes of twelve. The checks of the verdicts are silent in all six. And the rise is there with no tied check, which weakens entry 06's pattern. Added.*
  - *"No check was tied" holds by construction, and the rule lets `reply exactly` by (25 checks as rules, 18 of them silent on the unseen cases). Said so.*
  - *"False alarms about half as many" is true of checks (37 and 78) and not of the cases in which they speak (298 and 280), and is mostly two requests. Both given.*
  - *The draft did not give the rise from the first cases to the unseen, which the title asks about: 9.1 points as now and 5.2 as rules, with more past on the first cases as rules. Added, as worked out afterwards.*
  - *Only 46 of the 120 mistakes tell one set from another. Added.*
  - *The sentence on the set as now in "Weekly look back" was wrong: 8 of its 10 such checks speak against the unaltered change. Mended.*
  - *That the author was told "two requests" and not three. Added to the entry.*
  - *Shares beside counts, against the notebook's rule for exploratory results: kept, since R4's rule is set on a share, and the entry says so.*
  - *Tests: nothing linked the replies and the runs to `asked/`. One change of eight is now asked again in a test (14 seconds). `past` is held to count only harmful ones, and the sorting of mistakes has a test.*
  - *R7: a check silent on every first case was to be named where a set is made. The number is reported, and each stands in `asked/`, but nothing names them as a list. Left, and said here.*
- [x] 4.2 AGENTS.md and `docs/ROADMAP.md`. Verify: they match the entry.
  *Done 28 December 2026. AGENTS.md keeps the advice to write checks as rules, by the author's choice at the close, marked as a habit that the evidence neither supports nor rules out.*
- [x] 4.3 `make build` and `make spec-check` pass, two read-only subagents verify the change, and the author gives the go. The entry is closed and the change archived.
  *Done 28 December 2026. The two reviews of 4.1 covered the change as well as the entry. The author's go: \"Close, but keep the advice\".*
