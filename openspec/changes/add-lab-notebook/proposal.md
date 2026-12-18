# A lab notebook beside the papers

> **Status: approved by the author on 18 December 2026** (task 0.1); proposed the same day. Written at the author's request
> after the first read of the former grants paper. The idea and its central rule are the
> author's: an experiment closes with a write-up, kept in the repository and treated as a
> lab notebook, which no paper ever cites. Nothing is implemented before task 0.1.

## Why

Until now each registered experiment has ended in a paper of its own. Measured at
`b0eb7da`: there are four registration files (`poc/generation/registration.json`,
`poc/architect/registration.json`, `poc/architect/cost-registration.json`,
`poc/architect/second-registration.json`), and three papers were each built around one
experiment: Paper 3 (generation), Paper 4 (architect) and the former grants paper, which
covered the last two. Paper 1 and Paper 2 were not built this way.

Tying a paper to each experiment has two costs, and the former grants paper showed both:

- **A paper is written whether or not the result is interesting.** Two registered runs,
  security zeros that held by construction, and cost verdicts that flip under a refit
  were not enough for a paper. The author's read on 18 December 2026 found it "almost
  like a lab notebook section", and folded it into the next paper (`add-paper-5` 4.2).
- **The record has nowhere else to go.** Amendments, hardening after review, earlier
  runs and pilots are part of an honest account of an experiment. With no other home,
  they went into the paper's body. That made it hard to read, and pushed qualifications
  into its abstract.

The rest of the mechanism is already in the repository: registrations committed and
hashed, records committed, and a report per harness generated from them (`dist/*.md`).
What is missing is the step that closes an experiment: one readable write-up. With that
in place, a paper becomes something written when the programme has an argument to make.

## What Changes

- **A lab notebook** (`notebook/`): one entry per experiment, in Typst, with every figure
  interpolated from the experiment's generated JSON, built by `make build` into
  `dist/notebook/<id>/` (PDF, Markdown, HTML). An entry holds the whole record: what was
  registered, what ran, deviations and amendments, each registered outcome as
  registered, post hoc analyses labelled as post hoc, exploratory counts labelled as
  exploratory, limits beside the results they bound, and the history.
- **An entry closes a registration.** A registered experiment is closed by its notebook
  entry, not by a paper. A check holds that every registration file is named by an entry,
  or is on a fixed list of registrations reported by published papers (Papers 3 and 4).
- **Papers never cite the notebook.** A paper restates everything it relies on, with its
  figures interpolated from the same JSON the entry reads. Within the paper it carries
  the registration, deviations and limits its argument needs. It may link an entry as
  supporting material in its *Availability* paragraph and nowhere else, and never
  through the bibliography. A check enforces the mechanical part.
- **No paper per experiment.** A paper is proposed when there is an argument for a
  stranger, and it draws on any number of entries.
- **The former grants paper becomes the first entry**, `notebook/01-grants/`, recovered
  from the tag `paper-5-before-fold`. It is re-framed as a notebook entry: no abstract,
  no title block that presents it as a paper, the process history kept. Its figure pin
  and asserts are kept.
- **`add-paper-5` archives with its `paper-corpus` delta moved.** Its four requirements on
  "the grants paper" become requirements on notebook entries. The three that generalise
  become general; the citation one is dropped, because an entry is never published.
- **AGENTS.md, `METHODOLOGY.md`, `papers/README.md` and `docs/ROADMAP.md`** say what the
  notebook is and that experiments no longer imply papers.
- **`weave-specified-system` depends on this change.** Its experiment closes with an
  entry, and Paper 5 is written from entries.

## Capabilities

### New Capabilities
- `lab-notebook`: entries, what they hold, how they are built and checked, and how they
  close a registration.

### Modified Capabilities
- `paper-corpus`: a paper never cites a notebook entry, links one only as supporting
  material, and restates what it relies on; experiments do not imply papers.

## Not in this change

- **No entry for the generation and architect experiments.** Papers 3 and 4 already
  report them in published form. They are listed as exempt, not backfilled.
- **No publication of entries.** Entries get no DOI and are not uploaded anywhere. If
  entries are deployed to Pages, that is a copy for links, not a publication (design
  open question 2).
- **No rewrite of Paper 5.** It is not yet written, and remains the weave's.
- **No change to how registrations are made**: AGENTS.md's five pre-approval steps and
  the harnesses' guards stand as they are.
- **No new figures.** The grants entry reads `dist/grants.json` as it is pinned.

## Impact

- **New:** `notebook/` (an entry per experiment, and a README), build rules in
  `Makefile`, a check script under `scripts/` (stdlib-only), tests for it.
- **Moved:** `papers/05-grants/proposal.typ` at the tag becomes `notebook/01-grants/entry.typ`.
- **Changed:** `scripts/check-corpus-citations.py` or a sibling, which enforces "no
  paper cites an entry"; `tests/test_paper5_figures_pinned.py`, whose source check
  returns, pointed at the entry; AGENTS.md, `METHODOLOGY.md`, `papers/README.md`,
  `docs/ROADMAP.md`, `.claude/commands/review-proposal.md`.
- **Changes:** `add-paper-5` (archived here, its delta moved) and `weave-specified-system`
  (gated on this change).
- **End condition:** the notebook builds, the grants entry is in it, both checks are
  green, `add-paper-5` is archived, and this change is archived.
