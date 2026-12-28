**Status: proposed on 28 December 2026, and not approved.** Nothing is built until the author approves it. The run needs a separate approval of its registration.

## Why

Notebook entry 05 found that 16% of the harmful mistakes in the code got past everything when only the graph is reviewed. Its main weakness is that the author of the acceptance checks had seen the cases on which harm was then looked for. In use, inputs are ones that nobody wrote a case for. The author chose on 28 December 2026 to strengthen this before any Paper 5.

What the records hold (`dist/change-review.json`, at `e7cfb1ca`):

- 589 alterations of eight changes were run. 24 did not build, 36 were refused at the import gate, and 137 only stopped the run.
- 285 were silent and judged. 5 were silent in one case and stopped the run in another.
- **102 changed nothing that any case showed.** Some of them may do harm that no case brought out, and they are in no share.
- The contracts stopped 37 mistakes, and a check stopped each of those too. On inputs that no check has seen, only the contracts are there.

## What Changes

- New cases for each of the eight changes, by a writer that sees neither the checks nor the first cases.
- The 392 alterations that did not stop the run in every case that differed (285, 5 and 102) are run again on the new cases. Two blind judges say which of the differences do harm, as before.
- For each mistake that does harm on the new cases, it is asked whether **the first cases and their checks** would have stopped it before release, and whether a contract stops it in use.
- Two faults that entry 05 reports are mended first: the audit number that differed with each start, and the calls of an inner graph that were lost when it stopped.
- One registration, one run, and notebook entry 06.

Not in this change:

- new requests, architects, developers or checks (see the design's question 1);
- any change to the contracts, the checks or the canonical graphs;
- the two cheap steps that entry 05 suggests (a least length on texts, a report of silent checks);
- cases from real use, which this repository has none of;
- a paper.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `change-review`: gains what must hold when harm is looked for on cases that the checks' author never saw.

## Impact

- New code beside `poc/change/`, and small mends in `poc/change/run.py`. The records and the report of entry 05 are not touched.
- A registration file and `notebook/06-…/`.
- Model calls on the author's subscription only: about ten to write cases, and readings up to a limit that the registration fixes (at most 720 is proposed).
