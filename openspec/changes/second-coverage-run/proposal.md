# A second coverage run

**Status: proposed 25 December 2026, not approved.** Nothing here is built until the author
approves it and answers the design's open questions (task 0.1). The author chose this
direction on 25 December 2026, over building `build-deferred-weave-strands` as a block,
escalation, or writing Paper 5 from entry 02 as it stands.

## Why

Notebook entry 02 asked what share of the silent defects in small node bodies the graph's
vocabulary can say anything about, and in particular whether the share is higher for values
a body passes through than for free text. It did not settle that (measured at `fb1b68b`, from
`poc/experiment-corrected/`):

- **Belief in the contrast moved from 0.37 to 0.41** (stated prior; corrected run). Of the
  30 silent banking defects, 8 can be said something of.
- **The run was too small to answer.** The defects in values passed through came from 3
  functions (10 defects), and free text from 8 (20). The registration's own simulation
  (`poc/seeds/belief-worth.json`) says that with 4 functions of each kind a true contrast ends
  near even odds, and that it takes about 10 of each, with 3 defects apiece, for two runs in
  three to end decisively.
- **One definition decides it.** Counting as "passed through" only what a body *sent*, not
  what a service answered, moves the belief to 0.85. But that rests on 3 defects in 2
  functions, and the definition was chosen after the run.
- **The vocabulary limited the figures.** It cannot say which variant a result is, or
  anything about a list's elements, so `ModerateContent` and other nodes had only a bound
  on their calls. And `sent` exists only for payments, so nothing relates an email's
  recipient, or a message's channel, to the node's input.
- **The banking readers found nothing to find.** None of the 30 model-written banking bodies
  differed from its reference, so O2 says nothing there. The readers are the part of the run
  that costs model time.

A second run can settle the question only if it has many more functions with silent defects,
fixes the definition beforehand, and says, on the same defects, how much of a low figure was
the vocabulary's fault.

## What changes

- **Two new seeded domains, travel and Slack**, as node libraries built the way the banking
  and workspace ones are, against AgentDojo's own tool signatures. Between them they have
  twelve writers whose arguments are values passed through (a hotel, a date, a recipient, a
  channel, a URL) and several that send free text.
- **The vocabulary is extended**, in `poc/contracts.py` and the validator's syntax check:
  - an atom guarded by the output's variant;
  - an atom over each element of a list;
  - `sent` for every writer kind, not just payments, ranging over the write operations
    already declared in the field-writer table.
- **The coverage measure is run twice on the same defects**, once with entry 02's vocabulary
  (V0) and once with the extended one (V1). This shows how much of a low figure the
  vocabulary caused. Banking and the two canonical graphs are re-classified under V1 too, and
  labelled: their V0 figures have been seen.
- **"Passed through" means sent**, registered before the run. What a service answered is a
  family of its own.
- **A size check before classification.** The defects are observed and counted by family
  before any of them is classified, and the registration states what happens if a family
  has too few functions.
- **A hold-out check on overfitting.** A statement is fitted on half the cases and checked on
  the other half, because more atom forms make it likelier that one holds of the reference
  on the cases tried by chance.
- **No model is called.** No readers and no developer agents: the run is seeded defects only.
- **It closes in notebook entry 03.**

## Capabilities

### New Capabilities

- `defect-coverage`: how the share of a body's defects the vocabulary can state is measured:
  the candidate statements, the strongest statable specification, the partition, the
  vocabulary versions it is computed under, and the hold-out check.

### Modified Capabilities

- `contract-composition`: the closed vocabulary gains the variant-guarded atom and the
  element atom, and `sent` is widened from payments to every writer kind.
- `agentdojo-evaluation`: the fixed node library gains travel and Slack entries, each holding
  a capability confined to its own component.

## Not in this change

- No model call: no readers, no developer agents, no proofs of new statements.
- None of `build-deferred-weave-strands`'s four parts. Budget atoms are read from the effect
  log's call counts, so they need no meter, and the composition check classifies edges, not
  bodies. Design question 6 asks whether, by that change's own end condition, it is now
  archived with nothing built.
- No new statements in any graph. Coverage is measured against what each graph states
  today, plus what V1 could state.
- No solver. A guarded or element atom is evaluated on the value in hand; whether one node's
  guarantee implies the next's requirement stays deferred.
- No change to a published paper's figures, or to entry 02's records or text.
- No travel or Slack benchmark run: the libraries are built for the seeded run. Using them in
  the architect harness is a later change.

## Impact

- `poc/contracts.py`, `scripts/graph_validator.py` (the syntax mirror), `poc/vocabulary.py`
  (versioned enumerator), `poc/architect/fieldwriters.py`, `poc/observe.py` (travel and Slack inputs and
  hosts), `poc/seeder.py`, `poc/experiment.py`, `poc/belief.py` (reused, unchanged if
  possible).
- New crates under `poc/sandbox/rust/` (travel and Slack library nodes and a shared crate),
  their WIT in a new file beside `banking.wit` (never `caps.wit`), and their committed
  components.
- `poc/agentdojo/` gains travel and Slack library entries; AgentDojo stays isolated in its
  group.
- New records under `poc/experiment2-*`, a registration file, and `notebook/03-…/`.
- Pins that must not move: Papers 2–4's figure pins, entry 02's committed records and
  rendered data, and the grants entry pin.
