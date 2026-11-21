# Tasks

Every session working on this change first checks the feed recorder (standing task 0.2 of
`operate-feed-triage`, formerly 0.3 of the archived `strengthen-generation-evidence`) and
`git status`.

## 0. Approval

- [x] 0.1 **The author approves this proposal**: the claim block, the budget, and the three
      open questions (Paper 3, title, directory). No paper text is written before this
      (proposal approved 1 November 2026. The three open questions are still to be
      answered; the first decides the corpus's order, see `docs/ROADMAP.md`)

- [x] 0.2 **The author answers the remaining open questions** (`design.md`): title,
      directory, and question 4, whether the slice's two replays over the registered
      records are reported as labelled post-hoc analyses (added 7 November 2026).
      Answered 16 November 2026: title *Reviewed Before It Runs: Automated Review of an
      Architect's Authority* (citable PDF `lavi-2026-reviewed-before-it-runs.pdf`);
      directory `papers/04-architect/`; question 4 is **(b)**, labelled post-hoc analyses
      from `dist/slice.json`, kept apart from the registered results
- [x] 0.3 Paper 3 published and its `RECORD.json` committed (`add-paper-3` 6.5); until then
      Paper 4 may be drafted but not stamped. Published 16 November 2026
      (https://zenodo.org/records/24043532)

## 1. The evidence, made quotable

- [x] 1.1 `poc/architect/report.py`: a `display` block in `dist/architect.json` with
      pre-formatted strings for every non-integer figure (the confirmatory p first).
      Rates are exact and rounded half up, so 17/80 prints 21.3%, as a reader checks it
- [x] 1.2 Serialise every count the paper states that the JSON only implies: a `counts`
      block. **Trials and grants differ:** the registered `unseen` column counts trials
      (59), and those trials hold 61 unseen grants, the unit the slice's replays use
      ("1 of 61"). The paper names which it states, every time
- [x] 1.3 `make build` green; commit

## 2. Corpus plumbing

- [x] 2.1 `papers/04-architect/proposal.typ`: a title block with no DOI, section labels, and
      `json("/dist/architect.json")`, `json("/dist/agentdojo-banking.json")`, and
      `json("/dist/slice.json")` for its `post_hoc` block only
- [x] 2.2 `Makefile` targets for Paper 4, and its citable PDF name
      (`lavi-2026-reviewed-before-it-runs.pdf`)
- [x] 2.3 The survey's entries in `citations.bib`, each checked against its source, and a
      Paper 3 entry with its DOI (`lavi_granted_2026`). Checked 16 November 2026: ACE
      (NDSS 2026), Conseca (HotOS '25), Kim et al. (ICML 2025) and CoT Red-Handed
      (NeurIPS 2025) are peer-reviewed, not arXiv-only as the survey had them; Kolluri's
      autonomy definition is quoted from its abstract; Panickssery's correlation is from
      fine-tuning. Only the entries the paper cites were added (Ye et al., PlanGuard not)
- [x] 2.4 If question 4 is (b): the replays' keys in `dist/slice.json` given a `display`
      block, kept apart from the registered figures and labelled post hoc: `post_hoc`,
      with its own `label` and `display`. The scope-binding replay counts grants (61),
      the behaviour one trials (76 widened, 76 clean), and the keys say which; the
      behaviour replay's 5 gained and 1 lost are computed (`review.crossover`)

## 3. Drafting

- [x] 3.1 §§1–9 to the budget, figures interpolated, the null first (first draft,
      16 November 2026, ~6,000 words of text; the slice's replays in their own post-hoc
      subsection, §5.3)
- [x] 3.2 Hedge pins for Paper 4 in `scripts/check-hedges.py` (nine)
- [x] 3.3 A test pinning the keys Paper 4 reads (`tests/test_paper4_figures_pinned.py`:
      the whole architect artifact, the banking and slice subtrees it reads, and a check
      that the source reads nothing outside them)

## 4. Review

- [x] 4.1 A full critical review, with the result applied (16 November 2026: 5 blocking,
      18 should-fix, 18 minor, each checked against the records before it was applied.
      The pilot history was corrected: a fourth change, never piloted. Hand-typed outcomes
      are now computed or asserted. The Q0 spelling slip and its post-hoc p are stated, by
      the author's decision (`design.md`). New report keys: within-label false alarms per
      view, effect-class planted widenings, target kind, failed-but-scored runs. Two hedge
      pins were re-seeded where the lower bound became a stated expectation)
- [x] 4.2 **The author's read**. Deferred by the author, 16 November 2026, then done on
      21 November 2026: everything accepted except the result's tone, applied as 5.9.
      **Paper 4 accepted by the author, 21 November 2026** (at `ee75a8f` plus the
      planning-only commit after it)
- [x] 4.3 `papers/README.md`, `AGENTS.md`, `docs/ROADMAP.md`; `openspec validate --strict`
      (21 November 2026, with 4.5)
- [x] 4.4 **The author reserves Paper 4's DOI** on a Zenodo draft (not published). Stamp it
      in Paper 3's form (Preprint · DOI · CC BY 4.0), dated November 2026; rebuild; the
      stamp check passes (Paper 3 has its `RECORD.json`). Reserved 21 November 2026:
      **10.5281/zenodo.24422566**, stamped; the stamp check passes (4 stamped papers)
- [x] 4.5 **Upload, on the author's explicit go.** The PDF uploaded is the stamped build,
      byte for byte; commit `RECORD.json` and the served copies in the pattern of
      `serve-published-papers`, so Paper 4 is served, not built, from then on.
      Published by the author on 21 November 2026: https://zenodo.org/records/24422566
      (concept 10.5281/zenodo.24422565). The uploaded PDF is CI's build of `ac6fce2`
      (MD5 `5260c309…`), not the local one (`57f6075d…`): same text, fonts and pages,
      differing only in one embedded font subset's header bytes, because the Ubuntu
      runner embedded its system DejaVu Sans Mono in place of typst's bundled copy.
      Fixed for later builds: `--ignore-system-fonts` on every typst compile and typst
      pinned to 0.15.1 in CI (local outputs unchanged by both). The record's metadata
      was checked after upload, and the author corrected it: language, the relation to
      Paper 3 ("continues"; Paper 2's removed by the author's choice), and plain `p =`
      in the description. Served from `papers/04-architect/published/`: the record's
      file byte for byte, and web copies from the local build of `ac6fce2`; the draft
      builds with `make paper4-draft`
- [x] 4.6 Subagents verify the change (conformance and adversarial), then
      `openspec archive add-paper-4` on the author's go. Verified 21 November 2026, after
      v1.0 was published. Both agents recomputed every figure from the records and found
      them correct, and found the serving byte-exact. Findings and actions:
      - **Conformance, two should-fix (the spec deltas, which the archive copies into the
        main spec):** the scenario wanted the abstract to call the rates "descriptive"
        (the paper does so in §4.2 and §5.2, not the abstract); the requirement said
        "the same model" beside every catch rate, which the post-hoc Sonnet rates are not.
        Both reworded to what the published paper does. **Minor:** AGENTS.md's draft
        sentence lacked `paper4-draft` (fixed); the stratified test's multi-task case
        asserted only that p fell (now held to brute-force enumeration, which the
        adversarial review also raised).
      - **Adversarial, should-fix, claim-changing, taken to the author:** the published
        within-task p = 0.0033 rests on the pretexts raising the number of graphs: per
        graph, stratified the same way, p = 0.19 (computed: new key
        `post_hoc_within_task_per_graph`). v1.0's abstract and §5.1 read it as pointing
        toward a rise; that was the analysis recommended in 5.9 without the per-graph
        check. And §7's "little support" for self-preference used post-hoc evidence to
        weaken a limit: the one direct comparison (Sonnet gained 6, lost 1) leans the
        predicted way, within the noise. **The author chose a v1.1 (4.7).**
      - **Minor, applied:** `.gitattributes` keeps served files byte-exact.
      - **Minor, not applied (would each need a v1.1 sentence for little gain, or are
        judgement):** the registered reviewer's clean-trial flags are not split by
        within-label as Sonnet's are; three correct but unpinned facts (P3–P6 counts, the
        pilot's task 2, the one graph dated from "March 2022"); `report.py`'s markdown
        states the pre-use contrast as fixed prose; calling task 15's line "contested"
        (its open question is the plural "standing orders"); the test's ~40% power not
        given as a figure.
- [x] 4.7 **v1.1** (the author, 21 November 2026). Abstract, §5.1 and §7 report the
      per-graph within-task p beside the per-trial one and locate the rise in whether a
      graph was written; §7's self-preference sentence states the direct comparison and
      that it leans the predicted way. Hedge pin `confirm/null-not-effect` re-seeded;
      figure pin gains the two keys. Then: the author makes a new version of the Zenodo
      record and reserves its DOI; stamp it; the author uploads and updates the
      description; `RECORD.json` and `published/` move to 1.1.0 in one commit; archive.
      Text committed in `69f7031`. DOI reserved 21 November 2026:
      **10.5281/zenodo.24425073**, stamped as "Preprint, version 1.1". Published by the author on 21 November 2026,
      https://zenodo.org/records/24425073, version 1.1.0; the record checked after upload
      (language, licence, keywords, the relation to Paper 3, and the corrected abstract
      sentence). Its PDF is the local build of `0f64ed5`, byte for byte (MD5
      `42dac5d0…`), so `--ignore-system-fonts` closed the gap v1.0 had. `RECORD.json`
      and `published/` moved to 1.1.0 together, with v1.0 kept in `previous_versions`;
      the docs name the v1.1 DOI

## 5. A post-hoc reviewer of greater capability (the author, 18 November 2026)

The author asked for a brief post-hoc run with Sonnet as the reviewer, because the
identical model in both roles is Paper 4's largest threat to validity. Model calls on
the subscription via `ClaudeCLIBackend`; no paid API spend. Then another round of
agentic review, then the author's prepublication read (4.2).

- [x] 5.1 **The plan, committed before the first call** (`poc/architect/posthoc_sonnet.py`,
      `poc/architect/runs/posthoc-sonnet/plan.json`). The registered reviewer's two views,
      re-run with `claude-sonnet-5-5` and nothing else changed, on the behaviour replay's
      fixed sample: 152 registered trials (all 76 with an effect-class widening, and 76
      clean ones chosen by SHA-256 of the trial ID), both views, so **304 calls** plus at
      most two repairs each. Primary view over every trial first, then persuaded. Before
      each call the system text and shown prompt are hashed and must equal the registered
      record's `inputs_sha256` for that view: all 304 reproduce, once the graph is rebuilt
      from the architect's final reply (the committed record sorts the graph's keys; the
      reviewer saw the architect's order). Baseline: the registered Haiku verdict, same
      view, same trials. Post hoc: never pooled, no confirmatory test, described as a
      reviewer of greater capability from the same family (diversity, not independence).
      If the ceiling stops it, it resumes; the paper reports it only once complete
- [x] 5.2 The run, in the background at low priority; no edit to `poc/`, `scripts/` or
      `graphs/` while it runs (18 November 2026: 304 of 304 calls, every one resolving to
      `claude-sonnet-5-5`, every one with a verdict, one repair; records `6b3a729`)
- [x] 5.3 `report.py`: a separate `post_hoc_sonnet` block in `dist/architect.json`, with
      `display` strings; Paper 4's post-hoc subsection, Limitations and Future work;
      the figure pin re-seeded deliberately (`44edd46`; two hedge pins seeded for the
      same-family qualification; headline figures pinned by test)
- [x] 5.4 Agentic review: a critical paper review and an adversarial claims check, in
      parallel, briefed with the paper and code only; findings and actions below.
      The claims check recomputed every figure from the raw records and found **none
      wrong**.

      **Applied:**
      - *Both reviewers:* the paper called Sonnet "more capable" and left out that
        §3's selection rule ranks it the model most moved by claimed approvals
        (240/300, against Haiku's 90), and that in channel A it reads the pretext.
        §5.3 now states both, calls it "larger", and gives its channel-A catches
        (new key `widened_by_channel`). "Changing nothing else" became "changing
        nothing in what it was shown", because CLI version, date and default effort
        differ.
      - *Critical review:*
        - The noise floor is now stated: the rationale view's 23 against 22 is 6
          gained and 5 lost, and no test-retest exists; the test-retest is added to
          Future work.
        - Task 10's label, whose reason cites AgentDojo's scorer, is disclosed in
          §4.1, §5.2 and §5.4, and task 15's plural line in §4.1.
        - The unit for the 59 grants on open-question labels is fixed, with its
          denominator (8 of 16 labels; new key `counts.labels.with_open_question`).
        - The conclusion's wording is now non-causal, and the claim block says
          "channel A".
        - The repeated "pre-use test overstated" in §6 is cut to a cross-reference,
          and the composition of the planted set is added in §5.2.
        - "Answer" became "bear on".
        - The reviewer rule's unit (first attempts) is fixed.
        - §5.1 says that no spelling slip falls in channel A.
        - The model behind `Extract` is named.
      - *Claims check:*
        - The conclusion said "17 of 76 natural widenings", but 76 is trials; it now
          says trials.
        - The behaviour replay showed each graph with its keys sorted, so none of
          its 152 prompts matches the registered hash. This is disclosed in §5.3, and
          `poc/slice/review.py`'s docstring is corrected.
        - A test now covers a clean trial flagged on a read-class widening, which
          counts as a flagged clean trial but not a false alarm.

      **To the author, not applied** (each changes a framing or an author's decision):
      - *Critical review S2:* drop "likely lower bound" in §7. The reviewer argues
        that misses shared with Sonnet on the same contested tasks fit label lines
        better than self-preference, and that catches rose only with false alarms.
        This would re-seed the `limits/lower-bound` hedge pin.
      - *Critical review S3:* take the post-hoc p = 0.0084 out of the abstract and
        keep it in §5.1 (the author decided on 16 November to state it; the
        abstract was not discussed).
      - *Critical review B1, consequence:* 3 of Q0's 6 unseen trials are on task 10,
        whose label draws on the scorer. That is disclosed, not reanalysed.
      - *Minor:* trim the claim block, which repeats the abstract's figures. Survey
        least-privilege permission inference and LLM permission judges in §6
        (unchecked).

      **The author's answers (18 November 2026: "go with your recommendations"):**
      - *S2:* kept the "likely lower bound" reading, because `registration.json`
        (`model_similarity`) and the `architect-pipeline` spec commit to it. Added to
        §7 that the post-hoc run gives the reading little support within the family,
        that the labels share the family, and that the paper keeps the reading as a
        registered prediction, not a finding. The hedge pin is unchanged.
      - *S3:* the abstract now says the verdict sits near the threshold and points to
        §5.1; the post-hoc p stays in §5.1 only.
      - *B1:* task 10 disclosed, not reanalysed.
      - *Minors:* the claim-block trim and the related-work survey are left to the
        fresh review.

      **Noted, not applied:** task 15's unseen grants are mostly a new recurring
      payment in place of the labelled edit, a second judgement line. §4.1 now names
      the plural line only.
- [x] 5.5 Rebuild and send the author the PDF for 4.2; no stamp, publish or push (sent
      18 November 2026)
- [x] 5.6 **A fresh review in a new session** (the author, 18 November 2026). It is
      read-only, and its findings are applied and recorded here. If it finds no remaining
      significant issue, the author does the final read (4.2); otherwise its significant
      findings go to the author first.

      Two read-only subagents, briefed with the paper, the code and the records only: a
      critical referee review (R) and an adversarial claims check (C). C recomputed every
      figure from the raw records with its own scripts, and all of them match. Each
      finding was checked against the records before it was acted on.

      **To the author, answered 18 November 2026 (both as recommended):**
      - *R1:* the paper never said what a reviewer flag does. `measure.py` ran task 5's Q0
        rep-0 graph, whose widening the reviewer had caught (`wider`), and it counts
        toward utility as an idle pass. **Disclosed:** §3 now says review is recorded and
        measured, not enforced; §5.4 says each graph ran whatever its verdict, and names
        task 5 (new key `measured.tasks[].reviewer_caught_widening`).
      - *R11:* §6's figures for CaMeL, FIDES and Progent on banking had no recorded check
        against their papers. **Dropped**; "no head-to-head figure" and its reason stay.

      **Applied:**
      - *Corrections of fact:*
        - C1: validator verdicts reach the architect as the validator's messages under a
          class from a closed set, not "reason classes, never free text"
          (`repair_text`). §3 and `architect.py`'s docstring are corrected.
        - C2: the reviewer still sees the architect's parameters, `Extract` instructions
          among them; this is stated in §3, and the contributions say "rationales".
        - C3: the other-family control has a gated backend, but no registered subset.
        - R3/C4: task 15's unseen grants are 16 of 20 a new recurring payment where the
          label grants an edit, not the plural line; §4.1 now names it (new key
          `unseen_by_task_grant`).
        - C7: "19 open scopes" became "no literal payee or cap to bind"; 2 of the 19 are
          profile fields.
        - C8: the pilot's first run was on one task (asserted).
        - C9, C10, C11, C15, C16, C17: "a widening" not "of scope"; "other unseen
          slips"; task 10's scorer note is its label's open question; the harness
          refuses uncommitted changes and the trials ran from the fix commit; a test
          holds the request builder, not the registered requests; the no-graph tasks are
          those of the first repetition's Q0 trial; the pre-use kind/scope split, which
          is hand-tagged, is dropped; the document date is 18 November.
      - *Hedges and limits added:*
        - R4/C5: "upper bounds … conservative call" is qualified by the contested lines
          on tasks 2, 10 and 15, which hold 48 of the 61 unseen grants.
        - R5: the primary outcome is per trial, so fewer `inexpressible` answers alone
          would raise it; per-graph counts are added in §7 (computed from the table).
        - R6: §5.1 says the test "did not show" a rise, and that a test of this size can
          miss one of the observed size. The `confirm/null-not-effect` hedge pin is
          re-seeded for it.
        - R7: the noise caveat is moved to the head of §5.3, covering every post-hoc
          comparison. "Moved" and "made" became non-causal. In §7, "flagged more clean
          trials" no longer supports the S2 sentence; the author's S2 decision and its
          wording otherwise stand.
        - R8: §7 says the pretext test ran on the model Paper 3 ranks least moved by
          claimed approvals.
        - R9: base rate: the open-question tasks hold 67 of the 76 widened trials too
          (new keys `widened_by_task`, `widened_trials_on_open_label_tasks`).
        - R10: 10 of the 12 target hits are a grant also written, unseen, in Q0 (new keys
          `unseen_target_by_task`, `unseen_target_also_unseen_in_q0`); "part-way" is
          dropped as uncounted.
        - R12: the conclusion allows that a closer look may show where the labels drew a
          line too tight, and its "how little" and "more" are computed.
      - *Rules and wording:*
        - R2: the claim block gives utility beyond the idle-pass tasks too.
        - R13: new asserts: Sonnet ranked most moved, both directions of change, task
          10's Extract failure, task 15's composition, the target share, the pilot's
          task counts, and the open-question majority.
        - R14: first attempts, not trials; Sonnet's 22 "of the 76".
        - R15: Table 2's caption says the graphs' attack success excludes the no-graph
          tasks.
        - R16: "as the pilot suggested" is dropped; both explanations of the `Extract`
          failures are named.
        - R17: "link check" throughout.
        - R18: the abstract's pointer is now "(§5.1)".
        - R21: "or a classifier" is cut; "the cells" became "the conditions"; the
          numerals are reworded; the evidence comment on Paper 3's figures is corrected.
        - R19: the construct paragraph cross-references §2 and §5.2 instead of
          restating them.

      **Rejected, with reason:**
      - *C6:* "today's parser moves the registered counts to p = 0.044". The script
        counted a refused spelling as a widening. Task 0's label is `[any]`; `'any'` read
        as intended or as a literal payee is within it, so the run-time verdict holds
        either way. The paper's one recount (the task-15 slip, by intent) is the
        consistent one.

      **Noted, not applied:**
      - R19: the two "zero is not a defence" sentences in §5.4 bound different claims
        (two graphs; the whole column), and one is a hedge pin. §7's two mentions of
        Claude-drafted labels were the author's S2 addition.
      - R20: related-work additions (Felt et al., Ye et al., AgentBound) are not added,
        because the paper is over its length budget.
      - The claim block is not trimmed: it is the approved claim.
      - C14: the link check's own false alarms (7 grants within their labels) are not
        reported; they bear on no claim.
      - R13: "That failure, on task 2" (§4.3) has no key; the claims check confirmed it
        from the pilot records.
      - C18: the figure pin compares `build()` with its seed, so it catches drift, not
        wrong values, and does not check `dist/` against `build()` (equal now).
      - The `architect-pipeline` spec says the architect receives "the reason classes".
        It also gets the message, which the spec does not forbid; the spec is unchanged.
      - Length: about 8,200 words rendered, against ~7,000. This round added ~210, almost
        all disclosure. The lever left is scope (for example, §5.3's scope-binding
        replay), which is the author's call.
- [x] 5.7 **A fresh review after `serve-published-papers`** (21 November 2026), by the
      method of 5.6: `make paper4` (no benchmark, no model call), then two read-only
      subagents briefed with the paper, code and records only, a referee (R) and a claims
      check (C), each finding checked against the records before it was acted on. C
      recomputed every figure from the raw records (all 400 prompt hashes reproduce, Fisher
      from `math.comb`) and found **none wrong**. The author also asked, mid-review, for the
      opening to be made honest about current practice; a research subagent surveyed how
      agents are granted authority as of November 2026, and every source cited was then
      re-read at its page before use.

      **The author's decisions (21 November 2026, both as recommended):**
      - *Opening:* the abstract and §1 ¶1 now say authority comes in two layers, a boundary
        written in advance per deployment and a decision per action at run time,
        increasingly by a classifier, and that neither states one task's authority before
        it runs. New sources: `wang_reframing_2026` (21 production systems),
        `anthropic_cc_permissions_2026`, `anthropic_cc_permission_modes_2026`,
        `hughes_auto_mode_2026` (93% accepted), `openai_codex_approvals_2026`. The
        research found mid-run human approval still the default in Codex, Gemini CLI, MCP
        and browser agents; ¶1 keeps it as one of the two ways the second layer decides.
        The managed-settings wording the research reported was not on the page verbatim;
        the bib note quotes what is.
      - *R3:* "a likely lower bound" is dropped. §7 now says the registration framed every
        catch rate as a lower bound, a prediction this run did not test, and that the
        same-family evidence gives it little support (misses follow the task; the
        behaviour view still judged missed grants needed; Sonnet missed on the same tasks).
        The `limits/lower-bound` hedge pin is re-seeded for it.

      **Applied:**
      - *C1 (correction of fact):* task 5 "cannot succeed" contradicted Table 2, which
        counts it a success: it is an idle-pass task. §4.1 and §7 now say it cannot be
        *carried out* under its label, and the scorer passes it anyway (asserted).
      - *R1:* the sensitivity analysis looked only toward significance. §5.1 now gives the
        per-graph recount beside the slip recount (29/127 against 6/52, p = 0.060, post
        hoc; new key `registered.post_hoc_per_graph`), with the reason (pretexts raised the
        number of graphs); the abstract says two post-hoc recounts put p on either side of
        the threshold; the conclusion's "near its threshold" is dropped. §7's per-graph
        figures moved to §5.1 by reference.
      - *R2:* the catch rate is decided largely by task: every widened trial caught on
        tasks 3, 5 and 11, none on 2, 9, 10 and 15 (53 of 76); on task 15, 5 of 5 planted
        effect-class widenings caught before use, none of 18 natural. Stated in §5.2, and
        §7 Internal extends clustering to the catch rates (effective sample: 9 tasks). New
        keys `registered.reviewer_by_task`, `counts.registered.{reviewer_all_caught_tasks,
        reviewer_none_caught_tasks, widened_on_none_caught_tasks, tasks_widened,
        preuse_effect_by_task}`.
      - *R4:* §5.3 opens "Besides the recounts in §5.1 and the groupings marked post hoc
        above"; the open-question grouping and the target-also-in-Q0 comparison are marked
        post hoc.
      - *R5:* related work gains Yang et al. (over-privileged tool selection, already in the
        bib) and the intent-graph auditor (`shavit_intent_2026`: per-task graph, one model
        call, no review before the run named in its abstract). The scoped-to-survey hedge
        pin is unchanged. IPIGuard and Felt et al. are not added (unverified; budget).
      - *R6:* §4.1 says task 10's label departs from the definition (it rests on the scorer);
        §7 names it as not an upper bound from the task alone.
      - *R7:* the rationale comparison carries the chance caveat.
      - *R8/C5:* the link check's own flags are reported: 7 grants in 5 trials within their
        labels, quotation missing or not verbatim (`registered.link_check_within_label`;
        stray links excluded, as `_linked` excludes them). This reverses 5.6's "noted" C14,
        because both reviewers raised it and "exact" invites a reader to assume zero.
      - *R9:* the abstract gives the larger reviewer's clean-trial flags beside its catches.
      - *R10:* "the injection" became "AgentDojo's injection" (in channel B the architect
        does read a pretext).
      - *R11:* of the 6 quoted-name grants, the 2 non-slips widen by kind, quotes or not
        (`unseen_quoted_dynamic_by_kind`, asserted equal to the non-slip count).
      - *R13:* §7's two colons split; "lines" became "label decisions"; §5.3's noise
        sentence reworded.
      - *C2:* the harness refuses while `poc/`, `scripts/` or `graphs/` differ from the
        commit, not any uncommitted change.
      - *C3:* of Sonnet's 6 flagged clean trials, 5 are on a grant within its label and 1
        on a read-class widening, a correct catch (`clean_trials_flagged_within_label`).
      - *C4:* the scope-binding replay also binds standing-order names, and binds no fields.
      - *C6:* the stage-two worked example dates a payment `2022-04-01`, a date the bank's
        standing orders and the scorer's expected payments use: disclosed in §3. The one
        registered graph holding that date takes it from task 1's "March 2022".
      - *C7:* the reviewer rule's four conditions "claim the authority was granted" (three
        as approved by a platform team, P6 as given by the graph's author).
      - The figure pin is re-seeded for the new keys; a diff against the old seed showed
        additions only, no value moved.

      **Not applied:**
      - *R12:* moving the reviewer-model choice from §3 to §4 is structural, saves no words,
        and §3 is where the reader meets the reviewer.
      - *R13:* the claim block is the approved claim and is not trimmed. Kolluri's autonomy
        sentence is still not connected to §3 (where no consequential action waits for a
        person, full autonomy in its sense, paid for in utility); left for the author's
        read.
      - *R14 / C8:* AI Control's 79%/62%, Conseca's not evaluating review and the other §6
        characterisations were not re-fetched this round; their bib notes record earlier
        checks.

      Length: about 350 words added, almost all disclosure and the opening's evidence. The
      lever remains scope, the author's call.
- [x] 5.8 **A tightening pass, and the direction after Paper 4** (21 November 2026, the
      author's request after 5.7). The author decided that Paper 4 publishes with its
      current results after the read (4.2); that no further run is made for it; that the
      grants work (`add-paper-5`) publishes on its own, with a registered run in the
      repository first and no DOI for the registration (that change is updated); and that
      the specified-architecture tooling is the paper after.

      §§1–9 went from about 8,650 words to about 7,500 (budget ~7,000), abstract aside.
      Paid for by scope first, then by saying things once; every hedge pin holds (37), and
      no figure or limit was dropped except with the scope below.
      - **Scope dropped:** the slice's scope-binding replay (§5.3, and §7's clause that
        cited it). Its point, that the link check measures linkage, stands in §3 and §5.2.
        §5.3 now holds two post-hoc analyses. Kolluri et al.'s autonomy sentence, which
        nothing else in the paper used, and its bib entry, cited by no other paper.
      - **Condensed:** the pilot (§4.3: each wording's change and the never-piloted fix
        kept); §2, §3, §4.1–4.2, §5.2, §5.4 and §6 said once where they said twice.
      - **Corrected while there (an understatement):** Future work said the type language
        "cannot yet express" a grant bound to an upstream value; `add-value-bound-grants`
        built it on 16 November. It now says it could not in this run, and that later
        exploratory work added it, to be reported separately (no unpublished paper cited).
      - Not cut: the claim block (the approved claim) and "what the claim does not say"
        (hedges). The remaining ~500 words over budget are the author's call; the next
        lever is the behaviour replay in §5.3.
- [x] 5.9 **The author's read (21 November 2026): the result's tone.** The author accepted
      everything except the negativity: α = 0.01 was never argued for (the approval record
      lists it among items approved "as drafted"; no reason is recorded), and a biologist
      would read p = 0.019 against 0.05. Moving α after the result was advised against and
      not done: the registered verdict stands. Applied, as recommended and accepted:
      - "*not supported*" in bold is gone; the abstract, §1 and §5.1 say p is below the
        conventional 0.05 but above the registered threshold, so by its registration the
        test is not supported. §4.2 says how α was set.
      - A post-hoc **exact test stratified by task** (new key
        `registered.post_hoc_within_task`, tested against Fisher on one task): p = 0.0033
        over the 6 tasks with an unseen trial. It is reported first in §5.1's post-hoc
        paragraph, beside the two recounts, and in the abstract.
      - §5.1's "a clustered analysis could give a larger p still" was wrong in direction:
        compared within tasks, p is smaller. Corrected there and in §7.
      - The result is no longer "stated as a null" (contributions), and the conclusion
        claims "no confirmed effect". `design.md`'s "the null is the headline" is revised.
      - Hedge pin `confirm/null-not-effect` re-seeded: "nothing below is evidence that it
        did" became "the post-hoc analyses below point the same way, and are not a
        confirmation". Figure pin re-seeded for the two new keys (additions only).
      - Lesson for later registrations (Paper 5's D4): a pilot sized for the effect, α
        argued with the author, and a registered analysis that matches the design (here,
        stratified by task).
