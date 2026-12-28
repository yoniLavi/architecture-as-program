## 0. Approval

- [x] 0.1 The author approves the proposal and answers the design's four open questions. Verify: the answers are written into `design.md`.
  *Approved on 28 December 2026. The run waits for its own approval (4.3).*

## 1. Mends, with no model

- [x] 1.1 Fix the hash seed of every process that runs a change (U6). Verify: a test runs a customer-support change in two processes and gets the same record.
- [x] 1.2 Keep the calls of an inner graph that stopped. Verify: a test in which the inner graph writes and then stops shows the write.
  *The mend is in `poc/runtime.py`: the trace of an inner graph was attached only when it had ended. A run that ends well is as before.*
- [x] 1.3 Entry 05's report and records are unchanged. Verify: `tests/test_change_render.py` passes as it is.

## 2. The new cases

- [x] 2.1 The writer's prompt, held by the withheld check to show no check, contract, code or first case. Verify: the build fails on each when planted.
- [x] 2.2 Write the cases, drop repeats, and count what is dropped. Verify: each clean change shows itself in enough of them, or its cases are written again once.
  *Done 28 December 2026 with ten answered calls to Sonnet 5.6, and one that failed and left nothing. 16 cases for each change, none unreadable and none a repeat.*
  *"Enough" is 4 cases in which **what the owner asked for happens**, seen from outside (`unseen.DOES`). It was at first 4 cases in which the change shows any difference, set after the first writing was seen. The adversarial review of 4.1 found that this let two changes through that hardly acted: "Check security items" had no software list in any new case, since our prompt never said that a case could hold one, and "Carry over" left something out in 2 of 13.*
  *Four changes had their cases written again, once each: "Out of hours notice" (0 cases, then 10), "Queue must-read papers" (3, then 10), "Carry over" (2, then 9) and "Check security items" (0, then 13). The writer was then told by which words the stand-in goes, and for the last how the owner's list is kept. Twelve answered calls in all. Every change now does what was asked in 5 to 13 of its new cases, which are 12 to 16 each.*
  *For "Check security items" the condition was mended after its second writing had been counted. It asked for "affected" or "not affected", which came in 3 cases. The owner asked for three answers, "can't tell" among them, so a verdict now counts wherever the case holds a list. No alteration had been run on a new case.*
  *Two of the first checks speak against the clean change on one new case each.*

## 3. The run

- [x] 3.1 Run the kept alterations on the new cases, resumable, with progress (done, total, elapsed). Verify: a stopped run goes on and gives the same lines.
- [x] 3.2 T1 to T3 from the lines of both sets, each effect once and every alteration. Verify: a model-free case brings each out both ways.

## 4. Registration

- [x] 4.1 The five steps of AGENTS.md: two read-only reviews, falsifiability, invariants, a stress pass, path coverage. No registered alteration is run on a new case before approval. Verify: each is recorded here.
  *Done 28 December 2026.*
  1. *Two read-only reviews of the draft (`3b584cda`). Neither found a fault in T1 or T3. What they found, and what was done:*
     - *The new cases of two changes hardly brought out what was asked: written again (2.2).*
     - *"The wrong call was made first" also counted what was sent after the stop, since a case goes on: only what is sent up to the first stopped input counts now, with a test of two inputs.*
     - *The report left out much that the registration promised (entry 05's share, the priors' disagreement, all that is given beside, the sums over requests): added, and tested.*
     - *T2's own path was reached once in the rehearsal, and the coverage hid it: it is now a path of its own, and the old cases are dealt both ways.*
     - *"No contract could speak of what the first cases never showed" was said to hold by construction, and does not. It was tried, for all 102, and is recorded with the coverage.*
     - *T2 is small by construction, and this was not said. Several limits were wrong or missing: which way fewer cases push, that a judge wrote the new cases, what 87% was a share of, that 137 alterations told of before release are in no share. All mended.*
     - *Pairs left out for an objection to the clean change are now counted by whether they had been told of, since losing mostly the others would lower T1.*
     - *More than 720 readings could be needed in theory (864). None is then made, and the author is asked.*
  2. *Falsifiability: `tests/test_change_second.py` has a model-free case for T1, T2 and T3 each way.*
  3. *Invariants: equal effects are one mistake, a difference in either set makes two, a made-up number makes none; a stopped run goes on to the same lines.*
  4. *Stress: all 392 were run through the harness on their old cases, and gave entry 05's lines but for the made-up number. Lines that are missing, moved, unjudged or of another component are refused.*
  5. *Coverage: `poc/change/unseen/reached.json`, checked by the harness before a run.*
- [x] 4.2 Simulate what a run of this size can tell. Verify: the width and the chances are in the registration.
- [x] 4.3 Open notebook entry 06. **The author approves the registration.** Verify: the approval is committed before the run.
  *Approved ahead by the author on 28 December 2026, before the registration was final, while travelling: "no need to check with me about this one; you have my pre-approval to start the run when it's ready". It was taken to cover this one run as agreed before: the same eight changes, at most 720 readings, on the subscription. The author has not read the registration.*

## 5. Run and report

- [x] 5.1 Run and judge, with the estimate restated within the first tenth if it is off. Verify: the log shows it.
- [x] 5.2 A recount by separate code. Verify: it agrees.
  *Done 28 December 2026: 392 alterations in four parts, 388 readings by two judges, none failed. The recount from the raw lines, by code that shares nothing with the harness, gives the same T1, T2 and T3 for each request and in all four ways of counting.*
  *Beside it, not registered: if every pair that was left out for an objection to the clean change had been harmful, T1 would be 20% and not 18%.*
- [x] 5.3 Write entry 06, and have it reviewed by two read-only subagents. Verify: findings dealt with; a change of claim goes to the author.
  *Done 28 December 2026. Two read-only reviews of the draft (`dcd13ac3`). Every figure recomputes. Each finding below was checked against the records before it was acted on:*
  1. *"The advantage did not show" was wrong. T1 reads "stopped" from the first cases. On the new cases the same checks and contracts would let 39 of the same 120 mistakes past (35%, and 18% for T1), and 60 of the 91 checks say anything there, against 90. **A change of claim, told to the author.** Now in the entry's summary and a section of its own, as not registered.*
  2. *"About the same share as entry 05" hid three requests that moved far in opposite directions. The entry now gives both by request, with the reason for each.*
  3. *The fault of "Out of hours notice" was not named, and is the same number for every night case. The judges excused it here and not in entry 05. Named, with T1 without those six mistakes (14%).*
  4. *The writer had seen what the changed system may reach. Corrected here, in the entry and in the design (U5).*
  5. *The bound for the pairs left out was the mild one (20%). The other, 26%, is given too, with Opus's judgements alone (24%, "little" at 61%).*
  6. *"Both judges objected" for the duplicate paper: Sonnet in 17 readings, Opus in 10.*
  7. *Missing: the simulation, the four that a first check speaks against, what the priors' agreement rests on. Added.*
  8. *One mistake was filed under the wrong kind and three reasons were incomplete. Mended. The web page dropped a number after "of", which the PDF did not: the key was renamed.*
  9. *"Some of the 16 cases of each change were set aside" was false for two. Mended.*
  *A second look at the corrected text, by the adversarial reviewer. It found an overcorrection:*
  10. *The entry now said that "the checks" are much weaker on other cases. All of the rise from 18% to 35% is in three requests, in which 25 of 36 checks name a first case or a link in one (counted by a rule in `unseen_posthoc.tied`). In the other five, 1 of 55 does, and nothing was lost. **The claim is narrowed to that, as seen after the run.***
  11. *"Leaving pairs out lowers T1" was wrong: it could go either way (16% to 26%). Several sentences on what the judges said were too strong. Mended.*
  12. *The spec would have repeated the fault in the next run. A requirement was added: what the same checks say on the unseen cases is given with the result, and is an outcome in a later run.*
  *Tests were added for the new figures and for beliefs worked out from other counts.*

## 6. Close

- [x] 6.1 AGENTS.md and `docs/ROADMAP.md` say what was found. Verify: they match the entry.
- [x] 6.2 `make build` and `make spec-check` pass, two read-only subagents verify the change, and the author gives the go. The entry is closed and the change archived.
  *Done 28 December 2026. The two reviews of 5.3 also checked the change's requirements, tasks and tests, and the second look checked the corrections. CI passed on `1134d3e3`. The author gave the go to close the entry and archive the change, with the requirement added after approval.*
