## 0. Approval

- [x] 0.1 The author approves the proposal. Verify: the approval and its words are recorded here.
  - On 30 December 2026 the author was given this description and asked "Shall I draft a proposal for the first option, for you to approve before anything is built?":
    > **Test the remedy first (my recommendation).** Take the same 118 workflows, state more about n8n's own steps where its documentation or code supports it, and measure how much the lists shrink. If every such step gave one result and passed on its input, the share would be 37%. Many don't, so the real gain will be smaller. It needs no model calls for the measurement, and Paper 5 could then say whether the line can be made useful, not only that it holds. Because we've already seen these workflows, a confirming figure would need a fresh sample.
  - The author answered: "I approve it based on your description, please take it on now, in a new session. Thanks", and in the new session: "So the proposal is approved on that description: write it (openspec-propose skill), record the approval and its words in task 0.1, and go on to build it (openspec-apply-change skill)."
  - Not settled by it, in the author's words: "The description settles neither the design's details nor whether, or how, a fresh sample is drawn, and no registration has been shown to me or approved."

## 1. The promises

- [x] 1.1 Count the kinds of step in the 118 and fix which are read (D4). Verify: the count is a committed record with no word of a workflow in it.
  - `kinds` in `poc/others/records/stated.json`, by the names that n8n publishes. A kind that n8n does not publish is counted and not named.
- [x] 1.2 Read n8n's code for each, and write the table with conditions, sources and reasons for having none. Verify: every kind of 1.1 has a promise or a reason.
  - `poc/others/promises.py`. `test_every_common_kind_was_read` holds the table to the count.
- [x] 1.3 The trial on n8n's own code (D5). Verify: it runs without a network; a promise made wrong on purpose fails; the record is committed, and names what was only read.
  - `poc/others/trial.py` and `trial.cjs`, record `poc/others/records/trial.json`. No kind was only read. The trial found two mistakes in our own table before any figure was taken (an `editImage` step that replaces the file it reads, and `notion` operations that version 1 does not have), and the fault with `html` in the older rules (design D5).
- [x] 1.4 The translator takes the promises, and mends the error triggers. Verify: for each promise a test that fails when it is taken away, and one with a setting that its condition excludes; without the promises entry 09's records come out the same.
  - `poc/others/stated.py`. The measurement stops if entry 09's lists do not come out the same without the promises, for all 118 workflows; this needs the workflows under `var/`, so it is not part of the build.
  - Faults of the older rules, mended on both sides (design D5, D6): `html`, an old `dateTime`, a `wait` for a request, and a `set` step whose yes or no is worked out. None of the four changes any of the 372 lists of entry 09, which takes a dated addendum (2.3).
- [x] 1.5 A review of the promises by a subagent that is given n8n's code and the table, and not our reasons. Verify: each finding is recorded here with what was done.
  - Read-only subagent, 30 December 2026, given the table and n8n's code. Its findings, and what was done:
  - `executeWorkflow` that does not wait hands on its mapped inputs, and not what came in: mended, tried, tested. No step of the 118 had that promise.
  - Three faults in the older rules (`dateTime`, `wait`, `set`): mended, see 1.4.
  - Names with a dot, which several steps write as they stand: no promise on what is kept there. Mended, tried.
  - A workflow that keeps its files among the fields: no promise. Mended, tested. None of the sample does.
  - `markdown` where an item has a field called `json`: hands on that field alone. No setting shows it. Left, and said in the table.
  - An empty name for the output of `httpRequest`, and a `compression` step whose operation is worked out: no promise. Mended.
  - Promises that could be added (some operations of services, files that are gone): not added. By its count few would matter here, and adding after the figures were seen would be choosing by them.
  - No figure to three places in `ways` moved with these mends.

## 2. The measurement on the 118

- [x] 2.1 Measure what D7 lists. Verify: progress is shown; the record holds figures alone; made-up bodies in unlisted steps change nothing that is sent.
  - `poc/others/stated_measure.py`, record `poc/others/records/stated.json`. 16 of the 118 workflows get a shorter list, and none a longer one. As first measured, the median for one destination was 71% before and 70% with the promises, and on some list 88% and 86%. After the mends of 4.3 it is 73% and 72%, and 88% both times. 744 runs with made-up bodies changed nothing that is sent.
- [x] 2.2 Count the main figures again with separate code. Verify: any difference is explained here.
  - Read-only subagent with a search of its own, which does not use the checker: every list of all 118 workflows has the same length, before and after. It shares the translation with ours, so a fault there would show in both. It was made before the mends of 1.5, which moved no figure. It was not repeated after the mends of 4.3, which did.
- [x] 2.3 Put the result to the author, and with it whether to draw a fresh sample. Verify: the answer is recorded here.
  - The author answered on 30 December 2026, by the questions tool. *A fresh sample:* "No, close it here", since the gain is about a point and seen workflows would if anything flatter it. *A word in the language for "exactly what the service answered"* (56% by supposition): "Draft a separate proposal", after this change is archived. *The four faults in entry 09's rules:* "Yes, a short addendum".

## 3. A fresh sample, only if the author wants it

The author does not (2.3), so 3.1 to 3.3 are not done: no registration was drafted, and nothing was fetched.

- [x] 3.1 *Not wanted (2.3).* Draft the registration and take the five steps of AGENTS.md. Verify: each is recorded here.
- [x] 3.2 *Not wanted (2.3).* **The author approves the registration.** Verify: the approval is committed, with entry 10 open, before anything is fetched.
- [x] 3.3 *Not wanted (2.3).* Fetch, translate and measure. Verify: nothing of a workflow but its number, hash, size, reasons and figures is committed.

## 4. Close

- [x] 4.1 Entry 10, reviewed by two read-only subagents, and closed with the author's go. Verify: findings are recorded here.
  - Reviewed together with the change; the findings are under 4.3.
  - The author's go, by the questions tool on 30 December 2026: "Yes, close and archive", having been told the corrected figures, that nobody has reviewed the mends made after the reviews, and that the recount was not repeated. On the addendum to entry 09, with the fault that changes lists: "Yes, add the new text". On the proposal to come: "Yes, covering both statements".
- [x] 4.2 Take the result into `AGENTS.md`, `docs/ROADMAP.md` and the notes for Paper 5's plan. Verify: 69% is nowhere given as what stating more leaves.
  - `AGENTS.md`, `docs/ROADMAP.md`, and `paper-5-notes.md` here, beside the plan in the earlier change.
- [x] 4.3 Two read-only subagents check the change; then `make build` and `make spec-check`, and archive with the author's go. Verify: both pass before and after.
  - `make spec-check` passed before and after the archive. `make build` passed before it without the suite, and with it in the hooks of the commit that archives.
  - *The two reviews, 30 December 2026* (of the change and of entry 10 together, so they serve 4.1 too). Each was checked before it was acted on.
  - **Adversarial.** (1) A `googleSheets` step that adds a row to an empty sheet sends all that comes in: confirmed in n8n's code and by our trial; mended on both sides; it moves entry 09's mended 71% to 73%. The trial now looks at what is sent. (2) "New content is the larger reason" was an artefact of the order: withdrawn, and each reason is measured alone. (3) The supposed 56% was too kind: a stricter form is given beside it. (4, 7) Two sentences said more than was computed: rewritten. (5) A third promise, that a step uses only what its settings name, shortens more by a rough try: named in the limits, not built. (6) Steps were put in the wrong class: now read off the graph. (8, 9) By construction, and wording: said.
  - **Conformance.** (F1) Three promises had never been tried: tried now, and the trial refuses any version or operation with a promise and no run; two operations lost their promise. (F2, F3) Unpublished steps, and steps of which nothing is stated, were in the wrong class: mended. (F4) Kinds still listed are now a table. (F5, F10, F11, F12, F16) Said in the entry, or reworded. (F6, F7, F8) The record holds each promise as tried, so a wider, narrower or otherwise marked one fails a test. (F9) Tests added for the lines on the rest of an item, for the classes and for the patch. (F13) "For the first item alone" on older kinds: mended, changes no list. (F14) The entry leads with counts; shares stand beside them, as in entry 07. (F15) Reworded.
  - One reviewer ran n8n's code outside our sandbox, with stand-ins for the services. It made a folder `~/.n8n`, which that reviewer then deleted. The folder's time and content were from that run, by its report.
