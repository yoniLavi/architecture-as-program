# Tasks

Every session first checks the feed recorder (`operate-feed-triage` 0.2) and `git status`.

## 0. Approval

- [x] 0.1 The author approves this proposal and answers `design.md`'s three open questions.
  Record the date and the answers here. Nothing below starts before this box is checked.
  **Approved 21 November 2026.** Answers:
  1. Paper 2's web copies: **recover the original** (the build at publication), falling
     back to rendering only if it is lost.
  2. The overhead band: **out of `make build` entirely**: "I don't see the benefit of this
     in CI now that the paper is published and frozen. It should only be run as a
     dependency of future work where relevant." Read as the overhead *measurement*: the
     rest of the evaluation harness (corpus verdicts, the derivation, the injection
     scenario) is machine-independent and stays in the build.
  3. Pages deploys **no drafts**.

## 1. The guard

- [x] 1.1 `scripts/check-freeze.py`: `PUBLISHED_PAPERS` gains `papers/02-demonstrator` and
  `papers/03-generation`; `published_problems` reads `PUBLISHED.json` or `RECORD.json`. The
  source freeze stays Paper 1's. Verify: `tests/test_check_freeze.py` cases for a versioned
  paper (missing, altered, unlisted file; wrong record MD5) fail as Paper 1's do.
  *Done:* the damage tests are parametrised over all three papers; a paper carrying both
  markers also fails (`test_two_markers_fail`). 32 tests pass.

## 2. The stored artifacts

- [x] 2.1 Paper 3: store the record PDF (checked against `RECORD.json`'s MD5), the web copies
  and CSS, and add their SHA-256s to `RECORD.json`. Verify: the guard passes, and `make
  paper3` copies the store byte-identically.
  *Done:* the PDF downloaded from Zenodo has the record's MD5 (`dd49703f…`). A draft build
  on 21 November 2026 produced a PDF with that same MD5, so its Markdown, HTML and CSS come
  from inputs identical to the publication build (since `6d432ef`, `citations.bib` only
  gained entries Paper 3 does not cite, and the filter only learned pandoc 3.14's form).
  `RECORD.json` gains `artifacts` and a `served` note.
- [x] 2.2 Paper 2: store the record PDF fetched from Zenodo (MD5 checked), the web copies
  (per question 1), the CSS, the graph and diagram SVGs and the inspector PNG it
  references, with their SHA-256s. Verify: the guard passes, and every measurement string
  in the stored Markdown appears in the record PDF's text.
  *Done, by the fallback:* the publication build's web copies are not recoverable (no CI
  artifact is kept, and the Zenodo record holds only the PDF). They were rendered once
  with pandoc 3.11 from the source, which is unchanged since `0576a5d`, as are its
  graphs, screenshot and the 81 bib entries it cites. The seven measurement strings
  and four machine fields were read by pattern from the record PDF's text, not typed, and
  each was checked to appear in the stored Markdown and HTML. The store holds what the
  HTML references: two graph SVGs and one screenshot (no diagram SVG: Paper 2's HTML
  references none). The `served` note in `RECORD.json` says how they were made.

## 3. The build

- [x] 3.1 `Makefile`: Papers 2 and 3 served like Paper 1; their PDFs no longer depend on
  `dist/evaluation.json` or the shared inputs. Verify: `make paper2` runs no benchmark (the
  evaluation step is not invoked), and `dist/papers/02-demonstrator/` equals the store.
  *Done:* after `make build`, `diff -r` finds each served directory equal to its store
  (plus `proposal.pdf`, the record PDF under its internal name), and `dist/evaluation.json`
  does not exist. The deprecated root aliases copy the served Paper 2.
- [x] 3.2 Draft targets `paper2-draft` and `paper3-draft` build the source into
  `dist/drafts/<id>/`; the Pages job deploys none of it. Verify: the targets build, and
  `publish.yml`'s artifact holds no `drafts/`.
  *Done:* both build. The Pages step copies `dist/papers`, `dist/graphs`, `dist/diagrams` and
  the aliases only, and now says why `drafts/` is absent.
- [x] 3.3 The overhead band in `make build`, per question 2.
  *Done:* `make build` runs `evaluation-pins` (`python -m poc.evaluate --pins-only`): every
  pin, no benchmark, no artifact. `make evaluation` is unchanged and still enforces the band;
  `paper2-draft` depends on it. A `figures` target keeps the shared SVGs that the deprecated
  root HTML alias resolves against. Two tests: a pins-only run never measures, and it still
  fails on a broken pin. The suite `make build` runs takes no measurement either (added
  after 5.1's review; see finding A1): `tests/conftest.py` gives the harness a fixed,
  in-band result, and the one test that measures directly is marked `measures` and runs
  only with `AAP_MEASURE=1`.

## 4. Documentation

- [x] 4.1 `AGENTS.md`, `papers/README.md`, `README.md` and the `Makefile` comments: every
  published paper is served; a new version is a deliberate act; drafts build separately.
- [x] 4.2 `openspec validate serve-published-papers --strict`; `make build` green.

## 5. Verification

- [x] 5.1 Two read-only subagents (conformance, adversarial) check the change before the
  archive, as `AGENTS.md` requires. Findings recorded here.
  Both ran on 21 November 2026 against `080c148`. Neither found anything blocking.
  **Independently confirmed:**
  - Every checksum and record MD5 holds, and each served directory equals its store.
  - `make -n -B paper2 paper3` runs only copies.
  - Paper 3's web copies re-render byte-identically.
  - Paper 2's stored Markdown matches the record PDF word for word outside the
    bibliography (page numbers and captions aside), every number included.
  - `--pins-only` runs every pin the full run does, and no draft is deployed.

  The author pre-approved acting on the findings (21 November 2026).
  - **C1, should-fix.** `main()` read `sys.argv`, so three tests failed under `pytest
    <paths>`. *Fixed:* `main(argv=None)`; the CLI passes `sys.argv[1:]`.
  - **C2 / A-note.** No test ran the `--pins-only` CLI, and the pins-only test passed on
    the corpus check alone. *Fixed:* four tests:
    - the CLI measures nothing and writes nothing;
    - the CLI fails on a broken pin;
    - an unknown argument is a usage error;
    - a spy shows the pins-only run calls all five checks.
  - **C3 / A1, should-fix.** The suite inside `make build` still benchmarked (task 3.3's
    note claimed "never enforce the band", but `within_envelope` is pinned).
    *Fixed rather than reworded:*
    - `tests/conftest.py` stubs `poc.evaluate.measure` session-wide with Paper 2's
      published figures;
    - `test_overhead_is_measured_and_reported_against_the_envelope` is marked `measures`
      and skipped unless `AAP_MEASURE=1`;
    - a test holds the stub in place.
  - **C4 / A3.** The deprecated root alias's figures come from the living graphs, and its
    screenshot is not deployed at the site root (as before this change). *Kept:* the
    Makefile comment that overstated it is corrected. The aliases are deprecated, and the
    graphs match the store today.
  - **C5 / A2, should-fix.** Stale text in `proposal.md`'s status and `AGENTS.md`
    (evaluation "on every build", the band "fails the build", `make build`'s outputs).
    *Fixed.*
  - **C6.** `PUBLISHED_PAPERS` was hand-listed, held by a `<=` test. *Fixed:* the test
    now requires every paper with a published marker to be in the list, and the list to
    hold nothing else.
  - **C7 / A-note.** A record PDF missing and also delisted passed the guard silently.
    *Fixed:* a missing record file fails, with a test.
  - **A4, should-fix.** No spec requirement backed the benchmark decision. *Fixed:* an
    `evaluation` delta modifies "The demonstrator ships a reproducible evaluation
    artifact" (on demand, not on build) and adds "The build runs the evaluation's pins
    without measuring".
  - **A-note.** Stale `dist/` copies can survive locally, and a `.DS_Store` in a store
    would fail the guard. *Kept:* CI starts clean, and failing on an unlisted file is the
    guard working.
  - **A-note.** The web copies' references are in pandoc/CSL form, unlike the PDF.
    *Recorded* in Paper 2's `served` note.
  - **A-note.** The bib count was 81, not 82. *Corrected* above.
