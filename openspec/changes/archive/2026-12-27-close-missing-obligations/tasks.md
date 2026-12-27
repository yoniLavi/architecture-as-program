# Tasks

## 0. Approval

- [x] 0.1 The author approves the proposal and answers the design's open questions. **Approved 26 December 2026**, with the five answers recorded in the design. The revised plan (D9) was not reviewed a second time; the author was
  told so and chose to start.

## 1. Before anything rests on it

- [x] 1.1 Pin the faults of D10 as they behave today: each accepted by the validator, or refused and by what. Verify: a committed table, made by running them.
  *Done 26 December 2026:* `poc/obligation_corpus.py`, `poc/obligation-corpus/before.json`. Of 21 planted mistakes, 18 pass both the validator and the service's own check today.
- [x] 1.2 The stored copy of the four graphs, the loaders of closed work pointed at it, and the two tests that keep it honest (D9). Verify: with trial contracts in the live graphs, only proofs and statements fail in the whole suite; a changed
  edge, type or grant in a live graph fails the second test.
  *Done 26 December 2026:* `poc/as_published/`, `tests/test_as_published.py`. Paper 2's corpus, Paper 3's and the tools of entries 02 to 04 read the copy.
- [x] 1.3 The obligations block in the schema, and the overlay's lines moved into the graphs. Verify: the diagrams and pseudocode are unchanged; no pin of Papers 2 and 3 moves; the two stale proofs are accepted again.
  *Done 26 December 2026:* figures compared byte for byte with those of the published copy; the gate accepted.

## 2. Contracts that mean something (P7, P2)

- [x] 2.1 The record shapes and their tests against WIT and Python (D5). Verify: removing a field from any of the three fails the test.
  *Done 26 December 2026:* `graphs/records/records.json`, `tests/test_record_shapes.py`. Two differences from WIT are written in the test: `CustomerRequest` and `EscalationTicket` are not there, and WIT says `session` for `session_id`.
- [x] 2.2 The validator refuses, in a graph that states obligations, a path that the shapes do not hold, under a guard, an `each`, a join's `in1`, and `sent`. Verify: the four forms tried in the proposal are refused; the validator's verdicts on every committed graph are unchanged.
  *Done 26 December 2026:* `scripts/graph_obligations.py`. Of 893 committed graphs that are the same before and after, none moved between accepted and refused. What is inside an argument of a write is refused, as it has no type here.
- [x] 2.3 `len(out)` and `len(in0)` on lists, in both parsers and the evaluator (D4). Verify: both tiers; refused on a record; the generated inputs of `contracts.strategy` honour it.
  *Built 26 December 2026, on the host tier; on the confined one with `LimitBatch` (4.5), the first confined node held to a bare list's length.* A join's `len(in0)` is older than this form, and is judged as before on a graph with no obligations: the first version broke that, and the suite found it.
- [x] 2.4 The comparison along edges, with its fuzz over every verdict (D2). Verify: contradicted and unsatisfiable are refused, open is listed; every committed graph gives the verdict it gave when measured.
  *Done 26 December 2026:* the validator refuses; `scripts/validate-graphs.py` lists what is left open. The live graphs leave nothing open.
- [x] 2.5 Facts that travel through an equality, by variant and by join position. Verify: the wrapped question is implied; the same need on another variant is not; the fuzz runs chains of three nodes, merges, and a clean value on an untrusted input.
  *Done 26 December 2026:* as 2.4.

## 3. The graph as a whole (P5, P3)

- [x] 3.1 Inputs declared to be from outside, and the rule by capability kind (D6). Verify: both graphs' unmarked source is refused by this rule's own message, and so is a sum with one marked variant; the feed corpus and Paper 3's pin are untouched.
  *Done 26 December 2026:* an input already marked `Untrusted<_>` is left to the lattice (design D6, spec).
- [x] 3.2 `after` and `guaranteed` (D3). Verify: joins, merges, per-item nodes and nested graphs each have a case that holds and one that does not; an entry node, and a node whose capability has no edge, do not hold;
  a guarantee whose need is dropped, loosened or on an entry node is refused.
  *Done 26 December 2026:* `tests/test_graph_obligations.py`.
- [x] 3.3 Fuzz both against the runtime. Verify: on random small graphs, no run reaches a node that `after` said it could not, and planting a wrong rule in the check is found.
  *Done 26 December 2026:* `tests/test_obligations_against_runs.py`: 400 graphs for `after` with three wrong rules found, 800 for implied needs.
- [x] 3.4 Write the contracts and properties of the three graphs (D3, D9). Verify: each property holds of the graph as it is and fails when its cause is removed; the live graphs differ from the stored copy in contracts and obligations only.
  *Done 26 December 2026:* `FetchContext`'s need is also stated as guaranteed, which the design did not list. Of 20 planted mistakes meant to be refused, 13 now are; 7 wait for the accepted record (5.2).

## 4. The outward nodes (P1)

- [x] 4.1 Mend `PublishDigest`'s link, date and white space in both bodies, and `EscalateToHuman`'s ticket number. Verify: the forged section, by link and by date, is a failing test first; the two bodies agree on every white-space code point; the number is the same in two processes.
  *Done 27 December 2026:* before the fix, date and link could each forge a section, and overview, title and summary could not. Both bodies also stopped trimming the page's end, which shows only when there is no overview and nothing is listed.
- [x] 4.2 The statements of the seven, and what the generator needs to render them. Verify: an agent that has not seen the bodies reads each against the node's purpose, and what it finds is recorded here; a statement silent on what is sent
  is refused.
  *Done 27 December 2026.* The agent read all eight (these seven and `LimitBatch`), had not seen the bodies, and ran nothing. What it found:
  - **`LimitBatch` could give nothing, or one item twenty times.** Its statement now also says: 20 items, or all if there are fewer, and none more often than given. The core was rewritten to be provable so, with the same results in the differential test. Which items, and fairness between feeds, are still tested and not proved.
  - **`PublishDigest` changed where a link leads**: `?tag[]=x` was sent as `?tag()=x`, and a `)` could end the link early. In a link these are now percent-encoded, in both bodies and in the statement.
  - **An overview could pose as a heading or an entry**, since it had a line to itself. It is now sent after `Overview: `. The attacker's words still arrive, and the residual case stays pinned as succeeding.
  - **The queue's and the notifier's answers are not read**, so a `no` would still give a ticket, or mark items seen. Every host here answers yes or stops the run. The statements now say that the answer is not read. *Not changed:* that is a field on a record, so a design change.
  - **What a person receives may be too little or too much.** The escalation names a ticket and a reason, and not the question; an internal error or a moderation reason goes to the customer whole. The proofs hold the nodes to exactly that. *Put to the author, who decided on 27 December 2026:* **the escalation stays**, as an example of what no proof settles, which is whether the statement is the right one. **The error's own text is no longer sent**: `HandleLLMError` now sends one fixed apology whatever the error says, proved again, with a new component. A moderation reason is still sent whole; the code only ever gives the fixed words "content policy".
  - *Not taken:* links other than http and https (the parser and the page's renderer both refuse them, with tests); other Markdown and HTML in a field (the statement now says it is sent as it is; the renderer escapes it).
  - Nothing found for `SendReply`, `RecordSeen` alone, or `FetchFeeds`.
- [x] 4.3 `SendReply`, `RecordSeen`, `FetchFeeds`: cores, differential tests, proofs. Verify: `make proofs` accepts; planted mutations fail (`make mutations`).
  *Done 26 December 2026:* the gate accepts all twelve; five mutations planted, five killed. A developer's brief hid only the sections of nodes on its own list, so these cores showed whole in it; every section is hidden now.
- [x] 4.4 `HandleLLMError`, `NotifyUser`, `EscalateToHuman`: components built as shells, with types in their own WIT file, then proofs. Verify: `caps.wit` and Paper 2's components unchanged by hash; the new ones are in a registry of their own; imports equal the clause's; both tiers agree
  on the same inputs.
  *Done 26 December 2026:* each component is the proved core in its shell. `make proofs` rebuilds it and compares bytes, and its hash is in the accepted record, so a component that is not its core's build stops the build. No new type was needed: the worlds are in `wit/outward.wit`. The ticket's number is now a digest of the question (4.1's part).
- [x] 4.5 `LimitBatch`. Verify: as 4.4.
  *Done 26 December 2026:* at most 20, and each item one it was given. The statement does not say which, in what order, or that none is given twice; those rest on the differential test, and a planted body that takes the first 20 in order is caught by it alone. *(Strengthened the next day, 4.2: it now says how many, and none more often than given.)*
- [x] 4.6 `PublishDigest`. Verify: accepted, or exempt with what was tried and where it stopped.
  *Done 27 December 2026:* accepted, so no exemption. The statement gives the page sent, whole, and says that its line breaks depend only on how many entries each section lists. The shipped component stays, and a differential test links it to the core.

## 5. Asking for it, and seeing it (P4, the report)

- [x] 5.1 `make build` fails on an outward node with neither proof nor exemption. Verify: a sender added to each graph, in a test.
  *Done 27 December 2026* (`poc/obligations.py`): nothing is exempt. A node that runs a child graph is judged by the child's nodes only if the child is itself under obligation.
- [x] 5.2 The accepted record and the comparison, one test for each line of D7's table and for each kind of stop. Verify: a proof of a loosened statement still stops the build.
  *Done 27 December 2026.* The first draft had the grant comparison the wrong way round, so a wider allowlist passed as narrower; the planted mistakes caught it. The record also holds each Lean definition a statement uses, so a definition cannot be loosened behind an unchanged statement. Harmless differences are not recorded until the next acceptance.
- [x] 5.3 The report, from the receipts, each obligation held in one way. Verify: for each way a test shows a case; the weakest fact names the whole; no line calls a graph check a proof.
  *Done 27 December 2026* (`dist/obligations.md`): 53 obligations: 24 proved, 9 checked on the graph, 19 enforced in the run, 1 not held (corrected in 6.2; first given as 29, 8, 14 and 1 of 52) (that `Tick` is not from outside). Each proof's own statement, assumptions and link are printed.
- [x] 5.4 The corpus of D10. Verify: each case is refused by its pinned check and that check's own message, and those that must pass and those that nothing refuses are pinned as accepted.
  *Done 27 December 2026:* 32 cases, each pinned to its check and that check's words. Three harmless ones are on proved nodes, for want of an unproved one that has the thing to loosen; there the proof goes stale, which is said in the case. A model that judges badly is a test of its own, since it is no edit.

## 6. Close

- [x] 6.1 The Purpose of `contract-composition` and the docstring of `poc/contracts.py` no longer say that implication is unchecked. AGENTS.md, `docs/ROADMAP.md` and `proofs/README.md` say what is now required and what is not. `measure-change-review` is revised to stand on this, and goes back to the author.
- [x] 6.2 Two read-only subagents, conformance and adversarial. The second is asked by name to get a bad change past the build. Verify: findings and what was done are recorded here; a change of claim goes to the author.
- [x] 6.3 `make build`, `make proofs` and `make spec-check` pass, the author gives the go, and the change is archived with the new spec's Purpose in the same commit.
  *27 December 2026:* the build passed with 4,794 tests, the gate accepted 17 theorems, and the author gave the go.

## Review before the archive

27 December 2026, two read-only agents, each in its own copy. The second got one bad change past every obligation check, and another past those and every test file it ran. All of it is mended but where noted.

**A bad change got through**

- A new graph file named `NotifyUser` took the place of the proved node, since the runtime looks for a graph before a body. It sent two messages, and the report still said "proved". The record now holds which nodes run a graph, and no proof of a body covers such a node.
- One category's text was changed in the bytes of `node_publish_digest.wasm`, and nothing noticed. The record now holds the hash of each proved node's component. That shows a change, not that the component is right.
- An acceptance written by hand, with no reason, date or list of changes, passed. Each entry now needs all three.
- An instance added to `Hosts.lean` could change what a definition means without a stop here (`poc.proved check` did go stale). The record now holds the whole file, comments left out. 5.2 had said too much.
- A new order of inputs was hidden by a harmless grant edit beside it. The order is now always compared.
- A model's tool that writes did not count as acting outside. Any tool not known only to read now does.

**A claim said too much**

- **Five promises of `ComposeDigest` were reported as proved. They are enforced in the run**, since the proof assumes a date that only the run checks. The spec's rule was right and the report was not. The count is corrected in 5.3.
- "Proved of the component that runs" is true of the four shells only. Each line now says what ties the proof to the component.
- The service ran `LimitBatch` in Python on both tiers, so its proof spoke of nothing that ran. The confined tier now runs its component. Lines that rest on earlier proofs say what holds on the host tier.

**Missing**

- A need between two inputs was not listed as undecided. It is.
- That `FetchFeeds` marks what it fetches had no line in the report. It has.
- Tests were added where breaking the code broke none: the report's four rules, a join and a nested graph that fail `after`, an implied need still checked in the run, a pinned residual case that now runs the graph. `before.json` can no longer be written over.
- D1 said that the report names `SupportPlatform` as outside. It says nothing of it, as the spec asks, and D1 is corrected.

**Left as it is, and said**

- `PublishDigest`'s component is also the hand-written control of Paper 3's generation runs. Mending it (4.6) changed its bytes, so a new run of the differential step would compare old generated bodies with new output. The committed results do not move.
- Obligations go by a graph's name. A copy under another name states none. A test now holds the graphs that the service loads to the accepted ones; nothing stops a new driver from loading another.
- Three of D10's cases are in `tests/test_obligations.py` and not in the corpus.

The contract comparison was attacked with 30,000 random graphs and 400,000 random sets of contracts, and no wrong verdict was found.

## Review before approval

26 December 2026, one read-only agent, on the first draft, with trial contracts run on a copy. Fourteen findings, all taken:

- Moved pinned evidence of Papers 2 and 3: contracts in the canonical graphs, and the outside rule in the validator. First moved to files beside the graphs; since the author's answer, met by the stored copy (D9).
- Unsound as worded: `after` held of every node, and facts at a merge were joined (D2, D3).
- Could be evaded: a guarantee emptied by dropping its need, a rewiring, an edited exemption or list. The comparison now stops on anything not known harmless (D7).
- Untrue: that only the link is unflattened; that contracts can say most of the seven statements; "for every answer" with no assumption; a discharger exception that the validator forbids; 10 graphs with contracts,
  which counted four built in memory (D6, D8).
- Also mended: sums with one marked variant, clean values on untrusted inputs, the registry of new components, and contradictions in the text.

Not reviewed: whether the seven proofs can be done.
