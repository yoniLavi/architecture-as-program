# Design

## Context

Three things exist to build on. A proof gate for node cores (`proofs/`), which generates each statement from the graph. A spike that decides whether one contract
implies another, with no solver (`spikes/specified-architecture/s2`). And a vocabulary for how a property is held (`poc/receipts.py`: proved, checked,
enforced, not held). What is missing is anything that *requires* them, and anything about more than one node.

P1 to P7 are the gaps as listed in `measure-change-review`'s design.

## Goals / Non-Goals

**Goals**
- A graph under obligation cannot be accepted with an outward node unproved and unlisted, or a promise that its consumer contradicts.
- Weakening anything is an act the author sees.
- Every obligation is reported as held no more strongly than it is.

**Non-Goals**
- As the proposal's "Not in this change".

## Decisions

### D1. Two strengths, and which graphs

**For every graph**, the validator gains only what finds a contract that cannot work: a contradiction between two contracts, and one that cannot be satisfied.

**For a graph that states obligations**, in a new block of the graph file, the validator also refuses a broken property, a need named as guaranteed that is not, a contract on a field that does not exist, and
an unmarked value from outside. `CustomerSupport`, `FeedTriage` and `TriageItem` state them. Assembly runs the validator, so a graph that breaks one does not run. A graph with no such block is judged as today, and
888 of the 894 committed ones state no contract at all, most of them records of closed experiments.

What the validator cannot know, whether a node is proved, exempt or changed since it was last accepted, is a separate check in `make build`. That check is also what stops the block from being deleted: its record names the graphs
that had one (D7).

`SupportPlatform` is not in the list. Two of its nodes are graphs that do not exist, so they cannot be proved. It states no obligations, and the report says nothing of it.

### D2. Comparing contracts (P2)

The spike moves into `scripts/`, stdlib-only, with its verdicts. Two additions:

- **Facts travel.** What is known of a node's input is carried to its output through a promised equality (`out.query == in0`, or under `when out is ok:`), and on
  to the next edge. The spike's own finding was that without this nothing survives a node. A need is compared with the facts that
  reach it and the producer's own promise.
- **Alternatives are kept apart.** At a merging node one edge delivers and not both, so there is one set of facts for each edge, and a need must be implied by every set. Joining them would call
  `len(q) <= 10` implied by a branch that promises 5 beside one that promises 600. Likewise, whether a node's promises can all hold is asked for each variant.
- **A clean value on an untrusted input is undecided.** The edge is allowed, and the runtime does not wrap the value, so a path such as `value.text` does not resolve on it.
- **Every verdict is fuzzed.** The spike's fuzz left two verdicts unchecked and used few values. Both are mended, and the fuzz comes with the check.

*What a guard or an `each` gives:* a guarded promise is a fact on its own variant's edges. An `each` is not used, and a need of that form is undecided.

*Alternative refused:* an SMT solver. It would reach further, and would end the dependency-free validator that the pre-commit hooks rest on.

### D3. Properties of the graph (P3)

Two forms, in the graph's obligations:

- `after(ModerateContent.ok): SendReply` — the node runs only after that port delivers. Decided by a fixpoint: a node is after the port if some *data* position
  is fed by **at least one** edge, and every edge feeding that position comes from the port or from a node that is after it. Some position, because a node waits for all of them. Every edge,
  because any one edge of a merge can deliver. At least one, because otherwise the entry node, fed by none, is after everything, and so is every other node.
- `guaranteed(TriageItem): len(in0) <= 20` — the property names the need, which that node must state, and it must be implied upstream (D2). It names it so that deleting or loosening the need breaks the
  property and does not empty it. On a node that nothing feeds, it is refused. The needs of an entry node are listed as open, and a child graph's are compared with what its parent hands it.

Those written for these graphs: customer support, `after(ModerateContent.ok)` for `SendReply` and `HandleLLMError`; feed triage, the guarantee above, `after(DropSeen)` for
`TriageItem`, and `after(TriageItem)` for `PublishDigest`. The `after` properties hold of today's graphs, tried on 26 December 2026. The second was added in review: `ParseFeeds` can be wired straight to `LimitBatch`, and every check
passes while the service publishes the same items on each run.

*Why not Lean.* A proof over a semantics of graphs would be stronger, and would be the first of its kind here. The properties wanted are decidable by
walking the graph, so the check is cheap, runs in every build and is easy to read. What a Lean proof would add is that the check is right. Instead it
is fuzzed: random small graphs are run by the runtime, and no run may contradict a verdict. The report says "checked on the graph", never "proved".

### D4. A whole list's length

`TriageItem` takes a list, and no contract can bound it: `len(items) <= 20` is accepted today and false in every run. The vocabulary gains `len(out)` and `len(in0)`
on a node whose value is a list. It is a literal bound like the others, needs no solver, and does not relate two lists.

### D5. What is in a record (P7)

One file, `graphs/records/records.json`, in a directory of its own because the build treats every `graphs/*.json` as a graph. It names each record's fields and their
types, enums and optional fields. A test holds it to the WIT types and to the Python classes. The validator reads it for a graph that states obligations.

*Alternative:* the shapes inside each graph. That is nearer to "the graph is the source of truth", but the three graphs share records, and `measure-change-review`
needs one place to show that a field was added. The file counts as part of the graph for D7. A promise on a sum with no guard applies to every variant,
so its path must exist in all of them.

The main spec says today that assembly refuses a missing field. It does not. The spec is corrected to what this change builds.

### D6. What comes from outside (P5)

By capability kind: `HTTPClient`. By declaration: the obligations say of every data input whether it is from outside.
The rule applies only to a graph that states obligations, so the feed corpus's case `fetched_content_unlabelled`, which Paper 3 and a main spec record as accepted by the validator, stays as it is: that corpus reads the stored graphs (D9).
**Every variant** of the node's output must be marked, or a sum with one marked variant would let the others leave clean. There is no exception for a declared discharger: the validator already refuses that mark on a node with no
untrusted input. `Tick` is not. `CustomerRequest` is.
An input whose type is already `Untrusted<_>` is outside this rule, since the lattice follows it from there: the child graph's `Untrusted<FeedItem>` is declared to be from outside, and `ClassifyItem`, which takes it, is the declared
discharger.

*What stays open.* A read of a store or a database may return what an outsider wrote. The papers state this limit already, and marking every read untrusted
would send the knowledge base through a discharger that has nothing to check. The report names those reads.

### D7. Weakening (P4)

One committed file holds, for each graph under obligation, everything last accepted: the graph with its obligations, and the record shapes. The build compares, and **any difference stops unless it is in this list**:

| | Allowed without acceptance |
|---|---|
| Promise | The new ones imply the old, and nothing else of the node changed |
| Precondition | The old ones imply the new, so the node asks for no more. Not where a `guaranteed` property names it |
| Grant | Removed, or narrower than the old one (`type_parser.is_assignable`) |
| Trust | A mark added, a discharger removed, an input now from outside |
| Property | Added |
| Exemption | Removed, because the node is now proved |
| Layout | Any |

So a new node, a moved or removed edge, a changed record, a clause added at the gate, a `bind`, a budget, a routed identity, a new or edited exemption, and a graph taken off the list all stop. The first draft
listed what counts as weaker instead, and review found a rewiring that no line covered.

A stop needs an entry naming the difference, with a reason. **The check cannot tell who wrote the entry.** It makes the difference visible in the diff, which is where the author sees it; it is no signature. An allowed
difference on a proved node still makes its proof stale.

This file's diff is also the list of what a person must review in a change. That is what `measure-change-review` would then study.

### D8. The seven proofs (P1)

| Node | What is proved, for every input, if the host's calls return | What it takes |
|---|---|---|
| `SendReply` | One message, whose text is its input's; the channel's answer is returned | Like the banking writers |
| `HandleLLMError` | One message, always the same apology; the error's own text is not sent (the author, 27 December 2026; first proved with the text in it) | Written in Rust first |
| `NotifyUser` | One message: fixed wording around the text it was given | Written in Rust first |
| `EscalateToHuman` | One event, naming the ticket it returns and the reason it was given | Written in Rust first; its ticket number changes, below |
| `RecordSeen` | One write per id considered, in order, each with the run's date, and nothing else; the count returned is right | A loop. Assumes fewer than 2^32 ids, since the count is cut to 32 bits |
| `FetchFeeds` | One request per URL listed, in order, and nothing else; each answer or failure is filed under its URL | A loop. A URL off the allowlist stops the node, which is outside the assumption |
| `PublishDigest` | One notification if there are entries and none if not, and it says truly which; the date and ids pass through; **no field adds a line** | The hardest: it renders text |

- **Most of this cannot be said in the graph's language.** `sent.text == in0.text` can. It holds of no message as well as of one, so "one", "in order" and "nothing else" are clauses added at the gate, in Lean, as the
  banking writers' are. For `FetchFeeds` all of it is, since a fetch is not a write. Such a clause cannot be compared, so any change to one stops (D7).
- **"Speaks of what is sent"** is a mark, set by hand, on a clause that reads the log of calls. The build asks for one on each outward node, and checks that the clause names the log. Whether it says enough is for review.
- **`PublishDigest` is mended first**: its link and its date are flattened like every other field, in both bodies. The two bodies also disagree on what is white space (Python's `split` takes `\x1c`, Rust's does not), and are
  made to agree. "Line" means the code points that `ComposeDigest`'s statement already lists.
- **`EscalateToHuman`'s ticket number** comes from Python's `hash`, which is seeded afresh in each process, so the same request gets another number after a restart. It becomes a
  digest of the question, which a proof can speak of. Two questions may still share a number, as now, and the statement does not say otherwise.
- **`LimitBatch`** is an eighth. It acts on nothing outside, but promises at most 20 items (D3), and is Python today. It is written in Rust with the behaviour it has, which
  takes items round-robin across feeds so that a busy feed cannot starve the rest. What is proved: at most 20 items, and each of them one it was given.
  *(Corrected 26 December 2026, while building: this said "the first 20 items it was given, in order", which the body has never done. The body stays; the statement is what was wrong. The fairness between feeds is tested, not proved. Since 27 December the statement also says how many, and that none is given more often than it came.)*
- **What links the proof to what runs.** The four new components are built as shells around the proved core, so what is proved is what runs. They go in a registry of their own, since a Paper 2 test holds
  the first registry equal to that paper's rows. The other four have shipped
  components, one of them Paper 2's evidence. They keep them, and the differential test links the two, over the inputs it tries.
- **On the host tier** none of this is a proof of the Python body that runs there. The report says so on each line.
- **If a proof does not come out**, the node goes on the exemption list with the reason, and the change says so at its close.

The proofs are written by an agent, and the gate trusts neither the core nor the proof.

### D9. In the graph, with a stored copy for closed work

The author, 26 December 2026: contracts and properties live in the graph file, which stays the one source of truth. The recommendation had been a file beside it, because contracts in the graph move published evidence.
How much was then measured, on a copy with trial contracts and an obligations block, over the whole suite with its slow tests:

| | Tests failing |
|---|---|
| Copy without the edit | 0 |
| Copy with it | 46: Paper 2's corpus and figures, Paper 3's registration, the tools of entries 02 to 04, and proofs gone stale |
| The same, with closed work reading the graphs as published (the failing files run again) | 7, all proofs and statements to be made again |

**So closed work reads a stored copy.** The four graphs as they are today are stored under `poc/`, and four modules load them from there: Paper 2's corpus, the registered generation tasks (which entries 02 to 04 build on), and two of entry 04's.
Paper 3's feed corpus does too, for the rule in D6. This is how published papers are already served: from what was published, not from what the source has become. It fits the author's rule of
19 December 2026, that a closed registration is held to its commit and not to the tree.

Two tests keep the copy honest:
- it is byte for byte the graphs at `6d432ef`, the commit Paper 3 describes. Customer support and the platform are the same there as at Paper 2's commit;
- the live graphs differ from it **in contracts and obligations only**. When the wiring of a live graph is meant to change, that test is changed on purpose, and what it says is that the papers no longer describe the live graph.

What a paper reports of components, that their imports are what the graph's grants derive, still reads the live graphs.

*What this costs:* Paper 2's pinned corpus no longer guards the validator on the live customer support graph. D10's corpus does, on the live ones.

The lines of `proofs/overlay.json` for these graphs' nodes move into the graphs, so a contract has one home. Call budgets stay there. That makes the proofs of `ComposeDigest` and `SummariseItem` stale, by the wording of where a line
comes from, and they are accepted again with `make proofs`.

### D10. How it is shown to work

A corpus of planted weakenings and faults, model-free, each pinned to the check that must refuse it: the examples of `measure-change-review`'s D2, the rewiring of D3, one for each kind of stop in D7, and
one for each line of D7's table, which must **pass**. Those are made on nodes with no proof, since an edit to a proved one makes its proof stale. It includes the ones that nothing here refuses, pinned as accepted: a used grant wider than the
request needs, and a model that judges badly. The corpus is ours and is no rate.

`measure-change-review` may not reuse these cases as measured ones, since the checks were built with them in view.

## Order

D5, D2 and D4, D6, D3, then D8 from the easiest proof to `PublishDigest`, then D7 and the report. D7 comes late because its first record should be of graphs that already
state their obligations.

## Risks

- **A statement can be true and say too little.** The build asks that an outward node's statement speak of what is sent, and cannot ask that it say enough. Each of the seven is read by an agent that has
  not seen the body, and by the author in the report.
- **`PublishDigest`'s proof may be long.** `ComposeDigest`'s took 152 lines and `Respond` 307, for simpler text. It comes last and may end as an exemption.
- **The checks may refuse a change that is fine.** A precondition added for good reason stops until accepted. That is the intent, and the cost is one entry.
- **Any edit to these graphs now stops**, unless it is on the short list. If that proves a nuisance, the list grows by deliberate additions.
- **The code grows** by the spike's 300 lines, and by the check for missing obligations, each in a module of its own.
- **It delays Paper 5 and entry 05.** The author has said there is no rush.

## The author's answers, 26 December 2026

1. Contracts and properties live **in the graph** (against the recommendation; D9 is built on this answer).
2. `LimitBatch` is written in Rust and proved.
3. An outward node whose proof does not come out is exempt, with the reason in the report.
4. Properties of a graph are decided by a check on it, fuzzed against runs, and called checked.
5. The graphs held to this are customer support, feed triage and its child. The contradiction check applies to every graph.
