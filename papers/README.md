# The paper corpus

The written outputs of this research program live here, one directory per paper,
ordered by an ordinal prefix. The date each paper claims lives *inside* the
document, where it is authoritative; the directory name carries only the sequence
and a content label.

All papers are backed by a single **shared research artifact** at the repository
root — `graphs/`, `scripts/`, `poc/`, `tests/`, and `citations.bib`. The corpus
is a set of *views* onto one evolving body of work: one artifact, one test suite,
one bibliography.

| Paper | Directory | Status | Builds from |
|---|---|---|---|
| 1. The founding vision | `01-vision/` | **Frozen** (errata-only), published | Served from its published files (`published/`), never rebuilt |
| 2. *Confinement by Construction* | `02-demonstrator/` | Versioned; **published** on Zenodo, 29 October 2026, DOI **10.5281/zenodo.23057135** (`RECORD.json`) | Served from `published/`; its draft builds from the shared root artifact |
| 3. *Granted by Claim* | `03-generation/` | Versioned; **published** on Zenodo, 16 November 2026, DOI **10.5281/zenodo.24043532** (`RECORD.json`) | Served from `published/`; its draft builds from `dist/generation.json`, `dist/evaluation-feed.json` |
| 4. *Reviewed Before It Runs* | `04-architect/` | Versioned; **published** on Zenodo, 21 November 2026; version 1.1, DOI **10.5281/zenodo.24425073** (`RECORD.json`; v1.0 was 10.5281/zenodo.24422566) | Served from `published/`; its draft builds from `dist/architect.json`, `dist/agentdojo-banking.json`, `dist/slice.json` |

Paper 2 reports **what the artifact establishes** and owns the
predictions-and-outcomes accounting of Paper 1 against it. From August to
September 2026 the accounting lived in a separate method paper, Paper 3
(*Predicting Before Building*, `03-method/`). The two cited each other while
neither was published, so neither could publish first, and on 30 September 2026
they were merged into one condensed Paper 2. Paper 3's last text is at the git tag
`paper-3-before-merge`. The rule that came out of it: **a published paper cites no
unpublished work.** The ordinal 3 was retired at the merge and
reclaimed by the author on 10 October 2026: the next paper is **Paper 3**, and its
directory will be `03-…/`. The tag and the archived changes still say "Paper 3" for
the merged one; in new writing it is *the former method paper*.

A draft Paper 5, *Bound to the Value* (`05-grants/`, `openspec/changes/archive/2026-12-19-add-paper-5`),
was written in December 2026 and never published. On the author's first read, on 18
December 2026, it did not stand on its own: its abstract and introduction assumed the
earlier papers, and its body read as a record of runs rather than a paper. Its
mechanism and results were folded into the next paper, and its last text is at the
git tag `paper-5-before-fold`. The ordinal 5 was retired and reclaimed the same day:
the next paper, from `openspec/changes/archive/2026-12-24-weave-specified-system`, is **Paper 5**. In
new writing the draft is *the former grants paper*. It is now entry 01 of the lab
notebook, below. Its evidence, `dist/grants.json`, still builds and stays pinned
(`tests/test_grants_entry_pinned.py`).

## Papers and the lab notebook

An experiment no longer implies a paper. Each experiment closes with an entry in the
**lab notebook** ([`notebook/README.md`](../notebook/README.md)), which holds its whole
record and is not a publication. A paper is proposed when the programme has an argument
for a stranger, and may draw on any number of entries. **A paper never cites an
entry**: it restates in its own text every result it relies on, with its figures
interpolated from the same generated JSON and the registration, deviations and limits
its argument needs, and may link an entry only in its Availability paragraph, never
through `citations.bib` (`scripts/check-notebook.py`).

The directory name `02-demonstrator/` is kept for its published GitHub Pages
URLs; per the convention below, a directory label carries sequence and a rough
content hint, not the title.

## Living vs frozen papers

A **living** paper (none at present; the next, Paper 5, is not yet written) builds from the shared artifact at the root
and is rewritten as the artifact evolves. Its figures are the current, canonical
ones. Once published it becomes **versioned** (see below).

A **frozen** paper (Paper 1) is a historical record: it reproduces the
repository's state at a freeze commit — for Paper 1, the last state before the
executable demonstrator (`poc/`) existed, which the document dates *June 2026*.
A frozen paper is **self-contained**: it carries its *own* copies of the graph
JSONs and diagram sources it references as of the freeze (`01-vision/graphs/`,
`01-vision/diagrams/`) and builds only from them, so later evolution of the
shared artifact can never alter its rendered figures. A frozen paper is changed
only by **dated errata** (`01-vision/ERRATA.md`), never by silent rewriting;
`scripts/check-freeze.py` fails the build if its sources drift from the freeze
commit.

A frozen paper that has been **published** (Paper 1, since 21 July 2026) goes one
step further. It carries a `PUBLISHED.json` marker, which records the DOI, the
record, the date, the source commit, the record's MD5 of its file, and a SHA-256
for every served file. From then on it is **served, not built**: `make` copies
`01-vision/published/` into `dist/`, and no typst, pandoc, filter, CSL or
bibliography change can reach it. The PDF is the Zenodo record's file
byte-for-byte. The web copies and figures were rendered once and frozen.
`check-freeze.py` fails the build if a served file is missing, altered, unlisted,
or (for the PDF) no longer the record's file.

A source freeze alone was not enough. The sources did not move, but the tooling
that rendered them did, and a rebuilt Paper 1 had drifted from its published copy
in September 2026 (see `01-vision/ERRATA.md`).

## Every published paper is served

Since 21 November 2026 the same holds for **versioned** papers once published
(Papers 2 and 3; `openspec/changes/archive/2026-11-21-serve-published-papers`; Paper 4 from its
publication the same day). A versioned paper's
source is not frozen: it may be revised for a new version of its Zenodo record.
But what the corpus serves is the published version: `make` copies
`<id>/published/`, and `check-freeze.py` holds it to the `artifacts` checksums and
the `record_file` MD5 in the paper's `RECORD.json`. The marker's `served` field
says how each web copy was made. Paper 2's were rendered on 21 November 2026, with
its measurement figures read from the record PDF, because the publication build's
copies were not kept and a rebuild re-measures. A revision builds as a draft
(`make paper2-draft`, `make paper3-draft`, `make paper4-draft`) into `dist/drafts/<id>/`,
which is never deployed. Every typst compile ignores system fonts
(`--ignore-system-fonts`) and CI pins typst, so a PDF builds to the same bytes on any
machine: Paper 4's record PDF, built by CI before that, differs from a local build in
one embedded font's header bytes. Publishing the new version replaces the store and the marker's version,
record and checksums in one commit.

### A note on the two symlinks in `01-vision/`

The frozen `proposal.typ` is byte-identical to its published commit (`FREEZE_REF` in
`scripts/check-freeze.py`) and so cannot be
edited to re-point its file references. Since Paper 1 is served rather than built,
these now matter only if the frozen source is ever rendered again deliberately. Two
committed symlinks make its original relative paths resolve correctly against the
shared bibliography and its own figure tree:

- `01-vision/citations.bib → ../../citations.bib` — the shared bibliography.
- `01-vision/dist → ../../dist/papers/01-vision` — its frozen figure outputs, so
  the paper's relative `dist/…` figure references resolve for both typst
  (file-relative) and pandoc (cwd-relative).

## Building

`make build` (from the repository root) builds the whole corpus. Outputs land
under `dist/papers/<id>/` — `proposal.{pdf,md,html}` plus the figures each paper
references.

Each paper's PDF is additionally emitted under a citable, self-identifying
name: `lavi-<year>-<slug>.pdf`. That copy is the file to upload to venues;
internal build names stay `proposal.*` (stable paths, no link churn). The year
is finalised at publication: Paper 1's is `lavi-2026-architecture-as-program.pdf`
(published — Zenodo,
[doi:10.5281/zenodo.21473361](https://doi.org/10.5281/zenodo.21473361));
Paper 2's is `lavi-2026-confinement-by-construction.pdf` and Paper 3's
`lavi-2026-granted-by-claim.pdf` (both published; each is its record's file). For one transition, `dist/proposal.{pdf,md,html}` are also emitted as
deprecated aliases to Paper 2, so existing inbound links keep working; they will
be removed once those links point at `dist/papers/02-demonstrator/`.
