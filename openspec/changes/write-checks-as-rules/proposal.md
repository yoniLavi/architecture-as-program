**Status: proposed, and approved by the author on 28 December 2026.** The second stage is for the author to choose after the first, and needs a separate approval of its registration.

## Why

Notebook entry 06 looked for harm on cases that no author of an acceptance check had seen. What it holds (`dist/unseen-cases.json`, at `9a6f3a76`):

- Of 120 harmful mistakes, 18% had been stopped by nothing before release. The same checks and contracts, run on the unseen cases, would let 35% of them past.
- **All of that rise is in three requests of eight.** There, 25 of 36 checks name a case they were written on, or a link in one, and the share goes from 13% to 52% in one heap. In the other five, 1 of 55 does, and it goes from 22% to 18%.
- 90 of the 91 checks say something of the unaltered change on the cases they were written on, and 60 on the unseen ones. One said nothing on either, and hid a real fault.

This was seen after the run, on three requests against five, which differ in more than how their checks are written. Nobody had asked the checks' author for rules: the prompt (`poc/change/acceptance.md`) does not say that a check will meet other cases.

If asking for rules is enough, it is a cheap thing to tell anyone who has models write their acceptance checks. If it is not, entry 06's pattern has another cause, and should not be passed on as advice.

**The first answer is cheap.** Entry 06's records hold what each altered system did on the unseen cases, so new checks can be asked of them with no altered code run and no new judging. Tried before proposing this, with the checks that were kept: all 392 alterations give the verdicts that were recorded, in about a minute in four parts.

## What Changes

- A second instruction for the checks' author, which asks for rules that hold in any case, and a refusal of checks that are tied to a case they were shown.
- For every set of checks, a report of how many cases each check has anything to say of.
- **Stage 1, exploratory:** for the eight changes of entries 05 and 06, checks are written anew under each instruction and asked of the recorded runs. The author then decides whether stage 2 is worth its cost.
- **Stage 2, registered:** the same comparison on new requests, with new changes, cases and judging. One registration and one run.
- Notebook entry 07, which holds both stages and keeps them apart.

Not in this change:

- any change to the canonical graphs, the contracts, or the records and reports of entries 05 and 06;
- contracts as a thing to compare, which stopped nothing that a check had missed in either entry;
- checks written by a person, or by a model of another maker;
- cases from real use, which this repository has none of;
- a paper. Whether Paper 5 follows is decided after entry 07.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `change-review`: gains what must hold when two ways of writing acceptance checks are compared, and that a check's silence is reported.

## Impact

- New code and one prompt beside `poc/change/`. `accept.py` gains the refusal and the report, and the instruction in use now stays as it is.
- Model calls on the author's subscription only. Stage 1: at most 120, all to write or mend checks. Stage 2: a limit fixed by its registration.
- A registration file and `notebook/07-…/` for stage 2.
