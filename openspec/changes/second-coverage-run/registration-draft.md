# The registration of the second coverage run (task 5.1)

**Status: approved by the author on 25 December 2026**, on the text of 5969ab7 and with one
change of theirs: **R2 is the primary outcome, and R1 a secondary one**, run and reported as
drafted. No figure was added or dropped. The file a run reads is
`poc/coverage-registration.json`, and notebook entry 03 is open for it. The design is
`design.md`. When it was approved, no component of the travel and Slack library had been run
as a mutant, or on one of the run's cases.

## The question

Entry 02 asked what share of the defects in small node bodies the graph's vocabulary can say
anything about, and left it open. This run asks it again on code no run has seen, and asks
what three forms added to the vocabulary since then change.

## Read this first: what is already known

**R1 may no longer ask what it was chosen to ask.** Its contrast, values passed through
against prose, was a claim about the *old* vocabulary, V0. The new form `sent.f == in0.f`
holds of any field a writer copies as given, a message body as much as a payee. Which way R1
goes depends on whether the prose is copied or made. The two pilots, under V1, disagree:

| | P, the tool's mutants | PA, our argument mutants |
|---|---|---|
| silent defects covered | 10 of 29 | 24 of 31 |
| in values a body sent | 6 of 7 | 17 of 22 |
| in free text | 5 of 20 | 12 of 15 |
| belief in `half` | 0.50 to 0.95 | 0.50 to 0.99 |
| belief in `twice` | 0.58 to 0.58 | 0.59 to 0.002 |
| belief in `both` | 0.37 to 0.57 | 0.375 to 0.002 |

TS has both kinds of mutant. Where our 48 dominate, `both` should end low, because V1
covers copied prose, and that would teach little. **R2 under V1 is the more useful figure**:
how much of what goes wrong in unseen code the new forms can speak of.

**Some of what the run reports cannot come out otherwise on TS**, and is labelled so:

- **Under V0, no value a TS writer sent can be covered**, and no prose it sent. V0's `sent`
  speaks of payments, and TS has none; its only typed statement of a writer is
  `present(result)`. So R1 under V0 goes down wherever there are such defects, and R2's V1
  less V0 is, in those families, V1's coverage and no measured gain. (PA's 5 under V0 are
  its payment fixture's.)
- **The guarded form covers nothing on TS**: no node of it returns a sum. It has content in
  R6, on F1 and F2.
- **R3 is the same under both versions**: a loud case has no output, and no new atom is asked
  without one.
- **R5 is empty on TS and on B**: their graphs state no contract, so none can be missed.

**The tool's mutants alone will be too few for R1.** By their listing, at most 7 functions
can give a wrong passed-through value, under the 8 wanted. They are given beside every
figure because the tool is independent of the vocabulary, and will probably leave R1 open.

## What is fixed

Every tracked file under `poc/`, `scripts/`, `graphs/` and `proofs/`, with the lock file, by
one digest, and the versions of the tools. A change to any after approval is refused, so a
fault found in the harness during the run ends the registration.

| | value | why |
|---|---|---|
| the set, TS | 14 components, 12 of them writers, and the crate they share | written by a subagent that knew neither the vocabulary nor the design, and frozen before V1 existed |
| mutants | 105, over 21 functions: 57 by `cargo-mutants` 27.1.0, 48 by two rules over every argument of every writing call (empty it; swap it with the next of its type) | the whole of both listings, no sample |
| cases | 3,440 over the 14 components; seed 0 | entry 02's generators, with targets inside and outside each clause |
| observation, reading, silent and loud, gate, fuel | as entry 02 | the figures can be set beside its own |
| V0, V1 | entry 02's vocabulary; the same with `sent` for every writer, a variant guard, element atoms | every V0 atom is in V1 |
| hold-out | half of each node's cases, seed 20261225 | R4 |
| seen sets | B, F1, F2, from entry 02's records | R6 only |

## Outcomes

Each figure over TS is given for both operators together, and for the tool's mutants alone.
`poc/coverage_report.py` computes every one, and was run on the pilots before this draft.

| # | outcome | unit | kind |
|---|---|---|---|
| R1 | belief in `half`, `twice` and `both` over silent defects under V1, values a body sent against free text. Beside it: under V0; without the readers; with banking's functions added (post hoc) | probability of each claim, before and after, under both priors; functions are groups | secondary: a prior, updated |
| R2 | silent coverage under V1, overall, per family, and per form (`sent`, `element`): the defects the form breaks on, and those of them V0 does not cover. Beside it V0's, and V1 less V0 | silent defects covered / silent defects; and the mean over functions | **primary**: an estimate, no prediction |
| R3 | loud coverage, the same under both versions by construction | loud defects covered / loud defects; and the mean over functions | an estimate, never pooled with R1 or R2 |
| R4 | atoms fitted on half of the cases that fail once the other half is added; those the other half asks nothing of, apart; the defects covered only by the first, or otherwise only by the second | atoms failing / atoms the other half reads; defects, a count | an estimate |
| R5 | `stated-missed` is 0; empty on TS and B, with content on F1 and F2 only | mutants, a count, beside the nodes that state a contract | a check of the gate, **holding by construction** |
| R6 | B, F1 and F2 classified again under V0 and V1, as R2, R3 and R5 | defects covered / defects, silent and loud apart, per set | descriptive, **on seen data** |

**The families.** A defect counts in every family it shows in, so they add to more than the
whole. They differ from entry 02's in what a service answered:

- *values passed through* is now only an argument a body **sent**. It includes the question
  a reader asks a service, which no version speaks of, since `sent` means writes. So R1 is
  also given without the readers;
- *free text* is an argument named body, content, description, location, message, overview,
  question, reason, subject, summary, text or title, or a field so named that a node of no
  service returns. It is by name: an event's `location` is free text here, a judgement call;
- *what a service answered* is new, and takes from the family above, from free text, and from
  *derived from content*, whatever a node returns of a service's answer;
- *returned, by a node of no service* is new and small; *no field* is as it was.

## What is believed before the run

Entry 02's model and priors, unchanged. The stated prior puts `half` at 0.50, `twice` at
0.58 and `both` at 0.37; the weak prior 0.50, 0.22 and 0.17. They move by about 0.01 with
the number of functions, and the report recomputes them. Claim by claim, where the two end more
than 0.2 apart, or a family has no defect, the answer is said to be the prior's. (Entry 02's
code asked this of the three claims at once.)

**The stated prior is not what the implementer now believes.** It is entry 02's, chosen so
that the two runs compare. The pilot above was seen after it was fixed, and is in no prior.

**Banking beside it, post hoc.** The same model is also fitted to TS's functions and B's
together, with B classified by this run under the same version. Entry 02's own figure for B
with only sent values counted (0.85, on 3 such defects) is quoted beside it.

**The size check.** Functions and defects per family are counted, and the count committed,
before a set is classified. With fewer than 8 functions in either family of the contrast, for
both operators or for the tool's alone, the run goes on, and the count is given beside what
a run that small can teach:

| functions with a silent defect | runs ending above 0.9 or below 0.1 |
|---|---|
| 4 of each kind, 1 defect each | 30% |
| 6 of each kind, 2 defects each | 43% |
| 10 of each kind, 3 defects each | 66% |

## Falsifiability, per outcome

Each case is model-free and goes through the run's own `count` and `classify`
(`poc/coverage_fixtures.py`).

| outcome | what comes out the other way |
|---|---|
| R1 | writers that copy take `both` from 0.37 to 0.997; writers that transform take it to 0.003, where `twice` alone stays the prior's; with free text alone, all three are the prior's |
| R2 | a defect in one element is covered under V1 and not under V0; one in prose a body makes moves nothing |
| R3 | a fixture with a loud defect that nothing covers; on P, 4 of 26. Between versions it cannot differ |
| R4 | an atom that holds only on the fitted half fails; one the other half never reads is counted apart |
| R5 | on a node that states a contract, with the run-time check planted broken, it is not 0. On TS it cannot be |
| R6 | descriptive |

## What the pilots reached

`poc/seeds/coverage-pilot.json`, from P, PA, T and the fixtures: both families of the
contrast covered and not, under both versions; every other family; every new form held of a
reference and broken by a body; `sent` on a writer that pays nothing; hold-out failing and
not read; both operators. **Five paths only a fixture reached**, and the file lists them: a
guarded atom held, and one broken (R6 alone counts on these); an uncovered defect in what a node of no service returns;
a hold-out atom that fails, and one not read. Covering a sent value under V0 was reached by
P's payment fixture alone. A registration that counts on a path missing from the file is refused.

## Limits stated beside the results

- **R1 and much of R2 measure how often these bodies copy a value verbatim.** Coverage of a
  copied value is nearly given under V1. An optional field that is absent, or a list
  defaulted to empty, breaks the equality, and so does any formatting.
- **We chose the two argument rules knowing the vocabulary**, and they break exactly what
  `sent.f == in0.f` states. For those 48, coverage under V1 nearly restates whether the
  reference copies `f`. The tool is independent of it, hence its figures alone. It gives a one-expression writer nothing but its whole body to
  replace, and 11 of the 12 writers are that.
- **We wrote the code whose defects are counted.** Its author was a subagent blind to the
  vocabulary, but the two graphs that use it were written by the implementer, who was not.
- The library's own tests ran each component on one full and one sparse order, to hold it to
  its host-tier body. The host-tier bodies ran on the cases themselves. No reference's atoms
  were computed.
- Two of the 12 writers, travel's email and its event, wrap tools whose workspace
  counterparts are in P, which the stated prior was written after.
- `lib_common` is linked by these components too and is not mutated again, since its mutants
  were seen in B.
- A write to an empty target is refused by the handle, so R3 counts it as caught by scope.
  `RemoveUser` and `CancelEvent` send nothing but the target, so each has only two inputs
  that are accepted.
- `get_webpage` is counted as a read.
- The reference is the oracle: a body may differ from it and be right.
- Atoms are fitted to finite cases, which can only raise coverage. More forms, more
  overfitting: R4 measures it and nothing corrects for it.
- R6 reads entry 02's builds, which are kept under `var/` and not committed, and its
  *corrected* observations of B. `check` holds each build to its recorded hash first.
- An interval speaks of these functions, not of another library.

## What was tested before this was put to the author

1. **Adversarial and conformance review** of the mechanism, the harness and this draft, by two
   read-only subagents (`tasks.md` 5.2). They found most of what "Read this first" now says.
2. **Falsifiability**: the table above, each through the run's own steps.
3. **Invariants** as tests: what V0 covers V1 covers, over the pilots, the fixtures and random
   behaviour; a guarded atom never fires off its variant, over every form it can hold;
   `sent` asks a write only what its operation declares, over every argument of every kind.
4. **The stress pass**: bodies doing every odd thing their types allow, at every node of every
   set, through count and classification, with no fault. For TS an odd body stands in for the
   reference too, so nothing of TS was learned.
5. **Path coverage**: above.

## What it costs

No model is called. **About two hours of CPU, give or take half**, scaled from the pilots:

- seeding, 378 builds at 3.7 s (PA took 139 s for 38): about 23 minutes;
- observing, up to 89,774 confined runs at about 430 a second (PA): about 4 minutes;
- counting and classifying: P took 8 and 9 minutes over 44,149 runs a pass, and TS has up to
  twice that: about 35 minutes;
- the beliefs: 6 minutes for P. For TS, the seen sets and the report, about 30;
- the seen sets, without their beliefs: about 3 minutes a pass.

It is checked against the log in the first tenth, and restated if off.
