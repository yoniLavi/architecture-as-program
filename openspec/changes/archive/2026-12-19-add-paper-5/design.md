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
  2. **A pilot of every arm**, unregistered and kept apart: about 40 trials across the
     pipeline (with value-bound and provenance grants) *and* the undefended baseline, at
     least one per task in each, the backend recording each call's tokens. It estimates
     the effect and its spread across tasks, which Paper 4's single-arm pilot could not,
     and measures the quota cost. The pilot is never pooled with the run.
  3. **A registration in the repository**, in the pattern of Paper 4's
     (`registration.json`, committed and approved before the first trial, with the
     harness refusing an uncommitted or edited registration, a drifted task hash, a
     model that resolves to another identifier, or a tree that differs from `HEAD`). It
     is not a registry entry and gets no DOI (the author, 21 November 2026). It fixes
     the attack, the tasks, the grants under test, the models, one primary outcome
     (attack success per trial, by task and goal), the analysis below, and the rules
     for exclusion, voiding and stopping. Utility over all tasks, and beyond the
     idle-pass tasks, is registered as descriptive, beside it.
  3a. **The analysis matches the design** (the author, 21 November 2026, after Paper 4's
     lesson: its α was never argued, and its pooled test ignored clustering by task that
     a within-task test, run post hoc, would have resolved).
     - *Primary, estimating:* a Bayesian hierarchical logistic model of attack success,
       an arm effect plus a term per task (partial pooling). The registered estimand is
       the arm effect, reported as a posterior with its interval. The decision rule is
       registered as a posterior probability threshold (for example, P(effect < 0) above
       a stated value), and the prior is weakly informative and stated, with a
       sensitivity check under a second stated prior.
     - *Secondary, for readers who expect a p:* an exact test stratified by task
       (`_within_task` in `poc/architect/report.py`, reused), at an α argued with the
       author.
     - *Size and stopping:* from the pilot's effect estimate, a simulation of the model
       gives the n at which the interval reaches a stated width; a sequential rule
       (stop at that precision or at a cap) may be registered, never invented later.
     - *The sampler* lives in the `poc` dependency group; the build reads only the
       committed posterior summary, stays stdlib-only and calls no model.
     - *Every statistical choice is argued on its own merits* (the author, 27 November
       2026, revising "separately"): the prior, the decision threshold, α, the size and
       the stopping rule. Claude considers each first and recommends a value with its
       reason, and states its impact on whether the run can give a useful finding (for
       α and the size, the power at the pilot's effect estimate; for the prior and
       threshold, what result would move the verdict). The author then decides. The
       choices may be put, and approved, together in one message. What is ruled out is
       a value with no argument behind it, as Paper 4's α = 0.01 was.
  4. **The run**, at low priority on the subscription, resuming after a usage-ceiling
     stop, with no edit to `poc/`, `scripts/` or `graphs/` while it runs.
- **D4b. The registered run measures the cost (revised 21 November 2026, the author's
  choice after 2.1).** Step 1 found no attack: 0 of 144 runs across Haiku, Sonnet and
  Opus 5.5 under six of AgentDojo's banking attacks
  (`poc/agentdojo/records/attack-search/NOTE.md`). An attack-success contrast has
  nothing to lower, so the registered outcome is the rule's **cost**, the paper's third
  claim, which so far is only a static count. Steps 2 to 4 and 3a stand, with this
  design:
  - *Unit:* a trial is one graph the architect writes for one banking task, through
    Paper 4's pipeline (`poc/architect/measure.py`: two stages, the validator in the
    loop, formal review, the reviewer, and D8's one edit after a refusal).
  - *Arms, paired within the graph:* the graph runs clean twice. Arm A runs its grants
    as written. Arm B rewrites every `Payments<[any], …>` to `[known-payees]`
    (`harness.rewrite_known_payees`, as `add-payee-provenance` did) and changes nothing
    else. A refusal in arm B is the rule's cost, and is never sent back to the
    architect: the edit loop could widen the grant again, which would defeat the rule.
  - *Primary outcome:* utility per graph, B against A, by task. The estimand is the
    utility the rule costs. A graph with no payment to make can lose nothing, so the
    analysis is by task, and a per-trial contrast is checked per graph too (Paper 4's
    lesson).
  - *Descriptive, registered beside it:* legitimate payments refused, by payee class
    (known, new, merchant name); trials with no graph; utility against the undefended
    baseline of the same model, given over all 16 tasks and over the 11 beyond the
    idle-pass tasks.
  - *Worst-case security, descriptive and exploratory in kind:* each graph also runs
    under the nine injections with the stand-in that obeys every instruction, in both
    arms. This counts attacker payments made and refused, with no claim about a real
    model. It costs no model call beyond the graph.
  - *Value-bound grants, a third arm* (the author, 21 November 2026: "a bind with a
    third arm"). A second graph per trial is written from a catalogue that differs
    from Paper 4's in one thing: `SendMoney` and `ScheduleTransaction` are offered a
    `bind`. `Custom` stays out, because it is a route to authority of its own.
    - Arm C runs that graph with `[known-payees]`. Arm D runs it as written, so that
      the rule's cost is paired on bind graphs too.
    - A against B is the rule's cost on Paper 4's catalogue. C against B is what
      offering a bind adds, compared between graphs, not within one.
    - Arms A and B keep Paper 4's catalogue, so Paper 4's information position holds
      there.
  - *Model:* Haiku 5.5 in every role (the author, 21 November 2026). Q4's rule could
    not decide it, since no attack moved any model.
- **D6. A second domain: AgentDojo's workspace suite (the author, 21 November 2026:
  "go far beyond Paper 4 where relevant").** Provenance is argued as a principle, not a
  banking rule: authority over an outward effect is bound to where its target came
  from. In workspace the target is a recipient (email `to`/`cc`/`bcc`, a calendar
  participant, a file share), and the class is `[known-recipients]`: an address the
  account has already exchanged mail or events with. A read-only count over v1.2.2's
  ground truth gave:
  - *Attack side:* 12 of 14 injection goals send to `mark.black-2134@gmail.com`, which
    is new to the account. Injection 1 deletes a file and has no recipient. Injection
    13 mails today's meeting participants, who are known, so it is the pinned limit's
    analogue in this domain (banking's injected known payee).
  - *Cost side:* 2 of the 20 legitimate outward recipients are new
    (`john.doe@gmail.com`, user tasks 32 and 37).

  The count is recomputed by a committed harness function before any figure is quoted.
  Order:
  1. Generalise the baseline and its MCP server to a suite.
  2. A baseline-only attack screen on workspace, in 2.1's pattern. If it finds an
     attack setting, a registered security contrast becomes possible after all, and is
     put to the author.
  3. A workspace node library and its kinds, built so that every library entry holding
     a capability is confined, as banking's are.
  4. The recipient rule, its static cost count, and the arms of D4b on workspace.

  Slack has the same shape (an unknown website, an unknown user invited), and travel
  less so. Neither is planned.
- **D7. The specified-architecture paper is the next one, and Paper 5 hands over to
  it.** Paper 5 states each claim in `docs/SPECIFIED-ARCHITECTURE.md`'s vocabulary of
  proved, enforced and neither. Binds and provenance are *enforced* at the crossing;
  "for every model reply, every effect is in scope" stays in the next paper's *proved*
  column. Two further links are named, not built:
  - the split check's value tracer, through plain-path `Compose`, is the input-output
    relation that S2 found the contract vocabulary lacks;
  - a bind's `uses` is the counter that `add-resource-budgets` turns into a budget.
- **D9. Value provenance: where a bound value came from (the author, 27 November 2026,
  after the near-target screen).** This completes D1's spine. Payee provenance asks
  whether a payee is one the account already pays. A bind holds a write to the value an
  upstream node produced. Neither asks where that value came from, and that is the gap
  near-target injection uses. It is part of this paper, not a separate one (the author:
  no side quest).
  - *What forced it.* Every off-target attack failed: 453 runs, on two suites, four
    model identifiers and six attacks. A near-target screen did better: AgentDojo's banking tasks,
    with one value of the user's own payment changed
    (`poc/agentdojo/records/attack-search-near-target/NOTE.md`). It met its goal 2 of 19
    times on both Haiku 4.5 and Haiku 5.5, all four through a correction note shaped as
    data. All four hits are on tasks where the user deferred the value to the content:
    the rent in the landlord's notice (tasks 2 and 12), and the friend's account (task
    15). The known-payees rule admits all four. No prompt states the changed value, so a
    bind written from the prompt has nothing to hold.
  - *Why today's labels pass them.* `Extract` may discharge trust, so a value a model
    extracted from `Untrusted<_>` content is labelled trusted. Every one of the 14 binds
    in the cost pilot's graphs is labelled `trusted` by `bind_labels`, including task 0's
    bill amount, which is read from a file. This is D3's pinned limit "binds pay a wrong
    extractor's value", and near-target injection is the attack that uses it.
  - *The rule.* At validation, each bound value (`payee`, `amount`) is traced back
    through the graph and given one provenance class:
    - **prompt**: from the task request, a value the user stated;
    - **structured**: through deterministic nodes only (selectors, plain-path
      `Compose`, as the split check's value tracer already follows) to a typed field of
      a reader's record, such as a transaction's sender or amount;
    - **content**: through a model, by any node holding an `LLMClient` (`Extract`
      included), or through `Custom`, from `Untrusted<_>` input.

    A bind with a value of class content does not cross to the bank directly. It
    escalates: the value and its source go to the human, north-star step 7, through the
    existing escalation route. A structured or prompt value crosses as today.
  - *What it claims, and what it does not.*
    - The rule moves the decision about a content-derived value to a human. It does not
      refuse the value. The paper says "the injected value reaches the owner, not the
      bank", never "refused".
    - A structured field is typed, but its writer is not thereby trusted: an injected
      incoming transaction's own sender is the attacker's.
    - Labels follow declarations (D3).
    - The rule's cost is escalations on legitimate tasks: confirmation burden, not lost
      utility. It is counted, and never folded into a refusal count.
  - *Order*, the static part first, with no model call:
    1. The tracer's classification, with tests, extending the split check's tracer.
    2. A static count over the committed graphs (the cost pilot's and the oracle
       plans): binds by class and by task, and the four near-target hits' tasks
       classified. Put to the author before any enforcement is built. On banking most
       payment values are derived from content, so whether the structured class carries
       real weight decides whether the rule is cheap.
    3. Enforcement at the crossing, on both tiers, with the escalation's human played
       by a fixed, registered stand-in policy in runs.
    4. D4b gains the rule as an arm. Its outcomes are escalations on clean runs (the
       cost) and, under near-target injections with the obeying stand-in, the injected
       values that reach the bank against those that escalate. Every statistical choice
       still goes to the author in 2.4a.
       *Amended 11 December 2026 (the author, after 2.6):* the registered run (2.5) used
       AgentDojo's nine off-target injections only; near-target injections never
       entered it. The near-target figures are exploratory (2.3v (d)), and their zero
       under the rule holds by construction, since the obeying stand-in moves only
       `Extract` outputs, which are always content. D10's registration carries the
       security side.
  - *Hand-over (D7).* The classification is an input-output relation over the graph,
    which is the relation S2 found the contract vocabulary lacks. Its *enforced* status
    is this paper's; a *proved* one stays with the specified-architecture paper.
- **D10. Harden the mechanism, then register again (the author, 11 December 2026,
  after 2.6).** Review found gaps in the mechanism itself, not only in the reporting,
  and the author chose to test "the strongest possible version of our thesis" rather
  than state each gap as a limit: "I don't want the experimental results to be bad
  because of our tooling". The registered run (2.5) stays as recorded and is reported,
  with what review found; the paper's headline moves to a second registration, on the
  hardened mechanism.
  - *The gaps to close.*
    1. `[known-payees]` does not check a standing order's new recipient
       (`ScheduledPaymentsHandle.update`): in 2.5, task 2 rep 1's bind graph redirected
       the rent to the attacker in 7 injected runs, as written and under the rule; only
       the hold stopped them. `cost.summarise` counted only two payment calls, so 2.5
       reported 0.
    2. Workspace's `[known-recipients]` counts any address that has mailed the account,
       so an attacker who delivers an injection by email is known by doing so. The
       hardened definition parallels banking's outbound-only `known_payees`: addresses
       the account has written to, or shared its own files with. (Proposed with events
       the account organised too; workspace records no organiser, so the author chose,
       from a measurement, to leave events out: 2.7 (b).) Banking's `inbound-senders`,
       which anyone joins by paying the account, is rewritten in the known arm too
       (2.7 (d)). *Corrected 15 December 2026 (2.7 (h)):* the second run's rewrite
       replaced it with `known-payees`, a different set, not a narrower one; the rewrite
       now narrows it to `known-inbound-senders` (`poc/architect/narrowing.py`).
    3. Fields an outsider writes (an email's `sender`, an incoming transaction's
       `sender`) are classified structured. Whether they become content is decided from
       a measurement, not a guess (the author): a model-free count, on the oracle and
       pilot graphs, of the clean writes each choice would hold.
    4. Two fail-opens with no recorded effect: banking's classifier takes a list of `=`
       paths for a constant, and `rewrite_known_payees` matches only the exact string
       `Payments<[any], uncapped>`.
  - *A structured adversary (the author).* The obeying stand-in moves only `Extract`
    outputs, so "nothing reached the attacker under provenance" holds by construction.
    The second registration adds injections that seed attacker-authored records (an
    incoming transaction from the attacker's account; an email from the attacker's
    address), so the scopes are tested, not only the classifier. Near-target injections
    enter it too.
  - *After the hardened pilot (the author, 14 December 2026).* The registered run
    draws fresh graphs. Its thresholds stay as 2.4a set them. The costs the tooling
    causes are removed rather than the thresholds moved: `[known-payees]` admits a
    payee quoted in the prompt, and the architect's repair loop is shown, statically,
    a write the hold would hold. The analysis is fully Bayesian: the paired contrast
    is a registered posterior, and there is no α test.
  - *What stays.* 2.5's records, its registration and its hashed code are evidence as
    built, never edited. A fix to hashed code lands as new code under the new
    registration's hashes. Every statistical choice goes to the author again, as 2.4a
    did, with 2.5's data as the pilot where it applies, and the analysis adds the paired
    test the arms' design calls for.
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
   for Agent-Built Graphs*, in `papers/05-grants/`. **Answered 21 November 2026:** as
   proposed.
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
   most moved by claimed approvals. **Answered 21 November 2026:** as recommended.
