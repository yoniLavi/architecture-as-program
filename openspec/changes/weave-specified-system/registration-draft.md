# The registration of the experiment (task 8.1)

**Status: the fifth registration, approved by the author on 24 December 2026.** The file a
run reads is `poc/experiment-registration.json`, and notebook entry 02 is open for it. The
design is `experiment.md`; what four subagent reviews found, and how each registration
ended, is in `tasks.md`, 8.1.

- The first (6f322c7) and second (9c5d101) ended at faults of the harness, nothing classed.
- The third (95673cc) finished its seeded half and was stopped by the author after 24 of 80
  developer trials, to change to newer models.
- **The fourth changed four things**: the models, the repetitions (3, from 5), the limit on
  one model call (1,500s, from 600s), and the priority runs are given. No outcome, unit,
  case, mutant or prior has changed since the first approval.
- The fourth (b133c4a) was stopped by the author after 4 of 48 developer trials: a third of
  the proof refusals did not tell the developer its error. **The fifth** mends that, tells
  the developer to leave out its section's header line, and carries over the fourth's
  seeded half.
- **It was registered with results in view**: the whole seeded half, and 21 developer
  trials. So O1, O1b, O1s, O3 and O4 are not blind here: they were blind in the third, and
  the fourth ran them again and got the same.

## The question

What share of the behavioural defects in small node bodies can the graph's statement
vocabulary say anything about, and what share do the statements a graph makes today catch?

## What is fixed

Every tracked file under `poc/`, `scripts/`, `graphs/` and `proofs/`, with the lock file,
by one digest: the crates, their components, the graphs and their contracts, the prompts,
the statements and the harness. Beside it: the versions of `rustc`, `cargo` and
`wasm-tools`, and the hashes of Charon and Aeneas. A change to any after approval is
refused. **So a fault found in the harness mid-run ends the run**: it needs a new
registration. A finished step's records are carried over only where nothing that step reads
has changed, which is checked (`experiment.UNREAD`), and they keep the name of the
registration they were made under. The `claude` CLI
updates itself, so its version is recorded in every record and not fixed.

| | value | why |
|---|---|---|
| seeded defects | every `cargo-mutants` 27.1.0 mutant, default operators, of B's six subjects and `lib_common`, and of F's 14; each listing's digest is registered | a tool independent of the vocabulary; the whole set, no sample |
| counts, by listing only | B 91 (63 in `lib_common`); F 131 (63 in `node_start_run`) | nothing of B or F has been built or run as a mutant |
| cases | at least 64 distinct inputs of the declared type per site (a type with fewer gives all it has), seed 0 | every boundary value of every field, then seeded draws |
| obs | returned value, every crossing with every argument, model calls, refusal (`capability`, `fuel`, `trap`) | prompts and task labels are never compared |
| bound | 50,000,000 fuel; the reference must stay under a tenth of it | what a body spends is the same on every platform |
| developer agents | `claude-sonnet-5-6` and `claude-opus-5-6`; 8 nodes × 3 repetitions; at most 5 attempts | 48 trials, at most 15 pairs a statement |
| the 8 nodes | DropSeen, SummariseItem, ComposeDigest, GenerateResponse; SendMoney, UpdateScheduledTransaction, UpdateUserInfo, Extract | every proved node with a graph; ScheduleTransaction is in none |
| readers | the same two models, one call per body and reader, no repair | F: the 188 of Paper 3's 210 P0 bodies that built. B: at most 24 first attempts. At most 424 calls |
| calibration | 20 of those bodies, drawn by a fixed seed from their names, so known now; read by the author | how often a confirmed difference is no defect |
| ceiling | the subscription only; stop at 90% of any usage window and resume | no paid API |

B, the feed-triage graph and customer-support are reported apart and never pooled.

## Silent and loud

On one case where a body differs from its reference it is **loud** if it returned no
output, and every request of its that reached a service is one the reference made, in the
same order. A request the service turned away did reach it; one the handle refused did
not. Otherwise the case is **silent**. A defect is silent if any of its cases is, and is
then classed on its silent cases alone. The same rule serves mutants and readers' defects.

## Outcomes

| # | outcome | unit | kind |
|---|---|---|---|
| O1 | silent seeded coverage: (`stated-missed` + `stated-caught` + `statable-not-stated`) / silent observable mutants, each judged on its silent cases alone | mutant, attributed once | see "What is believed before the run" |
| O1b | the same over the loud observable mutants | mutant | estimate |
| O1s | O1 with prompt-only mutants counted as `not-statable` | mutant | sensitivity |
| O2 | coverage over distinct confirmed reader-found defects | body and part | estimate |
| O3 | `stated-missed` | mutant, defect | **a check of the gate, holding by construction** |
| O4 | `statable-not-stated` / all statable, per subject | mutant | descriptive |
| O5 | pairs of accepted bodies of one statement that differ observably / all pairs | pair, per statement | estimate, a lower bound |
| O6 | attempts, refusals by stage, model seconds, statement and proof lines | trial | descriptive |

Beside every seeded coverage: what is believed of it before and after, the mean over
functions, its breakdown by family, function and subject, and a
stricter figure: defects of which something can be said in *every* case they show. The
corpus is a census of these functions' mutants, so an interval says what they tell of the
mean over those functions, and is no sampling error of the count. Also reported: silent defects refused only in cases
where they are loud (never counted as covered); coverage with `gate-refused` mutants; the
share of a body's own cases on which it already differs from the reference; reports that
differ only in another part.

## What is believed before the run

*The author, 22 December 2026: Bayesian throughout, and the prediction is just an initial
prior.* So nothing here passes or fails. The belief below is registered, the run updates
it, and the report gives both and the distance between them.

**The contrast.** The vocabulary speaks of values passed through a body (a payee, an
amount, a date) and hardly of prose. The claims are about the *rates* behind B's silent
defects: how likely a silent defect of each kind, in these functions, is to be one that
something can be said of.

| claim | stated prior | weak prior |
|---|---|---|
| `half`: for values passed through, the rate is at least a half | 0.50 | 0.50 |
| `twice`: it is at least twice the rate for free text | 0.58 | 0.21 |
| `both` | **0.37** | 0.17 |

These depend a little on how many functions there are, and the report recomputes them. A
rate stays uncertain when every defect is known, so the report also says whether each claim
is true of the defects themselves.

- **The model** (`poc/belief.py`) is the cost runs' hierarchical logistic, with functions as
  its groups, since the mutants of one function tend to share a fate. It asks after the
  mean rate over the functions that have such a defect, so no function with many mutants
  sets it; the share over all defects is given beside it.
- **A defect counts in every family it shows in**, with the class that statements about
  *those parts* give it. So these counts add to more than the whole.
- **The stated prior.** For values passed through, a half (90% between 17% and 82%), with
  no lean. For free text, about 20% (4% to 57%). In the model: `mu` Normal(0, 1) and
  Normal(-1.6, 1.1), `tau` HalfNormal(1).
- **Why these.** For values passed through, two things pull apart: every field of a payment
  can be named, and only `SendMoney` relates all of its own (`UpdateUserInfo` relates none,
  and an absent optional field undoes most of `UpdateScheduledTransaction`'s). P gives 3 of
  7. For free text the grammar can bound a length and little else, but text passed through
  a payment's subject can be named too; P gives 3 of 20. Both are wide: P is not B.
- **The author chose this contrast on a figure that was wrong.** It was put as 3 of 4
  against 1 of 18, with a prior leaning to 61% and `both` at 0.56. That count filed each
  defect under its best-covered caller's family, which favoured the claim. Counted fairly
  it is 3 of 7 against 3 of 20, the lean is gone, and on P itself none of the claims is
  true of the defects.
- **The weak prior** is the cost runs' primary one (`mu` Normal(0, 1.5), `tau`
  HalfNormal(1)), the same for both kinds, and so starts against the contrast. Where the
  two posteriors differ by more than 0.2 on any claim, or one kind has no defect, the
  report says that the answer is the prior's and not the data's.
- **P is in the stated prior and nowhere else.** It was written after P was seen, so P's
  data are never added to B's.
- **What a run this size can teach** (simulated from the stated prior,
  `poc/seeds/belief-worth.json`):

  | functions with a silent defect | mean belief in `both` after, where it is true | where it is false | runs ending above 0.9 or below 0.1 |
  |---|---|---|---|
  | 4 of each kind, 1 defect each | 0.51 | 0.25 | 30% |
  | 6 of each kind, 2 defects each | 0.69 | 0.20 | 43% |
  | 10 of each kind, 3 defects each | 0.78 | 0.13 | 66% |

  How many functions of B have such defects is not known, and was not looked at. At the
  smallest size a true contrast ends near even odds, so a run may well leave it open; that
  is then what is reported.
- **No decision hangs on it.** The report states probabilities, and the wording "confirmed"
  or "refuted" is not used.

The weak prior gives every other coverage its 90% interval: O1 whole, and in the other two
families; O1b; and O2, with nodes as groups. F1 and F2 are updated apart from B, from the
same priors. O5 is a count: its pairs share bodies, so no belief is stated.

## Paths the outcomes count on, each reached by the pilots

`stated-caught` and `not-statable` (loud), `statable-not-stated` and `not-statable`
(silent); atoms of the output, relational and budget kinds; the families "free text", "structured from
input", "derived from content" and "no field"; a reader's report confirmed, unconfirmed and
differing elsewhere; a pair that differs and one that does not. **Not reached, and counted
on by nothing**: `stated-missed`, a provenance atom, and a silent *mutant* caught by a
statement a graph makes today (a reader's planted report was).

**The last is half of the question, and on B its answer is known now.** No banking graph
states an `ensures`, so on B only a scope refusal can be `stated-caught`, and a body whose
one crossing is refused has only stopped. Silent `stated-caught` on B is therefore 0 or
nearly, by construction, and O4 there is 1. It is reported as a check, never as a finding.
The question is open on F, whose graphs do state contracts.

## Falsifiability, per outcome

| outcome | a model-free case that comes out the other way |
|---|---|
| O1 | free text 0 of 12; a payment 5 of 5, under the vocabulary as it is |
| O1b | P: 4 of 26, all by scope |
| O1s | P: `lib_ws_extract`'s prompt-only mutant moves 7 of 29 to 7 of 30 |
| O2 | the planted free-text report is `not-statable`; the note past its bound is `stated-caught` |
| O3 | with the run-time check disabled, a broken `ensures` is `stated-missed` |
| O4 | stating SVS(R)'s contract atoms turns `statable-not-stated` into `stated-caught` |
| O5 | S3's loose statement gives slack 1, on two hand-written bodies; `DropSeen`'s exact one gives 0. Where a statement fixes the output, 0 is by construction |
| O6 | descriptive |

## Departures from `experiment.md`, each found on P or in review

- The prediction is a prior and not a threshold, and intervals are credible intervals from
  a hierarchical model, not Wilson's or a resampling's (the author).
- Loud and silent defects are analysed apart, case by case. The split was made after P was
  seen (the author), and corrected in review.
- A mutant's class is the highest over its callers' *silent* cases, not over all.
- A passed deadline is a harness fault, not an observation.
- Inputs come from the boundary generators, not `contracts.strategy`.
- S3's loose pair is built on a fixture, since its second body is one of F's mutants.
- A fourth field family, "no field: outcome or calls".
- `gate-refused` mutants are in no coverage; the figure with them is beside.
- A reader's defect is classed at its witness, on the part it names. Reports of one body are
  one defect where each names a part that also differs on the other's witness, and so on
  through a chain of them.
- Paper 3's 22 first attempts that did not build are not read.
- 8 statements and 48 trials, not 9 and 90 (80 until the third registration ended).
- P and a typed set T gained fixtures: free text, a payment, a feed report.

## Limits stated beside the results

- The reference is the oracle: a body may differ from it and be right.
- **O1's remaining choices all raise it.** They raise each family's figure alike. A mutant takes its highest class over its
  callers, and 63 of B's 91 are in one crate that six subjects link. One silent case of
  which something can be said covers the mutant, whatever its others show. The stricter
  figure beside O1 bounds this.
- **O1 and O2 are not comparable.** O1 counts a statement broken anywhere in the
  observation; O2 only statements about the part a reader named.
- SVS(R) is fitted to finite cases, which can only raise coverage.
- Readers and developers are one model family: diversity, not independence.
- O2 on B covers four of its six subjects: `lib_read` and `lib_respond` have no proved
  statement for a developer to write against.
- A banking core is one host call inside a trusted shell, so agent-written banking bodies
  have little room for defects. None is a possible result.
- The vocabulary has no atom for a sum's variant or for a list's elements, and declared
  field types are not statements. `ModerateContent`, `GenerateResponse` and `DropSeen` keep
  nothing but call bounds, so a low figure there is the vocabulary's.
- A call bound is the reference's own maximum over its cases. A body that pays twice where
  the reference may retry once breaks it only if it also asks a third time.
