## Context

An acceptance check is a small function over what a system did in a case, seen from outside. A model writes up to twelve for each change, from the request, the decisions and the cases it is shown. Entry 05 measured what they stop on those cases, and entry 06 what they stop on others. `proposal.md` gives the pattern that this change tests.

## Goals / Non-Goals

**Goals:** to find out whether checks that are asked for as rules stop more harmful mistakes on cases that their author never saw, and what that costs in false alarms.

**Non-Goals:** to find the best instruction. Two are compared, and one of them is what we use now.

## Decisions

### R1. Two instructions, and one difference between them

- **As now:** `acceptance.md`, word for word.
- **As rules:** the same, and in addition that the checks will be run on cases that the author has not seen; that a check must say of any case whether it applies, from what the case holds, and never by the case's name or by a particular item, link or text in it; and that a check tied to a case is refused.

Both authors are shown the same request, decisions, records and first cases. Hiding the cases from the second would be a second difference, and would take away how a case looks.

A refused check is returned once with the reason, in both arms, under each arm's own rules. In the first arm nothing is refused for being tied. So what is compared is the instruction *with* its refusal, as one thing.

### R2. When a check is tied

Entry 06's rule: its code names a first case, or a link in one. That is easy to pass by, with a title or a phrase from an item instead. So the refusal also takes in any text in the check that stands in a first case and in none of the request, the decisions, the records, the system's description or the stand-in's words. It is tried first on the 91 checks that exist, by hand against what they do, and how often it is wrong is reported. If it cannot be made to agree with a reading of them, the refusal falls back to entry 06's rule.

**What came of it (task 1.2).** It agrees with the reading, once the names of a case's parts, the days of the week and the marks of a feed are no ties. By the reading 31 of the 91 checks are tied and not 26: five go by an item's wording, a customer's phrase or a session's name. Four of the five are in "Confirm account changes" and "Log questions", which entry 06 counts among the five requests with almost none. By the reading, 26 of 36 are tied in the three requests, and 5 of 55 in the others. The contrast stands.

### R3. What the checks find in the unaltered change is a result, not a gate

In entry 05 a change stood only if its own checks passed, and checks that broke it were mended by a second reader. With two sets of checks for one change, a gate would pick changes that suit one set. So a change stands if it builds, meets its contracts and does what was asked in enough cases, and no check is mended. A check that speaks against the unaltered change is put to a second reader who is not told its arm: either the change is wrong, or it is a **false alarm**.

This also stops a harm that entry 06 found: one check was mended to pass over the summaries, and mistakes in the summaries then got past.

As before, a case in which a check speaks against the unaltered change says nothing of an alteration by that check.

### R4. Stage 1: on the records there are

The eight changes, the unseen cases, the 392 recorded runs and the 120 judged mistakes of entry 06. Each instruction is given three times for each change, since one writing may be lucky: 48 calls, and at most 120 with returned checks and second readings.

It gives, for each instruction: the share of the 120 that its checks and the contracts let past on the unseen cases, by request and as a mean; the same on the first cases; the false alarms; the silent checks; and how much the three writings differ. On the first cases the recorded runs of entry 05 are used in the same way, and are first shown to replay exactly.

**It is exploratory, and cannot settle the question.** The pattern was found on these very mistakes. The mistakes are also chosen by harm on the unseen cases, and the changes by having passed the checks of entry 05. No belief is stated from it.

**What follows is the author's decision.** Proposed beforehand, so that we do not argue it from the result:

| Stage 1 shows, as a mean over the eight | Then |
|---|---|
| Rules let at least 10 points less past, in most requests where the checks were tied | Stage 2, at the size its spread asks for |
| A smaller difference, or one in a single request | Close with entry 07 as it is, and give no advice |
| Rules let more past, or bring many false alarms | Close, and report that asking for rules is not enough |

### R5. Stage 2: registered, on new requests

Twelve new requests, six for each system, written and checked by blind calls as in entry 05. Changes, first cases, unseen cases, alterations and judging go as in entries 05 and 06, with R3's difference. Harm is judged on the unseen cases only. All sets of checks are asked of the same mistakes, so each request is its own comparison.

| Outcome | What it is | Kind |
|---|---|---|
| **P1, primary** | Of the mistakes harmful to both judges on the unseen cases, each effect once: the share that the checks as now and the contracts let past there, less the share that the checks as rules and the contracts do. For each request, and the mean | A belief, before and after |
| P2 | The same on the first cases: what is lost or won before release | An estimate |
| P3 | False alarms for each change, on both sets of cases, for each instruction | A count |
| P4 | Checks that say nothing on any unseen case, for each instruction | A count |

**Does P1 answer the question?** Entry 06's primary outcome could come out either way and still hardly bore on what was asked. P1 is read where the checks' author has not looked, for both instructions, on one set of mistakes. It cannot say how a check fares in real use. This question is put to the reviewers of the registration, for each outcome.

### R6. What a run of that size can tell

Simulated roughly, by drawing requests again from entry 06's eight with some noise. The rise there is 17 points as a mean, with a spread of 30, since it is nothing in five requests and up to 75 points in one.

| If the true difference is | Requests | 90% interval, points wide | "Rules are better" believed at 0.9 or more |
|---|---|---|---|
| 17 points | 8 | 39 | in 62 of 100 runs |
| 17 points | 12 | 31 | in 77 |
| 17 points | 16 | 27 | in 87 |
| 9 points | 12 | 19 | in 63 |
| none | 12 | 12 | in 11 |

So twelve requests would tell that rules are better if they undo most of the loss, and would not tell by how much. This rests on eight requests and is done again from stage 1's spread before anything is registered.

### R7. The report of silence

For each check: in how many first cases, and in how many unseen ones, it says yes or no of the unaltered change. A check silent on every first case is named where a set of checks is made. It is not returned or refused, in either arm, since that would be a second difference in R1. Whether to do that in practice can be said afterwards.

### R8. What it costs

- **Stage 1:** at most 120 calls and no judging. The replay is about a minute for each set of cases, in four parts.
- **Stage 2,** from what entry 05 took: about twenty minutes to make each change, 83 minutes for 589 alterations, and 422 readings. With two sets of cases the alterations are run twice, which took eleven minutes for 392 in entry 06 where the components were kept.

### R9. Limits known now

- One model writes the checks, on two small systems, with a stand-in for the language model.
- The unseen cases are written by a model, and are no sample of use.
- The judges are models, and in entry 05 they called nearly every visible difference harmful.
- The alterations are small changes made by a tool, and are not the mistakes that a model makes.

## Risks / Trade-offs

- **The rules are vaguer and stop less even on the first cases.** → P2 shows it, and it is reported beside P1.
- **The rules speak against right behaviour.** → P3, with a second reader who does not know the arm.
- **Checks pass the refusal and are tied all the same.** → R2 is tried on known checks first, and what gets by is read and reported.
- **We tune the instruction on stage 1's changes.** → The instruction is written once before stage 1. If it is changed after, stage 1's figures are of the old one, and it says so.
- **Fewer changes stand than planned.** → A request that comes to nothing is counted and not replaced, as in entry 05.

## Open Questions

None is open. The author answered on 28 December 2026, each as proposed.

1. **Two stages, with your decision between them?** Proposed: yes. Stage 1 costs little and can end the matter.
2. **How many new requests in stage 2?** Proposed: twelve, to be settled again from stage 1's spread. Sixteen tells more, for a third more work.
3. **Is the table in R4 the right rule for going on?** Proposed: as it stands, with 10 points as the least difference worth advice.
4. **Who writes the checks?** Proposed: Opus 5.6 alone, as in entry 05, so that only the instruction differs. A second model would show whether this is a habit of one, and doubles the calls.
5. **At most 120 calls for stage 1, on the subscription?** Proposed: yes. Stage 2's limit comes with its registration.
