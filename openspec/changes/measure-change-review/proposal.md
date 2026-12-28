# Measure the review of a change

**Changed 27 December 2026, after the trial, and approved by the author that day** (design, "Changed after the trial", which holds where the text below differs). The
registered run asks one question: **if people review only the graph, what stops a harmful mistake in the code?**

- 12 new requests on the same two systems, changed by an architect and a developer model as in the trial.
- Mistakes are planted in code only. Two judges, who see what the system did and no code, say which are harmful.
- The result is the share of harmful mistakes that neither the graph's contracts nor acceptance checks written without sight of the code stop.
- No reviewer is asked. The comparison of views below was run as the trial, and is reported as exploratory.
- The run still needs an approval of its own (task 5.6).

**Status: revised 27 December 2026 to stand on `close-missing-obligations` (archived that day), and approved by the author the same day.** What the revision
changes, and the author's three answers, are in the design, "Revised after the obligations". The registered run needs an approval of its own (task 5.6).

**As proposed 26 December 2026.** The author asked for this proposal after Paper 1
was reread against everything built since. Its claims about existing code were checked against the code the same
day, and the design corrected (design, "What the code can and cannot do"). Nothing is implemented before task 0.1, and the measured run
needs the author's approval of its registration as well (task 5.6).

## Why

Paper 1 says how people would work: "Humans review graph transformations; they do not routinely
review generated code" (§2), and its workflow starts from a request to change a system (§5.2). The
programme has measured the parts around that sentence and never the sentence. State at a990a737:

| What the claim needs | What is known |
|---|---|
| What a graph states of itself is held to | Since `close-missing-obligations`: seven outward nodes proved, and any change that is not known harmless stops the build. A stop is not a judgement: right and wrong changes both stop |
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

- **First, with no model asked: what the stated obligations refuse.** The same planted mistakes go through the build's checks, and
  each is refused outright, stopped until someone accepts it, or passed in silence. Only the last two are left to a reviewer.
- **Change requests on two existing graphs**, customer support and feed triage. For each, an
  architect model edits the graph and writes its decisions and contracts. Only then does a
  developer model write the bodies.
- **Each change exists clean and with one planted mistake**, of three kinds: authority, flow and code. Only mistakes with an
  impact outside the system count, and that is found by running it, not by reading its code. Wider authority always counts.
  A mistake that a machine check stops is not put to a reviewer.
- **Three views of the same change**: the graph's change, led by the differences that the build asks someone to accept; that and what the system was observed to do; and the code's change with
  the same observations. Each has the same request and decisions.
- **Reviewer models report findings and a verdict.** A catch is decided by where the mistake is, by rule,
  and false alarms on clean changes are counted beside it.
- **The architect's own contracts are run** against the faulty bodies, and what they catch is reported beside the reviewers.
- **A small unregistered trial first**, of 4 requests. Then the author decides on a registered run, under AGENTS.md's five steps.
  Either way it is closed in notebook entry 05.

## What each result would mean

| Result | What it says |
|---|---|
| No more gets past the graph side than past the code side (within a margin fixed at registration), with no more false alarms | Paper 1's sentence holds, for model reviewers who have also seen the system run |
| More gets past the graph side, and it is mostly code faults | Behaviour still has to be reviewed in the code, or seen in more runs, whatever the graph shows |
| More gets past the graph side, authority and flow included | The graph is not the better place to review even what it states, and the sentence needs withdrawing or narrowing |
| The graph alone does much worse than the graph with the effects | It is running the system that replaces reading the code, and not the graph by itself |

These are for a registered run. The trial supports none of them.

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

- `change-review`: how changes to a graph and its code are made and altered, how harm is judged, what
  stops a harmful mistake, and how the earlier trial of reviewers was kept apart.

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
