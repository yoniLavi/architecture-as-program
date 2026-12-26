# Measure the review of a change

**Status: proposed 26 December 2026, not approved.** The author asked for this proposal after Paper 1
was reread against everything built since. Its claims about existing code were checked against the code the same
day, and the design corrected (design, "What the code can and cannot do"). Nothing is implemented before task 0.1, and the measured run
needs the author's approval of its registration as well (task 5.6).

## Why

Paper 1 says how people would work: "Humans review graph transformations; they do not routinely
review generated code" (§2), and its workflow starts from a request to change a system (§5.2). The
programme has measured the parts around that sentence and never the sentence. State at a990a737:

| What the claim needs | What is known |
|---|---|
| A node cannot exceed its grant | Held for confined nodes by the derived gate (Papers 2 and 3) |
| Reviewing a graph finds excess authority | Paper 4: on whole new graphs, the reviewer caught 17 of the 76 trials with a widened grant |
| Agents write bodies to a specification | Entry 02: 46 of 48 trials passed the proof gate, on small nodes |
| Contracts stand in for reading a body | Entry 03: something can be said of 23 of 35 silent defects at best. Entry 04: models state contracts that catch 1 of 106, or 42 when told what was decided |
| **Reviewing a change to the graph does the work of reviewing the change to the code** | **Not measured** |

Two gaps meet here:
- **Nearly all the evidence starts from a blank page.** The vertical slice edited a graph for a
  developer's request, on a few units and unregistered. Most real work changes a system that exists.
- **Entry 04's decisions were written from finished code**, so its 42 says nothing of what an
  architect's own notes would do. Here the decisions are written before any code exists.

A short search on 26 December 2026 found arguments for reviewing intent instead of code, and no
controlled comparison of the two (design, "Prior work").

## What changes

- **Change requests on two existing graphs**, customer support and feed triage. For each, an
  architect model edits the graph and writes its decisions and contracts. Only then does a
  developer model write the bodies.
- **Each change exists clean and with one planted fault**, of four kinds: authority, flow, contract,
  and body only. A fault that the validator or the import gate stops is not put to a reviewer.
- **Three views of the same change**: the graph's change, the code's change, and both, each
  with the same request and decisions.
- **Reviewer models report findings and a verdict.** A catch is decided by where the fault is, by rule,
  and false alarms on clean changes are counted beside it.
- **The architect's own contracts are run** against the faulty bodies. That is what the graph side has
  to offer on a fault its reviewer cannot see.
- **Registered, then run, then closed in notebook entry 05**, under AGENTS.md's five steps.

## What each result would mean

| Result | What it says |
|---|---|
| The graph view catches graph faults about as often as the code view or more (within a margin fixed at registration), with no more false alarms | Paper 1's sentence holds, for model reviewers, for what the graph states |
| The code view catches them more often | The graph is not the better place to review even what it states, and the sentence needs withdrawing or narrowing |
| Both together beat either | The graph adds to code review and does not replace it |
| The architect's contracts catch few body faults that the code view catches | Behaviour still has to be reviewed in the code, whatever the first row says |

## Not in this change

- **No human reviewers.** The claim is about people and the reviewers are models: a proxy, said wherever
  a result is.
- No claim about malicious authors. Faults are planted as mistakes, with no cover story.
- No new form in the contract language, no visual diff viewer and no new inspector feature.
- No replay debugging, principals, CHERI or soundness proof. The paper names them as open.
- No paid API. No change to a published paper, a closed entry, the canonical graphs in `graphs/`, or
  the frozen travel and Slack library.
- **No paper.** Whether and how to write Paper 5 is decided after the entry closes.

## Capabilities

### New Capabilities

- `change-review`: how changes to a graph and its code are made, faulted, shown to reviewers in
  matched views, scored and reported.

### Modified Capabilities

None. The validator, the import gate and the mutation tool are used as they are. The architect is not: today's
writes graphs from the AgentDojo node library and writes no contracts, so the edit step is new code.

## Impact

- New modules and records under `poc/`: an architect's edit step, a developer step that takes nodes and records
  nobody has built, and cases for them. Reused in parts: `poc/architect/`, `poc/generation/`, `poc/slice/developer.py`,
  `poc/sandbox/interfaces.py`, `poc/{seeder,observe,authoring_judge,belief,withheld,records,llm}.py`.
- Changed copies of the two graphs, kept with the experiment's records.
- A registration file and `notebook/05-…/`.
- Model calls on the author's subscription, through `ClaudeCLIBackend`.
- Pins that must not move: Papers 2 to 4's figures, and entries 01 to 04's records and data.
