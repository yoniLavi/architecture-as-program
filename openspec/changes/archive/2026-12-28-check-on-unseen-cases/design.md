## Context

Entry 05 asked what stops a harmful mistake on one set of cases, and used that set for both the checks and the harm. This change parts the two.

## Goals / Non-Goals

**Goals:** the share of mistakes that do harm on unseen cases and that nothing stopped before release; and what the contracts stop in use.

**Non-Goals:** a fresh sample of requests; a claim about real users' inputs.

## Decisions

### U1. Two sets of cases, and one question to each

- **The first cases** are those of entry 05. A mistake is *stopped before release* if on them it breaks an acceptance check or a contract, or stops a run (five alterations do so in some case and are silent in another).
- **The new cases** say whether it does harm. They play the part of use.

The checks are not asked about the new cases in the main count, since nobody runs them in use. What they would say there is given beside it. *Seen after the run: that is the figure which answers the question, and it should have been an outcome (U8).*

### U2. The outcomes

- **T1, primary.** Of the mistakes that both judges call harmful on the new cases, the share that nothing stopped before release.
- **T2.** Of those in T1, the share that a contract stops in use, on a new case. It is given apart where the wrong call had already been made. It is small by construction, since a mistake that a contract stopped on a first case is not in T1.
- **T3.** Of T1, the share that had shown nothing at all on the first cases. It tells a want of cases from a want of checks.

Alterations that stop the run on a new case are counted apart, as before.

### U3. Each effect counts once

Entry 05 counted every alteration, and the chance that little gets past fell from 83% to 64% when equal effects counted once. Here alterations count as one if they do the same on the new **and** on the first cases, and are stopped alike there. The number that customer support's audit step made up at each start is left out of the comparison. The count of every alteration is given beside it. The request stays the unit, and the belief is worked out as before.

### U4. The prior

The wide prior of entry 05 is used (a mean anywhere, 90% between 10% and 90%), and beside it one that starts from entry 05's own belief with each effect once (23%, 14% to 36%), widened. What the second adds is then seen, and not hidden.

### U5. Who writes the new cases

A model that is shown the purpose of the system, the request, and the names that a case must use. It is shown none of the checks, the first cases, the contracts or the code, and it is not told that anything was altered. The proposal is Sonnet 5.6, since Opus 5.6 wrote the first cases and checks: two sets by one model would share its habits. A new case equal to a first one is dropped and counted. *Added while building:* a change that does what the owner asked in fewer than 4 of its new cases has them written again, once. The writer is then also told by which fixed words the stand-in sorts a message or an item, and for "Check security items" how the owner's list of software is kept. The words are of our test bench. The form of the list is of the change. (It was said here to be the one thing of the design that the writer was told, which is wrong: see below.)

*Correction, found when entry 06 was reviewed:* the writer was also shown what the changed system may reach, since the names that a case must use come with it. So it saw a little of the edit, such as a store called `queued`.

### U6. What is mended first

- **Every process that runs a change is started with one fixed `PYTHONHASHSEED`**, so that customer support's audit number is the same on both sides of a page. `poc/nodes.py` is left alone, since closed work uses it.
- **The calls of an inner graph that stopped** are kept in what a run did outside itself.

A test holds each.

### U7. What a judge sees

The page and instructions of entry 05, unchanged, so that the two can be set side by side. The tool's own word ("value") was three times taken for the stand-in's. Results are given with and without the alterations that put it there.

### U8. What this cannot show

- The changes, alterations and checks are the ones whose first result is known. This is a second look at one sample, and not a second sample.
- The drawn alterations stopped at 40 that were silent on the first cases. Those beyond are not run.
- "Unseen" means unseen by the checks' author. The cases are still written by a model, and are no sample of what users do.
- "Out of hours notice" has a known fault that made 39 of its 40 pairs drop out. It stays in, and results are given without it as well.

- *Found after the run, by the review of entry 06:* **T1 hardly tests what this change was proposed for.** It reads "stopped" from the first cases, where the checks' author had looked, so only a mistake that the first cases never showed could tell of an advantage (5 of 120). What the same checks and contracts say on the new cases does test it, and was in the records without being an outcome: 35% of the same mistakes would get past there, and 18% before release, with all of the rise in three requests whose checks mostly name a first case or a link in one. The two reviews of the registration asked whether each outcome could come out either way, and not whether the outcome answers the question. The cost: that figure is given as not registered, with no belief stated beforehand.

### U9. What it costs

Entry 05's run took 83 minutes for 589 alterations and 15 minutes for 422 readings, measured on this machine. *Built since:* entry 05's altered components are all kept, and each is held to its recorded hash, so none is built again. Run on the old cases, the 392 took eleven minutes in four parts side by side, and gave entry 05's lines again but for the made-up number. The number of readings is not known before the run. It was 422 for 285 silent alterations, and up to 102 more may now show something. The limit is put at 720.

## Risks / Trade-offs

- **The new cases bring out little.** → Before registration, each change must show itself in a stated number of new cases. If one does not, its cases are written again once, before any alteration is run.
- **The new cases are much like the first.** → Exact repeats are dropped. How far the two sets bring out the same alterations is reported.
- **A judge remembers nothing, but we do.** → The rules, the counts and the code are fixed by the registration before any alteration is run on a new case.

## Open Questions

None is open. The author answered on 28 December 2026, each as proposed:

1. The same eight changes. New requests may follow.
2. Sonnet 5.6 writes the new cases, from the request and not the decisions.
3. 16 for each change.
4. At most 720 readings, on the subscription.
