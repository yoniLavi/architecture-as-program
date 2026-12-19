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

- [x] 1.1 `notebook/README.md`: what an entry is, what it holds, that it is not a
  publication and is never cited, how it closes a registration, and the rule for a
  closed entry (open question 1). Verify: AGENTS.md links it.
  - *Done 18 December 2026; linked from AGENTS.md's Key files on 19 December.*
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
- [x] 1.3 The registration check (design D3): a stdlib-only script that reads every
  `notebook/<id>/entry.json`, lists every registration file under `poc/`, and fails on
  any that no entry names and that is not exempt. An exemption names its paper and
  requires that paper's `RECORD.json`. Run in `make build` and pre-commit. Verify: tests
  in which an unclosed registration, a doubly-claimed one, and an exemption whose paper
  has no marker each fail. The two real exemptions pass.
  - *Done 19 December 2026.* `scripts/check-notebook.py` (stdlib-only; `make
    check-notebook` in `make build`; its own pre-commit hook). `EXEMPT` names each
    paper and its DOI, and the marker must say published with that DOI. Also fails on an
    entry naming a file that is not a registration. Tests: `tests/test_check_notebook.py`.
- [x] 1.4 The artifact check: an entry's source reads JSON only from the artifacts its
  `entry.json` lists. Verify: a test with an entry reading an unlisted path fails.
  - *Done 19 December 2026*, in the same script. Every data loader (`json`, `read`,
    `yaml`, `toml`, `csv`, `xml`, `cbor`) is checked, a non-literal path fails, and each
    listed artifact must be a JSON file under `/dist/`.
- [x] 1.5 The no-citation check (design D2): fails on a `citations.bib` entry naming a
  notebook path or URL, and on a notebook path in a paper's source outside its
  Availability paragraph. Run in `make build`. Verify: tests for both failures, one for
  a link inside the Availability paragraph that passes, and the current corpus passes.
  - *Done 19 December 2026*, in the same script rather than a second one. A
    "notebook path" is any `notebook/`, which the deployed URL and a tagged link both
    contain. Every `.typ` under `papers/` is scanned, comments included.
- [x] 1.5a The append-only check (answer 1): `entry.json` names an entry's closing
  commit once it closes, and the check fails if the entry's text before its
  `= Addenda` heading differs from that commit's. It reads git like
  `scripts/check-freeze.py`, through functions its test replaces (no test touches the
  system git). Verify: tests in which an in-place edit fails and an appended addendum
  passes.
  - *Done 19 December 2026.* Also: earlier addenda must be unchanged, and each
    addendum (a `==` heading under `= Addenda`) must begin with a date. Trailing
    whitespace before the heading is not counted as an edit. A closing commit that
    cannot be read fails in a full clone and is skipped with a warning in a shallow one,
    as check-freeze does. Limit, stated in the script: removing `closed` from
    `entry.json` unguards the entry, which only review of the diff sees.
- [x] 1.5b Deploy (answer 2): the Pages workflow publishes `dist/notebook/` beside the
  papers, and an entry's header says it is a lab notebook entry, not a publication.
  Verify: the workflow's artifact list includes it; a built entry shows the header.
  - *Done 18–19 December 2026.* `.github/workflows/publish.yml` copies
    `dist/notebook/`; the built entry 01 shows the header in its PDF, Markdown and
    HTML; the check fails on an entry whose header (before its first heading) lacks the
    sentence, or that carries a DOI.
- [x] 1.6 Verify the strand: two read-only subagents (conformance, adversarial), briefed
  with the change and the code. Findings and what was done about each are recorded
  here.
  - *Done 19 December 2026.* Two read-only subagents, briefed with the change and the
    code, after `d718e00`. Conformance found nothing blocking; adversarial found the
    following. What was done:
    1. **A false claim of mine: CI does not run the slow tests.** The hook comment, the
       `slow` marker, the Makefile and AGENTS.md said CI's `make build` runs the whole
       suite. It runs pytest with the dev group alone, so every test needing `numpy`,
       `wasmtime` or AgentDojo skips there (184 skipped in its last run), the four slow
       ones included. Corrected in all four places; the commit message of `d718e00`
       still says it and is superseded by this note. **To the author:** whether CI
       should install those groups.
    2. **`pytest-slow` missed `graphs/`**, which `assemble` reads. Added.
    3. **Append-only bypasses**: moving `closed.commit` to a commit holding an edit (or
       a dangling one), removing `closed` after commit, undated text under `= Addenda`,
       and rewriting an addendum made after closing all passed. Now: `closed` must equal
       its first committed value and cannot be removed once committed; it must name an
       ancestor of HEAD; all text under `= Addenda` sits under a dated `==` heading;
       addenda committed at HEAD are held at commit time. Each has a test. What remains
       is stated in the script and README (history rewrites; post-close addenda only at
       commit time).
    4. **Availability ran to the next heading**, not the paragraph the spec names, and
       could be opened many times. Now it ends at a blank line or a heading (`#heading`
       included), one per paper; D2's wording updated to match.
    5. **The bib scan missed three entry shapes** (indented closing brace, parenthesised,
       a field line starting with `}`). Now every line is scanned, with the nearest key.
    6. **An entry could read through an imported file or an aliased loader.** Now an
       entry may not `#import`/`#include` a file (packages allowed), and a loader bound
       or passed as a value fails.
    7. **The registration glob** missed names such as `second_registration.json`. Now
       any `.json` under `poc/` whose name contains `registration`.
    8. **Nits fixed:** the header sentence in a comment no longer counts; CRLF is not an
       edit; `NO_TEST=0` no longer skips the suite; the corpus hook also runs on
       `ui/screenshots/`; the hooks use `--dist loadfile`; the entry header says the body
       calls its statement of findings "the claim"; the shape of `closed` is checked
       without git.
    9. **Stated, not fixed:** a deletion-only commit triggers no hook (CI runs the
       check); `raw(read(...))` of a source file is refused in an entry, on purpose.
    10. **To the author:** a closed entry's rendered figures can move with its records,
        since only its source is guarded; entry 01 is pinned by a test, a later entry
        need not be. And when entry 01 is closed (proposed: after 5.1, before the
        archive).
  - **The author's answers, 19 December 2026, with the questions tool:**
    1. *CI:* install the `poc` and `agentdojo` groups. `make test` now runs
       `uv run --group poc --group agentdojo pytest -n auto --dist loadfile`, so CI's
       `make build` runs the whole suite on every push; the comments, marker and
       AGENTS.md say so. Not yet seen on CI: the first push will show whether the
       gated tests pass on its Linux runner.
    2. *Figures:* hash each artifact at close (design D7; a scenario added to "A closed
       entry is append-only"). `closed.artifacts` holds the canonical-JSON SHA-256 of
       each artifact (`check-notebook.py --hashes <id>`); `make check-notebook` builds
       the artifacts first and runs with `--require-artifacts`; a re-pin needs a new
       dated addendum in the same commit, checked over history and against HEAD. Six
       tests.
    3. *Entry 01:* closed after 5.1, before the archive (task 5.1a).

## 2. The grants entry

- [x] 2.1 Recover `papers/05-grants/proposal.typ` from the tag `paper-5-before-fold` to
  `notebook/01-grants/entry.typ`. Re-frame it as design D4 says: a notebook header in
  place of the title block, the process note and the abstract; the *Claim* block as a
  plain statement of what was found; the body, its asserts and its limits unchanged.
  Write its `entry.json`, which closes `cost-registration.json` and
  `second-registration.json` and reads `dist/grants.json`. Verify: the entry builds;
  `git diff paper-5-before-fold -- …` shows only the re-framing; the registration check
  passes with both files closed.
  - *Done 18 December 2026* (`8aec2db`). The diff against the tag replaces the title
    block, the process note (a one-sentence version is kept in the header) and the
    abstract, unwraps the *Claim* block as "*What was found.*", and changes the
    document title and date; nothing else. The header says the text still calls itself
    a paper. The check passes with both registrations closed (19 December).
- [x] 2.2 `tests/test_paper5_figures_pinned.py` becomes the grants entry's pin. It holds
  `dist/grants.json` as before, and its source check is restored against the entry.
  Verify: the pin is unchanged and both tests pass.
  - *Done 18 December 2026.* Renamed (`git mv`, content of the pin unchanged) to
    `tests/test_grants_entry_pinned.py` and `tests/grants_entry_pin.json`; the source
    check reads `notebook/01-grants/entry.typ`. Both tests pass.
- [x] 2.3 `add-paper-5`: move its `paper-corpus` delta here as design D5 says (the
  lab-notebook requirements above already carry it), delete that delta from
  `add-paper-5`, record the move in its tasks, and archive it. Verify: `openspec
  validate --strict` before; the archive holds `add-paper-5`; `make spec-check` green.
  - *Done 19 December 2026.* Validated strictly before; delta removed and the move
    recorded in its tasks (5.2); archived with `--skip-specs` as
    `archive/2026-12-19-add-paper-5`, as `operate-feed-triage` was; `make spec-check`
    46/46. Two of its cases had no scenario in the `lab-notebook` delta, which D5 says
    keeps the grants cases: added (*A refused attack is cited*, *A rule trusts a
    structured field*). Its parents 2.3 and 2.7 had every step done but their boxes
    open; ticked with a note saying so.

## 3. The documentation

- [x] 3.1 AGENTS.md: the notebook in "What this repo is" and "Key files"; the rule that
  experiments do not imply papers; a paper never cites an entry and restates what it
  uses; the "Paper 5" note updated (the former grants paper is now notebook entry 01).
  Verify: a grep for "the next paper may cite it" and for paper-per-experiment wording
  finds nothing stale.
  - *Done 19 December 2026.* A paragraph in "What this repo is", two Key files rows
    (`notebook/`, `scripts/check-notebook.py`), `make notebook` in Build, and the
    "Paper 5" note (entry 01, the renamed pin, restate-never-cite). Both greps find
    nothing outside archives and this change. Also recorded there: the pre-commit hooks
    now rerun only what a commit can affect (the author's request the same day).
- [x] 3.2 `METHODOLOGY.md` (the evidence trail now ends in an entry), `papers/README.md`
  and `docs/ROADMAP.md`. Verify: each names the notebook once and links its README.
  - *Done 19 December 2026.* METHODOLOGY's evidence trail, a "Papers and the lab
    notebook" section in `papers/README.md`, and the weave's paragraph in the roadmap;
    each links `notebook/README.md` once. The weave's proposal names the renamed pin.
- [x] 3.3 `/review-proposal`: check a paper against any entry it links, for claims that
  rest on the entry rather than on the paper's own text. Verify: the step is in the
  command.
  - *Done 19 December 2026*, under *Corpus contract*: a must-fix for any claim a reader
    could judge only with the entry.

## 4. The weave depends on this change

- [x] 4.1 `weave-specified-system`: task 0.3 waits for this change's archive; 8.1
  closes the experiment with a notebook entry; the proposal's "The paper itself" says
  Paper 5 draws on entries, cites none, and restates what it uses. *Done when this
  change was proposed (18 December 2026, at the author's request), as an edit to plans
  only.* Verify, at the archive: those three passages still say so, and `openspec
  validate weave-specified-system --strict` passes.

## 5. Close

- [x] 5.1 Two read-only subagents verify the whole change before the archive
  (conformance and adversarial). Findings, and what was done about each, are recorded
  here; any that changes a claim or the design goes to the author.
  *Run 19 December 2026, briefed with the change and the code. Conformance found nothing
  blocking; adversarial found the defects below. What was done:*
  1. *Renaming or deleting a closed entry shed its history* (`git log` without
     `--follow`), so a rename could reopen and rewrite it. Fixed: a fifth git question,
     `paths_ever`, lists every `entry.json` ever committed, and one committed closed that
     is gone fails. Tests for a rename and a deletion.
  2. *The loader and import rules could be evaded* (a loader in a dictionary,
     `json.with(…)`, an import inside a code block, `#include (…)`). Fixed: in code (lines
     starting `#`, and the lines of a bracket they open), a loader not called directly on
     a string literal, or reached through a method, fails, and so does any import or
     include not of a package. Prose is not code, so "read from a field" passes. Four
     evasion tests and one prose test. `image()` and `plugin()` are not checked: they read
     no figure.
  3. *The pytest hooks installed the dev group only*, so the slow hook skipped wherever
     the groups were not already synced. Fixed: all three run with `--group poc --group
     agentdojo`.
  4. *A re-pin committed without its addendum could not be fixed forward.* Fixed: a re-pin
     is answered once the entry holds more addenda than before it, in that commit or later.
  5. *The spec overstated:* "every experiment" (conformance S1) is now every experiment
     closed from this change on, other than one a published paper reports, as the
     proposal's "Not in this change" already said; "a record changes" is scoped to an open
     entry (D7 fails a closed one); "every registration file in the repository" is now
     "under `poc/`", as the code and README say; the structured-field scenario now has its
     SHALL. The Availability link's content is a review item, added to
     `/review-proposal` and listed in the README.
  6. *The real-corpus test hashed whatever `dist/` held*, so a stale build blocked commits.
     The test now leaves the figure check to `make check-notebook`.
  7. *`add-paper-5`'s archive-time notes* said 2.3's box "had been left open" where its
     Verify was not met, and ticked 5.2 "`make build` green" where only spec-check ran.
     Both corrected in place, dated.
  8. *Drift:* the stale `openspec/changes/add-paper-5` paths (AGENTS.md, papers/README.md,
     Makefile; the pilot's `NOTE.md` is a record and kept), the old registration globs
     (README, design D3), "two git functions", AGENTS.md's row and "on every commit" line,
     the README's account of what `closed` names (the commit holding the final text, as
     5.1a says), and D5's silence on the dropped "Paper 4's figures cited" clause. All
     fixed.
  9. *Small gaps:* impossible dates (`31 February`) now fail; a top-level heading after
     the addenda fails; the header phrase inside a `/* */` comment does not count; a DOI in
     any `entry.json` value fails; an unreadable artifact is a reported problem, not a
     traceback; `notebook/` inside a name (`add-lab-notebook/`) is no notebook path; CI's
     deploy step tolerates no `dist/notebook`; the build hook's `files` now match
     `.jsonl` records. Amending a closing commit is refused; stated in the README.
  10. *Left as stated limits:* history rewrites; addenda after close held against HEAD
     only at commit time; an addendum that says nothing passes; CI has not yet run with
     the groups (nothing is pushed).
  11. **To the author** (conformance S2): the registration check passes once an entry
     *names* a registration, closed or not, so an open stub satisfies it indefinitely, and
     `weave-specified-system` 8.1 says the check "holds it open until the entry closes
     it". Either 8.1 is reworded to what the check does, or the check requires a closed
     entry once a registration's run is done. **The author, 19 December 2026: reword
     8.1**; the check stays as it is. 8.1 now says the check requires an entry to name
     the registration, and that closing is the entry's own act, which no check forces.
- [x] 5.1a Close entry 01 (the author's answer, 19 December 2026): in its own commit
  after 5.1's fixes, add `closed` to `notebook/01-grants/entry.json` naming the commit
  that holds its final text, with the date and the artifact hashes
  (`check-notebook.py --hashes 01-grants`). Verify: the check reports it closed and
  passes; an in-place edit to the entry then fails it.
  *Done 19 December 2026: `closed` names `969e1c9` (the last commit to change
  `entry.typ`), date 2026-12-19, and `/dist/grants.json` at `eea6580a…e951`, the same
  hash as `tests/grants_entry_pin.json`'s artifact. The check reports "1 closed" and
  passes with `--require-artifacts`; with "What was found." edited in place it failed
  ("its text before `= Addenda` has changed"), and the edit was reverted.*
- [x] 5.2 `make build` and `make spec-check` green; archive with the author's go. Write
  the `lab-notebook` spec's Purpose in the archive commit.
  *19 December 2026: `make build` green at `f0a30ad` (2,370 passed, 2 skipped, with the
  poc and agentdojo groups; one skip is `test_architect_registration`'s "approved", the
  other was not identified), `make spec-check` 46/46. The author's go the same day, with
  "push to test the CI": `main` pushed (CI run 50473117109); the tag
  `paper-5-before-fold` is not pushed, since nothing in the build reads it.*
