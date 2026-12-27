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

- [x] 2.1 A call is logged once on each tier (D1). Verify: a write through a nested facade, and one from a tool callback, each appear once.
  *Done 27 December 2026: `tests/test_poc_sent.py`.*
- [x] 2.2 One parser to one tree, with rooted paths, one equality and no `present` (D3). Verify: each old form is refused with the new one named; the five modules hold no grammar of their own.
  *Done: `scripts/contract_language.py`. A message gives the line respelt.*
- [x] 2.3 Respelling where closed work enters live code (D5). Verify: old and new agree on generated values for every contract line; Paper 2's and Paper 3's pinned verdicts do not move.
  *Done: `poc/as_published/respell.py`, `tests/test_respell.py`; `poc.evaluate --pins-only` holds.*
- [x] 2.4 Text tables, and literals that fit their field (D2, D3). Verify: a missing value, an extra one, and `out.title >= 3` are refused.
  *Done: `tests/test_message_contracts.py`. No live graph uses a table yet.*
- [x] 2.5 `sent` as a value, and joined text, in the validator and the run (D1). Verify: a second message, a missing one and a wrong word each break it on both tiers; a node that retries and one that sends on one outcome can state their limits; a node that pays and also messages must name the kind; an argument left out equals null; an unknown operation, an ungranted one and an enum in text are refused at validation; what is unsaid is reported; the swapped shell of
  `spikes/change-review/by-hand/` is caught.
  *Done, with a limit: on the confined tier a wrong count, channel, text and payee are shown on real components; a missing and a second message, and the swapped shell, are shown with Python bodies. Both tiers fill the one log that the lines read.*
- [x] 2.6 Every need implied (D4). Verify: a need dropped, loosened, or no longer implied stops; `guaranteed` is refused.
  *Done: `tests/test_graph_obligations.py`, `tests/test_obligations.py`.*
- [x] 2.7 These lines to Lean and prose, from the tree. Verify: a line that speaks of `sent` needs no hand-written mark; a hand-written clause about what is sent is shown as such in the report.
  *Done: `tests/test_statements.py`. A line whose calls are more than the one log a proof has is refused.*

## 3. Move the live graphs

- [x] 3.1 Contract lines of the three graphs, and `proofs/overlay.json`. Verify: wiring, types and grants are unchanged.
  *Done: compared with `HEAD` by script, only `requires`, `ensures` and `properties` differ.*
- [x] 3.2 Statements made and proved again. Verify: each new one implies the clause it replaces; `make proofs` accepts; the replaced clauses and constants are deleted.
  *Done: the implications, proved in Lean, are kept in `implication/`. The gate accepted all 17.*
- [x] 3.3 Accept the difference, with the author's approval as its reason. Verify: `python -m poc.obligations check` is clean, and the report lists what each node sends.
  *Done: accepted under the approval of 0.1.*

## 4. Close

- [x] 4.1 `CLAUDE.md`, `poc/README.md` and `measure-change-review` (its 2.2a, and the tables in both views) say what is now true.
  *Done. The two spikes that read the old evaluator are marked as records.*
- [x] 4.2 Two read-only subagents review it: conformance, and an adversarial one asked by name for a wrong send that passes. Verify: findings and what was done are recorded here.
  *27 December 2026. Findings, and what was done:*
  - *Adversarial, wrong sends that passed. Mended, each with a test:* a tuple's length was read from its encoding; a hole on a null input read the output; a text subclass or a string enum answered `==` for itself; an output that calls when it is
    read was not counted (the run now stops). **Left, and stated in the code:** on the host tier, a thread that a body leaves running may call after its promises were checked.
  - *Adversarial, silence that misled. Mended:* the report now lists an argument that is only bounded, a part of a text that the body chooses (`EscalateToHuman`'s `out.ticket_id`, whose form only its proof holds), and two grants of one kind. The
    statement generator refuses a line on more calls than its one log. A child's need left open by its parent's edge is refused under obligation. Respelling refuses a text that would gain a hole.
  - *Conformance, contradictions about calls passed. Mended:* counts that do not add up, and two things said of each call that no call keeps, are refused; two texts for one argument, where either has a hole, are listed as undecided.
  - *Conformance, behaviour that no test held (ten breakages survived).* Tests added for each named one. Refusals now give the whole line respelt.
  - *Conformance, words that said more or less than the code.* The report's line on the host tier, the comments of `Reference.lean`, the claim about the swapped shell in `measure-change-review`, and the scope of the closed-work list (entries 02 on) are corrected.
  - *Not done:* the swapped shell as a component (see 2.5). A list's length is still called "code points" in a statement's prose; no statement has one on a list today.
- [x] 4.3 `make build` and `make spec-check` pass; archive on the author's go. *27 December 2026: both pass, CI too (`17c0117a`); the author: "Great, yes please".*
