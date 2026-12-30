**Status: proposed on 30 December 2026, and not approved.** The author asked for a proposal that covers both statements below. Nothing is built until they approve it.

## Why

A list names the steps whose code has to be read for one destination. In the 118 workflows of others that we could translate, a typical list holds 73% of the steps, with the faults mended that are known. Promises of n8n's own steps, tried last, bring that to 72% (notebook entry 10, exploratory).

Two things that are often true cannot be said in our graphs today:

1. **What a step uses.** Once a step is listed, the checker asks about everything that comes in to it, used or not. A step that posts one field of twenty puts the makers of all twenty on the list.
2. **What a service answered.** For given answers from outside, a value that a service gave is settled. But a contract can only relate a step's output to its input. So a step that hands on an answer is said to decide it.

**What they could be worth**, by supposition, on the same 118 workflows (scratch code of a reviewer, run again on 30 December 2026 on the rules as mended for entry 10):

| What is stated | To read for one destination, the median | The mean | Workflows with a shorter list, of 118 |
|---|---|---|---|
| Nothing new | 73% | 69% | |
| Entry 10's promises | 72% | 68% | 16 |
| What a step uses, without the promises | 72% | 69% | 5 |
| What a step uses, with the promises | 69% | 66% | 31 |
| What was answered, with the promises | 64% | 62% | 63 |
| Both, with the promises | 62% | 60% | 66 |

In the last two rows the checker asks who wrote to the service before, and the step stays listed unless the question it put is stated. So most of the gain is from the second statement, and even both leave more than half of a typical workflow to read.

These are no results. The code supposes the statements wherever it finds them possible, and the first has not been checked against n8n's code.

## What Changes

- **`uses`**: a node may state which fields of its inputs it uses. The runtime then hands its code those alone. So the statement holds by enforcement and nobody has to read the code to believe it.
- **`got`**: a contract line may speak of what a call answered, as in `out.body == got.fetch.body`. The runtime sees each answer pass, and compares. The checker then asks what decides the question that was put, and who may have changed what the service holds, instead of listing the step.
- **In that order, with a stop between.** First the worth is measured on the 118 workflows, with conditions tried on n8n's code. The author sees it, and only then is anything built into the language, the checker and the runtime.
- Notebook entry 11, whichever way it comes out.

Not in this change:

- a fresh sample or a registration, unless the author asks for one after the first stage;
- a word for arithmetic, for text that code composes, or for anything else that neither statement covers;
- any claim that an answer is true or harmless: it is only the answer that was given;
- any change to published papers, closed entries or the frozen copies of the graphs;
- a call to a model or a paid API;
- Paper 5.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `lists-on-others-systems`: how the two statements are measured before they are built.
- `trusted-code-boundary`: what a list may rest on when a node states what it uses, or hands on an answer.

If the author approves the second stage, its own requirements for the contract language and the runtime are added to this change then, and shown before they are built.

## Impact

- First stage: `poc/others/` only, with its trial, tests and records. Nothing live changes.
- Second stage: `scripts/contract_language.py`, `scripts/deciding.py`, `scripts/remaining_type.py`, the runtime and both tiers, the small model of the rule in `proofs/rule/`, and customer support and feed triage where the statements are true. An edit to those graphs has to be accepted with a reason.
- Paper 5 can wait for the first stage or not: its plan stands either way.
