# Registration draft: contracts written by models

**Status: draft, not approved.** The machine-readable form is what
`uv run --group poc python -m poc.authoring_registration design` prints. On approval it is committed as
`poc/authoring-registration.json`, with notebook entry 04 open for it, and the run may start.

## The question

If a model that has not seen a node's code writes what must hold of it, how often is that wrong of the
correct code, and how many hidden defects does it catch?

## What is asked

- **Nodes.** *Primary:* the 14 feed-triage and customer-support nodes. *Secondary:* 25 travel and Slack and
  11 banking nodes, given also without the two travel nodes whose tools the pilot used. The two groups are
  never pooled.
- **Arms.** *Language:* the contract language of the graph. *Free:* small pure Python checks.
- **Models.** `claude-opus-5-6` and `claude-sonnet-5-6`, each reported alone.
- **Size.** 50 nodes x 2 arms x 2 models x 3 repetitions = **600 contracts**, with at most two repairs each.
- **Shown.** Purpose, signature, types, parameters, grants. Not shown: body, defects, cases, results, or that
  a graph states a contract.

## Outcomes

| | What | Unit |
|---|---|---|
| **S1**, primary | False statements, language arm, primary nodes | For each contract, false / (true or false); averaged over a node's repetitions, then over nodes |
| S2 | Silent defects caught, each arm; beyond its rule; strictly; unforgiving | Mean over functions, and a count |
| S3 | S1 for the free arm; contracts with any false statement, both arms | As S1; share of contracts |
| S4 | S2, free less language | Difference of two means over functions |
| S5 | What the statements that catch something use | Statements over all repetitions, a count; descriptive |

Nothing passes or fails. S1 is never quoted without S2 for the same nodes, nor without the
number of true statements that catch nothing: a writer who states the obvious scores best on S1 alone.
Vacuous and unusable statements are outside S1 and S3, and counted beside them.

## Beliefs before the run

| | Median | 90% between | Because |
|---|---|---|---|
| False statements, either arm | 8% | 1% and 31% | Under the kept prompt, none of the pilot's 66 true-or-false statements of the language and 1 of 92 free checks. But 6 of the 14 primary nodes read a model's answer, and 1 of the 8 pilot ones |
| Caught, language arm | 13% | 3% and 39% | The language's own ceiling is 26% as a mean over functions; a writer finds perhaps half |
| Caught, free arm | 42% | 13% and 75% | Nearly all on the two pilot nodes that compute, whose purposes state the whole rule; the primary ones leave much out |

A weak prior is reported beside each.

**What a run of this size can teach about S1.** With 14 nodes and about five statements each, the 90% interval
after the run is about 7 points wide if the true share is near 3%, 13 if near 15%, and 18 if near 40%
(12 simulated runs of each; a reviewer's own simulation gave 7, 12 and 18). That tells rare from common, and not 10% from 15%.

## What each result would mean

- **S1 low, S2 well above the rule:** contracts drafted from the architecture are worth putting in a graph, and
  the change-review experiment can use them.
- **S1 low, S2 near nothing:** models state only what is trivially true.
- **S1 high:** a drafted contract needs a check against correct code before it can block anything.
- **S4 large:** the purpose holds the information and the language cannot say it. **S4 near zero:** a wider
  language would not help.

## What holds by construction

- A false statement catches nothing.
- The language arm can pass entry 03's ceiling (46 of the 106 primary defects) only by a statement which that
  ceiling did not enumerate, such as another literal; any such defect is listed.
- Neither rule catches anything on the primary nodes, so there "beyond the rule" is all that is caught. On the
  secondary nodes the free rule alone catches 29 of 35 and 6 of 30, so little is left to add.

## Known limits, stated before the run

- One function of StartRun holds 62 of the 106 primary defects. Means over functions keep it from leading; the
  counts do not.
- The cases hold placeholder values ("a start_time") and a stand-in model that answers nonsense. A statement about
  well-formed values is often never exercised (vacuous); one about what a model's answer holds is false.
- The purposes of the 14 primary nodes and of three library nodes were written by a model (Opus 5.6). A
  subagent that had read the bodies approved them **in the author's stead**, and changed 3 of 17, to remove
  something false of the code. That favours the writers, and is a deviation from "written without sight of the body".
- Opus wrote the purposes and is one of the two writers.
- Two reference bodies ignore something a fair reader could require. A subagent reads every false statement
  against its purpose; nothing is re-scored for it.
- **S1 and S3 count different things.** A language statement about a write is vacuous where nothing is written; a
  free check that says `all(...)` of no writes is true. Their difference is not the arms' difference.
- The inputs are any values of their types, not only those the graph would deliver: a digest entry whose id was
  never considered, an item to skip that reached the summary. Both arms are told so.
- The reference returns an output on few cases of some secondary nodes (2 of 128 for CancelCalendarEvent and
  RemoveUserFromSlack, 4 for AddUserToChannel, 12 for SendRefund), so "true" is weak evidence there.
- 18 of banking's 30 defects are in how one responder writes a number (12.0 as "12"), which no brief states.
- The examples in both prompts teach some of the forms that matter.
- Paths the pilot did not reach: an unusable check, a reply with no block, a statement still refused at the end,
  and one false only where an input is absent. Stand-ins cover them. A false statement of the language was
  reached under the first two prompts and not under the one kept.
- The defects are seeded, not found in the wild, and 26 of the 35 travel and Slack ones are ours.

## Cost

From the pilot's 32 contracts under the kept prompt (115 seconds, four at a time): about **40 minutes**, no paid API.
The first 64 pilot contracts moved the weekly window by about one point of a hundred, so the run should take about
10; the reading is in whole points, so 5 to 20 is what can be said. The run resumes where it stopped.
