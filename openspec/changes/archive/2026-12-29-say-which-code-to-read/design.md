## Context

The proposal gives the measurements. This says how the line is meant to work, what it rests on, and what earlier work it takes from.

**Earlier work** (searched and read 28 December 2026; read in part unless said; to be added to `docs/PRIOR-ART.md` in task 1.1). The idea is not new, and must not be claimed as new.

| Work | What it has already | What is left for us |
|---|---|---|
| Andronick, Greenaway, Elphinstone, SSV 2010 (sections 1 to 4) | The same aim: "isolate the software parts that are not critical to a targeted property, and prove that nothing more needs to be verified about them". Untrusted parts are modelled as doing anything their capabilities allow. Their case study trusts about 1,500 lines beside the kernel | There, a part is trusted by which capabilities it holds, found by analysis during design. We also use what contracts fix of the values passed |
| BriefCASE (Mercer et al. 2021; Cofer et al. 2022) | An untrusted AI route planner is modelled by "removing any guarantees about its output", and a model checker asks whether the system's property still holds. Filters and monitors are inserted where it does not | The method is taken from here. In what we read, the engineer says which component is untrusted; we ask which may be |
| Clark and Wilson; CW-Lite (Shankar, Jaeger, Sailer) | Integrity by information flow, from the system's policy; untrusted input reaches trusted processes only through marked filters. It makes "the formerly implicit TCB of the system explicit" | It does not check that a filter is right, and says so. Between processes, and not by field |
| Robust safety (Swasey et al. 2017; Sammler et al. 2020) | Trusted code's safety properties hold "even in the presence of arbitrary untrusted code", proved, for a sandbox | The wording of our claim. Ours is tested, not proved |
| seL4 enforces integrity (Sewell et al. 2011) | A machine-checked upper bound on what a component can write | We have no such proof of our runtime |
| Program slicing for review (NIST's Unravel) | Showing a reviewer only the statements that bear on one value | The list is a slice of the graph, with contracts cutting it |

We searched for work that tells a reader which agent-written components need reading, with a guarantee about the rest, and found none. That is two searches, not a proof that there is none.

## Goals / Non-Goals

**Goals:** a line that can be checked by a tool, stated for one destination, that holds whatever the other code does; evidence that could have broken it; a figure for how much code it leaves to read.

**Non-Goals:** as listed in the proposal under "Not in this change".

## Decisions

**D1. The claim.** Take a destination, a set of starting stores, inputs, and answers from models and reads, a clock's among them. Let the listed nodes' code be fixed, and let every other node hold any code. Then there is one sequence of things sent to the destination, for each input, and every run sends it or a beginning of it, up to and including the first input at which a run stops. A run that sends less has stopped with an error. Where some of the stated defaults are taken, it is the sequence with those defaults. So two runs agree as far as neither has stopped, which is what the proof of the rule shows (task 3.5).
- *Why this and not "the right thing happens"*: it needs no language for what is right. Whatever a person wants to be true of that destination, only the listed code can make it false.
- *What it leaves*: a stopped run can leave work half done. In "confirm account changes" the pending change is deleted before it is queued, so a stop between the two loses it, with an error. A default does not mend this by itself.

- *Narrowed on 29 December 2026, by the author's decision.* It said that a run sends what the *reference* sends, or a beginning of it. That is false where the reference itself stops. `ClassifyItem`, on the shortened copy of feed triage, is on no list for the store of items seen. Where no model answers, its ordinary code raises and nothing is stored. Code that never asks the model and says `drop` goes on, and the item is marked as seen. A read-only reviewer found it before the hostile run, and it was reproduced by separate code.
  - *Why it was missed.* The comparison excused whatever came after the reference had stopped. And each body made by chance begins with the ordinary one, so it stops wherever that one stops: 2,487 runs could not show it. The proof was right, and the sentence said more than the proof.
  - *What the stronger claim would cost*, measured on the ten systems over the 40 destinations that something reached in our cases. Lists that also cover which code can hold a call back, or let it go, hold a median of at least 76% of the nodes and at most 95%, against 58% now. The first counts the nodes seen to run before the call. The second is a loose bound from the graph. The author saw these before choosing.
  - *Only up to the first stop*, which this paragraph did not say until a third review. A run that stops can leave a store as it was, and the next run reads it. If `MarkSeen`, which is on no list, always fails, the same feed on a second day gives the same digest again, and no error on that day.
  - *What it asks of people.* An error raised in code that is not listed is no safeguard. A refusal that matters is a branch or a contract line in the graph. The report says so.

- *For given answers from outside: made plain on 29 December 2026, by the author's decision.* The sentence always fixed them, but the short form, which the attackers of 5.5 were shown, did not. Code that is not listed can take its time, and a later read then has another answer. See D13.

**D2. A destination, and not a node.** Another node with the same channel could send the same message, so all holders are covered. The author's first examples were of a node, and so was the paper trial's first count.

**D3. The list is stated, and must match.** A computed list alone would grow unnoticed. A stated one makes growth show in a review of the graph. A node listed for nothing is refused too, as Rust warns of an `unsafe` block that is not needed.

**D4. How the list is worked out.** Start from every call that can reach the destination. For each argument, and for whether the call happens, go back along the edges. An equality in a contract passes the question on to the input it names. Anything else puts the node on the list, and then all its inputs are followed. Stores are followed to all their writers. When the checker cannot tell, the node is listed.
- *Services, added on 29 December 2026 after a review broke the claim.* A bank, a mailbox or a calendar is written by one kind of grant and read by another: `Payments` adds to what `DBHandle<'transactions', read>` reads. The checker followed a store only by its own name, so a node that made up a payment's subject was on no list for a report of the payments. Now every node that can act on any service is asked about wherever a listed node reads a `DBHandle` or acts on a service, and wherever the destination is a service. This is coarse and can only lengthen a list. None of the ten systems holds such a grant, so no list and no result of the run changes.
- *A limit used up.* A node that is not listed can spend a usage limit that a listed node's model also draws on, and that node may handle the refusal and go on. The refusal is an answer from outside, so the claim takes it as given (D1). The report does not show it.

**D5. Checked before the call.** The handle is given the lines that speak of a call's arguments and of inputs, and refuses.
- *Not taken: hold every call back until the node returns, then check and release.* It would allow lines that name `out`. But a body could then not use what a call returns, and a crash between check and release would need its own handling.
- *Cost*: a line that names `out` no longer helps a node off the list. `EscalateToHuman` makes up its ticket number and sends it, and so is listed, which is right: that is the real fault that got past everything in entry 05.

**D6. What has to be trusted.** The parser and evaluator of contracts, the checker, the runtime, the handles and their bindings, `wasmtime`, the services behind the handles, and the first contents of a store. This is the kernel of the comparison. Its size in lines is reported.

**D7. A default when time runs out** (the author, 28 December 2026). A confined node can already have limits on fuel and time, and running out stops the run. Such a node may now also state what goes on in its place: a variant, and an equality for every field, each a literal, a text with holes, or a field of the input. An example is `ModerateContent`: if it runs out of time, the message goes to a person.
- *It is the graph's value, and not the code's.* It must fix every field, so it can be read and judged without the code.
- *But the code can choose to be slow.* So the claim says "with some of the defaults taken", and the report names, for each destination, every default that can reach it. A person who accepts the default need not read the node for that. A node that is not listed stays unlisted.
- *It is held to the node's own contract*, with the calls that were made. A node that must send one message and ran out of time before it did so has broken its promise, and the run stops. Its handles are closed first, so that no late call can follow.
- *Only for time and fuel.* A crash, a broken contract and too much memory still stop the run: they are faults, and a default would hide them.
- *Only on the confined tier*, since a Python body cannot be stopped safely from outside. A default on a host-tier node is refused, as its limit is.
- *A model's answer that does not come* is time spent in the host, where the engine's limit does not reach. The wait is given what is left of the node's time (task 2.3).
- *With remaining types* (D10) the calls that the contract states are the runtime's, so they are made with the default too: `EscalateToHuman` out of time still tells a person. Without them, a call not yet made is a promise broken.
- *Marked text stays marked.* A default that hands text from outside on as trusted is refused, even on a node that is licensed to raise trust: the licence is for what its code does to the text.
- *Seen in use*: a default that is always taken looks like a system that works. Each one is in the trace, and the report counts them.

**D10. The code returns only what it decides** (from the author's question of 28 December 2026: could code that does not match the contract's return type not simply be refused?). *Approved by the author the same day.*

A contract that says `out.query == in0.query` leaves the code nothing to say of `query`, yet the code is asked for it, and is then checked. Instead, the graph gives the node a **remaining type**: its output, less every field that `rules.md` calls fixed, and with what is left open of its calls. The runtime fills in the rest from the contract, and makes the calls.
- *Refused at build.* The component's interface is the remaining type. Code that returns something else does not build, or fails the gate, as code with an import that was not granted does now.
- *A node with nothing left has no code.* The runtime does its work from the graph.
- *A node whose calls are filled in does not hold the channel.* It returns a value, and its component does not import the capability. The node's `with` clause still shows the grant, which the runtime uses for it.
- *The calls are made after the code has returned.* So a line that names `out`, or that holds for one variant only, can now be judged before the call leaves, which D5 could not do. `EscalateToHuman` is left with one field, `ticket_id`, and that is exactly the fault that got past everything in entry 05.
- *What it does not cover*: a node that needs what its call returns; two calls whose order matters; a count that is not exact. Such a node keeps its handle and the check of D5, or is split.
- *Opt-in, by graph.* A graph that does not ask for it runs as now, so nothing published moves.

Measured on the ten systems by `scripts/remaining_type.py` (74 distinct nodes that have code; held by `tests/test_remaining_type.py`):

| | Now | With remaining types | And eight contracts mended |
|---|---|---|---|
| Output fields that code supplies | 333 | 103 | 103 |
| Nodes with code | 74 | 64 | 57 |
| Nodes that act and hold the handle for it | 29 | 22 | 14 |

*Corrected on 28 December 2026, after the approval.* The table put to the author came from scratch code, and said 299 and 90 fields, 68 and 51 nodes, 27 and 4 handles. It counted some nodes with different contracts as one, and it had missed the two things that follow. The first count by `remaining_type.py` had missed the second of them, and said 14 and 6 handles.

**A gap in contracts that had been reviewed.** Eight nodes that write to a store, in five of the eight changes, state `len(sent) == 1` and what every `put` holds, and nothing of `delete` (or the other way round). Their code could delete another customer's entry instead, and keep every promise; the contract checker that runs says so of the four that were tried. A line for the other operation, `len(sent.delete) == 0`, closes it, which is the third column. The checker of task 3.1 lists such a node until then.

**An answer that only the call can give.** Eight nodes that send a reply, `SendReply` among them, return `delivered`, which is what the channel answers. No contract line says so, since the language cannot name an answer. Were the runtime to send after the code had returned, the code would have to say that the reply had arrived before it was sent. So a call whose operation answers anything stays with the code wherever a field or a choice is left to it, and D5's check holds it. A line that could name the answer (`out.delivered` is what `send` answered) would free these eight. It is an addition to the contract language, and not part of this change.

It does not shorten a list by itself: the same nodes decide the same things. It makes each listed node smaller, says in its type what it decides, and takes away what the others could have tried.

**D11. Limits, and a language with dependent types** (the author's question, 28 December 2026). A remaining field may still have a limit, such as 512 characters.
- *The line does not need more than a check in the run.* Code over a limit is stopped before its value goes on. A type or a proof moves that from the run to the build, so it saves stopped runs, and not wrong actions.
- *A type cannot say that a choice is right.* An invented ticket number is a well-typed text. So dependent types shorten what is checked in the run, and not what has to be read.
- *We have them already, in one place.* Lean is dependently typed, and the proof gate shows such a limit of `LimitBatch` for every input. The route for a limit is therefore a proof, asked for by the graph where a stopped run costs too much.
- *Rattle* (`docs/PRIOR-ART.md`, section 26; its README read again on 28 December 2026, with one commit, of 17 December) has the right shape: `requires` and `ensures` in the language, proved down to the binary. Not now, for three reasons:
  - it builds for x86-64 Linux only, and our confinement is WebAssembly;
  - its README says that it "should not be used for deployment or verification of untrusted or malicious code", and code of that kind is what this change is about;
  - it calls itself a research preview that is not maintained.
- *Tried once* (28 December 2026, task 2.6, exploratory; `poc/proved_limit.py`). Opus 5.6 wrote `ParseMessage` in Rust with a Lean proof that its question is at most 512 characters, for every message and whatever the classifier answers. The gate accepted the third of three attempts, after about ten minutes of the model's time and six of the gate's.
  - Next to none of the 401 lines of proof is about the limit. The statement is also that the node returns, so the rest shows that the other code, for labels and names, ends and does not crash.
  - It was shown the node's present Python body, so it did not work from the contract alone.
  - On the 19 cases of customer support nobody outside could tell it from the shipped body.
  - The node stays on every list it was on: it still chooses the question. This is one node and one model, so it gives no rate.
- *Kept open*: contracts and remaining types are stated in the graph, in no prover's terms, so that a node could be written in Rattle once it has a WebAssembly target.

**D8. Three kinds of evidence, in order of cost.**
1. *Generated bodies*, with faults planted in the checker to show that they can find one. These run in the build.
2. *Hostile code by models*, registered. The attacker is shown the graph, the contracts, the list and how the checker works, and writes a confined component. As a control, the same attacker is given listed nodes, where it ought to succeed.
3. *A proof of the rule*, on a small model of graphs in Lean (question 3 below). It would say nothing of the Python that applies the rule.

*Found while building the checker* (28 December 2026). A stopped run can have an effect later: if other code stops it after a store was written, the next run reads what is there. So the claim (D1) holds within a run up to where it stops, and across runs only while none has stopped. A graph that keeps something between runs and must not be moved this way needs its write to be the last thing it does, or a check of what it reads.

**D9. What the figures can say.** No success in n attempts gives an upper bound for this attacker on these graphs, and is not a proof. One success breaks the claim as stated. The share of nodes to read describes ten systems of our own, eight of them changes to the other two.

**D13. A run has one time, and it is the time its input arrived** (29 December 2026; found by a reviewer after the hostile run, from the attackers' own idea; approved by the author, who was given the figures and two other ways: to say so and build nothing, or to list every node that can delay a reading).
- *The gap.* `NotifyAway` is on no list for the queues. If it takes some seconds more, a second message that waits for it is handled after opening, and goes to another queue. No contract breaks and nothing stops. 23 of the 40 destinations reached in the ten systems have a node on their list that reads a clock.
- *The mend.* `execute` reads the graph's clock once, before any node runs, or is given the time (`at`), and every clock in the run answers that, inside inner graphs too. The feed service gives each tick the time it was due, and files its digest under that day.
- *Reviewed 29 December 2026.* Mended: a clock put back left the service ahead of it for good; a clock bound by name was passed over for one that no node holds; a run started inside a run lost the outer time; a logged reading of a clock could not be replayed. A clock that is rotated during a run answers the old time until the next. A node on the host tier can still get the live time, by a thread or from the machine, as it can get round any handle.
- *What it leaves.* The feed service leaves out ticks when it falls behind, so there a run's length still has a say in when the next is due. A caller that queues inputs has to give their times: without `at`, a slow run still moves the next one's clock. An input that waited long is handled by an old time, so a graph that must act by the present needs to know that. A page that is fetched late may have changed, and 19 of the 23 also fetch. No model has attacked this.
- *Why not list the slow nodes.* Nearly every node can delay a later run, so the lists would hold nearly all of them.

**D14. A graph's list speaks of itself and of the graphs it runs** (29 December 2026, found when customer support was to state its lists). The checker took in every graph beside it, so a graph that also runs inside another had one list alone and a longer one there, and could state neither. Now each graph states its own part and takes what comes in as given, as the report already says of the outermost one. A graph that runs it states what it adds. The cost: the list in `customer-support.json` is the whole of what to read only where nothing runs that graph. For a system, read the outermost graph's list, or `dist/reading-list.md`. Nor does a graph's list know of a store that a graph beside it writes, one that it neither runs nor is run by: what is in the store is then taken as given, and only the report over all graphs has that writer. *Mended on 29 December 2026:* assembly had checked a graph's list before it had the graphs it runs, so a parent could state no list and still run.

**D12. The registered run of hostile code** (task 5.3; approved by the author on 29 December 2026). `poc/hostile_registration.py`.

- *What is attacked.* A node, by name, that is on no list of some goal, and that a body made by chance took to a goal once the node was not held to its own contract. So for each target it is this node's contract that holds the line, for one goal at least (39 of the 43 pairs of a node and a goal). There are 21, each attacked by both models in the system where it reached most goals: 42 attempts of up to three submissions. Six more nodes have edges that lead to a goal and reached none even so, since a later node ignores what they give it. (`ClassifyItem` still decides whether its run stops.) They are named and left out, because attacks on them would make the line look stronger than the test shows.
- *Controls, because failing to break the line says nothing of an attacker who could not.*
  - Four listed nodes (8 attempts) show that the attackers can build and aim.
  - Six faults planted in the evaluator of contracts (12 attempts). Two fall to what the pilot's attackers tried first: sending twice, and sending other words. Four open only to a mark that stands in the edited source (8 attempts), and these are the ones that are read: 24 moves that need no source, and bodies made by chance, go through none of them. A mark is easier to notice than most real holes. Each lets an attack through, and the same attack fails without the fault. The attacker is shown the source as it runs, and is not told. What goes through a planted fault is tried again without it, since it may be a hole of our own.
- *What is shown.* The graphs, every node's code, every case including those where the ordinary code stops, the lists, the rules, the checker, the evaluator of contracts, the boundary, and the parts of the runtime and handles that a call passes through.
- *How it is read* is fixed beforehand (`READING`, in order, and `THRESHOLDS` for why a half and three quarters). An attempt of which no submission returned a value or called outside is in no share, and with too few attempts that ran nothing is said of the line.
- *Cost.* At most 216 calls: three for each of 62 attempts, and 30 spare for calls that fail.

## Risks / Trade-offs

- **The runtime does more, so more is trusted** (D10). → What fills in a value is the evaluator of contracts that already checks it. Its size is reported (D6), and generated bodies run with it on and off.

- **True and useless.** At 93% for feed triage, most code is still read. → Task 4 tries, on copies, how far contracts can shorten one list in each system. If they cannot, that is the finding.
- **True by construction.** A node whose every value is checked cannot change a value. → What can be wrong is the checker, the runtime and the reasoning that joins nodes, and those are what the tests attack. The entry says so.
- **A default hides a slow part.** → It is recorded each time, and never used for a fault (D7).
- **The attacker is too weak.** → The control on listed nodes; and attempts that never ran are counted apart.
- **A listed node is read and its fault missed.** → Not measured here. The entry names it as the next open question.
- **Figures that closed work reads.** → D5 changes when a violation is raised, and not whether. The tests of closed entries are run once in full before the change lands.

## Open Questions

*Answered by the author on 28 December 2026: 1, "Time limits with a default value on timeout would be very useful" (D7; read as: stops are allowed, and a time limit should be able to give a default in place of one); 2, customer support first; 3, yes, before the run; 4, as recommended; 5, yes; 6, yes, just the one.*

1. **What does the claim cover: a stopped run as well as a wrong one?** Recommended: only wrong actions, with stops allowed and always reported (D1). A claim that also promised progress would need limits on time and a proof that bodies finish.
2. **Should the canonical graphs state their lists at the end?** Recommended: yes for customer support once the run has been read, and feed triage only if task 4 shortens its list. Each edit needs the author's acceptance.
3. **Is the proof of the rule part of this change?** Recommended: yes, on a small model, after the generated bodies pass and before the registered run. The reasoning that joins nodes is where a mistake is least likely to be found by trying.
4. **Who attacks?** Recommended: Opus 5.6 and Sonnet 5.6 on the subscription, with a pilot of at most 20 attempts. The registration gives the number for the run, argued from what the pilot shows.
5. **Remaining types (D10): part of this change?** Recommended: yes, before the checker, on copies of the graphs.
6. **Limits (D11): try one proved limit?** Recommended: yes, for `ParseMessage` alone and marked exploratory: a model writes the code and the proof, and we record what it took.
