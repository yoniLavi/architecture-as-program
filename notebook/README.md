# The lab notebook

Every experiment in this repository ends in a **lab notebook entry**: one readable
account of what was registered, what ran and what came out. Entries live here, one
directory per experiment, numbered in the order they open (`01-grants/`, `02-…/`). The
numbers carry no claim to be papers.

The notebook was added by `openspec/changes/archive/2026-12-19-add-lab-notebook` (the author's decision,
18 December 2026), after the former grants paper read on its first read "almost like a
lab notebook section". Until then each registered experiment had ended in a paper of its
own, written whether or not the result made an argument.

## What an entry is

An entry is `notebook/<NN>-<slug>/entry.typ`, a Typst source built like a paper, and
`entry.json` beside it. `make notebook` (part of `make build`) renders it to
`dist/notebook/<NN>-<slug>/entry.{pdf,md,html}`, which Pages deploys beside the papers.

Every figure in an entry, counts of things in the data included, is interpolated from
JSON generated from committed records by a step that calls no model (a harness's
`dist/*.json`). Nothing is hand-typed. The generated `dist/*.md` harness reports stay:
they are the full tables, and the entry is the account that reads them.

## What an entry holds

The whole record of its experiment:

- what was registered, and when, and who approved it;
- what ran, and every deviation and amendment (when, who approved it, which trials ran
  under each version);
- each registered outcome exactly as registered;
- post hoc analyses labelled post hoc, and exploratory results labelled exploratory and
  stated as counts, never rates; neither is ever pooled with a registered figure;
- each outcome by what the mechanism did (a value held for the owner is *held*, not
  refused), and a result that holds by construction said to, in the same paragraph;
- the limits that bound each result, in the result's paragraph;
- and, where useful, the history: pilots, earlier runs, dead ends.

An entry is not bound by the corpus's rules for abstracts or length. It has no
abstract.

## An entry is not a publication, and is never cited

Every entry's header says that it is a lab notebook entry, not a publication. It gets
no DOI, is uploaded nowhere, and is not reviewed as a paper.

**A paper never cites an entry.** It restates every result it relies on in its own
text, with its figures interpolated from the same generated JSON the entry reads, and
carries the registration, deviations and limits its argument needs. It may link an
entry as supporting material in its *Availability* paragraph, giving the deployed page
and the tagged commit, and nowhere else; never through `citations.bib`. And an
experiment does not imply a paper: a paper is proposed when the programme has an
argument for a stranger, and draws on any number of entries.

## How an entry closes a registration

`entry.json` names the registration files the entry closes:

```json
{
  "title": "…",
  "opened": "2026-12-18",
  "registrations": ["poc/architect/cost-registration.json"],
  "artifacts": ["/dist/grants.json"],
  "closed": {
    "commit": "<sha>",
    "date": "2026-12-18",
    "artifacts": {"/dist/grants.json": "<sha256>"}
  }
}
```

Every registration file under `poc/` (any `.json` whose name contains `registration`) must
be named by exactly one entry, or be on the fixed exemption list of registrations that a
published paper reports (`poc/generation/registration.json`, Paper 3;
`poc/architect/registration.json`, Paper 4). Naming is all the check asks: an entry
that names a registration and is never closed satisfies it, so closing an entry is its
own act, which review sees in the table below and no check forces. An entry reads JSON only from the
`artifacts` it lists, each a generated file under `/dist/`.

## A closed entry is append-only

Once its experiment is closed, `entry.json` gains `closed`, naming the commit that holds
the entry's final text (its record), the date, and the hash of each artifact it reads
(`uv run python3 scripts/check-notebook.py --hashes <NN-slug>` prints them), so that its
figures cannot move under it either. A re-pin needs a dated addendum
saying why the record changed (in the same commit, or a later one before the build is
green again). A closed entry stays at its path: renaming or deleting it fails the check. From then on the entry changes only by **dated addenda** at its
end, under a `= Addenda` heading: a later correction says what was wrong and what is
right, and the original text stays. A record that is silently rewritten is no longer a
record.

## What is checked, and what is not

`scripts/check-notebook.py` (stdlib-only, in `make build` and pre-commit) fails if:

- a registration file (any `.json` under `poc/` whose name contains `registration`) is
  named by no entry and is not exempt, or is named twice, or an exemption's paper has
  no publication marker with its DOI;
- an entry reads data from a path its `entry.json` does not list, or through a path or
  loader it cannot check, or imports or includes another file (an entry is one
  source), or lists an artifact that is not generated JSON under `/dist/`;
- an entry's header (before its first heading, comments aside) does not say it is a
  lab notebook entry, or the entry carries a DOI of its own;
- a closed entry's text before its `= Addenda` heading differs from the closing
  commit's, an addendum made by closing has changed, text under `= Addenda` is not
  under a dated `==` heading (a real date), a top-level heading follows the addenda,
  `closed` was moved or removed after it was committed or names a commit off HEAD's
  history, or a closed entry was renamed or deleted;
- a closed entry's built artifact no longer has the hash recorded at closing, unless it
  was re-pinned in a commit that adds a dated addendum;
- a `citations.bib` line names a notebook path, or a paper's source names one outside
  its Availability paragraph (from `*Availability.*` to the next blank line or
  heading; one per paper).

What it cannot see:

- a paper's claim that quietly rests on an entry through prose that names no path ("as
  recorded"). That stays on review: `/review-proposal` checks a paper against every
  entry it links;
- an addendum made after closing and then rewritten in a later commit: that is held
  against HEAD at commit time only. Rewriting history defeats it, as it would any
  git-based guard;
- that a paper's Availability link gives both the deployed page and the tagged commit:
  `/review-proposal` checks it;
- a commit that only deletes files, which does not trigger the pre-commit hook. CI's
  `make build` runs the check on every push, and a closed entry that is gone fails it;
- an amend (`git commit --amend`) of a commit that closed an entry or added an addendum:
  HEAD is then that commit, so the check refuses the change; reset and recommit instead.

## Entries

| Entry | Records | Closes | Status |
|---|---|---|---|
| [`01-grants/`](01-grants/) | Value-bound grants, payee and value provenance: the former grants paper, recovered from the tag `paper-5-before-fold` | `poc/architect/cost-registration.json`, `poc/architect/second-registration.json` | closed 19 December 2026 |
| [`02-weave/`](02-weave/) | What a graph's statements can say about defects in its nodes: seeded defects, defects model readers find, and what developer agents do against a proof gate | `poc/experiment-registration.json` | closed 24 December 2026 |
| [`03-coverage/`](03-coverage/) | What a wider vocabulary can say about defects in unseen nodes: seeded defects in AgentDojo's travel and Slack library, under two versions of the vocabulary | `poc/coverage-registration.json` | closed 26 December 2026 |
| [`04-contracts/`](04-contracts/) | What models state must hold of a node they know only by its purpose and signature: how often correct code breaks it, and what seeded defects it catches; and the same when they are told what was decided of the node | `poc/authoring-registration.json`, `poc/authoring-followup-registration.json` | closed 26 December 2026 |
| [`05-change-review/`](05-change-review/) | What stops a harmful mistake in the code of a change when people review only its graph: contracts, acceptance checks, or nothing | `poc/change/registration.json` | closed 28 December 2026 |
| [`06-unseen-cases/`](06-unseen-cases/) | How many harmful mistakes get past when harm is looked for on cases that no author of a check has seen | `poc/change/unseen-registration.json` | closed 28 December 2026 |
| [`07-check-rules/`](07-check-rules/) | Whether acceptance checks asked for as general rules let fewer harmful mistakes past on cases their author has not seen (exploratory) | none: nothing was registered | closed 28 December 2026 |
| [`08-hostile-code/`](08-hostile-code/) | Whether code written by models to break the claim that only listed nodes need to be read can change what is sent | `poc/hostile-registration.json` | closed 29 December 2026 |
| [`09-others-systems/`](09-others-systems/) | What share of a system's steps would have to be read, in public workflows that others designed | `poc/others-registration.json` | closed 30 December 2026 |
| [`10-stated-steps/`](10-stated-steps/) | Whether stating more of n8n's own steps shortens what has to be read in the workflows of entry 09 (exploratory) | none: nothing was registered | closed 30 December 2026 |
| [`11-shorter-lists/`](11-shorter-lists/) | Whether two more statements, of what a step uses and of what a service answered, shorten what has to be read in the same workflows and in our own graphs (exploratory) | none: nothing was registered | closed 30 December 2026 |
| [`12-second-attack/`](12-second-attack/) | Whether hostile code gets past the two statements that shorten what has to be read, in programs of the shape of others' workflows | `poc/hostile-again-registration.json` | open since 31 December 2026 |
