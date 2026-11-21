# Tasks

Every session first checks the feed recorder (`operate-feed-triage` 0.2) and `git status`.

## 0. Approval

- [ ] 0.1 The author approves this proposal and answers `design.md`'s three open questions.
  Record the date and the answers here. Nothing below starts before this box is checked.

## 1. The guard

- [ ] 1.1 `scripts/check-freeze.py`: `PUBLISHED_PAPERS` gains `papers/02-demonstrator` and
  `papers/03-generation`; `published_problems` reads `PUBLISHED.json` or `RECORD.json`. The
  source freeze stays Paper 1's. Verify: `tests/test_check_freeze.py` cases for a versioned
  paper (missing, altered, unlisted file; wrong record MD5) fail as Paper 1's do.

## 2. The stored artifacts

- [ ] 2.1 Paper 3: store the record PDF (checked against `RECORD.json`'s MD5), the web copies
  and CSS, and add their SHA-256s to `RECORD.json`. Verify: the guard passes, and `make
  paper3` copies the store byte-identically.
- [ ] 2.2 Paper 2: store the record PDF fetched from Zenodo (MD5 checked), the web copies
  (per question 1), the CSS, the graph and diagram SVGs and the inspector PNG it
  references, with their SHA-256s. Verify: the guard passes, and every measurement string
  in the stored Markdown appears in the record PDF's text.

## 3. The build

- [ ] 3.1 `Makefile`: Papers 2 and 3 served like Paper 1; their PDFs no longer depend on
  `dist/evaluation.json` or the shared inputs. Verify: `make paper2` runs no benchmark (the
  evaluation step is not invoked), and `dist/papers/02-demonstrator/` equals the store.
- [ ] 3.2 Draft targets `paper2-draft` and `paper3-draft` build the source into
  `dist/drafts/<id>/`; the Pages job deploys none of it. Verify: the targets build, and
  `publish.yml`'s artifact holds no `drafts/`.
- [ ] 3.3 The overhead band in `make build`, per question 2.

## 4. Documentation

- [ ] 4.1 `AGENTS.md`, `papers/README.md`, `README.md` and the `Makefile` comments: every
  published paper is served; a new version is a deliberate act; drafts build separately.
- [ ] 4.2 `openspec validate serve-published-papers --strict`; `make build` green.

## 5. Verification

- [ ] 5.1 Two read-only subagents (conformance, adversarial) check the change before the
  archive, as `AGENTS.md` requires. Findings recorded here.
