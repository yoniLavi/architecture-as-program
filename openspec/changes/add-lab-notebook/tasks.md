# Tasks

## 0. Approval

- [x] 0.1 The author approves this change and answers `design.md`'s open questions with
  the questions tool. Verify: the answers are recorded here.
  - **Answered 18 December 2026, each on its recommended option:**
    1. A closed entry is append-only; later corrections are dated addenda at its end.
    2. `dist/notebook/` is deployed to Pages beside the papers, and an Availability
       link also gives the tagged commit. Still no DOI and no publication.
    3. The generated harness reports (`dist/*.md`) stay; the entry is the account
       that reads them.
    4. The directory is `notebook/` at the root.
  - **Approved by the author, 18 December 2026**, to be implemented in a new session.

## 1. The notebook and its checks

- [ ] 1.1 `notebook/README.md`: what an entry is, what it holds, that it is not a
  publication and is never cited, how it closes a registration, and the rule for a
  closed entry (open question 1). Verify: AGENTS.md links it.
- [x] 1.2 Build rules: `make notebook`, part of `make build`, renders every
  `notebook/<id>/entry.typ` to `dist/notebook/<id>/entry.{pdf,md,html}`, with the
  paper rules' typst flags (`--ignore-system-fonts`, `--root`) and pandoc filter.
  Verify: a scratch entry builds all three, and `make build` stays green.
  - *Done 18 December 2026.* Pattern rules in `Makefile` (`NB_*`); an entry's inputs are
    its source, its `entry.json`, `citations.bib` and every `/dist/…` artifact any
    `entry.json` lists. A scratch entry (`notebook/99-scratch/`, deleted after) built
    PDF, Markdown and HTML. No `--pdf-standard`: an entry is not deposited.
    `scripts/check-citations.py` now also scans `notebook/*/entry.typ`: since the fold
    (`b0eb7da`) it had been failing on three bib entries only the draft cited
    (`biba_integrity_1975`, `lavi_reviewed_2026`, `zhong_rtbas_2025`), unseen because
    its hook does not run on a deletion.
- [ ] 1.3 The registration check (design D3): a stdlib-only script that reads every
  `notebook/<id>/entry.json`, lists every registration file under `poc/`, and fails on
  any that no entry names and that is not exempt. An exemption names its paper and
  requires that paper's `RECORD.json`. Run in `make build` and pre-commit. Verify: tests
  in which an unclosed registration, a doubly-claimed one, and an exemption whose paper
  has no marker each fail. The two real exemptions pass.
- [ ] 1.4 The artifact check: an entry's source reads JSON only from the artifacts its
  `entry.json` lists. Verify: a test with an entry reading an unlisted path fails.
- [ ] 1.5 The no-citation check (design D2): fails on a `citations.bib` entry naming a
  notebook path or URL, and on a notebook path in a paper's source outside its
  Availability paragraph. Run in `make build`. Verify: tests for both failures, one for
  a link inside the Availability paragraph that passes, and the current corpus passes.
- [ ] 1.5a The append-only check (answer 1): `entry.json` names an entry's closing
  commit once it closes, and the check fails if the entry's text before its
  `= Addenda` heading differs from that commit's. It reads git like
  `scripts/check-freeze.py`, through functions its test replaces (no test touches the
  system git). Verify: tests in which an in-place edit fails and an appended addendum
  passes.
- [ ] 1.5b Deploy (answer 2): the Pages workflow publishes `dist/notebook/` beside the
  papers, and an entry's header says it is a lab notebook entry, not a publication.
  Verify: the workflow's artifact list includes it; a built entry shows the header.
- [ ] 1.6 Verify the strand: two read-only subagents (conformance, adversarial), briefed
  with the change and the code. Findings and what was done about each are recorded
  here.

## 2. The grants entry

- [ ] 2.1 Recover `papers/05-grants/proposal.typ` from the tag `paper-5-before-fold` to
  `notebook/01-grants/entry.typ`. Re-frame it as design D4 says: a notebook header in
  place of the title block, the process note and the abstract; the *Claim* block as a
  plain statement of what was found; the body, its asserts and its limits unchanged.
  Write its `entry.json`, which closes `cost-registration.json` and
  `second-registration.json` and reads `dist/grants.json`. Verify: the entry builds;
  `git diff paper-5-before-fold -- …` shows only the re-framing; the registration check
  passes with both files closed.
- [x] 2.2 `tests/test_paper5_figures_pinned.py` becomes the grants entry's pin. It holds
  `dist/grants.json` as before, and its source check is restored against the entry.
  Verify: the pin is unchanged and both tests pass.
  - *Done 18 December 2026.* Renamed (`git mv`, content of the pin unchanged) to
    `tests/test_grants_entry_pinned.py` and `tests/grants_entry_pin.json`; the source
    check reads `notebook/01-grants/entry.typ`. Both tests pass.
- [ ] 2.3 `add-paper-5`: move its `paper-corpus` delta here as design D5 says (the
  lab-notebook requirements above already carry it), delete that delta from
  `add-paper-5`, record the move in its tasks, and archive it. Verify: `openspec
  validate --strict` before; the archive holds `add-paper-5`; `make spec-check` green.

## 3. The documentation

- [ ] 3.1 AGENTS.md: the notebook in "What this repo is" and "Key files"; the rule that
  experiments do not imply papers; a paper never cites an entry and restates what it
  uses; the "Paper 5" note updated (the former grants paper is now notebook entry 01).
  Verify: a grep for "the next paper may cite it" and for paper-per-experiment wording
  finds nothing stale.
- [ ] 3.2 `METHODOLOGY.md` (the evidence trail now ends in an entry), `papers/README.md`
  and `docs/ROADMAP.md`. Verify: each names the notebook once and links its README.
- [ ] 3.3 `/review-proposal`: check a paper against any entry it links, for claims that
  rest on the entry rather than on the paper's own text. Verify: the step is in the
  command.

## 4. The weave depends on this change

- [x] 4.1 `weave-specified-system`: task 0.3 waits for this change's archive; 8.1
  closes the experiment with a notebook entry; the proposal's "The paper itself" says
  Paper 5 draws on entries, cites none, and restates what it uses. *Done when this
  change was proposed (18 December 2026, at the author's request), as an edit to plans
  only.* Verify, at the archive: those three passages still say so, and `openspec
  validate weave-specified-system --strict` passes.

## 5. Close

- [ ] 5.1 Two read-only subagents verify the whole change before the archive
  (conformance and adversarial). Findings, and what was done about each, are recorded
  here; any that changes a claim or the design goes to the author.
- [ ] 5.2 `make build` and `make spec-check` green; archive with the author's go. Write
  the `lab-notebook` spec's Purpose in the archive commit.
