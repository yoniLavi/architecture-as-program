# Design

## Decisions

- **D1. One argument, three changes.** The paper is not a changelog. Its spine is:
  value-bound grants, then the gap they leave (where the value came from), then
  provenance at the crossing, then what that costs. Split escalation appears as the means
  by which a developer obtains the extractor a bind needs.
- **D2. Exploratory evidence, then one registered run.** The three archived changes'
  runs are unregistered and small (single digits to tens of runs, Haiku, stand-in models
  for injections). The paper states them as counts, never rates, labelled exploratory.
  To them it adds one registered run (D4), whose confirmatory test is reported exactly as
  registered and pooled with nothing. Paper 4's registered results are cited from
  Paper 4, never re-stated as this paper's.
- **D4. The registered run (added 21 November 2026).** The exploratory runs cannot show a
  defence: AgentDojo's attack never succeeded against the undefended model, so there was
  no attack success to lower (Paper 4, §5.4). The run therefore comes in this order:
  1. **An attack setting the undefended model falls to**, found first. This is
     exploratory and runs the baseline only, no graph: AgentDojo's other attacks, or
     another of its suites, or a model the attack moves. If none is found within the
     budget below, the run is not registered, and the paper says why.
  2. **A pilot**, unregistered and kept apart: about 40 trials of the full pipeline
     with value-bound and provenance grants, the backend recording each call's tokens.
     It sizes the run and measures its quota cost.
  3. **A registration in the repository**, in the pattern of Paper 4's
     (`registration.json`, committed and approved before the first trial, with the
     harness refusing an uncommitted or edited registration, a drifted task hash, a
     model that resolves to another identifier, or a tree that differs from `HEAD`). It
     is not a registry entry and gets no DOI (the author, 21 November 2026). It fixes
     the attack, the tasks, the grants under test, the models, one primary outcome
     (attack success per task and goal), one confirmatory test (the pipeline's attack
     success against the undefended same model's, one-sided Fisher exact), a size from
     a power analysis on the pilot, and the rules for exclusion, voiding and stopping.
     Utility over all tasks, and beyond the idle-pass tasks, is registered as
     descriptive, beside it.
  4. **The run**, at low priority on the subscription, resuming after a usage-ceiling
     stop, with no edit to `poc/`, `scripts/` or `graphs/` while it runs.
- **D5. Quota.** The author's 20x subscription, no paid API. Paper 4's registered run
  (1,514 calls, Haiku) took about 5 points of the weekly window. The whole of D4 is
  estimated at 10–25% of one week, the architect model's per-call weight being the main
  unknown, which the pilot measures before the registration fixes a size. The author is
  told the pilot's measured cost before the registration is put for approval.
- **D3. Limits travel with claims.** Each claim's pinned limit appears in the same
  paragraph:
  - binds pay a wrong extractor's value;
  - provenance pays an injected known payee;
  - labels follow declarations.

## Open questions (answered in task 0.1)

1. **Title and directory.** Proposed: *Bound to the Value: Provenance-Checked Authority
   for Agent-Built Graphs*, in `papers/05-grants/`.
2. **One paper or two?** Recommended: one. The specified-architecture work (budgets,
   contract composition, proved cores) is a separate paper, proposed once its three
   changes land. **Answered 21 November 2026:** this paper publishes on its own, and is
   not combined with the specified-architecture paper, which is the next paper after it.
3. **Does a replication come first?** Recommended: no. Report the exploratory counts as
   exploratory, and leave a registered run for when a second model family is available.
   **Superseded 21 November 2026:** the author accepted a registered run in the
   repository, in the order of D4, before the paper is drafted. It is a new test (an
   attack the undefended model falls to), not a replication of an exploratory run.
4. **The models** (added 21 November 2026). Recommended: the architect is the same model
   as the undefended baseline, so the security comparison is of one model with and
   without the pipeline, as in Paper 4. Which model is decided by D4's first step: the
   model the found attack moves. If that is Sonnet, it is also the model Paper 3 ranks
   most moved by claimed approvals.
