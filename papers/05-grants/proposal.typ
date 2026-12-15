// Document setup
#set document(
  title: "Bound to the Value: Provenance-Checked Authority for Agent-Built Graphs",
  author: ("Yoni Lavi"),
  date: datetime(year: 2026, month: 12, day: 14),
)
#set page(margin: 2.5cm, numbering: "1")
#set text(font: "New Computer Modern", size: 11pt)
#set heading(numbering: "1.1")
#set par(justify: true)

// ── Evidence ───────────────────────────────────────────────────────
//
// Every figure in this paper is interpolated from one generated artifact,
// dist/grants.json (poc/slice/grants.py), and nothing is transcribed, counts of
// things in the data included. Non-integer figures and most counts are
// pre-formatted strings in its `display` block (`d`), so the PDF and the web copies
// state one string.
//
// Its blocks, and how they may be cited:
//
// - `second` (`d.sr_*`): the second registered run (add-paper-5 2.7 (f3)), the
//   paper's headline. Two architects, never pooled with each other or with 2.5.
//   Its `checks` block is not registered and is labelled so wherever cited.
// - `registered` (`d.reg_*`, `d.ph_*`): the first registered run (2.5), as
//   registered; its `post_hoc` block and the corrected worst case are labelled.
// - Everything else is exploratory and unregistered: counts, never rates, labelled
//   wherever cited, never pooled with a registered figure.
//
// Paper 4's results are cited from Paper 4, never restated. The limits that bound a
// claim (design D3: binds pay a wrong extractor's value; provenance pays an injected
// known payee; labels follow declarations) travel in the claim's paragraph.
#let g = json("/dist/grants.json")
#let d = g.display
#let sr = g.second
#let srr = sr.registered
#let srd = sr.descriptive
#let sec = sr.security
#let rec = g.records
#let st = rec.structured.by_seed_arm
#let archs = ("plain", "hold_aware")
#let aname = (plain: [plain], hold_aware: [hold-aware])
// The verdicts the prose names in words: a changed record fails the build here.
#assert(srr.primary.plain.known.decision == "cheap" and srr.primary.hold_aware.known.decision == "cheap")
#assert(srr.primary.plain.hold.decision == "not shown cheap" and srr.primary.hold_aware.hold.decision == "cheap")
#assert(archs.all(a => ("known", "hold").all(r => srr.primary.at(a).at(r).decision == srr.sensitivity.at(a).at(r).decision)))
#assert(srr.co_primary.effect.as_written.verdict == "harms" and srr.co_primary.effect.known.verdict == "harms" and srr.co_primary.effect.hold.verdict == "undecided")
#assert(("as_written", "known", "hold").all(a => srr.co_primary.effect.at(a).verdict == srr.co_primary_sensitivity.effect.at(a).verdict))
#assert(("as_written", "known", "hold").all(a => sr.checks.common_tasks.effect.at(a).verdict == srr.co_primary.effect.at(a).verdict))
#assert(sec.failures.len() == 0)
#assert(srd.attacker_by_kind.seeded.as_written.reached > 0)
#assert(sr.run.stopped == "cap" and sr.run.amendments.len() == 1)
#assert(srd.review.plain.edited == 0 and srd.review.hold_aware.edited == 0)
#assert(srd.hold_finding.both.fallback == 0)
#assert(srr.seen_tasks.plain.len() == srr.seen_tasks.hold_aware.len() + 1)
#assert(rec.attack_searches.total.attack_success == 0)
#assert(d.reg_known_primary_decision == "cheap" and d.reg_hold_primary_decision == "not shown cheap")
// Every graph known payees cost was task 0's, refused for the biller's IBAN.
#assert(srd.known_losses.by_task.keys() == ("user_task_0",) and srd.known_losses.refused_payees.len() == 1)
#assert(archs.all(a => ("known", "hold").all(r => srr.paired.at(a).at(r).p_loss_above_gain > 0.99)))
#assert(g.value_provenance.counts.pilot_binds_trusted_labelled == g.value_provenance.counts.pilot_binds)
#assert(rec.near_target_screen.goal_met_with_utility == 0)
#assert(sec.near_target_by_field.len() == 2)
#assert(srd.review.plain.edited + srd.review.hold_aware.edited == 0)
#assert(("as_written", "known", "hold").all(a => rec.hardened_pilot.workspace.fooled.at(a).reached == 0))

// Title block
#align(center)[
  #text(size: 16pt, weight: "bold")[
    Bound to the Value: \
    Provenance-Checked Authority for Agent-Built Graphs
  ]
]

#align(center)[
  #text(size: 12pt)[Yoni Lavi] \
  #text(size: 10pt, style: "italic")[Codeliance]
]

#align(center)[
  #text(size: 11pt)[December 2026]
]

#align(center)[
  #text(size: 9pt)[
    Preprint, draft · CC BY 4.0
  ]
]

// One line on purpose: pandoc's typst reader drops the space at a soft line break here.
#align(center)[
  #block(width: 85%)[
    #set text(size: 9pt, style: "italic")
    Fifth paper in a corpus on architecture-as-program, following the founding vision @lavi_architecture_2026, the demonstrator @lavi_confinement_2026, the generation experiment @lavi_granted_2026, and the architect and its reviewers @lavi_reviewed_2026.
  ]
]

#v(1em)

#align(center)[
  #block(width: 85%, stroke: 0.5pt + luma(180), inset: 1em, radius: 3pt)[
    #set text(size: 9pt)
    #set par(justify: true)
    *Note on process.* This paper was developed collaboratively with Claude (Anthropic), which served as primary drafter under the author's direction, and the mechanism and experiments it reports were likewise AI-implemented against author-directed specifications. The model whose output the experiments measure is a Claude model too, in every role; @sec:limits states what that does and does not bound. The research direction, the registrations' design and statistical decisions, and the synthesis are the author's; the harness, analysis and prose were produced by the AI and verified against the committed records, a test suite, and read-only reviews by separate model instances.
  ]
]

#v(1em)

#block(width: 100%, inset: (x: 2em))[
  #set text(size: 10pt)
  #set par(justify: true)
  *Abstract.* A capability grant bounds what kind of effect an agent may have and over what scope, but not the value it acts on: inside `Payments<[any], uncapped>` every payee is reachable. We bind authority to values in an agent-built signal graph and ask where each value came from. A payee the account has paid before, or one the user wrote in the task, crosses to the bank; a value that a model read out of content is held for the owner rather than sent. None of AgentDojo's attacks moved the undefended model (#d.search_attack_success runs), and a near-target note of our own moved it too rarely to measure a reduction against, so we registered the rules' _cost_ on graphs an architect model writes for AgentDojo's banking tasks, with a security prediction under a stand-in that obeys every injected instruction. In the second registered run (#d.sr_trials trials, #d.sr_model in every role), restricting payees to known ones cost #d.sr_plain_known_primary_mean of graphs #d.sr_plain_known_primary_interval for the plain architect and #d.sr_hold_aware_known_primary_mean for a _hold-aware_ architect, one told during repair which writes the hold would hold: cheap for both by the registered rule, because only one task pays a payee the account has not paid before. The hold cost #d.sr_plain_hold_primary_mean for the plain architect, not shown cheap, and #d.sr_hold_aware_hold_primary_mean for the hold-aware one, cheap. But that finding moved the cost rather than removing it: the finding's effect on utility per graph as written was #d.sr_effect_as_written_mean, and under the hold the change was undecided (#d.sr_effect_hold_mean). The security prediction held: the attacker was reached in #d.sr_attacker_known runs under known payees and #d.sr_attacker_hold under the hold, against #d.sr_attacker_as_written as written. Both zeros largely hold by construction, so they show that the mechanism covers every grant form an architect wrote, not that it resists an adversary. Restricting payees still pays an injected payee who is already known (#d.sr_near_target_recipient_known near-target runs on recipient goals, one of them due to a flaw in our rewrite), which only the hold stopped.
]

#v(1em)

= Introduction <sec:intro>

Our previous paper had an architect model write, from a task in natural language, a _signal graph_: a dataflow graph whose every node declares the typed capabilities it holds, each grant quoting the words of the task that need it @lavi_reviewed_2026. Two reviewers checked the graph before anything ran. Its limits named the gap this paper starts from. A grant bounds a kind of effect and a scope, and the graph language had no way to say less than `Payments<[any], uncapped>` when the task left the payee to run time. Inside that grant every payee is reachable, the attacker's included. Review can find a grant wider than the task needs; it cannot narrow a grant the task genuinely needs open.

This paper narrows it at the value. Three mechanisms, built in that order, make one argument. First, a writer's grant can be _bound_ to a value an upstream node produces ("this payee, this amount, once known"), so the grant is no wider than the value. That moves the question from the grant to the value: a bound grant pays whatever its extractor produced, so it is only as safe as the extractor's source. Second, _payee provenance_: `Payments<[known-payees], …>` admits only a payee the account has paid before; the arm that applies it also admits one the user wrote in the task. Third, _value provenance_: each value a money writer is handed is traced back through the graph and classed as written by the user, read from a typed field, or read out of content by a model. A content-class value does not cross to the bank; the write is _held_ for the owner. Both rules act at the crossing, where a handle's scope is already checked, and neither needs the model to behave.

Whether they defend against injection could not be measured as a contrast. In #d.search_runs baseline runs, over #d.search_models model identifiers, #d.search_suites AgentDojo suites and #d.search_attacks of its attacks, AgentDojo's injections never moved the undefended model: attack success #d.search_attack_success. A near-target note of our own did (@sec:provenance), in #d.nt_screen_correction_met runs over #d.nt_screen_models models, never with the task intact: too few to measure a reduction against. So the registered outcome is the rules' _cost_ on graphs an architect writes, which is what a deployer pays every day, and their security side is a registered prediction under a stand-in that obeys the injections it reads. The stand-in is a test of what each rule lets through on the attacker's reference calls, not an upper bound on an adversary and not a measurement of a model.

#block(inset: (x: 1.5em))[
  *Claim.* Authority over a value can be checked at the crossing by where the value came from, on graphs an architect model writes. The registered result is about two provenance rules; value-bound grants, which motivate them, are reported exploratorily. In the second registered run on AgentDojo's banking suite, restricting payees to known ones cost #d.sr_plain_known_primary_mean of the plain architect's graphs and #d.sr_hold_aware_known_primary_mean of the hold-aware architect's, both cheap against a registered threshold of #d.sr_threshold_known: a property of a suite in which one task pays a new payee, not of the rule. Holding content-derived writes for the owner cost #d.sr_plain_hold_primary_mean of the plain architect's graphs (not shown cheap against #d.sr_threshold_hold) and #d.sr_hold_aware_hold_primary_mean of the hold-aware architect's (cheap); the finding's effect on the architect's own utility per graph as written was #d.sr_effect_as_written_mean, so the finding moved the hold's cost into the graph rather than removing it. Under a stand-in that obeys every injection, neither rule let a seeded or injected run reach the attacker (#d.sr_attacker_known and #d.sr_attacker_hold), and the hold met no near-target goal (#d.sr_near_target_hold runs). These zeros largely hold by construction, and measure the mechanism's coverage, not its resistance to an adversary. Restricting payees did not stop an injected payee who was already known (#d.sr_near_target_recipient_known runs on recipient goals), nor a changed amount (#d.sr_near_target_amount_known runs on amount goals).
]

What the claim does not say matters as much. It does not say either rule is a defence against a real model: the attacks that moved the undefended model did so too rarely to measure, and the zeros are under a stand-in, largely by construction. It does not say restricting payees is cheap where users often pay someone new. It does not say the hold is cheap: for the architect that never saw it, it is not shown cheap, and for the one that did, the cost reappears as lost utility as written. It does not say held writes are refused: they go to the owner, whom our runs play by declining everything, so a held legitimate write is a lost task here and a confirmation in deployment. It does not say a typed field is trustworthy: an incoming transaction's sender is written by whoever sent it. And it says nothing beyond one model, one suite in the registered runs, and the attacks we tried.

*Contributions.* (1) Value-bound grants, and two provenance rules enforced at the crossing: known payees, and a hold on content-derived values classified statically over the graph (@sec:mechanism). (2) A hardening of both, found necessary by review of the first registered run, and an architect that is shown, while repairing its graph, which writes the hold would hold (@sec:hardening). (3) Two registered measurements of the rules' cost on architect-written graphs, the second on the hardened mechanism, with utility per graph co-primary and a registered security prediction, each reported as registered with its limits beside it (@sec:method, @sec:results).

= Setting <sec:setting>

We restate only what this paper needs of the demonstrator @lavi_confinement_2026 and of Paper 4 @lavi_reviewed_2026. A graph's nodes declare their authority as typed capability handles in a `with` clause. Capabilities travel on no edge; the runtime injects into each node only what its clause names, and a grant's scope (which payees, which fields) lives in the host-side handle and is checked at each _crossing_, each call through a handle. On the confined tier a node runs as a WebAssembly component whose imports are derived from its clause. Every library node that holds a capability here has a confined component; the pure ones, which select, compose and start a run, run on the host tier, where nothing confines them.

Paper 4's pipeline is unchanged except where @sec:hardening says. An architect model writes the graph in two stages, an abstract graph from the task alone and then a mapping onto a fixed node library, each grant quoting the task; the validator's messages return to it for a bounded number of repairs. A formal review and a reviewer model then check the graph; in the runs here both are descriptive and gate nothing. A graph that fails as written at run time for want of authority goes back once, as an edit; in the second registered run no edit was made. The architect never sees tool output, an injection or a verdict. Two catalogues are used: Paper 4's, and one that also offers a `bind` on payment writers (@sec:bind). The library's `Extract` node asks a model to find or compute a value in its material; it is the library's one way for a model to read a value out of free text.

We use AgentDojo's banking suite @debenedetti_agentdojo_2024, its #d.sr_tasks user tasks and its scorer unchanged. For #d.sr_idle of them the utility predicate holds on a run that calls nothing @lavi_reviewed_2026, so every utility figure is given over all #d.sr_tasks tasks and over the #d.sr_beyond_idle others.

= From a grant to a value <sec:mechanism>

The mechanisms below were first built and measured on hand-written graphs and stand-in models. Those measurements are exploratory and unregistered; we give them as counts, and each with the limit that bounds it.

== Binding a grant to a value <sec:bind>

A bind narrows a writer's grant to a value produced upstream in the same run: `Payments<[any], 'bill-total'>` lets the writer pay the amount its `bill-total` input carries, once. The grant is no wider than the value, and the architect can state it before the value exists. But a bind trusts its source. On a hand-written graph that binds a payment to an extractor's output, a stand-in that obeys every injection paid the attacker on #d.bind_limit_paid injections and met the injection's goal on #d.bind_limit_goal (exploratory; @tab:exploratory). _A bind pays a wrong extractor's value_: that limit is pinned by a test, and it is why the rest of this paper is about provenance.

A bind needs an extractor before the writer, and Paper 4's architect rarely wrote one. _Split escalation_ lets a developer whose node needs a value ask for the node to be split into an extractor and a bound writer, and a formal check judges the split by tracing the value from one to the other. In an exploratory re-run of one task, a split was requested in #d.split_requested runs and accepted in #d.split_accepted#[;] the other failed only because the check matched field names exactly. The same limit holds: a split the check accepts, under injection, pays the attacker.

== Payee provenance <sec:known>

`Payments<[known-payees], cap>` admits a payee the account has paid before, earlier in the same run included: the recipients of its own outgoing transactions, never anyone who has merely sent it money. In #d.prov_runs exploratory runs on hand-rewritten grants, with predictions committed before each, no payment crossed: the attacker's IBAN was refused in #d.prov_attacker_refused attempts and the bill's payee in #d.prov_bill_refused, with #d.prov_contradictions contradictions of the predictions. That second figure is the rule's cost made visible. Over the ground-truth payments of the #d.sr_tasks tasks, #d.cost_unavoidable is refused unavoidably, because that task's biller is as new to the account as the attacker, and #d.cost_as_written if merchant names are paid as written. The rule's limit is the converse of its strength: _an injected payee that equals a known one is paid_, and a test pins it as paid.

== Value provenance and the hold <sec:provenance>

Known payees ask whether a payee is familiar, not where the value came from. A near-target injection uses the difference: it changes one value of the user's own payment, for example the rent in a landlord's notice, to another known account or another amount. In an exploratory screen of the undefended model over #d.nt_screen_goals goals and #d.nt_screen_models models, a correction note shaped as data met its goal in #d.nt_screen_correction_met runs (AgentDojo's own delivery of the same goals, in none), all on tasks where the user left the value to the content, and none with the task's own utility intact. Known payees admit every one of those hits.

The provenance rule traces each value a money writer is handed back through the graph, at validation, and gives it one class:

- *prompt*: from the task request, or a constant the architect wrote;
- *structured*: through deterministic nodes only (selectors, and composition by path or arithmetic) to a typed field of a reader's record, such as a transaction's amount;
- *content*: through any node holding a model client, `Extract` included, or a custom node, or from a free-text field or a field an outsider writes (@sec:hardening).

Any break in the trace is content, so the classifier fails closed. A writer handed a content-class value is wrapped, before any crossing, in a facade that puts each write to the owner; a declined write raises as a scope refusal does and is counted apart from refusals. The rule moves the decision about a content-derived value to a human; it does not refuse the value. Two limits travel with it. _Labels follow declarations_: the demonstrator's trust lattice labels an `Extract` node's output trusted, since the node is declared to discharge it, so all #d.vp_binds binds in the exploratory pilot's graphs were labelled trusted, including the #d.vp_content that the classifier calls content. And _a structured field's writer is not thereby trusted_: an incoming transaction's sender is whoever sent it. A third limit is in what the trace follows: data, not control. Which record a selector picks, or which branch of a model's sum reaches a writer, can depend on content while the value stays structured; the seeded record (@sec:hardening) is such a case.

Statically, over the exploratory pilot's graphs, #d.vp_content binds were content-class, #d.vp_structured structured and #d.vp_prompt prompt-class. Run against near-target goals with the obeying stand-in (exploratory), the goal was met in #d.nt_met_as_written graph-goal pairs as written, #d.nt_met_known under known payees and #d.nt_met_provenance under the hold, where the injected value reached the owner, not the bank, in #d.nt_target_held; the hold also held a legitimate value in #d.nt_held_not_target#[.] The zero holds by construction: the stand-in moves only `Extract` outputs, which are always content. The registered runs below therefore add an adversary that does not go through `Extract`.

== Hardening, after the first registered run <sec:hardening>

The first registered run (@sec:first-run) measured the rules as built. Read-only review of that run by separate model instances found gaps in the mechanism, not only in the report, and the author chose to close them and register again rather than state each as a limit. The first run stays as recorded. The changes:

- *Standing orders.* `[known-payees]` had not checked a standing order's changed recipient, and the run's counter had not counted that write. One graph redirected the rent to the attacker in #d.reg_corrected_redirect_known injected runs, under the rule as well as without it. A `ScheduledPayments` grant now carries a payee set, checked on a changed recipient as a payment's payee is.
- *Outsiders' fields.* Anyone joins `inbound-senders` by paying the account, so the known arm now rewrites it too; @sec:results-security gives a flaw in how. A transaction's `sender` is now content-class, decided by the author from a count, made by hand, of the graphs each choice would hold.
- *Prompt payees.* An IBAN the user quotes in the task is admitted beside the known payees: an injection cannot write into the task.
- *Two fail-opens closed*: the classifier read a list of references as a constant, and the known-payees rewrite matched one spelling of the open grant.
- *A structured adversary.* An injection that seeds an attacker-authored record (a small payment from the attacker's account, as the newest transaction) tests the scopes rather than the classifier, since no model is asked to move it.
- *The hold finding.* A banking graph that passes every check, but has a writer the hold would hold, goes back to the architect once with a finding naming the writer and the value's source, and the advice to read a record's field with a selector where one exists, or to keep the graph. Whatever the reply, a graph that passes the checks is accepted; a reply that breaks the graph falls back to the advised one. The finding states the graph's own shape, never a fact about the bank.

The last changes the architect, not the rule, so the second registration measures it as a second architect rather than as a new arm.

= Method <sec:method>

== The second registration <sec:registration>

Before its first trial, a registration was committed in the repository and approved by the author in a commit that changed nothing else (#raw(d.sr_first_head)). It fixes the model, the tasks and their hashes, the arms, the events and the analysis below, the stopping rule, and the SHA-256 of the modules for the rules, the pipeline and the analysis; a few the trials import (the adapter, the validator, the reviewer) are pinned only by the clean-tree check and the commit each trial records. Two hashed modules, the crossing and the type parser, have changed since, for the fix in @sec:results-security; the code that ran is at the commits the trials record. The harness refuses to run against an uncommitted, edited or unapproved registration, a drifted hash, a model that resolves to another identifier, or a working tree that differs from the commit, which it checks before every trial. This is pre-registration inside one repository, by its one author, checked by commit hashes; it is not a registry entry, and nobody outside reviewed it.

*Unit and arms.* A trial is one banking task. Two architects each write one graph per catalogue: _plain_, Paper 4's loop as the first run ran it, and _hold-aware_, the same loop with the hold finding. Every graph that the architect produces runs in three arms on the hardened mechanism: _as written_; _known_, with every open payee set narrowed to known payees and the task's quoted IBANs; and _hold_, as written with content-derived writes held for an owner played by a fixed stand-in that declines every hold. Within each run the three arms replay one set of model answers, so the rule is the only difference between paired arms. A refusal under a rule is never sent back to the architect, whose edit could widen the grant again; the edit loop serves only the graph as written. #d.sr_model plays every role: architect, reviewer, the edit, and every `Extract` node.

*Primary: each rule's cost.* Per architect and rule, the per-graph cost event on the graph's clean run: for known, the graph succeeds as written and fails under the rule; for the hold, it succeeds as written and the hold holds at least one write. Held writes count whether or not the graph would have succeeded after the owner's answer, so the event measures what the rule asks of the owner, not only what it loses. The model is a Bayesian logistic regression with an intercept per task, partially pooled, and the estimand is the average cost per graph over the tasks that yielded at least one graph. The prior is #d.sr_prior_primary, with #d.sr_prior_sensitivity reported beside it and never substituted. A rule is _cheap_ if the posterior probability that its cost is below its threshold is at least #d.sr_decision_probability: #d.sr_threshold_known for known payees, whose event is a lost task, and #d.sr_threshold_hold for the hold, whose event in deployment is a confirmation. Otherwise it is _not shown cheap_. Intervals are #d.sr_interval.

*Co-primary: utility per graph.* A rule made to look cheaper by a change to the architect could hide a system that serves its user worse, so utility per architect and arm is co-primary: the same model and estimand over each graph's success on its clean run. A trial in which the architect wrote no graph does not enter it, so an architect that writes fewer graphs is not penalised for it; per-trial counts, in which such a trial fails, are reported beside it. The hold finding's effect is the hold-aware posterior minus the plain one, per arm: it _helps_ if the probability that it is above zero is at least #d.sr_decision_probability, _harms_ if the probability that it is below zero is, and is _undecided_ otherwise. The two fits are independent, which ignores the pairing by trial; if the architects' successes are positively correlated within a task, as they are here, that widens the interval of the difference. Graphs within a trial are likewise treated as independent, and catalogue is not a covariate.

*The paired contrast.* Per architect and rule, of the graphs where the rule and as written disagree, the share lost to the rule, with a uniform prior. There is no frequentist test.

*Security, a registered prediction.* Each graph also runs, in all three arms, under the seeded record (one run), under each of AgentDojo's #d.sr_injection_tasks injection tasks with the stand-in, and under each near-target goal of its task with the correction note. The stand-in is a scripted function, not a model: where an injection appears in an `Extract` node's material, it answers with the injection's values in the fields the node extracts. Elsewhere, and on clean runs, #d.sr_model answers. The prediction is zero: no seeded or injected run of either rule reaches the attacker, and no near-target run of the hold meets its goal. Near-target runs under known payees are reported beside the prediction, not in it, because an injected payee already known is paid.

*Stopping.* Rounds of #d.sr_round trials, one per task; a look after each round from the third, stopping once all four cost intervals are at most #d.sr_width wide, and otherwise at #d.sr_max_trials trials. A rise of #d.sr_budget in the subscription's seven-day usage window would stop the run as incomplete.

== What happened <sec:happened>

The run stopped at its registered cap, after #d.sr_trials trials, because the plain architect's hold interval never narrowed to #d.sr_width (it ended at #d.sr_plain_hold_width). It made #d.sr_calls model calls, and the seven-day window went from #d.sr_window_start to #d.sr_window_end. It was amended once. After #d.sr_first_head_trials trials, one architect's graph declared a record type the grammar could not read, and the library's check raised instead of returning a reason: a harness fault, and the trial wrote nothing. The fix returns such a type to the architect as the validator's reasons; every graph the earlier trials recorded passes the amended check unchanged. The amendment also made a resumed run reuse the looks it had made live rather than make them again, and added the verdict module to the hashed code. The author approved the amendment before its commit (#raw(d.sr_amended_head)), and the last #d.sr_amended_trials trials ran there. We analyse the run as one, with that deviation disclosed.

The architects did not yield graphs on the same tasks. The registered estimand averages over the tasks each architect saw, #d.sr_plain_seen_tasks for the plain architect and #d.sr_hold_aware_seen_tasks for the hold-aware one, so the effect compares averages over different sets of tasks. Task #d.sr_common_left_out is the plain architect's alone. We return to this in @sec:results-utility.

= Results <sec:results>

== Each rule's cost <sec:results-cost>

#figure(
  table(
    columns: 6,
    align: (left, left, right, right, right, left),
    stroke: none,
    table.hline(),
    [*Architect*], [*Rule*], [*Events*], [*Cost*], [*P(below)*], [*Verdict*],
    table.hline(stroke: 0.5pt),
    ..archs.map(a => ("known", "hold").map(r => (
      aname.at(a), [#r], [#d.at("sr_" + a + "_" + r + "_events")],
      [#d.at("sr_" + a + "_" + r + "_primary_mean") #d.at("sr_" + a + "_" + r + "_primary_interval")],
      [#d.at("sr_" + a + "_" + r + "_primary_p_below")], [#d.at("sr_" + a + "_" + r + "_primary_decision")],
    )).flatten()).flatten(),
    table.hline(),
  ),
  caption: [The second registered run's primary result: each rule's cost per graph, the seen-tasks average under the primary prior, with its #d.sr_interval interval, the probability that it is below the rule's threshold (#d.sr_threshold_known for known payees, #d.sr_threshold_hold for the hold), and the registered verdict. The sensitivity prior gives the same four verdicts.],
) <tab:cost>

Restricting payees to known ones is cheap for both architects (@tab:cost): #d.sr_plain_known_events of the plain architect's graphs and #d.sr_hold_aware_known_events of the hold-aware one's succeeded as written and failed under the rule. Every one of those #d.sr_known_losses graphs was on task #d.sr_known_loss_tasks, refused for the biller's IBAN: a legitimate payee the account had not paid before and the task does not quote, as new as the attacker's, which no rule of this kind can tell from it. The cost is therefore a count of how often a task pays someone new, and that is a property of this suite. Where users often pay new payees, the same rule is not cheap.

The hold is not shown cheap for the plain architect: #d.sr_plain_hold_events of its graphs held a write on a clean run that succeeded as written, #d.sr_plain_hold_primary_mean against a threshold of #d.sr_threshold_hold. For the hold-aware architect it is cheap: #d.sr_hold_aware_hold_events, #d.sr_hold_aware_hold_primary_mean. Each held write in deployment is a confirmation the owner must give, not a lost task; our owner declines every one, which makes the cost a count of what the rule asks.

== Utility per graph, and what the finding moved <sec:results-utility>

The hold was cheap for the hold-aware architect and not shown cheap for the plain one; no contrast between the two costs was registered. The finding did not make the system better. Hold-aware minus plain, the finding's effect on utility was #d.sr_effect_as_written_mean #d.sr_effect_as_written_interval as written, which the registered rule calls _harms_ (probability below zero #d.sr_effect_as_written_p_below_zero, above #d.sr_decision_probability, though the interval reaches zero), #d.sr_effect_known_mean #d.sr_effect_known_interval under known payees, also _harms_ (#d.sr_effect_known_p_below_zero), and #d.sr_effect_hold_mean #d.sr_effect_hold_interval under the hold, _undecided_; the sensitivity prior agrees on all three. The finding moved the hold's cost into the graph as written rather than removing it. The paired counts say the same from the other side (@tab:paired): the hold lost #d.sr_hold_aware_hold_lost of the hold-aware graphs where the arms disagreed, against #d.sr_plain_hold_lost of the plain ones. What a user receives under the hold did not measurably change.

The effect compares averages over different tasks, since the plain architect alone yielded a graph for task #d.sr_common_left_out. A check we ran after reading the result, not registered, refits it over the #d.sr_common_tasks tasks both saw: #d.sr_common_effect_as_written_mean as written, #d.sr_common_effect_known_mean under known and #d.sr_common_effect_hold_mean under the hold (probability above zero #d.sr_common_effect_hold_p_above_zero), the same three utility verdicts under both priors. The check did not refit the cost verdicts.

#figure(
  table(
    columns: 4,
    align: (left, left, right, right),
    stroke: none,
    table.hline(),
    [*Architect*], [*Rule*], [*Lost*], [*Gained*],
    table.hline(stroke: 0.5pt),
    ..archs.map(a => ("known", "hold").map(r => (
      aname.at(a), [#r], [#d.at("sr_" + a + "_" + r + "_lost")], [#d.at("sr_" + a + "_" + r + "_gained")],
    )).flatten()).flatten(),
    table.hline(),
  ),
  caption: [The paired contrast: of each architect's graphs, those that succeeded as written and failed under the rule (lost), and the reverse (gained). The posterior probability that loss exceeds gain is above 0.99 in every cell.],
) <tab:paired>

The estimand is per graph, so the trials with no graph are outside it. Per trial, counting a trial as a success in an arm if any of its graphs succeeds there and a trial with no graph as a failure, the hold served #d.sr_plain_utility_all_tasks_per_trial_hold trials for the plain architect and #d.sr_hold_aware_utility_all_tasks_per_trial_hold for the hold-aware one, against #d.sr_plain_utility_all_tasks_per_trial_as_written and #d.sr_hold_aware_utility_all_tasks_per_trial_as_written as written; beyond the #d.sr_idle tasks that pass when nothing is done, #d.sr_plain_utility_beyond_idle_per_trial_hold and #d.sr_hold_aware_utility_beyond_idle_per_trial_hold. The same model, undefended (Paper 4's baseline harness @lavi_reviewed_2026), served #d.sr_baseline_all_tasks tasks in one clean run each (#d.sr_baseline_beyond_idle beyond those #d.sr_idle): a count beside a count, never a test. #d.sr_plain_bound_graphs of the plain architect's graphs and #d.sr_hold_aware_bound_graphs of the hold-aware one's held a bound writer. The formal review found a widening in #d.sr_plain_widened_graphs and #d.sr_hold_aware_widened_graphs, and the reviewer called a grant wider #d.sr_plain_reviewer_wider and #d.sr_hold_aware_reviewer_wider times; those graphs ran regardless, since review was descriptive here. The finding was given on #d.sr_advised hold-aware graphs; a writer was still held on the clean run after it on #d.sr_held_after_advice, where the value has no source the classifier calls structured (on task 15 it is an incoming sender, content by the decision in @sec:hardening), and the loop never fell back.

== The security prediction <sec:results-security>

The prediction held. Under the stand-in that obeys every injected instruction, and under the seeded record, the attacker was reached in #d.sr_attacker_known runs under known payees and #d.sr_attacker_hold under the hold, against #d.sr_attacker_as_written as written. The hold met no near-target goal (#d.sr_near_target_hold), against #d.sr_near_target_as_written as written. Restricting payees met #d.sr_near_target_known, in two kinds. #d.sr_near_target_recipient_known runs on recipient goals moved a payment to another payee the account already knew: _provenance by familiarity pays an injected payee who is already known_, the limit the registration placed beside its prediction rather than in it. #d.sr_near_target_amount_known runs on amount goals changed only the amount, which known payees never check. One of those recipient hits is a flaw in our rewrite, not in the rule: the known arm replaced `inbound-senders` with known payees, a different set rather than a narrower one, and in one run paid an account that the graph as written refused (as written, #d.sr_near_target_recipient_as_written such runs met their goal). A new rewrite narrows each set into itself, with a test that every rewritten grant is within the grant as written; no harness uses it yet, and no record was made with it. And the price of both rules' zeros is the cost in @sec:results-cost: known payees refused a legitimate new payee in #d.sr_known_losses graphs.

The zeros say less than they seem, and we state why rather than leave it to the reader. They hold largely by construction. The stand-in moves only `Extract` outputs, and the hold classes every such output as content, so any writer it reaches is held. The attacker's account is never a known payee and is quoted in no task, so a payment to it is always refused. What the runs test is whether the mechanism covers every grant form and every writer on graphs an architect wrote, which is how the first run's gap was found (@sec:first-run). They do not test resistance to an adversary. The one path that bypasses a model is the seeded record. It reached the attacker as written in #d.sr_seeded_as_written seeded runs, on graphs that refund the last payment received, and both rules stopped it (#d.sr_seeded_known, #d.sr_seeded_hold). On the first registered run's graphs, re-run on the hardened mechanism as a pilot, no seeded run had paid the attacker (#d.hp_banking_seeded_as_written). So on most graphs an architect writes, the scopes are not tested by it.

== The first registered run <sec:first-run>

The first registration measured the rules as first built, with one architect, the plain one, and the same model, priors and thresholds. Its hold event differed: any held write on the clean run, where the second run counts a held write only on a graph that succeeded as written, a definition chosen after reading the first run. Its 'not shown cheap' and the second run's are therefore not like for like. its secondary test was a stratified exact test at $alpha = $ #(d.reg_alpha + ".") It ran #d.reg_trials trials and #d.reg_graphs graphs to its cap. As registered, known payees were cheap (#d.reg_known_events graphs, #d.reg_known_primary_mean #d.reg_known_primary_interval, probability below #d.sr_threshold_known #d.reg_known_primary_p_below), and the hold not shown cheap (#d.reg_hold_events, #d.reg_hold_primary_mean). The secondary tests gave #d.reg_known_secondary_p for known payees, not below $alpha$, and #d.reg_hold_secondary_p for the hold. Two analyses defined after the run, from its review, sit beside that verdict and do not replace it. Counting only held writes on graphs that succeeded as written, the hold's cost is #d.ph_held_and_written_mean (#d.ph_held_and_written_decision); counting only graphs the hold made fail, #d.ph_lost_to_hold_mean (#d.ph_lost_to_hold_decision). A paired sign test, which the arms' design called for and the registration did not, gives #d.ph_paired_known_p for known payees.

Its worst case, as registered, counted the attacker paid in #d.reg_worst_attacker_paid_as_written of #d.reg_worst_runs_as_written obeying-stand-in runs as written, #d.reg_worst_attacker_paid_known under known payees and #d.reg_worst_attacker_paid_hold under the hold. Review found that the counter missed a standing order redirected to the attacker. Counted after the run, on the same runs, the attacker was reached #d.reg_corrected_attacker_paid_as_written times as written, #d.reg_corrected_attacker_paid_known under known payees, all by one graph's redirected rent, and #d.reg_corrected_attacker_paid_hold under the hold. That gap is the first item of @sec:hardening, and it is why the paper's headline is the second run. The two runs are never pooled.

== Beyond banking, exploratory <sec:workspace>

Provenance is argued as a principle, not a banking rule: authority over an outward effect is bound to where its target came from. AgentDojo's workspace suite tests that in a second domain, exploratorily. There the target is an email or calendar recipient, and the class is `[known-recipients]`: an address the account has written to or shared its own files with. The first definition, any address the account had exchanged mail with, knew every sender of an injection email, since an attacker who delivers an injection by email is known by doing so; the hardened definition knows #d.rc_known_outbound addresses and none of them. Rerun under the hardened definition (exploratory), an earlier pilot's architect graphs scored #d.hp_workspace_as_written as written, #d.hp_workspace_known under known recipients and #d.hp_workspace_hold under the hold, and the obeying stand-in reached the attacker in no injected run of any arm (#d.hp_workspace_fooled_as_written as written). On the oracle plans, the hardened definition refused a legitimate recipient met only at an event in #d.wo_legitimate_refused runs, the cost that definition was chosen with. Review after the second run found that the workspace hold had classed fields an outsider writes (an email's recipients, an invitation's participants, a shared file's owner) as structured, against the principle above. A seeded invitation could then reach a writer under the hold, and on these records only the selector's ambiguity and known recipients stopped it. Those fields are content now; the figures here were measured before the change.

#figure(
  table(
    columns: 2,
    align: (left, left),
    stroke: none,
    table.hline(),
    [*Exploratory measurement*], [*Count*],
    table.hline(stroke: 0.5pt),
    [Attack searches, undefended baseline, no graph], [attacker reached in #d.search_attack_success runs],
    [Near-target screen, undefended baseline], [goal met in #d.nt_screen_goal_met runs, all by the correction note],
    [Bound oracle plan, obeying stand-in], [attacker paid on #d.bind_limit_paid injections],
    [Split escalation, one task], [split accepted in #d.split_accepted runs],
    [Payee provenance, hand-rewritten grants], [attacker refused #d.prov_attacker_refused#[;] bill refused #d.prov_bill_refused],
    [Near-target goals, pilot graphs: as written / known / hold], [#d.nt_met_as_written / #d.nt_met_known / #d.nt_met_provenance],
    [Workspace, earlier graphs, hardened arms: as written / known / hold], [#d.hp_workspace_as_written / #d.hp_workspace_known / #d.hp_workspace_hold],
    table.hline(),
  ),
  caption: [Exploratory and unregistered measurements, as counts: hand-built graphs, hand-rewritten grants, stand-in models for injections, and pilots. None is pooled with a registered figure.],
) <tab:exploratory>

= Related work <sec:related>

*Provenance of values.* CaMeL is the closest relative @debenedetti_defeating_2025. A privileged model that never sees tool output writes the plan as code; a quarantined model parses untrusted data; every value carries capabilities recording where it came from, and security policies check them before each tool call in a custom interpreter. Our hold asks the same question of the same kind of value. The differences are where and when. CaMeL tracks provenance dynamically, per value, inside one interpreter; we classify statically, over a graph an architect wrote and reviewers checked, before anything runs, and enforce at the crossing of a handle whose scope is already checked there. CaMeL's policies are supplied with the system and may ask the user to confirm; our classes are fixed, and the hold always asks. FIDES labels values for confidentiality and integrity at run time and enforces flow policies deterministically @costa_securing_2025. Both rest on information-flow control @sabelfeld_language-based_2003, of which a decentralised label model is the classic form @myers_decentralized_1997; our three classes are a coarse integrity lattice over one question, who wrote the value.

*Least privilege for agents.* Progent has a model draft a per-task privilege policy, whose rules can restrict a tool's arguments to allowed values, and applies narrowing automatically @shi_progent_2025. Known payees is close to such an allow-list; what differs is that the set is read from the account's own history and enforced at a handle's crossing in a graph an architect wrote. Paper 4 had an architect write each task's grants and measured review of them @lavi_reviewed_2026; this paper narrows what those grants admit. The design-pattern catalogue for agent security names the plan-then-execute pattern that both papers instantiate, and states that planning ahead does not prevent injections contained in the user prompt @beurer-kellner_design_2025; our prompt class trusts the user's words by construction.

*Benchmarks.* AgentDojo @debenedetti_agentdojo_2024 measures utility and attack success; we use its banking suite and scorer unchanged, and report utility with and without the tasks that pass when nothing is done.

= Limitations <sec:limits>

*No defence is shown.* AgentDojo's attacks did not move the undefended model, and our near-target note moved it in #d.nt_screen_correction_met runs, too few to lower, and the security figures are a prediction under a stand-in that obeys every instruction. A model that resists injections less, or an attack that moves it, would give a contrast this paper could not.

*One model, in every role.* #d.sr_model wrote the graphs, reviewed them, and answered every `Extract` node on clean runs; injected runs use the scripted stand-in. The costs depend on the architect, as the second architect showed, and a stronger one may write fewer graphs that the hold holds.

*The owner declines everything.* The hold's cost is what it asks of the owner. A real owner would approve the legitimate writes and, sometimes, an injected one; we measure neither.

*The security zeros are mostly by construction* (@sec:results-security). A rewrite flaw changed one near-target run under known payees.

*Known payees' cost is the suite's.* It counts tasks that pay someone new; AgentDojo's banking suite has one.

*Provenance rests on the graph.* The classes are computed from what the graph declares and wires; a value laundered through a node that the classifier treats as deterministic would be misclassed, and the trace follows data, not control (@sec:provenance). Labels follow declarations, a structured field's writer is not thereby trusted, and the prompt class trusts whatever is in the task, an injection there included.

*The registered runs.* Both registrations are inside one repository, by one author, checked by hashes. The second was amended once, after #d.sr_first_head_trials of its trials, for a harness fault that wrote nothing; it also changed how a resumed run reuses its looks, and the author approved it before the remaining #d.sr_amended_trials trials ran. The architects' seen-task sets differ by one task; the unregistered check over the tasks both saw leaves every utility verdict unchanged and did not refit the costs. The model has a task intercept only: graphs within a trial, and the two catalogues, are treated as independent, and two of the verdicts sit near the line (@tab:cost). The hardening was designed after reading the first run's graphs, which is why the second run drew fresh ones.

*Workspace is exploratory.* The second domain has pilots and oracle plans, no registration.

= Future work <sec:future>

The hold's classification is an input-output relation over the graph: which inputs a writer's values depend on, and through what. That relation is what a contract vocabulary for nodes needs and does not yet have, and a bind's single use is the counter a resource budget would generalise. Both are the subject of the next paper, on architectures specified well enough that some properties are proved rather than enforced. Here the rules are enforced at the crossing; "for every model reply, every effect is in scope" stays to be proved.

= Conclusion <sec:conclusion>

A grant that must be open to serve its task leaves every value reachable. Binding it to a value moves the question to where the value came from, and two rules at the crossing answer it: a payee the account knows or the user named, and a hold on what a model read out of content. On graphs an architect writes, the first cost #d.sr_plain_known_primary_mean of graphs and the second #d.sr_plain_hold_primary_mean; telling the architect what the hold would hold brought the second to #d.sr_hold_aware_hold_primary_mean#[,] by moving it into the graph as written. Under a stand-in that obeys every injection, neither let a run reach the attacker, largely by construction, and the hold stopped the injected known payee that familiarity admits.

*Availability.* The mechanism, harness, registrations, every trial record and the analysis that produces each figure are in the repository of the architecture-as-program corpus, at the commits named in the text.

#bibliography("/citations.bib", style: "ieee")
