**Status: proposed, and approved by the author on 29 December 2026**, up to the registration. The measured run needs a second approval, of that registration.

## Why

`say-which-code-to-read` names, for each destination outside, the nodes whose code decides what is sent there. Over ten systems the median share to read was 47%. All ten are ours: two graphs we designed, and eight changes that models made to them. We wrote their contracts knowing what a contract can fix. So the likeliest objection to Paper 5 is that short lists are a fact about our graphs. Asked on 29 December 2026 what should come before the paper, the author chose to try systems made by others.

**Where such systems are.** n8n is a tool in which people build automations as graphs of steps, and it has a public library of them. Seen on 29 December 2026 through its public interface:

- 14,448 workflows. We looked at the 30 most viewed, with scratch code that was not reviewed.
- 27 of the 30 use an outside service, 12 hold steps of hand-written code, 17 hold a model that chooses among tools, and 4 have a loop.
- Their settings say where values come from. Of 441 expressions, 376 pass on a value from an earlier step unchanged, 42 compute something, and 23 are filled in by a model.

The third point is what makes a test possible. "The text of this message is that field of that step" is an equality of the kind our checker reads, and the workflow's own designer wrote it. So contracts can be worked out by a program, and we need not write any.

A study of 6,003 such workflows (Tang et al., arXiv 2606.29116; read in part) finds that in 68% of them a model's output can reach an outside action. It does not ask which steps decide what is sent. We did not search further for work that does, and task 1.1 is to.

## What Changes

- **A translator** from an n8n workflow to a graph in our language, contracts included, by rules fixed before the sample is drawn. What it cannot translate it refuses, with a reason.
- **The checker, unchanged**, run on the translated graphs.
- **A registered measurement** on a random sample: the share of steps to read for each destination, how much of the shortening comes from what the settings state and how much from the wiring alone, and why each listed step is listed.
- **Tests that call no model**: generated bodies in place of the unlisted steps of translated graphs, as was done for our own.
- Notebook entry 09, and the result taken into the plan for Paper 5, whichever way it comes out.

Not in this change:

- any change to the checker's rules to make lists shorter. A fault that is found is mended and disclosed;
- running anyone's workflow, or calling the services in it;
- any judgement of a workflow or its author. No workflow is named in a result;
- publishing the workflows. We found no terms that settle whether others may, so only their numbers, hashes and our figures are committed;
- calling a model, or a paid API;
- a claim about agent-written programs in general. These are automations, most of them small, and made in one tool;
- whether people find faults in the listed code, and attacks on the mended clock. Both stay open.

## Capabilities

### New Capabilities

- `lists-on-others-systems`: how a workflow made by others becomes a graph that the checker can read, what is refused, and how the share to read is measured and reported.

### Modified Capabilities

None.

## Impact

- New: `poc/others/` (translator, sampler, measurement), its tests, `poc/others-registration.json`, committed records, `dist/others-systems.json`, notebook entry 09.
- Workflows as fetched stay under `var/`, which is not committed, so CI rebuilds the figures from records and not from the workflows. The translator is tested in CI on small workflows that we write.
- Outside requests: reads of n8n's public interface, slowly, under a generic client name.
- No canonical graph, published paper or closed entry changes.
