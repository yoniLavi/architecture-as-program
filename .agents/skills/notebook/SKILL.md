---
name: notebook
description: Open, write, review, close or correct a lab notebook entry (notebook/<NN>-<slug>/). Use when an experiment's registration is approved and needs an entry, when a registered run has finished and its results are to be written up, when an entry is to be closed or an addendum added, or when the user says "notebook", "write up the run" or "close the entry".
---

# Lab notebook entries

`notebook/README.md` holds the rules: what an entry is, what it holds, and what is checked.
**Read it first.** This skill is the order of work, and the mistakes made before. Where the
two differ, the README wins, and this file is to be mended.

Find where the work stands, and start there:

| State | Step |
|---|---|
| Registration approved, no entry names it | 1. Open |
| Run finished, entry has no results | 2. Data, then 3. Text |
| Text written, not reviewed | 4. Review |
| Reviewed, `entry.json` has no `closed` | 5. Close |
| Closed, and something is wrong | 6. Addendum |

## 1. Open

1. Take the next number. Make `notebook/<NN>-<slug>/entry.json` (`title`, `opened`,
   `registrations`, `artifacts`) and a short `entry.typ` whose header says "This is a lab
   notebook entry, not a publication." and that it is open.
2. Add the row to the table in `notebook/README.md`, as open.
3. Commit it with the approved registration, **before the run**: the harness refuses a
   registration that no open entry names. One entry may name several registrations, such as
   a follow-up's.

## 2. Data

- **Count the main figures again** from the raw records with separate code before believing
  the report.
- Render `dist/<name>.json` from committed records in a step that calls no model, with a
  `Makefile` rule and a test that pins the headline figures. Keep what was registered apart
  from what was worked out afterwards.
- What can only be worked out from files under `var/` goes into a committed JSON by a step
  of its own, so that the build does not need `var/`.
- Never type a figure into the text. Where the prose says one in words ("four lines", "both
  models"), put an `#assert` at the top of `entry.typ` that fails when the data moves.

## 3. Text

Go through the registration line by line. Each of these must be in the entry:

- every outcome, in its registered unit, **with the beliefs before and after** for each
  condition and not only for the contrasts;
- everything the registration said would hold by construction, and every limit it stated;
- deviations, what the pilots and reviews found, and anything accepted with the approval;
- a registered figure that turned out wrong: give it, and the corrected one beside it.

Then read what you wrote for these, each of which has been wrong in an entry before:

- **A cause.** "The low catch is due to X" is a claim: compute it, or call it a reading.
  Count by function and not by node.
- **A limit of a method.** "The most it can do" is only what someone has tried. Say who
  tried what.
- **"None was false."** On which cases? Try one just past the edge of them.
- **An upper bound**, a "most" or a "nearly all": check it against the table beside it.
- **A result that was partly built in**, by how the materials were made.
- Which run a sentence is about, where there are two. They are never pooled.

Build with `make notebook` and look at both outputs. In the PDF, look for text printed as
code (`#x` inside backticks is not interpolated: use `#raw(x)`). On the web page, look at
the tables: pandoc flattens one level only, so rows made by two nested maps need
`.flatten()` on the inner one too. The build fails on a table with no rows.

## 4. Review

1. Commit the records and the draft first, so that nothing is only in the working tree.
2. Start two read-only subagents, or one for a section added later: **conformance** (was
   the registration followed, is all of it in the entry, do the figures recompute) and
   **adversarial** (is a result an artefact, is a sentence wrong or overstated). Give them
   the files and not your conclusions.
3. **Check each finding yourself** before acting on it, and before telling the user.
4. Mend, rebuild, and record each finding and what was done in the change's `tasks.md`. If
   an explanation or a claim changed, tell the user plainly what you had said and what is
   right. A finding that would change a result, a claim or the design goes to the user
   before closing.
5. Sweep the same claim out of `AGENTS.md`, the design, the roadmap and the tests.

## 5. Close

Closing needs the **user's go**: ask with the questions tool, with the headline result and
the path of the PDF. Then it takes two commits, because the closing record names the commit
that holds the final text.

1. **The final text.** Change the header to "Opened …, closed …", and the line under it to
   "It is closed: corrections are added at the end, dated, and nothing above them is
   rewritten." Mark the row in `notebook/README.md` closed, naming every registration.
   Archive the OpenSpec change here too if its tasks are done and the user agreed, and
   update the paths in `AGENTS.md` and `docs/ROADMAP.md`. Commit.
2. **The closing record.** Rebuild, then add `closed` to `entry.json`: `commit` (the full
   hash of commit 1), `date`, and `artifacts` as printed by
   `uv run python3 scripts/check-notebook.py --hashes <NN-slug>`. Change nothing else. Run
   `uv run python3 scripts/check-notebook.py --require-artifacts`, commit, and push.

Do not amend either commit: the check compares with history. If something is wrong before
the push, ask the user before rewriting anything.

Watch CI to the end, since it builds the entry on another machine. Then update the memory
note on what comes next.

## 6. Correct a closed entry

Never edit the text above `= Addenda`. Add a `==` heading that begins with the date, and say
what was wrong and what is right. If an artifact had to change, re-pin its hash in
`entry.json` in the same commit. A change to a result or a claim goes to the user first.

## Always

- An entry is never cited by a paper, and gets no DOI.
- Do not edit tracked files while a commit's hooks run (10 to 16 minutes when `poc/` or
  `tests/` changed): run the commit in the background and wait for it.
- Do not edit `poc/`, `scripts/` or `graphs/` while a model run is in progress.
