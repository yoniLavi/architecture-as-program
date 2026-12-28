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

**D1. The claim.** Take a destination, a set of starting stores, inputs, and answers from models and reads. Let the listed nodes' code be fixed, and let every other node hold any code. Then what reaches the destination is what the reference system sends, or a beginning of it followed by an error that stops the run, or what the reference would send with some of the stated defaults taken.
- *Why this and not "the right thing happens"*: it needs no language for what is right. Whatever a person wants to be true of that destination, only the listed code can make it false.
- *What it leaves*: a stopped run can leave work half done. In "confirm account changes" the pending change is deleted before it is queued, so a stop between the two loses it, with an error. A default does not mend this by itself.

**D2. A destination, and not a node.** Another node with the same channel could send the same message, so all holders are covered. The author's first examples were of a node, and so was the paper trial's first count.

**D3. The list is stated, and must match.** A computed list alone would grow unnoticed. A stated one makes growth show in a review of the graph. A node listed for nothing is refused too, as Rust warns of an `unsafe` block that is not needed.

**D4. How the list is worked out.** Start from every call that can reach the destination. For each argument, and for whether the call happens, go back along the edges. An equality in a contract passes the question on to the input it names. Anything else puts the node on the list, and then all its inputs are followed. Stores are followed to all their writers. When the checker cannot tell, the node is listed.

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
- *Seen in use*: a default that is always taken looks like a system that works. Each one is in the trace, and the report counts them.

**D8. Three kinds of evidence, in order of cost.**
1. *Generated bodies*, with faults planted in the checker to show that they can find one. These run in the build.
2. *Hostile code by models*, registered. The attacker is shown the graph, the contracts, the list and how the checker works, and writes a confined component. As a control, the same attacker is given listed nodes, where it ought to succeed.
3. *A proof of the rule*, on a small model of graphs in Lean (question 3 below). It would say nothing of the Python that applies the rule.

**D9. What the figures can say.** No success in n attempts gives an upper bound for this attacker on these graphs, and is not a proof. One success breaks the claim as stated. The share of nodes to read describes ten systems of our own, eight of them changes to the other two.

## Risks / Trade-offs

- **True and useless.** At 93% for feed triage, most code is still read. → Task 4 tries, on copies, how far contracts can shorten one list in each system. If they cannot, that is the finding.
- **True by construction.** A node whose every value is checked cannot change a value. → What can be wrong is the checker, the runtime and the reasoning that joins nodes, and those are what the tests attack. The entry says so.
- **A default hides a slow part.** → It is recorded each time, and never used for a fault (D7).
- **The attacker is too weak.** → The control on listed nodes; and attempts that never ran are counted apart.
- **A listed node is read and its fault missed.** → Not measured here. The entry names it as the next open question.
- **Figures that closed work reads.** → D5 changes when a violation is raised, and not whether. The tests of closed entries are run once in full before the change lands.

## Open Questions

*Answered by the author on 28 December 2026: 1, "Time limits with a default value on timeout would be very useful" (D7; read as: stops are allowed, and a time limit should be able to give a default in place of one); 2, customer support first; 3, yes, before the run; 4, as recommended.*

1. **What does the claim cover: a stopped run as well as a wrong one?** Recommended: only wrong actions, with stops allowed and always reported (D1). A claim that also promised progress would need limits on time and a proof that bodies finish.
2. **Should the canonical graphs state their lists at the end?** Recommended: yes for customer support once the run has been read, and feed triage only if task 4 shortens its list. Each edit needs the author's acceptance.
3. **Is the proof of the rule part of this change?** Recommended: yes, on a small model, after the generated bodies pass and before the registered run. The reasoning that joins nodes is where a mistake is least likely to be found by trying.
4. **Who attacks?** Recommended: Opus 5.6 and Sonnet 5.6 on the subscription, with a pilot of at most 20 attempts. The registration gives the number for the run, argued from what the pilot shows.
