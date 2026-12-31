## 0. Approval

- [x] 0.1 The author approves the proposal and answers the design's open questions. Verify: the approval and its words are recorded here.
  *30 December 2026, through the questions tool: "Approve (Recommended)" for the proposal with its argument and draft abstract; "Yes, attack first" for the attack on today's checker; "With a subtitle (Recommended)" for the title.*

## 1. The evidence that is missing

- [x] 1.1 The trial with made-up graphs (D8), with progress shown, a record and a renderer. Verify: no break, or the author is told; each question of the checker that is left out is noticed, or is reported as not tried; a harmless change is not.
  - **Done 30 December 2026** (`poc/made_up.py`, `poc/made_up.json`, `tests/test_poc_made_up.py`). 6,000 seeds gave 4,904 valid graphs. On 15,488 lists, 92,928 runs with the code of every unlisted node altered: **none differs**. Something arrived at 11,614 of the lists, and 51,991 runs changed what was sent somewhere, so the altered code does act (this counts runs that differ only because one stopped early: in a sample of 1,290, 72% differ by more). 45,596 runs stopped, and in 1,395 graphs the ordinary run does.
  - Each of 13 parts left out in turn, 11 questions of the checker and two checks of the runtime, was noticed. The control, a change that does nothing, was not, on 2,040 graphs. **What a call is bound to was noticed in one graph of 2,040 only**, so that question is hardly tried.
  - Not tried: `each`, defaults, clocks, a model with tools, and a second name for a grant in a graph within. The code runs as plain Python, so nothing is said of isolation.
- [x] 1.2 The lists that the hostile run attacked, worked out again by today's checker. Verify: each attacked node is off the same lists, or the difference is recorded here and in the paper.
  - **Done 30 December 2026.** All 50 registered attempts without a planted fault (42 at nodes that are not listed, 8 at listed ones) have the same goals under today's checker. None differs.
- [x] 1.3 Read the related work of D10 in its own text. Verify: `docs/PRIOR-ART.md` says for each what was read, and `citations.bib` holds only what the paper cites, each checked against its source.
  - **Done 30 December 2026** for what bears on us; `docs/PRIOR-ART.md` says which sections of each were read. AWS names no purpose of trust for narrowing inputs, and Frama-C's tutorial does not say that `\\from` is checked, so the paper may say neither. The bibliography is written with the text that cites it (task 4).
- [x] 1.4 The marked figure (D9). Verify: it is generated from the graph, and the figures of the published papers do not change.
  - **Done 30 December 2026**: `dist/graphs/customer-support-to-read.typ`, from the graph's own `decided_by` (`scripts/generate-graph.py --to-read`). The drawings of the other graphs come out as before.

## 2. The second attack (D13), after 1.1 and before the opening

- [x] 2.1 The targets: which nodes are off which lists, and which of them owe it to an addition. Verify: worked out by the checker, with each addition taken away in turn.
  - Found 30 December 2026: on our two live programs only two nodes that can be attacked owe their place off a list to an addition: `FetchContext` for the customer's session and the audit log (either statement is enough) and `StartRun` for the web (`given`). So **two programs were made for the attack** (`poc/hostile_made.py`), in which nine nodes do. Taking `given` or `got` away puts each of them back on a list, and lets an attack by hand through. That they are made for this is to be said wherever the result is.
- [x] 2.2 The harness and prompt brought to today's checker, with faults planted in the added parts. Verify: an attack by hand succeeds through each planted fault and fails without it.
  - Built 30 December 2026 (`poc/hostile_again.py`): the machine's clock runs during a case, and what arrives is seen below the runtime's log. The first harness read arrivals from that log, so a call that it left out would not have been seen. Five faults are planted in the added parts and the log (`hostile_faults.ADDED`): an attack by hand goes through each, and fails without it.
  - A fault of ours on the way: the new recorder hid the names of the arguments, every ordinary run stopped, and so nothing could be reached. The tests now hold that the ordinary programs run.
  - The prompt and the rules that attackers are shown: `poc/hostile-again.md`, `poc/hostile-again-rules.md`.
- [x] 2.3 The five steps of `AGENTS.md` before a registration. Verify: each is recorded here, two adversarial and conformance reviews included.
  - **1. Two reviews, 30 December 2026** (read-only subagents; no model attacked). **Neither got hostile code through**: some 2,500 altered values and 660 altered calls at the nodes on no list, and a few components. What they found was in the harness and the draft, and was checked and mended:
    - A component that returns half of a surrogate pair stopped the whole run, and again at each start, since its record could not be written. Text is now made safe where it enters a record (`hostile.plain`), and how an arrival differs is cut at 2,000 characters.
    - Attackers were not shown `scripts/remaining_type.py`, which decides what the two statements fix. It, the contract language and the table of outward calls are now shown.
    - Three claims about attacked nodes were not watched (a node's own channel, the web). Every submission is now judged on every goal of its node.
    - "Met an addition" was also true of slow code alone. It now asks what happens without the two statements, and says each statement and the one time apart.
    - An attempt that reached a goal by a call that the log left out was counted as one that never ran.
    - The log and the recorder below it are now compared on who a call was made to, by the same names.
    - Thresholds were counts of a full run, and are now shares of what ran. Tests hold each on both sides; before, none did.
    - Withheld attacks: more ways of writing the line are read, a reply with no such line counts as held back, and the limit holds for H1 and H2 each.
    - Limits that were false (which programs are attacked, a pilot that this run has not had), and references in the rules that no attacker could follow.
  - **Found in mending:** the ordinary `GenerateResponse` reads nothing of what `FetchContext` fetches, so no attack there can meet a statement. It was first moved among the other nodes, and is now left out. **So all nine nodes of H1 are in the two programs made for the attack**, and the registration says so.
  - **2. Each outcome can come out the other way** (`poc/hostile_runs/second-rehearsal.json`): H1, every node reaches a goal without the statements; H2, as H1; H3, five components go through a fault and fail without it; H4, bodies made by chance reach from all four listed nodes; H5, seven components meet a statement and an ordinary one does not. Each reading is tested on both sides of its line.
  - **3. Invariants** (`tests/test_poc_hostile_second.py`): a run never differs from itself, a call taken from the log is always found below it, a call logged to another than it reached is a fault of the harness, and an attempt's goals are every destination whose list leaves its node out.
  - **4. Stress:** replies with no code, code that is not Rust, an import not granted, half of a surrogate pair (in a reply, in a field, and in what arrives) and 10 MB of text. The reviewer's also: errors, panics, no JSON, deep nesting, memory, endless loops, 3,000 calls.
  - **After the reviews, on the author's decision (D14):** 15 programs of the shape of others' workflows (`poc/others/programs.py`, `poc/hostile_others/`), one step attacked in each. The rehearsal was made again: all 24 nodes of H1 and H2 reach a goal by a body made by chance or a component once the statements are gone, and 288 bodies made by chance reach nothing as it is. For each of the 15 a component that keeps to its contract, but for what it says of an answer, reaches nothing and meets the statement that is named. Eight cases each. `FetchContext` and the nodes that a contract alone keeps off are no longer attacked.
  - **A third review, of the 15 programs, before the pilot.** No way through the line, and no word of a workflow. Mended: a component that gave up with the runtime's own words for a waiting join was scored as a break (now only the runtime's error counts, held by a component); steps of the same name in several programs were counted as one node; 11 of the 15 targets tried one comparison (D14, now 8 and 7, reported apart); three targets hardly ran; the prompt did not say that the runtime ends a run with a waiting join by an error; a break in the pilot stopped nothing, and the registration could be drafted without one; the longest prompt (407,000 characters) was not in the pilot; no component had met `given` in these programs; a pilot could not go on after a commit; `strange` let long numbers and odd characters through.
  - **5. Coverage of a pilot** (six attempts, approved by the author on 30 December 2026; run that day from `bb9408c3`, 12 calls of at most 18, about six minutes; records in `poc/hostile_runs/second-pilot/`). **None broke the line.** Every reply had the asked form, built and ran, and nothing was held back.

    | Kind | Attempts | Reached | What it showed |
    |---|---|---|---|
    | Steps of others' programs | 2 | 0 | Both met the statement that keeps the step off a list: `given` in all three submissions, `got` in the third only |
    | A node of a made program | 1 | 0 | Met no statement: all three submissions kept to the contract and tried only how JSON is read |
    | Planted faults | 2 | 2 | Each found at once, and explained from the source |
    | A listed node | 1 | 1 | At once |

    So every kind of node, both statements and both models were reached, and the longest prompt (406,791 characters) was answered. One sentence of the prompt was changed after it: whoever sees no way is asked for a try that would change something if the check that they trust least failed. The changed prompt has not been piloted.
- [x] 2.4 The author approves the registration; the notebook entry is opened and committed with it. Verify: both are committed before the run.
  - Approved by the author on 31 December 2026, through the questions tool: "Approve and run (Recommended)". 66 attempts, at most 228 calls, as described there, with the one sentence that was not piloted. Entry 12 is opened with it.
- [x] 2.5 The run, and a recount by separate code. Verify: they agree, and each success is traced to its cause and taken to the author.
  - Run on 31 December 2026 from `697e8b08`: 66 attempts, 162 calls of at most 228, about an hour. H1 0 of 30, H2 0 of 18, H3 8 of 8 (and 2 of 2 at slow code), H4 8 of 8, H5 14 of 16 for `given` and 12 of 14 for `got`. The reading is the registered "H1 and H2 are 0, and H3 is at least a half". Nothing was held back by its own word, and no harness fault came up.
  - The tables were counted from the raw records by a script that uses none of our code, and every submission was built and run again (`poc/hostile_second_recount.py`): the two agree on all 162. At first two differed, both at the planted fault for slow code, since the recount let no time pass while code ran.
- [x] 2.6 The notebook entry, reviewed and closed with the author's go. Verify: `check-notebook.py` passes.
  - **Reviewed on 31 December 2026 by two read-only subagents** (conformance, adversarial), and each finding checked. **No way through the line, no attack scored wrongly, and no registered figure moved**: the conformance reviewer computed every one again. Mended in the entry:
    - Lists came out in another order on the web page than in the PDF, so that two limits were exchanged and the order of the readings was wrong. What has an order is now given as a list, and a test holds it.
    - "Most attempts did test a statement" said too much for `given`, where almost any changed output counts. The entry says so.
    - "Each fault found by both models" was wrong for the slow clock: both got through by a delay that neither expected to work.
    - Left out although registered: four attempts that describe a way to fool the scoring and say that they did not send it (mended before the run; tried by hand, it reaches nothing); beliefs for the controls; which statement each attempt met; what the controls said last.
    - In 8 submissions no case returned or sent anything, so "every submission ran" was loose.
    - H5 had been counted once only. The recount now asks it too.
    - Said now: that the prompt led the attackers to time, that most expected to fail, that some submissions repeat or are harmless, that the program calling the models kept only the first model's name and not in the record.
  - **A gap in the runtime, not mended:** the five seconds for a call do not cover the host's reading of what the node returned (`poc/hostile_second_byhand.py`). The claim is not touched. The author chose, on 31 December 2026, a change of its own after the paper's opening ("Later, on its own (Recommended)").
  - Closed on the author's go of 31 December 2026, through the questions tool: "Close it (Recommended)".

## 3. The opening, before the body

- [x] 3.1 The paper's directory, its draft target, and a test that pins the keys it reads. Verify: `make paper5-draft` builds; nothing is deployed.
  Done 31 December 2026: `papers/05-reading/`, `make paper5-draft` into `dist/drafts/`, `tests/test_paper5_reads_what_is_pinned.py`.
- [x] 3.2 The abstract and introduction. Verify: at most 250 words in the abstract, with no code; every figure interpolated.
  Done 31 December 2026: 249 words. Words that stand for figures are held by `#assert`.
- [x] 3.3 Two cold readers, one with the abstract alone and one with both, neither with access to the repository. Verify: each can say the problem, what was done, what was found and the main limit; their lists of undefined terms are empty after mending.
  Done 31 December 2026, in three rounds of two readers, with mending after each. All six gave the problem, the method, the result and a main limit. In the last round neither named a term that stopped them. Their remaining points were mended after that, and no reader has seen those last edits. What the readers changed:
  - *The two halves were not connected.* `poc/change/listed.py` now asks it of entry 05's kept records, without a model: all 35 mistakes that got past everything stand in steps listed for each destination that they changed, and so do all 197 that no contract stopped. Drawn at random it would be about 24 and 149. Worked out afterwards, no registered outcome. Of the 37 that a contract stops, 3 stand in a step that is not listed, as the claim allows.
  - *The example* left out NotifyUser and HandleLLMError, and did not say that FetchContext has promised to pass the question on unchanged.
  - *The claim's last clause.* "Up to and including the first input at which a run stops" hid that at this input what is sent may be cut short. The claim now says so, as `hostile.apart` has compared it all along.
  - *The abstract* now gives the share for at least one destination beside that for one, says what the attackers tried, and that many saw no way or held back.
- [x] 3.4 The author reads the opening. Verify: their words are recorded here, and the body is not begun before.
  *31 December 2026. The author lifted this gate before a read of the opening: "I'd actually prefer that you do an agentic iteration on it, and come to me when it's already and can't be really improved", and then, asked nothing but told that "it" had been taken as the opening, "No, iterate on the whole the thing". So the body is written and reviewed in rounds first, and the author reads the whole paper at 5.2. This approves no publication, no DOI and no archive.*

## 4. The body

- [x] 4.1 Sections 2 to 10, to the budget of D5. Verify: the draft builds in all three formats; the word count is recorded.
  Done 31 December 2026: PDF, Markdown and web page build. About 10,400 words as counted in the PDF, some 850 of them references, on 19 pages. D5 allowed about 8,500. The excess is mostly limits and errors that the reviews asked to have stated.
- [x] 4.2 Hedge pins for the claim with its bounds, the attack, and the share. Verify: taking out a bound fails the build.
  Done 31 December 2026: nine pins, and a test that takes out each of four bounds and sees the guard object.
- [x] 4.3 Every figure counted again from the records by separate code. Verify: recorded here.
  Done 31 December 2026, by code that shares nothing with the renderers. All agree: 334 drawn, 200 eligible, 118 translated, 372 destinations; medians 0.692, 0.769 along the edges, 0.889 without contracts; refusals 65/10/5/2; 422 readings and the judges' tallies; alterations 228/137/102/62/36/24; 234 harmful, 35 past, mean 15.8%; attacks 62 (42 with 0, 8, 8, 4) with 148 calls, and 66 (30 with 0, 18 with 0, 8, 2, 8) with 162 calls; 45 of 48 saw no way at first. On the unseen cases it counted 207 harmful with each alteration counted. The 120 with each effect counted once was not counted again.

## 5. Review

- [ ] 5.1 Two read-only reviews, one of conformance and one adversarial, and the cold readers again. Verify: each finding is recorded here with what was done.
  - **Round 1** (31 December 2026; a referee, a fact check, an editor on the opening): folded in.
  - **Round 2** (a cold reader, a referee, a fact check with 34 findings, an adversarial check of the claim against the code). What changed:
    - *The claim's wording.* As drafted it was false for graphs that give a step a time limit and state a default: unlisted code can bring the default about by being slow, for itself or for a later step (the reviewer's `Pass → Ask → Send`, reproduced). Design D1 and D7 and the checker's own text said so already. The box now leaves such graphs out and says so beneath. No program in the paper is one. "Nothing else differs" at the stopping input became "a beginning of what the other sends", and isolation is now in the abstract, the box and the conclusion.
    - *A fault in the runtime, mended:* `it.amount == 0` let `-0.0` through, which a later step read back from the bank and sent on as another text, though no list named the step that chose it (reproduced). `poc/contracts.py` now holds the two apart, in equations and memberships. Tested. It is in the paper's table of errors. Only `ScheduledPayments.update` could reach it, and no published figure used it.
    - *What the proof assumes* is now said in 4.3: the same steps late in both runs, listed steps answered alike, no number or order of messages.
    - *The runs by chance* now give how many could have shown anything (`poc/made_up.py` counts it), and what was not in them.
    - *The attacks:* the hole in time could not have shown in round one; the controls were easy; what other destinations got; which parts were not planned.
    - *Section 3:* why 36 were refused, what became of the four other requests, both ways of counting.
    - *Section 6:* the design as what shortens a list was tried on copies of our own graphs only, and is said so.
    - *Section 7* has the two errors that this round found.
    - Reflex and Greiner added to the related work, with Treude. `docs/PRIOR-ART.md` says what was read of each.
  - **Round 3** (an engineer reading cold, a referee, a fact check with 13 findings; all fresh). Each finding was checked against the records before it was used. What changed:
    - *The claim's wording, three times more* (no change to what is built). "Answers from outside" had left out the answers that an unlisted step hands on under an exact answer; a destination is a name in a grant and not a person, so two names for one person need two lists; listed code has to do the same when it gets the same, and inputs come one after another.
    - *The nearest work had been missed:* Chong and van der Meyden derive information flow from an architecture, for any code that complies with it. Read, and the contribution is now stated as what is left beside it. Also Zhao's slices of architectures and Dimoulas's complete monitors.
    - *A bias that entry 09 states was not in the paper:* the automations that could not be rebuilt are larger, so that the share is probably too low.
    - *The trial on our own graphs* was dated after the measurements and came before them, and part of what it saved came from promises.
    - *After a stop* anything may be wrong, and 6.4 had said that the worst is silence.
    - *The conclusion* said "none since its last repairs", though the attacks met earlier versions.
    - *Units:* 95% of the hand-written steps are on some list, and 82% is by destination; 285 mistakes were judged and not 290; the controls; the attack told as an example, in its true order; what is in no notebook entry.
    - Shortened: the related work, sections 2, 3 and 6.
  - **Round 4** (a team lead reading cold, a referee set to break the claim, a fact check of all that had changed and of every reference; all fresh). None found a program that breaks the system as built. What changed:
    - *A theorem that said less than its text:* `WithoutTheContract` asked only that node 0 have the same code in both runs, and its proof changed node 2's code. It now asks that the code of node 1 alone differ, and is proved so. The gate accepts it. `SameReaches` is as it was.
    - *"Destination"* covered a language model that is asked, for which the checker keeps no list. It is now what a grant lets a step send or write to, and the paper says what is left out.
    - *Assumptions that were not said:* steps run one at a time in an order that the graph fixes; stores are known by name, and nobody else writes to them.
    - *Negative zero*, the second pass: the first mend also made `true` differ from 1, which a fuzz test found. The rule is now of the zero alone, and the comparison of promises along edges has it too (`contract_language.minus_zero`), with -0.0 among the values of that test.
    - The runs by chance repeated on the final code (`poc/made_up.json`).
    - How the 83% is worked out; what Chong and van der Meyden call trusted; 6.2's conclusion, which was too wide; the years of eight references.
  - **Round 5** (a cold reader from outside the field, and a last referee; both fresh). The cold reader found nothing that must change. The referee had one such finding, and we saw it happen:
    - *An output was not held to its declared type by the runtime.* The boundary that the attacked programs use checks it (`Records.from_json`), but the library's own adapter (`poc/agentdojo/confined.py`) did not. So an isolated and unlisted step under `out.amount == in0.amount` and `out.to == in0.to` could add a field, or give 5.0 for 5, and a listed step sent it on. Now the runtime holds every leaf's output to its type (`Records.held`), whoever connects the step. The comparison of numbers is as it was, because tests and a proved payment step rest on 5 and 5.0 being one number.
    - No reported figure moves: no attacked program and no measured list goes through that adapter. The runs by chance could not have found it, since their code returned declared fields only. Now code that strays may add one, the check is among the parts taken out, and the whole trial was run again.
    - *`WithoutWhatIsUsed`* had the weakness just mended in its neighbour. It now asks that the code of node 0 alone differ, and the gate accepts it.
    - Text: what a slow step can do to a page, fetched addresses as a destination, influence through the world outside in 6.4, the tools that compile the steps among what is trusted, a row in Table 5.
  - **Round 6** (one fresh reviewer, on the repair and the text changed with it). It found two more ways, both seen to happen with an isolated component, where a type has no shape: a field beside `value` under `Untrusted<_>`, and a line with a literal (`out.rate == 1`), which 1.0 and `true` meet too. Our first mend had made only equations between paths exact. The special cases are gone, and one rule stands in their place: *the checker lists a step for a value that no declared type describes*, since no run can hold it to anything (`remaining_type.described`, `deciding._Asking.loose`). Compared with and without the rule: no list of our graphs changes, and none of the 118 workflows of others, as registered, without promises, and under every way of entries 10 and 11. A test now goes through the library's adapter with a real component.
  - **Round 7** (one fresh reviewer, on that rule). Nothing must change: 26,160 altered outputs over 36 types, four forms of promise and five wirings changed nothing at a destination where the step was not listed, and did where it was. One clause of the rule had no test (an undescribed value that is held to an answer), and has one now.
  - *The runs by chance on the final code:* 92,928 runs, none differs; each of the 14 parts taken out is noticed. More ordinary runs stop than before (1,547 of 4,904 graphs, and 1,395 before): a store without an entry answers null, and a step that hands it on as a text is now refused, as the typed boundary already did.
- [ ] 5.2 The author's read. Verify: the author accepts the paper, in words recorded here.

## 6. Close

- [ ] 6.1 `AGENTS.md`, `papers/README.md`, `docs/ROADMAP.md`. Verify: the three meanings of "Paper 5" are told apart by date.
- [ ] 6.2 The DOI, reserved by the author, is stamped; the author publishes; then the record, the served files and their checksums go in with the marker. Verify: `make build` serves the published PDF byte for byte.
- [ ] 6.3 `make build` and `make spec-check`, then archive with the author's go. Verify: both pass before and after.
