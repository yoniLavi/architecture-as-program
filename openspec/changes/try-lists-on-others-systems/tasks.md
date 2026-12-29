## 0. Approval

- [x] 0.1 The author approves the proposal and answers the design's open questions. Verify: the answers are recorded in `design.md`, and `openspec validate try-lists-on-others-systems --strict` passes.

## 1. Rules before code

- [x] 1.1 Search for work that asks which steps of a workflow decide what is sent. Verify: a section in `docs/PRIOR-ART.md` with what was read and how far.
- [x] 1.2 Complete D3's table from the 30 workflows already seen. Verify: each kind of step and expression in them has a row or a refusal.

## 2. The translator

- [x] 2.1 Build it in `poc/others/`. Verify: a test for each row, on small workflows that we write; the validator accepts every graph it gives.
- [x] 2.2 Run it on the 30. Verify: how many were refused and why is reported, and no step is dropped in silence.
  *Done 29 December 2026. 25 of the 30 are translated, and the validator accepts their graphs. Four are refused for a loop, and one for two streams that may both arrive. Four of the lists were read against their workflows step by step. That found a tool that only wraps a store counted as a destination, and a model's memory counted as one; both are mended and in `rules.md`. A test found `.length` read as a field.*
- [x] 2.3 Generated bodies on translated graphs. Verify: unlisted steps change nothing that is sent, listed ones do, and a fault planted in the checker is found.
  - `poc/others/bodies.py`, `tests/test_others_bodies.py`, and workflows made by chance in `tests/others_random.py`. On the 25 seen workflows that translate, no unlisted step changed anything. Three faults planted in the checker are each found.
  - **A fault in the translator was found by it, and mended.** A text with a true-or-false value in it became a contract line that no body can meet, so the checker took the text as settled. Such a text is now open (`rules.md`). No figure of the 30 moved.
  - A step that names an earlier one waits for ever if the way went elsewhere. Our runtime reports that once all else has run. The tests take it as an ordinary end.

## 3. The registration

- [x] 3.1 The sampler and the measurement. Verify: the 30 cannot be drawn; the same seed gives the same sample; the figures come from committed records alone.
  - `poc/others/measure.py`, `sample.py`, `report.py`, `registration.py`, `tests/test_others_sample.py`. No request was made to the library for it.
  - The main figure counts each workflow once, however many destinations it has, since the workflow is what is drawn (D5). The plain median over destinations stands beside it. A test showed that the belief had counted each destination.
- [ ] 3.2 The five steps of AGENTS.md before a registration. Verify: each is recorded here, with a case for each outcome that comes out the other way.
- [ ] 3.3 Open notebook entry 09. **The author approves the registration.** Verify: the approval is committed before the sample is fetched.

## 4. The run

- [ ] 4.1 Fetch, translate and measure. Verify: progress is shown, and nothing that D8 forbids is committed.
- [ ] 4.2 The second reader's 12 graphs, and the recount (D7). Verify: every difference is explained and recorded.

## 5. Close

- [ ] 5.1 Entry 09, reviewed by two read-only subagents, and closed with the author's go. Verify: findings are recorded here.
- [ ] 5.2 Take the result into the plan for Paper 5, `AGENTS.md` and `docs/ROADMAP.md`. Verify: the 47% is nowhere given without the figure for others' systems.
- [ ] 5.3 Two read-only subagents check the change; then `make build` and `make spec-check`, and archive with the author's go. Verify: both pass before and after.
