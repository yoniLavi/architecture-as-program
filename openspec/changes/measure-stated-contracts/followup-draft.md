# Registration draft: the follow-up run

**Status: approved by the author on 26 December 2026**, and registered in `poc/authoring-followup-registration.json`. The machine-readable form is made by `python -m poc.authoring_followup design`.
Design D9 says why it is run.

## The question

If a writer is told what a node's architect decided, and its checks are shown what each call was answered, how
many more hidden defects do its contracts catch, and are they wrong more often?

## What is asked

| Condition | Form | Told the decisions | Shown the answers |
|---|---|---|---|
| language | contract language | no | no |
| language+decisions | contract language | yes | no |
| free | Python checks | no | no |
| free+decisions | Python checks | yes | no |
| free+answers | Python checks | no | yes |
| free+decisions+answers | Python checks | yes | yes |

The 14 feed-triage and customer-support nodes, Opus 5.6 and Sonnet 5.6 each reported alone, 3 repetitions:
**504 contracts**, with at most two repairs each. The two sides of every comparison are asked in one run.

## Outcomes

| | What | Unit |
|---|---|---|
| **T1**, primary | Defects caught in the language form, told less not told | Difference of two means over functions; and a count |
| T2 | The same for free checks: told, shown answers, and both; each addition on top of the other; and free checks less the language, both told | As T1 |
| T3 | False statements in each condition | As S1 of the first run |
| T4 | Defects caught in each condition; strictly; unforgiving; and those that none catches | Mean over functions, and a count |

Nothing passes or fails. T3 is never given apart from what the same condition catches.

## Beliefs before the run

Written after the first run was read, so its figures are in them.

| Caught, mean over functions | Median | 90% between | Can reach at least |
|---|---|---|---|
| language | 4% | 1% and 14% | |
| language+decisions | 11% | 3% and 31% | 20% (61 defects, 4 of 16 functions) |
| free | 13% | 4% and 35% | |
| free+decisions | 27% | 7% and 61% | 63% (87 defects, 10 functions) |
| free+answers | 20% | 5% and 53% | |
| free+decisions+answers | 59% | 25% and 87% | 100% (all 106) |

The last column is what contracts written by a reviewer catch, from the decisions and with the bodies in view
(`poc/authoring/followup-reach.json`; a test works it out again). **Read each figure against it.**

T1 before the run: 6 points more, 90% between 6 fewer and 26 more; 82% that it is above zero. False statements:
about 4% in every condition, with more doubt where something is added. The reasons are in the registration.

**The weak prior is given first, beside the stated one.** The stated priors expect most of the rises, so where the data show no
difference at all they still end anywhere from 46% to 78% above zero. The weak prior ends at 50%.

## What each result would mean

- **T1 near what the language can reach:** much of the first run's low catch was ours. Contracts in the graph are worth asking of a writer
  who has the decisions, and the graph needs somewhere to record those.
- **T1 near zero, T2 large:** the writers use the decisions, and not in the language, though it can say enough to
  catch at least 61 defects.
- **T1 and T2 near zero:** even a told writer does not state what matters.
- **T3 rising with what is told:** more is caught at the price of stopping correct code.

## What holds by construction

- **T1 can hardly come out below zero.** The first run's contracts in the language caught about one defect of 106.
  What is open is how far above zero it is. A few single lines decide it: that the date has ten characters, that
  no address is blank, that a kept item is never `skip`.
- A check that is shown answers and told every rule can do the node's work again. A high figure there means that
  the node was written twice, and not that it was specified.
- The decisions were written from the bodies and are nearly a specification of them. So this is what a writer
  can do who is told all of it, and not what an architect would write down.
- No decision names a defect. But a defect is a departure from the body, so most depart from some decision. What
  is open is whether a writer states it, and rightly.

## Known limits, stated before the run

- It was designed with the first run's results in view, down to which defects were missed.
- One model family wrote the decisions and writes the contracts.
- One function, which turns the clock's reading into a date, holds 62 of the 106 defects. One check that works the
  date out again catches them all, so any count can swing by 62. The mean over functions, which is the unit, moves
  by at most a sixteenth.
- The belief in a difference takes its two conditions as independent. The nodes are the same, so it is wider
  than it need be.
- The decisions are uneven: 3 for one node and 19 for another. Some are about the text a model is asked with, which
  no check can see. A second agent read all 133 against the code, and five were reworded, two because a correct
  check written from them would have been judged false.
- The brief says of a model that it answers with text, though in one node it may ask for a tool. And the language
  takes a backslash in a quoted text as it stands. Both are left, so that the prompts stay the first run's.
- Our cases do not try every character, so a check that is wrong on an odd one can pass as true.
- A model's calls are listed after all others, so a check cannot tell which answer came before which lookup.
- **The pilot reached no false statement where the decisions were told** (0 of 219). The decisions change the prompt
  and not the judging, and false ones were reached beside them, with answers and without. T3 rests on that there.
- The pilot has three made-up nodes, in only one of which much is left undecided. Its answers come from its own
  script; the replay that the measured nodes use is held by a test on every case.
- The other limits of the first run hold: scripted cases with placeholder values, seeded defects, and a
  reference that is correct by definition.

## Cost

From the pilot's 72 contracts (271 seconds, four at a time): about **32 minutes**, no paid API. The reading of the
weekly window did not move in the pilot, so a few points at most. The run resumes where it stopped.
