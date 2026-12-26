# Close the missing obligations

**Status: proposed 26 December 2026, not approved.** Nothing is implemented before task 0.1. It comes before
`measure-change-review`, which is on hold until this is done.

## Why

The author, 26 December 2026: bad situations should be prevented by proofs, so where are proof requirements missing? An
*obligation* here is something a graph must be shown to satisfy before it is accepted, by a proof, by a check of the graph, or, where neither
reaches, by a run-time check that is named as such.

**What is shown today, at `f9d88823`**, each line tried on the code:

| | Today | Tried |
|---|---|---|
| Proofs | 4 of the 22 leaf nodes of customer support, feed triage and its child. **None of the 7 that act outside**: `SendReply`, `HandleLLMError`, `NotifyUser`, `EscalateToHuman`, `FetchFeeds`, `PublishDigest`, `RecordSeen` | Read from `proofs/accepted.json` and the graphs |
| One node's promise against the next one's need | Not compared | A digest promised at most 600 characters and needed at least 700 passes the validator, and fails in the run |
| The whole graph | No property can be stated | Feed triage without its limiting step validates and runs |
| A contract loosened | Its old proof goes stale. A proof of the weaker statement is then accepted, and nothing says it is weaker | Read from `poc/proved.py` |
| What comes from outside | Marked untrusted only if the graph's author marks it | Customer support with the mark removed validates and runs |
| A field that does not exist | `len(nothing) <= 12` is accepted, and fails in the run, blamed on the node's body or its caller. **The spec `signal-graph-runtime` says assembly refuses it; it does not** | Four forms tried |

**One case shows what an unstated need costs.** `PublishDigest` says in a comment that every field is flattened to one line, so that no
item can add a heading of its own. An item's link is not, and neither is the date. Handed a link or a date with line breaks, both the host body and the
confined component publish a forged section. No feed can do this today: `ParseFeeds` drops such links, tried through the whole service, and the
date comes from the clock. But nothing says that `PublishDigest` needs either, so a change upstream could open the hole and pass every check.

**The cost to existing graphs is small, but not nothing.** Of 895 distinct graphs committed in the repository, 6 state any contract, and the contract
comparison refuses none. But contracts added to the canonical graphs do move published evidence: on a copy with trial contracts, 46 tests failed that pass
without them, among them a pinned case of Paper 2, the task hashes that Paper 3 registered, and the tools of entries 02 to 04. With that closed work reading a stored copy of the graphs as
published, 7 of the 46 were left, all of them proofs and statements to be made again (design D9).

## What changes

- **Contracts are compared along edges.** A contradiction is refused. A need that nothing upstream guarantees is listed, and refused where
  the graph says it must be guaranteed. A promise can pass through a node that hands a value on.
- **A graph states its own obligations**, in the graph file: its contracts, its properties and what comes from outside. The validator holds it to them, so nothing assembles that breaks one.
- **Published and closed work reads the graphs as they were**, from a stored copy checked against the commit that Paper 3 describes.
- **Two kinds of property of a whole graph can be stated**: that a node runs only after another has let the value through, and that a node's need is
  guaranteed upstream.
- **What is in a record is written down**, and a contract naming a field that is not there is refused before anything runs.
- **What comes from outside must be marked untrusted**, whether it arrives through an HTTP client or as an input declared to be from outside, in graphs under obligation.
- **Every node that acts outside states what it sends, and is proved**, or is listed as exempt with a reason. All seven are proved, which means writing
  three of them in Rust first.
- **A change that weakens anything stops** until the author has accepted it: a looser promise, a new need, a wider grant, a lost trust mark, an edge moved, a property removed. Any edit not known to be harmless counts.
- **One report per graph** says of each obligation whether it is proved, checked, only enforced in the run, or not held.

## Not in this change

- **Proving that a grant is no wider than it is used** (P6 in `measure-change-review`). Paper 4's 61 unseen widenings were all used, so it would have refused none.
- **A proof in Lean of a whole graph.** Properties of the graph are decided by a check on it, and tested against runs. The check itself is not proved.
- Any claim that a statement says what a request meant, that a used grant is justified, or that a model judged well.
- A solver, arithmetic, or a contract relating two lists.
- Metering of budgets, and a route for a developer's request for authority.
- Any change to a verdict of the validator that a paper reports.
- Any change to the wiring, types or grants of the canonical graphs. They gain contracts and obligations only.
- Obligations on the agent-written graphs, the banking library or the frozen travel and Slack library.
- A model call, an experiment, or a figure for a paper. No figure of Papers 2 to 4 and no closed entry moves.

## Capabilities

### New Capabilities

- `graph-obligations`: what a graph must be shown to satisfy, how each obligation is held, and what stops a change that weakens one.

### Modified Capabilities

- `contract-composition`: contracts are compared along edges; a whole list's length can be bounded; the fields a contract names must exist.
- `trust-typing`: what comes from outside must be marked untrusted.
- `feed-triage-service`: the live graph's lost label is refused by the validator; the corpus keeps the published verdict.
- `signal-graph-runtime`: where a contract naming a missing field is refused.

## Impact

- `scripts/graph_validator.py` and a new stdlib-only module beside it, from `spikes/specified-architecture/s2/implication.py`; `graphs/schema.json`; a
  file of record shapes; contracts and obligations in `graphs/customer-support.json`, `graphs/feed-triage.json` and `graphs/triage-item.json`; the stored copy of the four graphs, and the few
  places that load them for closed work.
- `poc/contracts.py`, `poc/graph.py`, `poc/statements.py`, `poc/proved.py`, `poc/receipts.py`, and a new `poc/obligations.py`.
- `proofs/`: seven cores, statements and proofs. Three confined components, with their types in a WIT file of their own and never in `caps.wit`.
- `PublishDigest`'s bodies, and `EscalateToHuman`'s ticket number, which today differs from one process to the next.
- `make build` gains the checks, without Lean. `make proofs` gains seven theorems.
- Must not move: Paper 2's and Paper 3's pinned figures, Paper 3's registration, the committed components that are its evidence, and entries 01 to 04.
