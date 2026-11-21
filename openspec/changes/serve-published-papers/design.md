# Design: serve every published paper

## Context

- `papers/01-vision/PUBLISHED.json` lists every served file with its SHA-256, the record's
  file and MD5, and the source commit. `scripts/check-freeze.py` (`published_problems`) checks
  them, and needs no git history. The `Makefile` copies `published/` into `dist/`.
- `papers/02-demonstrator/RECORD.json` and `papers/03-generation/RECORD.json` record DOI,
  concept DOI, version, `describes_commit`, `source_commit` and the record file's MD5, but no
  served artifacts. `scripts/check-corpus-citations.py` reads either marker.
- Neither paper's `proposal.typ` has changed since its `source_commit` (checked 21 November
  2026).
- Checked 21 November 2026: Paper 3's current build has the record's MD5
  (`dd49703f…`). Paper 2's does not (`353ff5d9…` against `badd1780…`), because it
  re-measures the crossing cost on each build.

## Decisions

- **One guard, two kinds of paper.** `published_problems` runs over every paper with a
  served store. Paper 1 stays frozen in source too (`FREEZE_REF`). Papers 2 and 3 are
  versioned: their source may change for a new version, and their served files may not
  change until that version is published.
- **The marker.** Keep `RECORD.json` for versioned papers, and add the same `artifacts`
  block Paper 1's marker has. The guard reads `PUBLISHED.json` or `RECORD.json`, as the
  citation check already does. (Alternative: rename to `PUBLISHED.json`. Rejected: the name
  carries the versioned/frozen distinction, and the citation check and two papers' notes
  already use it.)
- **The stored PDF is the record's file**, fetched from Zenodo and checked against the MD5
  in the marker before it is committed. For Paper 3 the current build is byte-identical, and
  either source may be used, checked the same way.
- **Web copies are rendered once**, from the published source with the pinned toolchain
  (pandoc 3.11, typst 0.15). For Paper 2 they interpolate `dist/evaluation.json`, which
  re-measures. The magnitude strings must match the record PDF's, checked by extracting
  the PDF's text (question 1).
- **A new version is a deliberate act**, like Paper 1's errata: re-render, publish, update
  `RECORD.json` (version, record, MD5, `artifacts`) in the same commit as the files.
- **Drafts are not served.** `make paper2-draft` (and `paper3-draft`) builds the current
  source into `dist/drafts/<id>/`. The Pages job copies `dist/papers/` only.

## Open questions for the author

1. **Paper 2's web copies.** They state the crossing magnitude, re-measured on each build.
   Options:
   - (a) render once on a quiet machine, and keep them only if their measurement strings
     match the record PDF's;
   - (b) take them from the build at `describes_commit`, if its `dist/` survives anywhere
     (it is gitignored, so probably not).

   Recommendation: (a).
2. **The overhead band in `make build`.** Once Paper 2 is served, the band no longer
   guards a typeset figure. It still guards the artifact's claim ("tens of microseconds"),
   which a v1.1 would typeset. Options:
   - (a) keep it fatal in `make build` (the status quo), because per-paper targets already
     build anywhere;
   - (b) make an excursion a warning in `make build`, and fatal in CI and in `paper2-draft`.

   Recommendation: (a). It keeps the measurement discipline, and the reported need (build a
   paper anywhere) is met by the paper targets. (b) would let a stale claim live on a busy
   machine.
3. **Pages.** Today Pages deploys Papers 1 and 2 (and the build's 3 and 4). After this
   change, should it also deploy drafts of living papers (Paper 4, and any v1.1) under
   `drafts/`? Recommendation: no; a draft goes out when it is published.

## Risks

- **A wrong stored file is guarded forever.** Mitigation: the PDF is checked against the
  record's MD5 before commit, and Paper 2's web copies against the record PDF's text.
- **The draft target drifts from the served rules.** Mitigation: it reuses the paper's
  existing build rules with another output directory, not a copy of them.
