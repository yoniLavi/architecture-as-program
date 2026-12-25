# Design

Status: proposed and approved by the author, 25 December 2026. The measurement this change runs is entry
02's, set out in `openspec/changes/archive/2026-12-24-weave-specified-system/experiment.md`
and `registration-draft.md`. What is kept from it is named, not restated. What is new is
argued here.

## Context

Entry 02's seeded banking run left the contrast between values passed through and free text
at 0.41, against a stated prior of 0.37 (corrected). Three causes, each a design input here:

1. **Too few functions.** Values passed through had silent defects in 3 functions, and free
   text in 8. The registration's simulation needs about 10 of each for two runs in three to
   end decisively.
2. **A definition fixed too late.** Counting what a body *sent*, not what a service
   answered, moves the belief to 0.85. But that figure rests on 3 defects and was computed
   after the run.
3. **A narrow vocabulary.** It has no atom over a sum's variant or a list's elements, and
   `sent` names only payments.

The readers' half (O2) found nothing in banking, and is the part that costs model time.

## Goals and non-goals

**Goals:** an answer to entry 02's contrast that a run of this size can give, under
definitions fixed beforehand; and, on the same defects, how much coverage the vocabulary
was holding back.

**Non-goals:** readers, developer agents, proofs, statements added to graphs, the deferred
strands, and any travel or Slack benchmark result.

## Decisions

### D1. New seeded domains: AgentDojo's travel and Slack suites

- **Why these.** Banking's writers gave 3 functions with silent defects in values passed
  through. Travel and Slack together have 12 state-changing tools whose arguments are mostly
  such values:
  - travel: reserve a hotel, a car or a restaurant; create or cancel a calendar event; send
    an email;
  - Slack: send a direct or a channel message; add a user to a channel; invite or remove a
    user; post a web page.

  Several also send free text (an email body, a message, a page). Both suites are pinned in
  the AgentDojo version already in use (`089ed468`, which has `travel` and `slack`), and the
  library could later serve the architect harness on two more suites.
- **Why not reuse.** Banking and the two canonical graphs have been classified, and their
  figures seen. Workspace is the pilot set P, and it is in the stated prior.
- **The libraries are built the way banking's and workspace's are:** a reader per tool
  family, one writer per state-changing tool, an inference-only extractor, and a shared
  crate. Their WIT goes in a new file beside `banking.wit`, never `caps.wit`.
- **Their references are frozen by hash before V1 exists** (D2). Which hands write them is
  open question 3.
- **Estimated size, with its basis.** At banking's measured rate (about 76 mutants from its
  ~420 lines, one per 5–6 lines), ~800–1,000 lines give ~150–200 mutants. How many
  functions will carry a silent defect in each family is not known. D5 says what happens
  if it falls short.

**Added 25 December 2026, before anything of TS was built as a mutant (the author).** The
estimate above was wrong: the tool lists 57 mutants, and a one-expression writer gives it
nothing but the whole body to replace, which the gate refuses. A second operator is applied
to every argument of every writer's call (`poc/arguments.py`; `tasks.md` 4.5): empty it, and
swap it with the next of its type. It gives 48 more. The cost is independence, since we
wrote the rules knowing the vocabulary, so every figure is also given for the tool's
mutants alone. And since the writers copy most values as given, R1 over both operators
asks, more than before, how often they do (D4's correction).

### D2. The vocabulary, V0 and V1

**V0** is entry 02's enumerator exactly. It stays reproducible, and a test holds entry
02's committed classes to it.

**V1** adds three forms to `poc/contracts.py`, the validator's syntax mirror and the
enumerator:

| form | example | what it reaches |
|---|---|---|
| a variant guard | `when out is Rejected: out.text == in0.text` | atoms that hold on one branch of a sum. An unguarded variant atom holds of a reference only if it always returns one variant, so on its own it would add almost nothing. |
| element atoms | `each out.items: it.score >= 0`, `each out.items: it in in0.items` | a filter that invents or alters an item, and a bound on every element |
| `sent` for every writer kind | `sent.channel == in0.channel` | relates an email's recipient or a message's channel to the node's input, as already for a payee |

- **What stays out:** nested guards or quantifiers, guards on inputs, length relations
  between two lists, and any arithmetic.
- **Why each atom stays checkable without a solver.** A guard and an `each` are evaluated
  on the value in hand, and `it in in0.items` is a bounded scan.
- **What this costs.** The composition check that stays deferred gets harder: implication
  under a guard or a quantifier is no longer a table lookup. That is stated, not solved.
- **This widens the ceiling** that `poc/contracts.py`'s docstring names ("no quantifiers").
  The docstring is updated to say exactly how, and that the widening is bounded.
- **The enumerator's literals do not change.** Types, the graph's contracts, 0, and the
  reference's own call maximum, as before. V1 changes only which forms are combined with
  them. So, by construction, a mutant covered under V0 is covered under V1. A property test
  holds that.
- **The syntax is provisional** until 1.x is built. The author approves the forms, not
  their spelling.

### D3. Families, with "passed through" fixed as sent

Families as in entry 02, with one split made before the run:

- *values passed through*: an argument a body sent across a crossing that is not a model
  call;
- *what a service answered*;
- *derived from content*;
- *free text*;
- *no field*: a call made or dropped, or success turned to failure.

*As built (25 December 2026): the second family takes from the fourth too, since prose a
service answered is what it answered; and what a node of no service returns, prose aside, is a
sixth, small family. `registration-draft.md` gives each whole.*

The contrast is between the first family and free text. A defect counts in every family it
shows in, as before.

### D4. Outcomes

Labels and units are fixed here, as AGENTS.md asks. Every figure is Bayesian, under
`poc/belief.py`'s model, reused unchanged, with functions as groups.

**The author, at approval (25 December 2026): R2 leads, and R1 is secondary.** The new forms cover
prose a body copies as well as values, so R1 asks mostly how much these bodies copy.

| # | outcome | kind | comes out the other way when (model-free) |
|---|---|---|---|
| R1 | **the contrast** (primary): belief in `half`, `twice` and `both` over silent seeded defects in T and S, under V1 | prior, updated (D6) | a fixture library whose writers *transform* what they send (a prefix, a changed case) gives `both` low, since no path equality holds of the reference; one with only free-text writers leaves values passed through without defects, and the report says the answer is the prior's |
| R2 | **what the vocabulary held back**: silent coverage under V0 and V1, per family and overall, and their difference, on the same mutants | estimate, no prediction | a fixture whose defects all lie in one branch of a sum is 0 under V0 and covered under V1; one whose defects are all in free text moves 0 |
| R3 | **loud coverage**, under each version, never pooled with R1 or R2 | estimate | as entry 02's O1b |
| R4 | **hold-out**: the share of fitted atoms that fail on the held-out half, and the coverage resting on them alone | estimate | a fixture whose reference matches an atom only on the fitted half |
| R5 | **the gate check**: `stated-missed` = 0 | a check of the gate, **holding by construction**, labelled so | a planted trusted-base fault makes it non-zero |
| R6 | **B, F1, F2 re-classified under V1** | descriptive, labelled as on seen data | — |

**Corrected 25 December 2026, before any fixture was built.** R1's row first said that writers
passing values through *untouched* give `both` low. It is the other way round, run through
`vocabulary.judge` and `belief.contrast` on ten synthetic writers of each kind (free text
wholly uncovered in both): untouched, every defect breaks `sent.f == in0.f` and `both` goes
from 0.37 to 1.0; transformed, no such atom holds of the reference and it goes to 0.0.

**What that says about R1, for the author at registration.** Under V1 a value that a writer
copies verbatim is covered almost by definition, so R1 asks how often these bodies copy
verbatim on every case (an optional field that is absent, or a list defaulted to empty, breaks
the equality), and not how good the vocabulary is at finding defects. The same holds of
*free text a writer copies*: families keep entry 02's order, in which an argument named
`body` or `content` is free text even when sent, so `sent.body == in0.body` covers it, and
that pulls `twice` and `both` down. So R1 can come out either way, for reasons that are
about the code's shape.

R1 is computed under V1, the vocabulary the claim is about. R1 under V0 is given beside it.

### D5. The size check

After every mutant of T and S has been observed, and before any is classified, a record
counts the functions and defects per family, and holds no class. It is committed, and
classification refuses to start without it. Open question 4 is what follows a shortfall.
The recommended answer is to classify anyway, and report the count beside the power table,
because nothing in the count shows a coverage.

### D6. The prior

See open question 2. Whichever is chosen, the weak prior is reported beside it, with entry
02's rule that a gap over 0.2 between the two marks the answer as the prior's.

### D7. Nothing calls a model

With no readers and no developers, the run is CPU only. Entry 02's harness guards carry
over: the registration is committed and unedited; the tree equals `HEAD` before each
step; a harness fault stops the run. Progress output follows "Long-running work", and runs
lower their priority (`poc/polite.py`).

### D8. The five steps before approval

The five steps are run on the registration before it goes to the author: adversarial review,
falsifiability, invariants, the stress pass and pilot coverage. They are tasks 5.2–5.6. Pilot
coverage here means that every outcome's path is reached on P and on the fixtures: each
family, each V1 form, guarded and element atoms both satisfied and broken, and `sent` on a
non-payment writer.

## Risks and trade-offs

- **We write the references.** The code whose defects are counted is ours. Freezing it before
  V1 exists bounds this risk without removing it (open question 3).
- **More atom forms, more overfitting.** R4 measures it. It is not corrected for.
- **The functions may still be too few** (D5). Then the run is reported as one a run this
  size can leave open, as entry 02 was.
- **The contrast was chosen on banking.** Its edge, values passed through against free
  text, came from entry 02's pilot. T and S test it fresh, but the question is not new.

## Estimate

*Superseded 25 December 2026: 14 components and a shared crate, 105 mutants; the measured estimate
is in `registration-draft.md`.*

| part | size | basis | time |
|---|---|---|---|
| two libraries | ~20 crates, ~800–1,000 lines | banking: 27–60 lines a crate, plus a shared crate | building, not a run |
| mutants | ~150–200 | banking's rate, one per 5–6 lines | `experiment.md` estimated 2–4 h CPU for 300–500 mutants, a build and a few hundred confined runs each; scaled, **about 1–3 h CPU**, an estimate to be checked against progress output early, not a measurement |
| classification | each mutant twice, V0 and V1, plus hold-out | — | minutes |

No model time.

## Open questions for the author

*All six answered by the author on 25 December 2026, each on its recommended option (`tasks.md` 0.1). The author approved the change the same day.*

1. **Readers and developers: drop them?** *Recommended: drop.* Banking's readers had
   nothing to find, and a confirmed report was a low bar (entry 02). The seeded half is
   where the contrast lives. The alternative keeps O2 on travel and Slack, with bodies
   written by developer agents *without* proofs, so they would hold defects: about 6–10 h of
   model time.
2. **The prior for R1.** *Recommended: entry 02's stated prior, as registered, recomputed for
   T and S's function counts*, with B's sent-only result shown beside as a post hoc
   sequential update. Its definition was chosen after the run, and 3 defects should not
   carry the answer. The alternatives: start from B's sent-only posterior (0.85), or use the
   weak prior alone.
3. **Who writes the travel and Slack references?** *Recommended: a subagent briefed with
   AgentDojo's tool signatures and the banking library as a pattern, but not with the
   vocabulary or this design*, the brief recorded and checked by `poc/withheld.py`. The
   alternative is that the implementer writes them in session before V1, which is quicker
   and less independent.
4. **If a family has fewer than 8 functions with a silent defect at the size check?**
   *Recommended: classify anyway, and report the count beside the power table.* The
   alternative is to add mutants from a reserve fixed now. No unseen reserve of our own code
   exists except new code, so this would mean writing more crates after the count.
5. **V1's forms.** *Recommended: all three* (the variant guard, element atoms, `sent` for
   every writer kind), each with its own column in R2. The alternative is `sent` only, the
   smallest change: R2 would then speak only to values passed through.
6. **`build-deferred-weave-strands`.** This design uses none of its parts: budget atoms come
   from the log's call counts, and composition classifies edges. *Recommended: archive it
   now with nothing built*, as its end condition says, and keep its text in the archive for
   whoever needs a part later. The alternative keeps it open.
