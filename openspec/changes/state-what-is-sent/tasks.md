# Tasks

**Approved in principle 27 December 2026**, on the condition in 0.2.

## 0. Approval

- [x] 0.1 The author approves the change and answers the design's two open questions. *27 December 2026: approved in principle, both answered yes; the exact ordered list was questioned and replaced by D1.*
- [x] 0.2 A fresh read-only reviewer reads the revised design. The author: "if you achieve consensus, go ahead". Verify: its findings and what was done are recorded here.
  *27 December 2026: "build with named changes"; `sent` as a second return value is "the right core", and no simpler design was found. All seven findings are taken: `it.f in inN.xs` is admitted, since D1's own example needs it; a shared operation name is
  qualified by its kind; an argument left out is null; the answer half of two clauses stays by hand; respelling happens where closed work enters live code; the rule on the old evaluator is reworded; calls get a typed table. Of the smaller ones: needs that
  are unfed or relate two inputs are listed, a list argument may be ranged over, a raising body and quoting are stated, and old spellings in the specs are mended. Text tables are built last, since no live graph uses them yet.*

## 1. Set the old language aside

- [x] 1.1 Copy the evaluator to `poc/as_published/contracts.py`, hold it by hash, and point the seven closed tools at it. Verify: `dist/weave.json`, `dist/coverage.json` and `dist/contracts.json` are the same, byte for byte; no live contract is judged by it. *Done 27 December 2026.*
- [x] 1.2 The list of closed files and their tests, with hashes (D6). Verify: unchanged, the tests do not run; one byte changed in a listed file, they do. *Done 27 December 2026: 16 test files of entries 02 to 04 rest. The tools that `measure-change-review` uses (`seeder`, `observe`, `withheld`, `coverage`) are not listed.*

## 2. The language

- [ ] 2.1 A call is logged once on each tier (D1). Verify: a write through a nested facade, and one from a tool callback, each appear once.
- [ ] 2.2 One parser to one tree, with rooted paths, one equality and no `present` (D3). Verify: each old form is refused with the new one named; the five modules hold no grammar of their own.
- [ ] 2.3 Respelling where closed work enters live code (D5). Verify: old and new agree on generated values for every contract line; Paper 2's and Paper 3's pinned verdicts do not move.
- [ ] 2.4 Text tables, and literals that fit their field (D2, D3). Verify: a missing value, an extra one, and `out.title >= 3` are refused.
- [ ] 2.5 `sent` as a value, and joined text, in the validator and the run (D1). Verify: a second message, a missing one and a wrong word each break it on both tiers; a node that retries and one that sends on one outcome can state their limits; a node that pays and also messages must name the kind; an argument left out equals null; an unknown operation, an ungranted one and an enum in text are refused at validation; what is unsaid is reported; the swapped shell of
  `spikes/change-review/by-hand/` is caught.
- [ ] 2.6 Every need implied (D4). Verify: a need dropped, loosened, or no longer implied stops; `guaranteed` is refused.
- [ ] 2.7 These lines to Lean and prose, from the tree. Verify: a line that speaks of `sent` needs no hand-written mark; a hand-written clause about what is sent is shown as such in the report.

## 3. Move the live graphs

- [ ] 3.1 Contract lines of the three graphs, and `proofs/overlay.json`. Verify: wiring, types and grants are unchanged.
- [ ] 3.2 Statements made and proved again. Verify: each new one implies the clause it replaces; `make proofs` accepts; the replaced clauses and constants are deleted.
- [ ] 3.3 Accept the difference, with the author's approval as its reason. Verify: `python -m poc.obligations check` is clean, and the report lists what each node sends.

## 4. Close

- [ ] 4.1 `CLAUDE.md`, `poc/README.md` and `measure-change-review` (its 2.2a, and the tables in both views) say what is now true.
- [ ] 4.2 Two read-only subagents review it: conformance, and an adversarial one asked by name for a wrong send that passes. Verify: findings and what was done are recorded here.
- [ ] 4.3 `make build` and `make spec-check` pass; archive on the author's go.
