**Status: proposed, and approved by the author on 28 December 2026**, with two additions of theirs: a time limit with a default value, and code that returns only what its contract leaves open. The run against hostile code needs a separate approval of its registration.

## Why

Paper 1 says that people review the graph and do not routinely review generated code. Notebook entries 02 to 07 show that this does not hold in general: with contracts and acceptance checks in place, 16% of harmful mistakes in entry 05 got past everything, and 82% broke no contract. The author asked for a line in the sand: where the code must be read line by line, and where a well-defined graph is enough whatever the code does, as with safe and unsafe code in Rust or user mode and kernel mode in an operating system.

**The line proposed.** It is drawn for one destination at a time (a queue, a customer's channel, a store), and not for a node once and for all:

> The graph names the nodes that decide what reaches this destination. For given answers from outside, no code in any other node can change what is sent there, or in what order, up to and including the first input at which a run stops. Other code decides at most how far a run gets: it can stop a run with an error, go on where an error was meant to stop it, or run out of time, and then the default that the graph states is used and recorded.

*Narrowed by the author twice on 29 December 2026.* It holds for given answers from outside, those of a clock among them (D13). And it had said that other code can at most stop the run. A review before the hostile run broke that (design D1). So a refusal that matters has to be stated in the graph: an error raised in code that is not listed protects nothing.

A checker works the list out from the graph and its contracts, and refuses a graph whose stated list differs. So the list does for a graph what the keyword `unsafe` does in Rust: it says where to read.

**What a trial on paper found** (28 December 2026, at `7501715e`; no model called; the two base systems and the eight changed ones of entry 05; scratch code, not reviewed):

- Entry 05's 35 harmful mistakes that got past everything were all in nodes whose contracts leave something to the code: 14 in ordinary code, 21 in nodes that call a model. None was in a node whose contracts fix all it does. This was seen after the fact, and is close to true by definition.
- Of the 9 harmful mistakes that were in fully fixed nodes, contracts caught all 9. **Seven were in nodes that act, and there the wrong call had already gone out**, since a promise about a call is checked after the node returns.
- How much code decides what reaches a destination, over all of a system's nodes:

| Systems | Destinations | Median | Least | Most |
|---|---|---|---|---|
| Customer support and its four changes | 31 | 38% | 8% | 100% |
| Feed triage and its four changes | 14 | 93% | 62% | 100% |

  Destinations that a change left alone are counted again in each system. *Corrected on 28 December 2026, after the approval: the first count gave 12 mistakes and 90%. It had taken `RouteItem` as fixed, whose contracts let its code choose the branch (`rules.md`, the row on routes).*
- For "an account change is queued only after the customer says yes", 3 nodes of 24 decide within one run, and 6 once the store that an earlier run wrote is followed. The first count given to the author was two, which was wrong.

*These are the trial's figures. The checker, once built and reviewed, gives 9 of 24 for the last, and a median of 95% for feed triage (tasks 3.1 and 4.1).*

So the line looks as if it can be drawn, it needs one change to the runtime, and it is worth something for one of the two systems and little, as it stands, for the other. Whether it holds against code written to break it has not been tried.

## What Changes

- **A promise about a call is checked before the call leaves**, on both tiers. A call that breaks it is refused and the run stops.
- **A time limit may state a default value.** When a confined node runs out of time, the value that the graph states goes on in place of its output, and the trace says so. Without one, running out stops the run, as it does now.
- **The code returns only what it decides** (added and approved on 28 December 2026). Where a contract fixes a field or a call, the runtime fills it in or makes it, and the code's interface holds only what is left. A node with nothing left has no code.
- A graph may state, for a destination, the nodes that decide what reaches it. A checker works out the list, following contracts field by field and stores from one run to the next, and refuses a graph that states another.
- A report for each destination: the nodes to read, why each is on the list, which of them call a model, and what else has to be trusted, and which defaults can be taken.
- **Tests that call no model**: generated bodies that do whatever a node's grants and types allow, put in place of every node that is not on a list.
- **A registered run**: models are asked to write hostile code for nodes that are not on a list. One success breaks the claim.
- An exploratory look, on copies, at how far a list can be shortened by better contracts.
- Notebook entry 08.

Not in this change:

- any claim that the listed code is right, or that reading it finds its mistakes. The change says where to read, not how well reading works;
- any claim that the graph asks for the right thing, or that a model judged well;
- how far a run gets. Other code can still stop a run, go on where an error was meant to stop it, or run to its time limit;
- timing and other covert channels, and confinement at the level of memory;
- nodes on the host tier, where a body can reach past its handles. There the list is reported as holding by discipline only;
- splitting a model's judgement from the code around it as a new kind of node. The report shows where that would help;
- the canonical graphs, until the run has been read. Stating lists in them is the last task, and needs the author's word;
- **Paper 5.** The author wants it to be about the experiments that led here. It is planned in a change of its own once this run has been read, so that it does not end on an untested idea.

## Capabilities

### New Capabilities

- `trusted-code-boundary`: which nodes decide what reaches a destination, how that is stated and checked, and the evidence that no other code can change it.

### Modified Capabilities

- `signal-graph-runtime`: a promise about a call is checked before the call leaves.
- `resource-budgets`: a node that runs out of time may give a default that the graph states.

## Impact

- `scripts/`: a new stdlib-only checker beside `graph_obligations.py`; `graphs/schema.json` gains two optional fields.
- `poc/`: the handles and the confined tier's bindings, where a call crosses; a new harness for the generated and the hostile bodies.
- No published figure may move: `tests/test_paper2_figures_pinned.py` and the closed entries' tests hold that.
- Models are called on the subscription only, and only after the registration is approved.
