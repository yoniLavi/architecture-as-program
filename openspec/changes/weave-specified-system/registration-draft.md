# Draft registration of the experiment (task 8.1)

**Status: third draft, 22 December 2026. Not approved, and nothing here has run.** The
file a run reads (`poc/experiment-registration.json`) is written from this once the author
approves it, with a notebook entry opened at the same time. Until then every step of
`poc/experiment.py` refuses. The design is `experiment.md`. Three subagent reviews refused
the first two drafts; what they found is in `tasks.md`, 8.1.

## The question

What share of the behavioural defects in small node bodies can the graph's statement
vocabulary say anything about, and what share do the statements a graph makes today catch?

## What is fixed

Every tracked file under `poc/`, `scripts/`, `graphs/` and `proofs/`, with the lock file,
by one digest: the crates, their components, the graphs and their contracts, the prompts,
the statements and the harness. Beside it: the versions of `rustc`, `cargo` and
`wasm-tools`, and the hashes of Charon and Aeneas. A change to any after approval is
refused.

| | value | why |
|---|---|---|
| seeded defects | every `cargo-mutants` 27.1.0 mutant, default operators, of B's six subjects and `lib_common`, and of F's 14; each listing's digest is registered | a tool independent of the vocabulary; the whole set, no sample |
| counts, by listing only | B 91 (63 in `lib_common`); F 131 (63 in `node_start_run`) | nothing of B or F has been built or run as a mutant |
| cases | at least 64 distinct inputs of the declared type per site (a type with fewer gives all it has), seed 0 | every boundary value of every field, then seeded draws |
| obs | returned value, every crossing with every argument, model calls, refusal (`capability`, `fuel`, `trap`) | prompts and task labels are never compared |
| bound | 50,000,000 fuel; the reference must stay under a tenth of it | what a body spends is the same on every platform |
| developer agents | `claude-sonnet-5-5` and `claude-opus-5-5`; 8 nodes × 5 repetitions; at most 5 attempts | 80 trials |
| the 8 nodes | DropSeen, SummariseItem, ComposeDigest, GenerateResponse; SendMoney, UpdateScheduledTransaction, UpdateUserInfo, Extract | every proved node with a graph; ScheduleTransaction is in none |
| readers | the same two models, one call per body and reader, no repair | F: the 188 of Paper 3's 210 P0 bodies that built. B: at most 40 first attempts. At most 456 calls |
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
| O1 | silent seeded coverage: (`stated-missed` + `stated-caught` + `statable-not-stated`) / silent observable mutants, each judged on its silent cases alone | mutant, attributed once | see "The prediction" |
| O1b | the same over the loud observable mutants | mutant | estimate |
| O1s | O1 with prompt-only mutants counted as `not-statable` | mutant | sensitivity |
| O2 | coverage over distinct confirmed reader-found defects | body and part | estimate |
| O3 | `stated-missed` | mutant, defect | **a check of the gate, holding by construction** |
| O4 | `statable-not-stated` / all statable, per subject | mutant | descriptive |
| O5 | pairs of accepted bodies of one statement that differ observably / all pairs | pair, per statement | estimate, a lower bound |
| O6 | attempts, refusals by stage, model seconds, statement and proof lines | trial | descriptive |

Beside every seeded coverage: its Wilson 95% interval, a 95% interval that resamples whole
functions, the mean over functions, its breakdown by family, function and subject, and a
stricter figure: defects of which something can be said in *every* case they show. The
corpus is a census, so an interval says how far the figure hangs on a few mutants or
functions; it is no sampling error. Also reported: silent defects refused only in cases
where they are loud (never counted as covered); coverage with `gate-refused` mutants; the
share of a body's own cases on which it already differs from the reference; reports that
differ only in another part.

## The prediction

*To be settled by the author.* The first draft predicted O1 ≥ 0.5 on B. What the code and
the pilot now say of that:

- P's silent coverage is **7 of 29**. The free-text fixture is 0 of 12, the payments
  fixture 5 of 5, and P's own library 2 of 12. By the stricter figure it is 2 of 29.
- Of B's six subjects, only `SendMoney` relates every field it sends to its input.
  `UpdateScheduledTransaction` relates its `id` and has provenance on recipient and amount;
  an absent optional field makes the other relations false of the reference.
  `UpdateUserInfo` keeps a presence atom and call bounds, `Extract` presence and lengths,
  the readers and `Respond` next to nothing about what they pass on.
- So O1 ≥ 0.5 would more likely fail than hold.

## Paths the outcomes count on, each reached by the pilots

`stated-caught` and `not-statable` (loud), `statable-not-stated` and `not-statable`
(silent); atoms of the output, relational and budget kinds; the families "free text", "structured from
input", "derived from content" and "no field"; a reader's report confirmed, unconfirmed and
differing elsewhere; a pair that differs and one that does not. **Not reached, and counted
on by nothing**: `stated-missed`, a provenance atom, and a silent defect caught by a
statement a graph makes today.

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
- 8 statements and 80 trials, not 9 and 90.
- P and a typed set T gained fixtures: free text, a payment, a feed report.

## Limits stated beside the results

- The reference is the oracle: a body may differ from it and be right.
- **O1's remaining choices all raise it.** A mutant takes its highest class over its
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
