# Tasks

## 0. Approval

- [ ] 0.1 The author approves the proposal and answers the design's five open questions. Verify: recorded here, with the date.

## 1. Before anything rests on it

- [ ] 1.1 Pin the faults of D10 as they behave today: each accepted by the validator, or refused and by what. Verify: a committed table, made by running them.
- [ ] 1.2 The obligations file, its schema and the merge (D9), with nothing in it yet but the lines moved from the proof overlay. Verify: the whole suite passes with no pin of Papers 2 and 3 touched; the two stale proofs are accepted again;
  the service's driver runs the merged graph and the papers' harnesses the plain one.

## 2. Contracts that mean something (P7, P2)

- [ ] 2.1 The record shapes and their tests against WIT and Python (D5). Verify: removing a field from any of the three fails the test.
- [ ] 2.2 The check for graphs under obligation refuses a path that the shapes do not hold, under a guard, an `each`, a join's `in1`, and `sent`. Verify: the four forms tried in the proposal are refused; the validator's verdicts on every committed graph are unchanged.
- [ ] 2.3 `len(out)` and `len(in0)` on lists, in both parsers and the evaluator (D4). Verify: both tiers; refused on a record; the generated inputs of `contracts.strategy` honour it.
- [ ] 2.4 The comparison along edges, with its fuzz over every verdict (D2). Verify: contradicted and unsatisfiable are refused, open is listed; every committed graph gives the verdict it gave when measured.
- [ ] 2.5 Facts that travel through an equality, by variant and by join position. Verify: the wrapped question is implied; the same need on another variant is not; the fuzz runs chains of three nodes, merges, and a clean value on an untrusted input.

## 3. The graph as a whole (P5, P3)

- [ ] 3.1 Inputs declared to be from outside, and the rule by capability kind (D6). Verify: both graphs' unmarked source is refused by this rule's own message, and so is a sum with one marked variant; the feed corpus and Paper 3's pin are untouched.
- [ ] 3.2 `after` and `guaranteed` (D3). Verify: joins, merges, per-item nodes and nested graphs each have a case that holds and one that does not; an entry node, and a node whose capability has no edge, do not hold;
  a guarantee whose need is dropped, loosened or on an entry node is refused.
- [ ] 3.3 Fuzz both against the runtime. Verify: on random small graphs, no run reaches a node that `after` said it could not, and planting a wrong rule in the check is found.
- [ ] 3.4 Write the contracts and properties of the three graphs (D3, D9). Verify: each property holds of the graph as it is and fails when its cause is removed; `graphs/*.json` are unchanged by hash.

## 4. The outward nodes (P1)

- [ ] 4.1 Mend `PublishDigest`'s link, date and white space in both bodies, and `EscalateToHuman`'s ticket number. Verify: the forged section, by link and by date, is a failing test first; the two bodies agree on every white-space code point; the number is the same in two processes.
- [ ] 4.2 The statements of the seven, and what the generator needs to render them. Verify: an agent that has not seen the bodies reads each against the node's purpose, and what it finds is recorded here; a statement silent on what is sent
  is refused.
- [ ] 4.3 `SendReply`, `RecordSeen`, `FetchFeeds`: cores, differential tests, proofs. Verify: `make proofs` accepts; planted mutations fail (`make mutations`).
- [ ] 4.4 `HandleLLMError`, `NotifyUser`, `EscalateToHuman`: components built as shells, with types in their own WIT file, then proofs. Verify: `caps.wit` and Paper 2's components unchanged by hash; the new ones are in a registry of their own; imports equal the clause's; both tiers agree
  on the same inputs.
- [ ] 4.5 `LimitBatch`, if question 3 is answered so. Verify: as 4.4.
- [ ] 4.6 `PublishDigest`. Verify: accepted, or exempt with what was tried and where it stopped.

## 5. Asking for it, and seeing it (P4, the report)

- [ ] 5.1 `make build` fails on an outward node with neither proof nor exemption. Verify: a sender added to each graph, in a test.
- [ ] 5.2 The accepted record and the comparison, one test for each line of D7's table and for each kind of stop. Verify: a proof of a loosened statement still stops the build.
- [ ] 5.3 The report, from the receipts, each obligation held in one way. Verify: for each way a test shows a case; the weakest fact names the whole; no line calls a graph check a proof.
- [ ] 5.4 The corpus of D10. Verify: each case is refused by its pinned check and that check's own message, and those that must pass and those that nothing refuses are pinned as accepted.

## 6. Close

- [ ] 6.1 The Purpose of `contract-composition` and the docstring of `poc/contracts.py` no longer say that implication is unchecked. AGENTS.md, `docs/ROADMAP.md` and `proofs/README.md` say what is now required and what is not. `measure-change-review` is revised to stand on this, and goes back to the author.
- [ ] 6.2 Two read-only subagents, conformance and adversarial. The second is asked by name to get a bad change past the build. Verify: findings and what was done are recorded here; a change of claim goes to the author.
- [ ] 6.3 `make build`, `make proofs` and `make spec-check` pass, the author gives the go, and the change is archived with the new spec's Purpose in the same commit.

## Review before approval

26 December 2026, one read-only agent, on the first draft, with trial contracts run on a copy. Fourteen findings, all taken:

- Moved pinned evidence of Papers 2 and 3: contracts in the canonical graphs, and the outside rule in the validator. Both now stand beside (D1, D9).
- Unsound as worded: `after` held of every node, and facts at a merge were joined (D2, D3).
- Could be evaded: a guarantee emptied by dropping its need, a rewiring, an edited exemption or list. The comparison now stops on anything not known harmless (D7).
- Untrue: that only the link is unflattened; that contracts can say most of the seven statements; "for every answer" with no assumption; a discharger exception that the validator forbids; 10 graphs with contracts,
  which counted four built in memory (D6, D8).
- Also mended: sums with one marked variant, clean values on untrusted inputs, the registry of new components, and contradictions in the text.

Not reviewed: whether the seven proofs can be done.
