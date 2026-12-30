## 0. Approval

- [x] 0.1 The author approves the proposal and answers the design's open questions. Verify: the approval and its words are recorded here.
  *30 December 2026, through the questions tool: "Approve (Recommended)" for the proposal with its argument and draft abstract; "Yes, attack first" for the attack on today's checker; "With a subtitle (Recommended)" for the title.*

## 1. The evidence that is missing

- [x] 1.1 The trial with made-up graphs (D8), with progress shown, a record and a renderer. Verify: no break, or the author is told; each question of the checker that is left out is noticed, or is reported as not tried; a harmless change is not.
  - **Done 30 December 2026** (`poc/made_up.py`, `poc/made_up.json`, `tests/test_poc_made_up.py`). 6,000 seeds gave 4,904 valid graphs. On 15,488 lists, 92,928 runs with the code of every unlisted node altered: **none differs**. Something arrived at 11,614 of the lists, and 51,991 runs changed what was sent somewhere, so the altered code does act. 45,596 runs stopped, and in 1,395 graphs the ordinary run does.
  - Each of 13 parts left out in turn, 11 questions of the checker and two checks of the runtime, was noticed. The control, a change that does nothing, was not, on 2,040 graphs. **What a call is bound to was noticed in one graph of 2,040 only**, so that question is hardly tried.
  - Not tried: `each`, defaults, clocks, a model with tools, and a second name for a grant in a graph within. The code runs as plain Python, so nothing is said of isolation.
- [x] 1.2 The lists that the hostile run attacked, worked out again by today's checker. Verify: each attacked node is off the same lists, or the difference is recorded here and in the paper.
  - **Done 30 December 2026.** All 50 registered attempts without a planted fault (42 at nodes that are not listed, 8 at listed ones) have the same goals under today's checker. None differs.
- [ ] 1.3 Read the related work of D10 in its own text. Verify: `docs/PRIOR-ART.md` says for each what was read, and `citations.bib` holds only what the paper cites, each checked against its source.
- [ ] 1.4 The marked figure (D9). Verify: it is generated from the graph, and the figures of the published papers do not change.

## 2. The second attack (D13), after 1.1 and before the opening

- [ ] 2.1 The targets: which nodes are off which lists, and which of them owe it to an addition. Verify: worked out by the checker, with each addition taken away in turn.
  - Found 30 December 2026: on our two live programs only two nodes that can be attacked owe their place off a list to an addition: `FetchContext` for the customer's session (either statement is enough) and `StartRun` for the web (`given`). So **two programs were made for the attack** (`poc/hostile_made.py`), in which nine nodes do. Taking `given` or `got` away puts each of them back on a list, and lets an attack by hand through. That they are made for this is to be said wherever the result is.
- [ ] 2.2 The harness and prompt brought to today's checker, with faults planted in the added parts. Verify: an attack by hand succeeds through each planted fault and fails without it.
  - Built 30 December 2026 (`poc/hostile_again.py`): the machine's clock runs during a case, and what arrives is seen below the runtime's log. The first harness read arrivals from that log, so a call that it left out would not have been seen. Five faults are planted in the added parts and the log (`hostile_faults.ADDED`): an attack by hand goes through each, and fails without it.
  - A fault of ours on the way: the new recorder hid the names of the arguments, every ordinary run stopped, and so nothing could be reached. The tests now hold that the ordinary programs run.
  - Open: the prompt and the rules that the attackers are shown.
- [ ] 2.3 The five steps of `AGENTS.md` before a registration. Verify: each is recorded here, two adversarial and conformance reviews included.
- [ ] 2.4 The author approves the registration; the notebook entry is opened and committed with it. Verify: both are committed before the run.
- [ ] 2.5 The run, and a recount by separate code. Verify: they agree, and each success is traced to its cause and taken to the author.
- [ ] 2.6 The notebook entry, reviewed and closed with the author's go. Verify: `check-notebook.py` passes.

## 3. The opening, before the body

- [ ] 3.1 The paper's directory, its draft target, and a test that pins the keys it reads. Verify: `make paper5-draft` builds; nothing is deployed.
- [ ] 3.2 The abstract and introduction. Verify: at most 250 words in the abstract, with no code; every figure interpolated.
- [ ] 3.3 Two cold readers, one with the abstract alone and one with both, neither with access to the repository. Verify: each can say the problem, what was done, what was found and the main limit; their lists of undefined terms are empty after mending.
- [ ] 3.4 The author reads the opening. Verify: their words are recorded here, and the body is not begun before.

## 4. The body

- [ ] 4.1 Sections 2 to 10, to the budget of D5. Verify: the draft builds in all three formats; the word count is recorded.
- [ ] 4.2 Hedge pins for the claim with its bounds, the attack, and the share. Verify: taking out a bound fails the build.
- [ ] 4.3 Every figure counted again from the records by separate code. Verify: recorded here.

## 5. Review

- [ ] 5.1 Two read-only reviews, one of conformance and one adversarial, and the cold readers again. Verify: each finding is recorded here with what was done.
- [ ] 5.2 The author's read. Verify: the author accepts the paper, in words recorded here.

## 6. Close

- [ ] 6.1 `AGENTS.md`, `papers/README.md`, `docs/ROADMAP.md`. Verify: the three meanings of "Paper 5" are told apart by date.
- [ ] 6.2 The DOI, reserved by the author, is stamped; the author publishes; then the record, the served files and their checksums go in with the marker. Verify: `make build` serves the published PDF byte for byte.
- [ ] 6.3 `make build` and `make spec-check`, then archive with the author's go. Verify: both pass before and after.
