## 0. Approval

- [x] 0.1 The author approves the proposal and answers the design's open questions. Verify: the answers are recorded in `design.md`, and `openspec validate try-lists-on-others-systems --strict` passes.

## 1. Rules before code

- [x] 1.1 Search for work that asks which steps of a workflow decide what is sent. Verify: a section in `docs/PRIOR-ART.md` with what was read and how far.
- [x] 1.2 Complete D3's table from the 30 workflows already seen. Verify: each kind of step and expression in them has a row or a refusal.

## 2. The translator

- [x] 2.1 Build it in `poc/others/`. Verify: a test for each row, on small workflows that we write; the validator accepts every graph it gives.
- [x] 2.2 Run it on the 30. Verify: how many were refused and why is reported, and no step is dropped in silence.
  *Done 29 December 2026. 25 of the 30 are translated, and the validator accepts their graphs. Four are refused for a loop, and one for two streams that may both arrive. Four of the lists were read against their workflows step by step. That found a tool that only wraps a store counted as a destination, and a model's memory counted as one; both are mended and in `RULES.md`. A test found `.length` read as a field.*
- [x] 2.3 Generated bodies on translated graphs. Verify: unlisted steps change nothing that is sent, listed ones do, and a fault planted in the checker is found.
  - `poc/others/bodies.py`, `tests/test_others_bodies.py`, and workflows made by chance in `tests/others_random.py`. On the 25 seen workflows that translate, no unlisted step changed anything. Three faults planted in the checker are each found.
  - **A fault in the translator was found by it, and mended.** A text with a true-or-false value in it became a contract line that no body can meet, so the checker took the text as settled. Such a text is now open (`RULES.md`). No figure of the 30 moved.
  - A step that names an earlier one waits for ever if the way went elsewhere. Our runtime reports that once all else has run. The tests take it as an ordinary end.

## 3. The registration

- [x] 3.1 The sampler and the measurement. Verify: the 30 cannot be drawn; the same seed gives the same sample; the figures come from committed records alone.
  - `poc/others/measure.py`, `sample.py`, `report.py`, `registration.py`, `tests/test_others_sample.py`. No request was made to the library for it.
  - The main figure counts each workflow once, however many destinations it has, since the workflow is what is drawn (D5). The plain median over destinations stands beside it. A test showed that the belief had counted each destination.
- [x] 3.2 The five steps of AGENTS.md before a registration. Verify: each is recorded here, with a case for each outcome that comes out the other way.
  - **Step 1, two reviews before approval (29 December 2026).** Both said not to register yet. What they found, and what was done:
    - *Lists too short, the worst kind.* A setting that is left out of an export was read as nothing, so a web reply that sends back what came in seemed settled. Left-out settings now have the defaults that n8n publishes (`definitions.py`), and what takes from the input without an expression is found from n8n's own text on it. A step beside another was taken as never run: it is now an input, or open where it cannot have run. Also mended: names of fields with brackets or `dotNotation`, "always give something", files in `set`, an address that is worked out (it may be any host), code that calls out by `curl` or Python, `ssh`, what a workflow keeps between runs, and steps that may give nothing though they write.
    - *Refused for no reason.* Two conditions in a row on one value were refused, and the second figure (O4) could shut a workflow out of the first. Such a condition is now not tied, and O4 has its own gaps, counted.
    - *Lists too long.* A step with no operation was taken as writing. It now has its default.
    - *Causes* were told from the kind of step. They are now the checker's own reasons.
    - *The sampler* skipped a workflow after a failure, without a pause. It now waits longer each time and at last stops, and nothing is skipped for the network. The index is held to the library's own count and is committed.
    - *The draft* compared O1 with 47%, which counts each destination; counted as O1 is, ours is 50%. It said the 71% was of 16 workflows, and it was of the 11 that translated. Both mended.
    - *The rules* lacked rows for much that the code did. Written again, and moved beside the code (`poc/others/RULES.md`), since the registration holds their hash and this folder moves when it is archived.
    - *Not done:* defaults of options inside a group are not filled in, a tool of code is not counted as hand-written, and conditions of the old form are not tied. All three are in the rules or the limits.
  - On the 30 seen: 15 are now eligible (one falls below 8 steps, since steps that do nothing no longer count), 10 translate, and the median is 0.73 (0.71 before).
  - **Step 2, a case each way:** O1, O4 and the five readings in `test_others_sample.py`; O2, O3, O5, O6 and O7 in `test_what_the_other_outcomes_say_moves_with_the_records`. O2 is at most 1 and O4 at most O1 by construction, and the draft says so.
  - **Step 3, invariants:** the lists are in order, and a vaguer setting never shortens one, but where it turns a whole item into a text.
  - **Step 4, stress:** 500 workflows made by chance, with 1,774 runs of made-up code in unlisted steps, and nothing sent changed. 400 spoiled files: each was set aside, refused or measured, with no fault of ours.
  - **Step 5, coverage:** in the seen 30 no workflow has a step that sends its input by default, a way that goes several ways at once, or steps that use each other. Tests alone reach those, and what a workflow keeps between runs. Of the 15 that are eligible, 8 have an address that is worked out, 2 a step of a kind that n8n does not publish, 3 one that always gives something, and 3 a `merge`.
  - **Second round (29 December 2026): one more adversarial review, and a trial of the second reader.** The reader drew four graphs from `RULES.md` alone. Six of nine lists were the same, step for step. The other three differed by one step, a `set` whose files the rules left open. The rules now say what n8n's code does with files, for each version, and that step is on no list. The reader's 17 unclear places were put right in the rules.
  - The review said not to register yet. Mended, each with a test:
    - *Too short.* Steps that send the whole of what came in: `kafka` and its like (our rule on files undid our rule on input), an answer that sends a file, old `googleSheets` and `airtable`, `coda`, `amqp` and others whose code does it unsaid (`kinds.WHOLE`, from a reading of the 153 files of n8n's package in which an item's fields are read), and a row of attachments with its file left out. The answer that the caller gets from the last step (`lastNode`, every chat) was no destination and is one now. So are the table that an `evaluation` fills, and a memory or a vector store that a service holds. The next page of a web request may lie on any host.
    - *Without end.* A field set from inside itself had fields without bound, and could have hung the fetch.
    - *Counting.* Old triggers were not seen. A step named in a worked-out way was set aside in one place and refused in another. A fault of ours could look like a bad file. O4 left out workflows that O1 counted. Many operations that only read (`getPermalink`, `listTables`) counted as writing.
    - *Stated and not mended:* two ways out of one step may both run when there are several items (counted for each workflow; none in the 30), and `streaming` is taken only from the setting.
  - **A fault that neither review found:** the check that the registration is approved called a function that does not exist, and our test had put a stand-in there. The run would have stopped at its start. The test now uses a repository.
  - After both rounds: 15 of the 30 are eligible, 10 translate, 29 destinations, and the median is still 0.73. 736 more workflows made by chance gave 3,222 runs, and nothing sent changed.
- [x] 3.3 Open notebook entry 09. **The author approves the registration.** Verify: the approval is committed before the sample is fetched.
  - The author approved it on 29 December 2026 with the questions tool ("Approve and run"), with the draft, the rules and the list of what had changed in front of them. Nothing of the sample had been fetched.

## 4. The run

- [x] 4.1 Fetch, translate and measure. Verify: progress is shown, and nothing that D8 forbids is committed.
  - **Amendment 1 (29 December 2026), before any workflow was fetched.** The run stopped at its check of the index: the library counts 14,448 workflows and its pages gave 14,177. Two more readings gave the same ones but for 3, so about 270 are counted and never given. The check now holds two readings to each other. No rule, outcome or threshold changed.
- [x] 4.2 The second reader's 12 graphs, and the recount (D7). Verify: every difference is explained and recorded.
  - **Recount.** A subagent that had not seen the report's code counted every registered figure again from the records, and all agree but the belief beforehand, whose prior is drawn in 40 pieces (4% where about 2% is right). It also confirmed the order of the draw, every hash, and that the records hold nothing of a workflow but its figures.
  - **Second reader** (a subagent, from `RULES.md` alone; 12 workflows drawn by the seed 20261229). The steps agree in all 12, and 32 of 38 lists. In six lists ours has one step more, and never one fewer. Three steps are the cause: two send a value that a condition takes as true or false, which the rules leave open and the reader missed, and one is a web request with a worked-out address, where the rules do not say whether its call is stated. No rule was changed after the fetch. Read the other way, neither O1 nor O2 moves (`poc/others/after.py`).
  - **Made-up code** in the unlisted steps of all 118 graphs: 744 runs, and nothing sent changed. (First given as 758, with 14 on inner stores.)
  - **Found after the run, and not registered:** our own 50% is the middle of two groups, 38 to 39% in the five systems of customer support and 67 to 100% in the five of feed triage. So "more than ours" says little.

## 5. Close

- [x] 5.1 Entry 09, reviewed by two read-only subagents, and closed with the author's go. Verify: findings are recorded here.
  - **Two read-only subagents reviewed the draft (29 December 2026).** Every registered figure recomputes and every hash matches. What they found, each checked again here:
    - *A cause that was wrong.* The draft said that the rule on steps that may give nothing is not the reason for long lists. Each step is listed for two reasons, and only one had been taken away. Take both away and the share falls from 69% to about 14% (37% for the product's own steps alone). Now said, with its own table.
    - *A second wrong one.* "The wiring alone makes the lists short" in three of our systems: contracts shorten the customer's list in all five of that program, and the median lies elsewhere. Mended.
    - *The whole workflow.* For all destinations together others have less to read than ours (84% against 97%). Now in the result.
    - *O2 beside its line.* Drawn again, about three draws in ten fall beyond 85%. Now in the result: whether contracts shorten "clearly" is not settled.
    - *A fault in the rules:* n8n starts an error trigger when its own workflow fails, as its documentation says. Mended, the median is about 70%. The registered figure stands, no rule was changed, and the fault is in the result. A trigger on a service that the workflow writes to is not followed either: a limit now.
    - *Words:* pages that are only fetched count as destinations; the made-up runs held 14 on inner stores and did not give the stopped ones; the amendment was not approved by the author, and its numbers were of another reading; the reader's 12 were of the translated alone; the check of blacked-out values showed nothing, and was taken out. All mended.
    - *Tests that could not fail:* 19 cases in `test_others_translate.py`, and rules with no test, though 2.1 and 3.2 were ticked as if each had one. Mended, with new ones, and 14 planted faults are each caught. `tests/test_others_after.py` tests the calculations made afterwards.
    - *Spec:* a line is also written for what a kind of step is known to do. The spec now says so. `RULES.md` says it less clearly and is left, since its hash is registered.
    - *Left as it is:* `report()` still returns a share where the reading is "refused". It did not arise.
- [x] 5.2 Take the result into the plan for Paper 5, `AGENTS.md` and `docs/ROADMAP.md`. Verify: the 47% is nowhere given without the figure for others' systems.
- [x] 5.3 Two read-only subagents check the change; then `make build` and `make spec-check`, and archive with the author's go. Verify: both pass before and after.
  - **Two read-only subagents checked the whole change (29 December 2026), before the entry was closed.** The registered figures and the table of what the lists are made of held. Each finding was checked here:
    - *Claims.* The entry said that a step on no list "need not be read for anything", and gave no condition of confinement. Both are more than the claim says. Mended in the entry; `AGENTS.md`, the roadmap and the plan now say of what the figure is.
    - *A figure.* The mend for error triggers missed lists where a step after the error writes what a listed step reads, or is itself listed. Mended, and the share on some list is now given with the mend too. One of the pages that are "only fetched" was a request that sends.
    - *A cause.* 73 of the 173 lists are just as long as the edges', which needs no cause, and part of the rest comes from taking every writer as a reader. Now said, with the share without it.
    - *Words:* 334 were drawn and 200 were eligible; medians are called medians; the part of the refused workflows' higher share that a loop makes is said.
    - *Tests:* 22 more rules could be taken away unnoticed. `tests/test_others_kinds.py` has them, and the faults that both reviews planted are all caught, with a harmless one that passes.
    - *Spec and design:* two scenarios that the code does not carry out, and two rows of D3 that were built otherwise, now say what is so.
    - *Not done:* the recount's code and the second reader's lists are not in the repository.
  - The author gave the go to close the entry and archive the change on 29 December 2026, and again on 30 December with the corrected figures and claims in front of them.
