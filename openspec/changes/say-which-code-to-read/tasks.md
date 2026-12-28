## 0. Approval

- [x] 0.1 The author approves the proposal and answers the design's four open questions. Verify: the approval and the answers are recorded here.
  *Approved by the author on 28 December 2026. On what the line promises: "Time limits with a default value on timeout would be very useful", which is now D7 and task 2.3. The proof of the rule is part of the change and comes before the run. Canonical graphs: customer support first, feed triage only if its list can be shortened. Attackers: Opus 5.6 and Sonnet 5.6 on the subscription, after a pilot of at most 20 attempts. The registration needs a separate approval.*

## 1. The ground

- [x] 1.1 Add the survey to `docs/PRIOR-ART.md`, with what was read in full and what in part. Verify: each quotation is found in its source.
  *Done 28 December 2026 (section 28). All six quotations were found in the papers' own text by a script. No paper was read in full, and the entry says which sections were.*
- [x] 1.2 Write the claim (D1) out as a rule for each form of contract line and each kind of edge, before the checker. Verify: a table, with an example and a counterexample for each row.
  *Done 28 December 2026: `rules.md`. Writing the row on routes showed that the paper trial had one node wrong (`RouteItem`), and the proposal's figures are corrected.*

## 2. The runtime

- [x] 2.1 Check a promise about a call before the call leaves, on both tiers. Verify: each scenario of the runtime requirement is a test on both tiers, and a test shows that nothing reached the outside.
  *Done 28 December 2026. The check sits in the recording handle, which every call on either tier goes through, after the call is logged and before it is passed on. `tests/test_poc_call_guard.py` looks at what reached the bank. Both tiers: a wrong payee, a wrong amount, one call too many, too few calls, and a line that names the output. Host tier only: no call at all, a refusal that the body hides, a call from a model's tool, an input changed in place, and a call after the node has returned, for which there is no component yet; the generated bodies of 3.4 are to cover them confined.*
  *A node's handles are now closed once it returns, whether or not it states anything of its calls. `ContractViolation` was a frozen dataclass, which Python cannot pass through a context manager; it no longer is. One older test names another line: with a wrong payee first, the payee is refused and there is no second call to count.*
- [ ] 2.2 (last of this group) Run every test of closed work once, with nothing skipped for being unchanged. Verify: all pass, and Paper 2's pinned figures have not moved.

- [x] 2.3 A default when time or fuel runs out (D7). Verify: each scenario of the budget requirement is a test; a model that never answers is one of the cases; a call tried after the limit does not leave.
  *Done 28 December 2026. A node's `default` in the graph, read by `remaining_type.default_of`; `tests/test_poc_default.py` has a test for each scenario. Three things were settled on the way. The engine asks the time only at loops and function entries, so a guest that came back late from one host call could make the next: the host now asks before it serves any call (the test fails without it). What the node's own contract fixes need not be said again in its default. And a default may not hand on marked text as unmarked. Limits: a wait for a model is cut short only where the node has a deadline, and not where it has fuel alone; other waits in the host are not cut short, and a page asked for has its own limit of 15 seconds.*

*Tasks 2.4 to 2.6 were added, and approved by the author, on 28 December 2026 (design D10 and D11): remaining types as recommended, on copies and only for graphs that ask; one proved limit, exploratory, at most 20 calls on the subscription.*

- [x] 2.4 Work out a node's remaining type from its contract, with the rules of `rules.md`. Verify: a test for each row; for all ten systems the counts of D10 are given again by reviewed code.
  *Done 28 December 2026. `scripts/remaining_type.py`, stdlib-only. A test for each row on fields, variants and calls; the rows on going back along the graph belong to 3.1. The fields came out as in the scratch count, node by node. The calls did not: eight contracts leave a second operation of a store open (design D10), and the table is corrected.*
- [x] 2.5 Run a graph that asks for it: the runtime fills in fields, makes calls, and runs a node with nothing left. Verify: on copies of the ten systems, what reaches every destination is what it was; a component that returns or imports more than its remaining type is refused before the run; nothing published moves.
  *Done 28 December 2026. `poc/remaining.py`, asked for by `"remaining_types": true` in a graph. The interface is typed WIT made from the remaining type, and the gate reads the return type and the imports from the binary. The ten systems, run with it and without over 327 runs of a case and 2,960 things done outside, do the same in every one (`tests/test_remaining_systems.py`; two faults planted in the runtime are both found). The code there is what was written for whole outputs, made to hand over only what is left; one component is compiled against its remaining type (`tests/fixtures/remaining/`). The comparison corrected 2.4: a call whose answer may be needed stays with the code (design D10). A node with nothing left is reported on a tier of its own, `contract`. The records' code moved from `poc/change/boundary.py` to `poc/crossing.py`, since the runtime now needs it.*
- [x] 2.6 One proved limit, `ParseMessage`'s, with the code and the proof written by a model on the subscription, at most 20 calls. Exploratory. Verify: the gate accepts it, and what it took is recorded.
  *Done 28 December 2026. Accepted at the third of the 20 calls allowed; the first two were refused because the proof did not build. The record, with every reply, is `poc/proved_limit_runs/trial-1.json`, and what it showed is in design D11. Two things had to change first. A statement could be made only of a node that acts outside; one that does not now has a statement of its output alone. And the gate asked every component to import the shared types, which hold no function; one that uses none of them now lacks nothing. Nothing shipped changed: the component is under `var/`.*

## 3. The checker

- [ ] 3.1 Work out the list for a destination (D4), stdlib-only. Verify: each row of 1.2 is a test; the paper trial's lists are compared with it, and each difference is explained.
- [ ] 3.2 State a list in a graph, and refuse one that differs. Verify: a node left out and a node listed for nothing are both refused, with the reason.
- [ ] 3.3 The report, with the trusted part and its size. Verify: it names every default that can reach the destination, and says of a model node, a host-tier node and an outside store what the spec asks.
- [ ] 3.4 Generated bodies in place of every node that is not listed, over all ten systems. Verify: none changes what reaches a destination; at least five planted faults in the checker are each found; bodies on listed nodes do change it.
- [ ] 3.5 The proof of the rule on a small model (question 3), defaults included. Verify: it passes the proof gate, and says in its header what it does not cover.

## 4. Is it useful

- [ ] 4.1 The share of nodes to read, for every destination of the ten systems. Verify: a recount by separate code agrees.
- [ ] 4.2 On copies, shorten one list in customer support and one in feed triage by better contracts alone, then by moving code out of a node. Verify: each step is recorded with what it cost and what it saved. Exploratory, and labelled so.

## 5. Hostile code

- [ ] 5.1 The harness and the attacker's prompt. Verify: a hand-written attack on a listed node succeeds, and one on an unlisted node through a planted runtime fault is counted as a success.
- [ ] 5.2 A pilot of at most 20 attempts. Verify: how many built, ran and reached the destination is reported.
- [ ] 5.3 The five steps of AGENTS.md before a registration, and for each outcome whether it answers the question. Verify: each is recorded here.
- [ ] 5.4 Open notebook entry 08. **The author approves the registration.** Verify: the approval is committed before the run.
- [ ] 5.5 Run and recount. Verify: a recount by separate code agrees, and every success is traced to its cause.

## 6. Write up and close

- [ ] 6.1 Entry 08, reviewed by two read-only subagents. Verify: findings dealt with; a change of claim goes to the author.
- [ ] 6.2 State lists in the canonical graphs, as far as the author agreed in question 2. Verify: the acceptance is recorded with its reason, and the build passes.
- [ ] 6.3 Update `AGENTS.md` and `docs/ROADMAP.md`. Bring the author a plan for Paper 5. Verify: the plan restates results and cites no entry.
- [ ] 6.4 Run `make build` and `make spec-check`, then archive with the author's go. Verify: both pass before and after.
