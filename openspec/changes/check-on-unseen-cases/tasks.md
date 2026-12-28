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
  *"Enough" was set at 4 cases after the first writing was seen, and before anything was altered. Two changes fell short: "Out of hours notice" (0) and "Queue must-read
  papers" (3). The new cases asked for a person in many good ways, and the stand-in for the model knows none of them. Told by which words the stand-in goes, the
  writer brought each out in 10. Every change now shows in 7 to 13 of its new cases.*
  *Seen on the way: two of the first checks speak against the clean change on one new case each. It is not settled whether the check or the change is wrong there.*

## 3. The run

- [x] 3.1 Run the kept alterations on the new cases, resumable, with progress (done, total, elapsed). Verify: a stopped run goes on and gives the same lines.
- [x] 3.2 T1 to T3 from the lines of both sets, each effect once and every alteration. Verify: a model-free case brings each out both ways.

## 4. Registration

- [ ] 4.1 The five steps of AGENTS.md: two read-only reviews, falsifiability, invariants, a stress pass, path coverage. No registered alteration is run on a new case before approval. Verify: each is recorded here.
- [ ] 4.2 Simulate what a run of this size can tell. Verify: the width and the chances are in the registration.
- [ ] 4.3 Open notebook entry 06. **The author approves the registration.** Verify: the approval is committed before the run.

## 5. Run and report

- [ ] 5.1 Run and judge, with the estimate restated within the first tenth if it is off. Verify: the log shows it.
- [ ] 5.2 A recount by separate code. Verify: it agrees.
- [ ] 5.3 Write entry 06, and have it reviewed by two read-only subagents. Verify: findings dealt with; a change of claim goes to the author.

## 6. Close

- [ ] 6.1 AGENTS.md and `docs/ROADMAP.md` say what was found. Verify: they match the entry.
- [ ] 6.2 `make build` and `make spec-check` pass, two read-only subagents verify the change, and the author gives the go. The entry is closed and the change archived.
