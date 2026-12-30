## Context

See the proposal. The checker is `scripts/deciding.py`: from a destination it asks backwards what decides each call, each value and each way. A listed node "decides", and then all its inputs are asked about. The claim is for given answers from outside, up to the first stop, and for nodes that run confined.

**What others do** (searched 30 December 2026; the pages were read through search results alone, and are to be read in full before any paper cites them).

- *SPARK's `Depends`* states which inputs each output rests on, and flow analysis checks that it is correct and complete. *ACSL's `\from`* says the same of C, and Frama-C compares it with what its From plugin infers. Both check the code. We cannot: the point is not to have to read it, and a body may be in any language.
- *AWS Step Functions* narrows what a state receives (`InputPath`, `Parameters`) and puts the task's result in place itself (`ResultSelector`, `ResultPath`). So the platform does it and the task's code is not asked.
- We take the first pair's statements and the last one's way of holding them.

## Goals / Non-Goals

**Goals:** shorter lists by saying only what the runtime can hold; to know what that is worth before building it.

**Non-Goals:** a proof about bodies; following information through timing; shortening lists by a looser rule.

## Decisions

**D1. A statement counts only if it is enforced.** That is the existing rule for lists, and it decides the form of both. A `uses` that a body could break unseen would be a promise about code that nobody read.

**D2. `uses` is held by handing over less.** The code gets the named fields, and in place of each other field a fixed blank of its type. So what it does cannot rest on them. If the statement is wrong the node works with a blank, and its output may be wrong, but the list is not. Contract lines are still checked by the runtime on the whole input. A node whose contract hands on a field that it does not use is served by the remaining types, by which the runtime and not the code supplies what the contract fixes.

**D3. `uses` changes one question of the checker.** For a listed node it asks what decides the fields that are used, and not the whole input. Whether the node runs is asked as before.

**D4. `got` speaks of one call.** A line that names `got.OP` needs `len(sent.OP) == 1`, or it is refused: with several calls it would not say which answer. The runtime keeps the answer as it passes the handle, and compares before the output leaves the node.

**D5. `got` moves the question, and does not end it.** The answer rests on what was asked and on what the service held. So the checker asks what decides the call's arguments, and whoever may have written to that service before. Where the graph does not state the call in full the node's code chose the question, and it stays listed. This is the strict reading; entry 10's kindest figure left both out.

**D6. A model is a service here, with one difference.** Its answer is given, as the claim has it, and the prompt is the question. So a node that asks a model is taken off a list only if its graph states the whole prompt as a text with holes. The report counts these apart, since a reader may trust a database's answer and not a model's.

**D7. First stage: the worth, on the workflows we have.** The translator takes both statements as classes that can be left out, like entry 10's promises. `uses` comes from a step's settings, for kinds and operations where n8n's code uses nothing else. **Tried on n8n's own code:** the fields that no setting names are changed, and what the step gives (apart from what it hands on) and sends must stay the same. The case with the empty Google sheet is in the trial, and must be seen. `got` is stated for the steps that are promised one result, under D5. Reported: each alone, both, each with and without entry 10's promises, models apart, and the count of steps that each could be stated of.

**D8. No stop.** The proposal had one here, with a guide: a shorter list in at least half of the workflows and a median of 65% or less. The author chose to build straight after measuring. The guide stays as a yardstick: the report says whether the figures meet it, and the rough ones (66 of 118, 62%) were known when it was written.

**D9. Second stage.** The language, the checker and the runtime on both tiers. The model of the rule in Lean gets both cases before the checker is relied on. Attack cases by hand for each: a body that reads a blank as a signal, an answer swapped for an earlier one, two calls where one is stated, a refused call. Then our own graphs state what is true of them, and their lists are worked out again.

**D10. How it was built, where D2 to D6 left it open.**

- **The key is `given`, not `uses`.** The node library already has a `uses` on each node, and a bind has another. `given` also says what the runtime does. `[]` is nothing, `in0` the whole input.
- **A second list of calls, `asked`.** `sent` holds the calls that act outside, and reads of a store and questions to a model are not among them. Without a way to speak of those, `got` could be used for a web page alone. Adding them to `sent` would change what `len(sent) == 1` means in every graph. So `asked` holds them, with the same forms: `len(asked.read) == 1`, `each asked.read: it.key == in0.query.intent`. A model with tools is in neither, since one call of it asks many times; nor is a clock, whose answer is one for the whole run.
- **A question may be made of inputs and literals only.** One made of the node's own output is its code's choice, and could go in a circle.
- **A node may not need, or have to keep, what its code is not given.** A `requires` on such a field is refused, since a proof would count on it. An `ensures` on one is refused unless the graph has `remaining_types`, where the runtime supplies the value. A bind on one is refused too, since its refusal would tell the code of it.
- **A node that changes what it asks about stays listed.** Its code picks which comes first, the write or the question, and no contract says. Where the runtime makes the write it comes after the code, and the node may leave the list. Found in review.
- **A page may show what a node posted.** So who posts is asked about wherever a page is read. Which site is not worked out.
- **A bind is a question too.** A handle that is bound to a value refuses others, and so lets a stated call through or not, and tells the code of the value. The checker asks what decides it, also where the bind is on a node that runs the graph. This gap was there before this change.
- **Exactly one call is counted as attempted.** A call that was refused has no answer, and nothing equals it.

## Risks / Trade-offs

- **A list that is too short is the dangerous direction**, and every review so far has found a rule that said too much. → Both statements are enforced, not believed; the trial looks at what is given and what is sent; two reviews before the author is asked.
- **More to trust.** The runtime now narrows inputs and compares answers. → Both are small, are on the trusted list, and are tested with bodies made to break them.
- **A graph gets longer to read**, and the reader is the point of it. → The first stage counts the lines added for each step taken off a list.
- **The figures are again of workflows we have seen.** → Exploratory, and said so; a fresh sample only if the author wants one.

## Open Questions

Answered by the author on 30 December 2026 (task 0.1): build straight after measuring; a model's answer counts, reported apart; our own graphs are changed where a statement is true. As they were put:

1. **Is the stop between the stages right, and the guide in D8?** My advice is yes. Even the rough figures leave 62% to read, so it is a fair question whether that is worth more language.
2. **Should a model's answer count as an answer (D6)?** My advice is yes, reported apart.
3. **Should our own graphs be changed in the second stage, or only the language?** My advice is to change them where a statement is true, since a paper would show our graphs.
