## 0. Approval

- [x] 0.1 The author approves the proposal and answers the design's open questions. Verify: the answers are recorded in `design.md`, and `openspec validate try-lists-on-others-systems --strict` passes.

## 1. Rules before code

- [x] 1.1 Search for work that asks which steps of a workflow decide what is sent. Verify: a section in `docs/PRIOR-ART.md` with what was read and how far.
- [x] 1.2 Complete D3's table from the 30 workflows already seen. Verify: each kind of step and expression in them has a row or a refusal.

## 2. The translator

- [x] 2.1 Build it in `poc/others/`. Verify: a test for each row, on small workflows that we write; the validator accepts every graph it gives.
- [x] 2.2 Run it on the 30. Verify: how many were refused and why is reported, and no step is dropped in silence.
  *Done 29 December 2026. 25 of the 30 are translated, and the validator accepts their graphs. Four are refused for a loop, and one for two streams that may both arrive. Four of the lists were read against their workflows step by step. That found a tool that only wraps a store counted as a destination, and a model's memory counted as one; both are mended and in `rules.md`. A test found `.length` read as a field.*
- [ ] 2.3 Generated bodies on translated graphs. Verify: unlisted steps change nothing that is sent, listed ones do, and a fault planted in the checker is found.

## 3. The registration

- [ ] 3.1 The sampler and the measurement. Verify: the 30 cannot be drawn; the same seed gives the same sample; the figures come from committed records alone.
- [ ] 3.2 The five steps of AGENTS.md before a registration. Verify: each is recorded here, with a case for each outcome that comes out the other way.
- [ ] 3.3 Open notebook entry 09. **The author approves the registration.** Verify: the approval is committed before the sample is fetched.

## 4. The run

- [ ] 4.1 Fetch, translate and measure. Verify: progress is shown, and nothing that D8 forbids is committed.
- [ ] 4.2 The second reader's 12 graphs, and the recount (D7). Verify: every difference is explained and recorded.

## 5. Close

- [ ] 5.1 Entry 09, reviewed by two read-only subagents, and closed with the author's go. Verify: findings are recorded here.
- [ ] 5.2 Take the result into the plan for Paper 5, `AGENTS.md` and `docs/ROADMAP.md`. Verify: the 47% is nowhere given without the figure for others' systems.
- [ ] 5.3 Two read-only subagents check the change; then `make build` and `make spec-check`, and archive with the author's go. Verify: both pass before and after.
