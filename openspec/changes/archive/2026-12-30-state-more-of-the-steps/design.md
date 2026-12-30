## Context

Entry 09's rules (`poc/others/RULES.md`) leave open how many results a step gives, unless it is one of a dozen kinds, and what it hands on, unless it is `set`, `if`, `switch`, `filter`, a wait or a step that does nothing. The checker asks both questions of every step on the way to a destination, so a step with either left open is listed. n8n's code answers both for many steps.

Our language can say two things that matter here: that a node has one form of output, so that it always gives something, and that a field of the output equals a field of the input or a text made from such fields. It has no word for "what the service answered".

## Goals / Non-Goals

**Goals:** the share to read when all that is true, sayable and known of the product's own steps is said; what is left, and why; promises that a reader can check.

**Non-Goals:** as in the proposal. Nor is this a claim about n8n as it runs, where nothing is confined.

## Decisions

**D1. Two promises, and no others.**
- *One result*: for each item that comes in, the step gives exactly one, or it fails and the run stops.
- *Keeps*: what it hands on is what came in, but for fields that the settings name. Written as equalities, field by field, as is done for `set`.

  A step may have one of them. Both are of the step for given answers of its service. *Why:* these are the two reasons entry 09 found, and the only two that our language can hold for these steps.

**D2. A promise is made for a kind, an operation, a range of versions and a condition on settings.** In doubt there is none. There is none for a step that goes on after an error, always gives something, or runs for the first item alone, since the engine then changes what the step gives. There is none if a setting that the condition rests on is an expression.

**D3. Where a promise rests on what a service answers**, it is made only if the service's own interface answers with one object, or n8n's code makes one of it whatever the answer. A web request may answer with a list, which n8n takes apart, so it has the promise only when its settings fix the form of the answer. The two sorts are marked apart in the table (`code`, `service`), and the share is also given with the first sort alone.

**D4. Which kinds are read.** Every kind that n8n publishes and that stands in at least two of the 118 workflows, hand-written code aside. The rule is on how common a kind is and never on what a promise would do to a figure. The report says how many steps have a promise, how many were read and have none, and how many were not read.

**D5. Tried on n8n's own code.** Every review of entry 09's rules found a list that was too short, and each time by reading. So each promise is also run: the step's own `execute`, from the published package, with a stand-in for what n8n gives it. Two and three items go in, with fields that the step does not know, under each setting that the condition admits. Results are counted, and kept fields compared. *Added after the reviews of 4.3:* a field that no setting names must not be sent by a step whose call we say is stated, and every version and operation that has a promise must have been run. The services answer with made-up data, in several forms: usual, empty, and with more fields.
- It also runs settings that the condition *excludes*, to see that the exclusion has a reason, where one is known.
- It runs without a network and may write nowhere but in its own directory (macOS `sandbox-exec`), and no install script of a package runs.
- It is no build step: it needs Node and the packages. Its record is committed with the hashes of the files, and a test holds the table to that record.
- A step that cannot be run this way is read only, and the table says so. *In the event there was none: a model's step ran too, with a made-up model.*

- *Added on 30 December 2026, while reading:* the older promises of `RULES.md` (`set`, `if`, `switch`, `filter`, a wait, and the kinds said to give one for each) get the same trial. One of them was wrong. `html` was said to give one result for each item, but it gives several when it reads pages from a list, and one for all when it makes a table. That made lists too short, so it is mended on both sides of the comparison (D6).

**D6. The same footing.** The fault with error triggers, mended until now only in what was worked out afterwards, is mended on both sides of the comparison. So the baseline is 71% and not 69%, and 73% with the fault below. All are shown. The fault with `html` (D5) is mended on both sides too.

*Added on 30 December 2026, after the review of 1.5:* so are three more faults of the older rules, each of which made a list too short. An old `dateTime` step gives nothing for a value that is not there. A `wait` for a request or a form gives what the request holds, and not what came in (read in the step's code; what the engine then does was not run). A `set` step whose yes or no is worked out by an expression was read as if it said yes. *After the reviews of 4.3, two more:* a `googleSheets` step that adds a row to an empty sheet sends all that comes in, which lengthens 21 of entry 09's 372 lists; and a step that runs for the first item alone was taken to give one for each, which changes none.

**D7. What is reported**, on the 118 and as exploratory:
1. the share to read for one destination, and the share on some list: as entry 09 had it, with the error triggers mended, and with the promises;
2. with *one result* alone, and with *keeps* alone. Each is expected to do little by itself, since a step with two reasons stays listed for the other;
3. with the promises of the product's own steps, and with those of the steps that hold a model too;
4. with the promises, and every condition on one value held, as entry 09's O4 did, since a condition is another sufficient reason;
5. beside them, the suppositions of entry 09 on the same footing. They are not true, and no target;
6. for each step left on a list, its kind and which promise it lacks.

7. *Added after the first figures were seen:* the share had our language a word for what a service or a model answered, supposed only of the steps that are promised to give one result. It is no promise and no target. It is there because the first figures left open whether the lists stay long for what the steps do, or for what our language cannot say. *After the reviews of 4.3* it is given in four forms: with nothing said of how many results there are, with the promises, asking also who wrote to the service before, and without the steps that hold a model.

**D8. Then a fresh sample, if the author wants one.** The kinds were chosen from these workflows, and the promises written after seeing them, so a figure on them flatters the promises to a degree we cannot tell. The next workflows in the order that entry 09's seed fixed have been seen by nobody. A registration for them is drafted when the figures are known, goes through the five steps of AGENTS.md, and is put to the author. If the promises change nothing worth confirming, the author is told that instead.

## Risks / Trade-offs

- **A promise that says too much makes a list too short.** → D2, D3 and D5, a review by an agent that has not seen our reasons, and made-up bodies in the unlisted steps as before. The last tries the checker and not the promises.
- **Older versions of a step.** The published package holds the code of every version it still runs. → The range of versions is part of the condition, and each version found in the 118 is run.
- **The stand-in is not n8n.** What the engine does around a step (retries, pairing of items) is not run. → D2 leaves those settings out, and the limit is stated.
- **Running others' code.** → D5: no network, no scripts, one directory, pinned versions.
- **Reading n8n's code took choices.** → The table is short enough to be read whole, and each row has its file.

## Open Questions

None that must be answered first. Two come to the author later: whether to draw a fresh sample, with its registration (D8), and what the result means for Paper 5.
