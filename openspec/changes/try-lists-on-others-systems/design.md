## Context

See the proposal for the aim and for what the 30 most viewed workflows held. The checker is `scripts/deciding.py`, by `RULES.md` of the archived `say-which-code-to-read`. It reads graphs in our language, which has no loops, and whose merging of edges is restricted.

## Goals / Non-Goals

**Goals:** a figure for the share to read on systems whose shape and stated values we did not choose; a clear account of what could not be translated; a result that can go against us.

**Non-Goals:** as listed in the proposal under "Not in this change".

## Decisions

**D1. n8n's library, and not another source.**
- *Why*: its programs are graphs already, there are thousands, and values are linked by expressions that a program can read.
- *Not taken: LangGraph projects on GitHub.* What passes between steps is a shared state that any step's code may change, so each contract would have to be written by us or by a model. That is the choice we want out of our hands. A study found 443 such systems (arXiv 2612.05071, seen as a search summary).
- *Not taken: asking a model to design systems in our language.* It would be our style again, one step removed.

**D2. Every step is taken as code that somebody wrote.** In n8n most steps are the product's own, and only some hold hand-written code. Our question is about programs whose steps an agent writes. So the main figure treats each step as a node with unknown code, held to what its settings state: what would have to be read if an agent had written the steps of this design. A second figure is for the workflow as it is: of the hand-written code steps alone, how many are on a list.

**D3. Contracts come from settings, by rule.** A setting that passes a value on becomes an equality. The rules in short, to be completed in task 1.2 from the 30 workflows and then fixed:

| In the workflow | In the graph |
|---|---|
| A parameter that is a path into an earlier step's output | An equality, with an edge from that step if there is none |
| A text with such paths in it | A text with holes |
| A fixed value | A literal |
| An expression that computes, a code step, a model's answer | Nothing is fixed |
| IF, Switch, Filter whose conditions compare a value with literals | Its variants, tied to the value where our language can say it, and otherwise open |
| A model that chooses among tools | One node that holds every tool's capability. *As built, the whole call is the model's, also where settings fix a part of it: lists are longer for it* |
| A step that acts once for each item | *As built, one item at a time, and never refused for this. How many there are is decided by the step above that may give several* |
| What an outside service or a trigger answers | Given, as in the claim. The step that fetches it is listed where nothing says it passes the answer on |
| A loop, or a merge that our language does not have | Refused, with the reason |

  When a rule is in doubt the value is left open, which can only lengthen a list. n8n's own steps promise more than their settings say (a mail step returns what it sent), and we do not add such promises.

**D4. Three figures for each destination**, so that a short list is not credited to the wrong thing:
1. *by the wiring alone*: every step from which the action can be reached;
2. *with contracts*: the checker's list;
3. what listed the step: hand-written or computed, a model, an outside answer handed on, or a route left open.

  The share is of all steps of the workflow, as before. Since small workflows give coarse shares, each figure is also given by size.

**D5. The sample.** Drawn at random with a fixed seed from the library's free workflows with at least 8 steps that run and at least one that acts outside. The 30 already seen are for building the translator and are never in it. 200 workflows. If shares differ from one workflow to the next by about 0.25, the middle of 200 is known to within about 0.04, which is enough to tell 47% from 60%. More would narrow a figure whose larger doubt is what was refused. The size floor is there because on a graph of three steps the share says little, and it is the smaller of our two systems' size, 9, less one.

**D6. What the result would mean**, written before it is known. The belief beforehand, to be argued in the registration, is that lists are *longer* than ours, with a median between 55% and 80%: these workflows are mostly chains, and nobody wrote them to be checked.
- *Near ours (at most 55%)*: the share is not a fact about our graphs alone.
- *Longer, and contracts still shorten the wiring's list clearly*: the line works on others' designs and buys less. Paper 5 says so, and that contracts have to be written for it.
- *Contracts shorten almost nothing*: the line holds and is of little use on designs like these. Paper 5's third part has to say that first.
- *Most are refused*: the figure is about our language and not about others' systems, and is reported as that. If more than half are refused, no median is claimed for the library.

**D7. Is the translation right?** It is the weakest link, since a wrong equality shortens a list for no reason.
- A reader that has not seen the translator's code writes the graph of 12 sampled workflows by the rules of D3 alone, and the lists are compared. It is a model, a subagent, and is disclosed as such.
- Separate code counts the figures again from the records.
- Generated bodies replace the unlisted steps, and nothing sent may change. That tests the checker on new shapes, and not whether the graph is what the workflow does.

**D8. What is kept.** Workflows stay under `var/`. Committed: number, hash, size, what was refused and why, and the shares. Names, texts and authors are not committed.

## Risks / Trade-offs

- **Refusals bias the result.** Loops and odd merges are likelier in large workflows. → Refused ones are described by size and kind, and the wiring's figure is given for them too, since it needs no translation.
- **A public library is not what people run.** Many are examples. → Said, and no wider claim is made.
- **The rules were made after seeing 30 popular workflows.** → Those are outside the sample. A rule that has to change during the run is a deviation, and is reported with the figures before and after.
- **The checker meets kinds it was never tried on.** Payments showed that a kind can be missed. → Every service in a workflow is one of the service kinds or a new one, and is followed as D4 of the archived change now does. Generated bodies are the test.
- **n8n's terms are silent**, as far as we found. → Read slowly, redistribute nothing, and question 2 below.

## Open Questions

*Answered by the author on 29 December 2026, all as recommended: 1, n8n's library; 2, yes, about 250 workflows, with nothing republished; 3, every step, with hand-written steps beside it; 4, 200.*

1. **Is n8n's library the right source?** Recommended: yes (D1).
2. **May we fetch about 250 public workflows, given that we found no terms on reuse?** Recommended: yes, read slowly through the public interface, with nothing of them republished.
3. **Is "every step counts as code" the right main figure?** Recommended: yes, with the figure for hand-written steps beside it (D2).
4. **200 workflows?** Recommended: yes (D5).
