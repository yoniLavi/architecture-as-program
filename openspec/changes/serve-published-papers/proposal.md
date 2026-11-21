# Serve every published paper from its published artifacts, as Paper 1 is

> **Status: proposed, 21 November 2026. Not approved.** The direction is the author's
> ("the same as with Paper 1", 21 November 2026). The open questions in `design.md` are
> the author's before any task starts.

## Why

Paper 1 is served, not built. The build copies its Zenodo PDF and its frozen web copies
from `papers/01-vision/published/`, and the freeze guard holds them to checksums. Papers 2
and 3 are published too (`RECORD.json`, 29 October and 16 November 2026), but they are still
rebuilt on every build through the shared toolchain. Two problems follow.

- **Paper 2's served PDF is not its record.** The build re-runs the overhead benchmark and
  typesets the measured magnitude, so the PDF differs from the Zenodo file on every machine.
  On 21 November 2026, its MD5 was `353ff5d9…` against the record's `badd1780…`. The
  PDF CI deploys to GitHub Pages is a re-measurement, not the published paper. Paper 3's
  build still matches its record, but only until a shared input moves (pandoc 3.14 already
  broke every cross-reference in CI, November 2026).
- **Building Paper 2 needs a quiet machine.** The overhead step fails outside its pinned band
  (5–100µs) on a loaded or very different machine. The author hit this building away from
  the usual machine. `make paper4` works anywhere; `make paper2` and `make build` do not.

## What Changes

- **Papers 2 and 3 are served from `papers/<id>/published/`**: the Zenodo PDF byte-for-byte,
  and web copies and figures rendered once and frozen. `make paper2` and `make paper3` copy
  them, and Paper 2's PDF no longer depends on `dist/evaluation.json`.
- **The freeze guard checks every published paper**: `scripts/check-freeze.py` holds each
  served file to its checksum, rejects unlisted files, and holds the PDF to the record's MD5.
  The source freeze (`FREEZE_REF`) stays Paper 1's alone. Papers 2 and 3 can still get new
  versions; their source is not frozen.
- **A new version is a deliberate act**: re-render, upload, update the marker's checksums and
  version in one commit. No build input can move a published paper's files as a side effect.
- **A draft target** builds a published paper's current source into `dist/drafts/<id>/`, which
  Pages does not deploy, so a revision can be read before it is published.
- **The rule applies to every later paper on publication** (Paper 4 when it publishes).
- `AGENTS.md`, `papers/README.md`, `README.md` and the `Makefile` comments state the rule.

**Not in this change:** any edit to a paper's text or figures; Paper 1, whose serving and
freeze are unchanged; the overhead band itself (design.md, question 2).

## Impact

- **Specs:** `paper-corpus`: the requirement "A published frozen paper is served from its
  published artifacts" is renamed and widened to every published paper.
- **Build:** `Makefile` (Paper 2 and 3 rules, a draft target), `scripts/check-freeze.py`,
  `.github/workflows/publish.yml` (unchanged unless the draft target needs excluding).
- **Data:** `papers/02-demonstrator/published/`, `papers/03-generation/published/`, and their
  markers' `artifacts` blocks.
- **Tests:** `tests/test_check_freeze.py` gains cases for a living published paper.
  `tests/test_paper2_figures_pinned.py` stays: it guards the artifact, not the served PDF.
