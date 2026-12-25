# Tasks

Task numbers in brackets are those of `weave-specified-system`, whose archived `tasks.md`
says what was built beside each.

## Closed, 25 December 2026

Nothing here was approved, started or built. The boxes are ticked because the archive check
needs every task closed, not because any was done. Why: `proposal.md`, "Status".

## 0. Approval

- [x] **Closed unbuilt, 25 December 2026: not done** (see "Closed" above). 0.1 The author approves the proposal, answers the design's open questions, and says
  which parts are taken. The rest stay unbuilt.

## 1. Budgets

- [x] **Closed unbuilt, 25 December 2026: not done** (see "Closed" above). 1.1 (B1.2) A corpus case for a budget that widens at composition, which
  `is_assignable` already rejects. Verify: the case is pinned to the reason class of a
  widening scope.
- [x] **Closed unbuilt, 25 December 2026: not done** (see "Closed" above). 1.2 (B2.2) Meters for `Calls` and `Tokens`, shared down the routing chain, on both
  tiers. Verify: in a two-level composition the child exhausts the parent's meter.
- [x] **Closed unbuilt, 25 December 2026: not done** (see "Closed" above). 1.3 (B2.3) `Requests` on `HTTPClient` and `Bytes` on `StateHandle`, metered at the
  crossing. Verify: one test per kind, on both tiers.
- [x] **Closed unbuilt, 25 December 2026: not done** (see "Closed" above). 1.4 (P2.3) A node's proved call bound narrows its declared `Calls` budget. Verify: a
  larger declared budget is narrowed, and a smaller one is kept.

## 2. Contract composition

- [x] **Closed unbuilt, 25 December 2026: not done** (see "Closed" above). 2.1 (C1.1) Port the implication check into `scripts/`, stdlib-only. Verify: the
  spike's 25 tests pass from `tests/`.
- [x] **Closed unbuilt, 25 December 2026: not done** (see "Closed" above). 2.2 (C1.2) Wire it into the validator, as warnings, with contradicted and vacuous
  edges as errors. Verify: a corpus case is pinned to each reason class, and the canonical
  graphs still validate with their warnings listed.
- [x] **Closed unbuilt, 25 December 2026: not done** (see "Closed" above). 2.3 (C1.3) Fuzz every verdict class against the evaluator. Verify: a verdict made
  unsound by hand, in any class, fails the fuzz.
- [x] **Closed unbuilt, 25 December 2026: not done** (see "Closed" above). 2.4 (3.4, second half) Carry a guarantee across a node by path equality. Verify: the
  `ModerateContent` to `FetchContext` edge is discharged once the node between states it.
- [x] **Closed unbuilt, 25 December 2026: not done** (see "Closed" above). 2.5 (3.5) A discharged edge keeps its run-time check. Verify: a test fails if it is
  removed.

## 3. Escalation as a graph change

- [x] **Closed unbuilt, 25 December 2026: not done** (see "Closed" above). 3.1 (7.2) A developer's request for authority becomes a graph edit that goes through
  both reviews. Verify: no path gives a body authority its clause does not name, and the
  diff lists every changed grant, statement and receipt.

## 4. The generated module

- [x] **Closed unbuilt, 25 December 2026: not done** (see "Closed" above). 4.1 (6.1) Generate a per-node Rust module from the graph and the WIT. Verify: it is
  byte-identical when made twice, and a test fails if it exposes a handle.
- [x] **Closed unbuilt, 25 December 2026: not done** (see "Closed" above). 4.2 (6.2) Port one hand-written body to it. Verify: the same imports as before, and
  the contract and differential checks agree.

## 5. Close

- [x] **Closed unbuilt, 25 December 2026: not done** (see "Closed" above). 5.1 Two read-only subagents check what was built, one for conformance and one
  adversarially, and their findings are dealt with.
- [x] **Closed unbuilt, 25 December 2026: not done** (see "Closed" above). 5.2 `make build` and `make spec-check` green; the deltas of parts not built are
  dropped; archive with the author's go.
