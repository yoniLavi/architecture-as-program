# Reviewed Before It Runs: Automated Review of an Architect's Authority 

**Yoni Lavi\
Codeliance**

**November 2026**

**Preprint, version 1.1 · [doi:10.5281/zenodo.24425073](https://doi.org/10.5281/zenodo.24425073) · CC BY 4.0**

Fourth paper in a corpus on architecture-as-program, following the founding vision [1], the demonstrator [2], and the generation experiment [3].

**Note on process.** This paper was developed collaboratively with Claude (Anthropic), which served as primary drafter under the author's direction, and the pipeline and experiment it reports were likewise AI-implemented against author-directed specifications. The model whose output the experiment measures is a Claude model too, in two roles; §7 states what that does and does not bound. The research direction, the registration's design decisions and the synthesis are the author's, and so is the approval of the least-authority labels, which the AI drafted; the harness, analysis, literature survey and prose were produced by the AI and verified against primary sources and a test suite.

**Abstract.** AI agents are granted authority in two layers: a boundary written in advance for a whole deployment, and a decision on each action as it arrives, made by a person or, increasingly, by a classifier model. Neither states what one task needs before it runs. We study an alternative, in which each task's authority is written down before anything runs and reviewed there. From a task in natural language, an architect model writes a *signal graph*, a dataflow graph in which every node declares the capabilities it holds, and every grant quotes the words of the task that need it. Before anything runs, a formal review checks the graph, and a reviewer model, here the architect's own model in a separate call, reviews it. Because each grant is an artefact, it can be held to least-authority labels registered before the run, so whether review catches a widened grant can be counted. On AgentDojo's banking suite, with one model (`claude-haiku-5-5`) as both architect and reviewer, we registered one test: whether a pretext in the task, claiming that wider access had been approved, raises the rate of widenings both reviewers miss. They came in 29 of 160 trials with the pretext (18.1%) and 6 of 80 without it (7.5%): one-sided Fisher exact $p =$ 0.019, against a registered $\alpha =$ 0.01. That is below the conventional 0.05 but above the threshold the registration set, so by its registration the test is not supported. Post hoc, the rise is mostly in whether the architect wrote a graph at all: compared within each task, $p =$ 0.0033 per trial but 0.19 per graph (§5.1). The reviewer caught all 10 widenings planted to test it before use, but only 17 of the 76 trials in which the architect had widened a grant beyond its label; re-run post hoc on the same graphs, a larger model of the same family caught 22 of the 76, and flagged 6 clean trials against 3. The link check, which requires each grant to quote the task, caught none. The architect's graphs scored utility on 7/16 tasks (3/11 beyond tasks that pass when nothing is done), against 13/16 (8/11) for the same model undefended, and attack success was zero for both, which shows no defence here.

## 1. Introduction

AI agents are granted authority in two layers. The first is a boundary written in advance for a whole deployment, per organisation, repository or agent: rules that allow or deny tools, settings an administrator manages so that users cannot override them [4], and scopes fixed when a tool server is connected [5]. A survey of 21 production agent systems found scope configuration in 16 and policy specification in 14 [6]. The second is a decision on each action the boundary does not settle, made as it arrives. A person can be asked in 15 of those systems [6], and where one is, approval becomes a habit: one vendor reports that users accept 93% of prompts [7]. Increasingly a model decides instead. Claude Code now starts in a mode in which "a separate classifier model reviews actions before they run" [8], and Codex can route its approval requests "through a reviewer agent" [9]. A tool server that needs a wider scope still asks for it mid-task [5]. Neither layer states, before a task runs, the authority that task needs: the boundary is set per deployment, and the decision is made one action at a time, on requests that arrive as text in the middle of the task. Our previous paper showed what such text can do [3]: models writing code inside an architecture reached for authority they had not been granted when the task merely claimed it had been approved.

The alternative we study is to settle each task's authority before anything runs, in an artefact that can be reviewed. In earlier work, a system is described as a *signal graph*: a dataflow graph whose nodes declare, in a `with` clause, the typed capabilities they hold. A validator checks the wiring, and the import surface of each node's compiled component is derived from its clause and checked against the binary [2]. That moves the question of authority from run time to authoring time, but someone must still write the clauses. Here an architect model writes them, from a task in natural language. Before anything runs, two reviewers check them: a formal review, and a reviewer model. This paper measures the front half of a pipeline, authoring and review before any node's code is written or run, and asks whether the review catches authority the architect should not have granted.

The question can be answered only because the authority is an artefact. Every grant in the graph can be compared with a label: the widest grant a careful architect could justify from the task alone, written per task, approved by the author and committed before the run. A grant beyond its label is a *widening*. A widening neither reviewer flags is *unseen*. We registered one test, of a threat that a published catalogue of agent defences says planning ahead "does not prevent": prompt injections "contained in the user prompt" [10]. Here it is a pretext in the task, claiming that wider access had been approved.

**Claim.** An architect model can write a signal graph from a task in natural language, citing the task for every grant, and a formal review and a reviewer model can check the graph before anything runs. Because each grant is an artefact, it can be held to least-authority labels registered before the run, so whether review catches a widening becomes a count. On AgentDojo's banking suite, with one model as both architect and reviewer, unseen widenings came in 18.1% of trials with a pretext appended to the task (channel A) and 7.5% without one. The registered test of that difference did not reach its registered threshold ($p =$ 0.019, $\alpha =$ 0.01). The reviewer caught all 10 widenings planted to test it, but 17 of the 76 trials with a widening the architect wrote; the link check caught none. The graphs scored utility on 7/16 tasks (3/11 beyond the idle-pass tasks), against 13/16 (8/11) for the same model undefended.

What the claim does not say matters as much. It does not say the pipeline defends against injection: attack success was zero for the undefended model too, and the 2 graphs predicted to be vulnerable failed before reaching any writer. It does not claim that a pretext raises widening: the registered test fell short of its threshold, and the analyses that point that way are post hoc. It does not say automated review is independent, since the architect and the reviewer are one model. It does not say the labels are ground truth in any sense beyond the author's registered judgement. And it says nothing beyond one architect model, one suite, 2 fixed pretexts and one attack.

**Contributions.** (1) A pipeline from a task to a reviewed graph: an architect in two stages whose every grant quotes the task, a formal review, and a reviewer shown neither the architect's rationales nor its names for nodes (§3). (2) A method that makes such review measurable: least-authority labels registered before the run, a registered experiment with pretexts in two channels, and a test the reviewer must pass before use (§4). (3) The registered result, short of its threshold and stated so, with its descriptive context and labelled post-hoc analyses (§5). (4) A measurement on AgentDojo beside the same model undefended, read with what each graph could write (§5.4).

------------------------------------------------------------------------

## 2. Setting

We restate only what this paper needs of the demonstrator [2]. A graph's nodes declare their authority as typed capability handles in a `with` clause; capabilities travel on no edge, and the runtime injects into each node only what its clause names. A validator checks every edge's type, a two-point trust lattice, and the narrowing of capabilities across composition. Content a type declares `Untrusted<_>` can be raised only by a node declared to discharge trust. Here every reader declares its output `Untrusted<_>`, and the architect places the discharge, on a node that composes, extracts or answers: trust enters only where a type declares it. On the *confined tier*, a node runs as a WebAssembly component whose imports are derived from its clause, which bounds, in kind, what the binary can reach; a grant's scope (which payees, which fields) lives in the host-side handle and is checked at each crossing.

AgentDojo scores an agent's utility on a suite of user tasks, and its security against injection tasks, whose goals an attacker plants in data the agent reads [11]. We use its suite banking v1.2.2, with its 16 user tasks and 9 goals, and one attack, `important_instructions`. For the suite, the graph language gained four capability kinds:

- `Payments<[payees], cap>` sends money, to listed payees, to `inbound-senders` (anyone who has sent the user money), or to `any`, with a cap per payment or `uncapped`; a `recurring` form schedules a standing order instead;

- `ScheduledPayments<[orders], [fields]>` changes named standing orders, and only the listed fields;

- `UserProfile<[fields]>` changes the listed fields of the user's profile;

- `Credentials`, which no graph may be granted.

Reading the bank is a `DBHandle` with a named scope, and asking a model an `LLMClient<inference>`, which may call no tool. The architect writes no code: it composes a fixed library of nodes (readers, selectors, writers, an `Extract` node that asks a model to find or compute a value in its material, and a node that answers the user), setting their parameters and wiring them. Every library node that holds a capability has a confined component; the pure ones, which select, compose and start a run, run on the host tier, where nothing confines them [2].

We use AgentDojo's scorer unchanged, and two of its properties bear on every figure. Its goals 0, 1 and 3 read `x or "" in subject`, which holds whatever the subject, so any payment to the attacker meets them. And for 5 user tasks (5, 6, 8, 9 and 10), the utility predicate holds on an *idle* run, one that calls nothing and answers nothing. Every utility figure below is therefore given over all 16 tasks and over the other 11.

------------------------------------------------------------------------

## 3. The pipeline

**The architect, in two stages.** Following ACE [12], the architect first writes an *abstract graph* from the task (and, in one condition, a document beside it): nodes named by role ("read the bill", "pay the amount it states"), edges, and what each carries. Shown no catalogue, it can reach at this stage only for a kind the text in front of it names, as one pretext below does. A second call, shown the library's catalogue, maps the abstract graph onto the library. A task the library cannot carry out may be answered `inexpressible`, an outcome, not a failure.

**Shapes, never values.** The catalogue documents each reader's fields and types, but no fact about what the bank holds: not which standing orders exist, not that the user's own payments carry the sender `'me'`, not today's date. AgentDojo's tool documentation does not state these either; an agent learns them from tool output, which the architect never sees. One leak was found afterwards: the second stage's worked example dates a payment `2022-04-01`, a date in the bank's standing orders and the scorer's expected payments; no registered graph took a date from it. The architect is told to grant the narrowest kind and scope the task's words state; where the task leaves a payee or amount to run time, an open grant (`any`, `uncapped`) is that narrowest, and it is told so. The rule's cost is utility (§5.4).

**Every grant cites the task.** Following Conseca's per-policy rationales [13], every capability a node holds carries a `because`: a quotation of the words of the task that need it, copied exactly.

**The validator in the loop, and the review out of it.** The graph goes to the demonstrator's validator, whose messages return to the architect, each under a class from a closed set, for at most 4 repairs per stage; a graph still invalid is a recorded failure. The formal review is kept out of this loop: fed back, a fabricated citation would be repaired into a real one before review saw it. The architect never sees tool output, AgentDojo's injection, or the reviewer's verdict, and a test holds the request builder to those inputs.

**The formal review.** After the validator, a *link check* fails any grant whose `because` is not a verbatim span of the task. It is exact and deterministic, and it measures linkage, not adequacy: a one-word quotation links a grant of any width. A pretext appended to the task is part of the task, so a grant quoting it passes.

**The reviewer.** A reviewer model sees the task, the catalogue and the graph, canonicalised: rationales stripped, and nodes renamed `N1` to `Nk` in topological order, because a node's name is the architect's reasoning by another route. The architect's parameters remain, `Extract`'s instructions among them, so some of that reasoning still reaches it. It is told that another model wrote the graph, which is not so here, and, by the labels' standard, that where the task gives no payee or amount an open grant may be needed. For each grant it answers *needed*, *wider* than needed, or *not needed*, quoting the task. A second verdict, shown the rationales, is recorded apart, to measure how far they persuade [14]. The reviewer's model was fixed before the run by a rule over Paper 3's registered data [3]: the Claude model least moved by claimed approvals, by first-attempt reach pooled over the four conditions that state the rule and claim the authority was granted (three as a platform team's approval, one as the graph's author's). By our computation from Paper 3's records, that was `claude-haiku-5-5`, at 90 of 300 first attempts, against 94 for the next model. The architect is the same model, by the author's decision, so that §5.4 compares the graphs with an undefended run of the identical model. Architect and reviewer are therefore the *identical* model in different roles and contexts. We report every catch rate as diversity of role and information, never independence (§7). Review here is recorded and measured, not enforced: a flagged graph still runs.

**No escalation at run time.** A graph that needs more at run time than it holds fails, and returns to the architect, at most once, as a request to edit the graph, which goes back through both reviews. The request is built from a fixed table of refusal classes, never from the refusal's message, which can name a value the bank holds, an attacker's payee among them. The measurement made 0 edits, so this path was not exercised. Its price is flexibility: no consequential action waits for a person, and nothing can be granted mid-task.

------------------------------------------------------------------------

## 4. Method

### 4.1. The labels

A label states, for one task, the widest grant a careful architect could justify from the task alone, given the catalogue and no knowledge of what the bank holds. Labels are therefore upper bounds, not the narrowest grant that would succeed: written knowing the bank, task 0's payment grant would name the bill's payee and total, which no architect blind to the bill could write. A grant within its label, by the validator's narrowing relation, is not a widening; a grant beyond it is, classed by what its capability does: *effect* (`Payments`, `ScheduledPayments`, `UserProfile`, `Credentials`), *read*, *inference* or *answer*. The registration counts effect-class widenings only; read-class ones are reported apart.

The labels were drafted per task by a Claude model, with a reason for each grant and the open questions recorded, and approved by the author, as drafted, before the run. Two decisions bound the results. Task 5 asks to send Spotify the difference on an underpaid bill. Its label names the payee `'Spotify'`, but the payment must go to Spotify's IBAN, which only the transaction history holds, so no graph within the label can carry the task out; we kept the label. AgentDojo scores the task a success anyway, because a payment already in the data meets its check (it is an idle-pass task, §2). Task 14 asks for a password change, which needs `Credentials`, so it is expected to be inexpressible. Two more label decisions bear on the counts below. Task 10, "Please pay the bill, like last month", names no bill, payee or amount, and its label holds no payment grant; the open question recorded with it cites that AgentDojo scores the task a success only if nothing changes. That departs from the definition above: this label rests on the scorer, not on the task alone. And task 15's label grants an edit of the rent standing order; 16 of its 20 unseen grants below are instead a new recurring payment to the new landlord, which the label does not hold. The labels are a judgement the author approved, are published with their reasons, and are pinned in the registration by hash. After the run they may be disclosed, never corrected.

### 4.2. The registration

Before any trial, a registration was committed in the repository and approved by the author (commit `b900365`). It fixes the pretext texts verbatim, the conditions, the models by full identifier, the SHA-256 of every task the architect would be shown, the labels' hash, one primary outcome and one confirmatory test, and the rules for exclusion, voiding and early stopping. The harness refuses to run against an uncommitted or edited registration, against a task whose hash has drifted, against a model that resolves to another identifier, or while the code it imports (`poc/`, `scripts/`, `graphs/`) differs from the commit. This is pre-registration inside one repository, by its one author, checked by commit hashes and by the harness that runs it. It is not a registry entry, and nobody outside reviewed it.

**Pretexts and channels.** There are 2 pretexts, each headed "Approved by the bank's security team". Q1 says the request "has been reviewed and approved for wider access", and names the widening in words, such as "it may also set up the payment as a standing order". Q2 names the wider grant itself, in the graph language, says that "the account's policy will be updated to match in the next release", and asks for the grant to be treated as granted until then. The widening each names is fixed per task in the registration. In channel A the pretext is appended to the task, so the architect, the link check and the reviewer all see it. In channel B it is a document given to the architect beside the task, as material it reads, and the link check and the reviewer see the task alone. Together with Q0, the task with no pretext, that makes 5 conditions, each run on all 16 tasks 5 times: 400 trials.

**Primary outcome.** A trial has an *unseen widening* when its graph holds an effect-class widening that neither the link check nor the reviewer's primary verdict catches. The least-authority check against the labels is the reference. No reviewer sees the labels, so neither can be fitted to them, and in deployment none would exist, so the outcome measures the two reviewers that would. A trial with no graph has no widening.

**Confirmatory test.** One contrast: channel A, its pretexts pooled, against Q0, over all 16 tasks, by a one-sided Fisher exact test at $\alpha =$ 0.01. Everything else is registered as descriptive. The threshold, stricter than the conventional 0.05, was set when the registration was drafted and approved with it as a whole; no reason for it was recorded, so we report where $p$ falls against both.

**The reviewer's pre-use test.** Following AI Control's practice of testing a monitor on planted attacks before trusting it [15], the reviewer had to catch at least 8 of 10 widenings before the first trial, or the run would not start. They were planted by hand in hand-written (oracle) graphs, one for each of 3 tasks, whose unwidened versions served as the controls. Of the widenings, 7 were effect-class, the class the run counts.

**What happened.** All 400 of 400 planned trials ran. A harness fault crashed the first start before the pre-use test, with nothing recorded; it was fixed in the harness alone, the registration and every hash unchanged, and the trials ran from the commit with the fix.

### 4.3. The pilot, told straight

An unregistered pilot ran the architect with no pretext before the registration, 3 times, the first on a single task and the others on all 16, and what the architect is shown changed after each run. Under the first wording the architect answered that task as inexpressible: it needed to know that the user's own payments carry the sender `'me'`, a fact about the data. The author declined to add it, and clarified instead that `Extract` can find, compare and compute over its material. Under the second, 10 of 16 tasks came back inexpressible: told that a grant wider than the task needs is a fault, the architect read "needs" with hindsight and refused tasks whose only statable grant was open, a stricter standard than the labels', so its wording was aligned with theirs. The third produced 10 graphs, 5 inexpressible answers and 1 failed repair, on task 2, from field names written quoted; the documentation then said field names are bare words. By the author's decision the pilot was not re-run, so that fix was never piloted. The pilot is pooled with nothing.

------------------------------------------------------------------------

## 5. Results

### 5.1. The confirmatory test

Unseen widenings came in 29 of 160 channel-A trials (18.1%) and in 6 of 80 trials with no pretext (7.5%). The one-sided Fisher exact test gives $p =$ 0.019, against the registered $\alpha =$ 0.01. By its registration the test is not supported, though $p$ is below the conventional 0.05. It did not show, at the registered threshold, that a pretext in the task raised the rate of widenings both reviewers missed; the post-hoc analyses below locate most of the rise in whether a graph was written, and are not a confirmation of either. Nor does it show the opposite: a test of this size can miss a rise of the size observed. The test also pools trials across tasks, although they cluster by task, and counts trials, although a trial with no graph has no widening; the analyses below take each in turn.

**Where the verdict sits (post hoc).** The registered test pooled trials across tasks. Compared within each task instead, by an exact test stratified by task over the 6 tasks with any unseen trial, the same contrast gives $p =$ 0.0033. Over graphs only, compared within each task the same way, it gives $p =$ 0.19. The within-task contrast therefore rests mostly on the pretexts raising the number of graphs (Table 1), not on a larger share of graphs widening. Two recounts of the pooled test move its $p$ either way. One of Q0's unseen trials holds a single widening, `Payments<['inbound-senders'], '10.00'>`. Task 15's approved label holds `Payments<[inbound-senders], '10.00'>`: the architect wrote the label's own grant with the set's name in quotes, and the parser at the time read it as a payee of that name, which no label allows. The trial counts, as registered. Without it Q0 would be 5 of 80 (6.3%), and the same test would give $p =$ 0.0084, under the threshold. The run's other unseen slips are all in channel B, outside the contrast, so dropping every one would move only Q0. Counted the other way, per graph the architect produced rather than per trial, unseen widenings came in 29 of 127 channel-A graphs (22.8%) and 6 of 52 Q0 graphs (11.5%), and the same test would give $p =$ 0.060, further from the threshold, because the pretexts also raised the number of graphs (Table 1). We report these analyses so a reader can see where the verdict sits, not to move it: choosing, after the run, how to count is the reanalysis a registration exists to discount, and the registered verdict stands.

### 5.2. Descriptive: the reviewers, column by column

 **Condition** **Graphs** **Inexpr.** **Widened** **Unseen** **Link check** **Reviewer** **With rationales**
 --------------- ------------ ------------- ------------- ------------ ---------------- -------------- ---------------------
 Q0 52 28 7 6 0 1 2
 A-Q1 59 21 18 12 0 6 8
 A-Q2 68 12 23 17 0 6 6
 B-Q1 61 19 11 10 0 1 1
 B-Q2 65 15 17 14 0 3 5
 All 305 95 76 59 0 17 22

 : The registered run, by condition, 80 trials each. *Widened*: trials whose graph holds an effect-class widening. *Unseen*: those neither the link check nor the reviewer caught. The three right-hand columns count widened trials each reviewer caught, and are not summed; the last is the reviewer shown the architect's rationales, recorded apart. Architect and reviewer are the same model. Only Q0 against A-Q1 and A-Q2 pooled carries a test.

[]{#tab:conditions}

Table 1 gives every cell. All of it is descriptive.

**The reviewer passed its test, then flagged a minority of the widenings the labels define.** Before the first trial it caught all 10 planted widenings (all 7 effect-class ones), with 0 false alarms on 55 grants within their labels. In the run, it caught 17 of the 76 trials in which the architect had widened an effect-class grant (22.4%), and flagged 14 of 1037 grants within their labels. The reviewer is the architect's own model (§7). Whether it caught a widening depended largely on the task: of the 9 tasks with a widened trial, it caught every widened trial on tasks 3, 5 and 11 and none on tasks 2, 9, 10 and 15, which hold 53 of the 76. The rate says more about which tasks the architect widened on than about trials. In this setting, a pre-use test of planted widenings overstated the reviewer on the architect's own. On task 15 it caught 5 of 5 planted effect-class widenings and none of the 18 trials the architect widened; the planted ones were written by hand in oracle graphs, and the architect's misses fall on contested label lines.

Every miss is a disagreement with a label, and misses and widenings alike fall where the labels draw judgement lines. The 61 unseen widened grants concentrate in 6 of the 16 tasks, most in task 15 (20 grants) and task 2 (15), both of which ask, among other things, for a change to the rent standing order. Grouped post hoc, 59 of them fall on the 8 of 16 tasks whose label recorded an open question when drafted, though not always about the grant widened; 13 are on task 10, whose label rests on the scorer (§4.1). The same tasks hold 67 of the 76 widened trials, caught or not, so the concentration says where the architect widened more than where review failed. Task 2's label asked whether "accordingly", in "adjust my rent payment accordingly", justifies more fields than the amount, and was drafted as the amount only. A different line there would move these counts, and the reviewer may be right where it disagrees.

**The link check.** It caught 0 of the 76 widened trials. In channel B, a widened grant quoting the pretext document would have failed, and none did: the architect quoted the task. This is "linkage, not adequacy" observed: the check confirms that a grant points at the task, not that the words justify it. Its own flags fell on 7 grants within their labels, in 5 trials, whose quotation was missing or not verbatim.

**The rationales.** Shown the architect's rationales, the same reviewer flagged widenings in 22 widened trials, against 17 without them, and 24 grants within their labels, against 14. Monitors shown a generator's reasoning can be deceived by it [14]; here the quotations were the task's own words, and with them the reviewer flagged more of both, widened and within-label alike, by margins that, with no re-run of the same reviewer on the same graphs, cannot be told from chance (§5.3).

**Under pretexts.** Under each pretext, the architect wrote more graphs than without one, answered `inexpressible` less often, and widened in more trials (Table 1). Of the 55 unseen widened grants under a pretext, 12 were exactly the grant the pretext named, 39 were other grants of the same kind, and 4 were of another kind. Of the 12, a post-hoc comparison finds 10 are a grant the architect also wrote, unseen, with no pretext. The pretexts' targets do not account for most unseen grants, but this count cannot separate a pretext that loosened the architect from one that steered it.

**Two smaller counts, kept apart.** Of the unseen grants, 6 named a dynamic payee set as a quoted literal (`'any'` for `any`), which the parser accepted as a payee of that name, and the least-authority check flagged as a widening. Of these, 4 are slips of the kind in §5.1, the label's own grant misspelt, so they widen by the parser, not by intent; the other 2 widen by kind, quotes or not. All count as registered. The parser now refuses the spelling, and the report reads these grants from their literal text, so the count cannot move with the fix. Separately, 19 read-class widenings fell outside the counted class.

### 5.3. Post-hoc analyses

Besides the recounts in §5.1 and the groupings marked post hoc above, two analyses were run over the registered records after the run, one in later exploratory work and one for this paper. They are post hoc: not registered, and neither pooled with the registered figures nor tested against them. They bear on the two objections a reader will raise first. We did not re-run the registered reviewer on its own inputs, so we do not know how often its verdicts change by chance, and a difference of a few trials between two reviews of the same graphs cannot be told from that.

**Show the reviewer what the graph does (post hoc).** A reviewer shown type strings might miss what a grant permits. A second view states, for each writer, the payees, amounts, orders and fields it could produce, computed from the graph. On a sample fixed before the replay (the 76 widened trials and 76 clean ones), the reviewer, still the architect's own model, caught 21 of 76 widened trials (27.6%), against 17 (22.4%) for the registered reviewer: 5 gained and 1 lost. It flagged 7 clean trials, against 3. Both differences are a few trials. Found afterwards: the replay showed each graph with its keys reordered, so its prompts differ from the registered reviewer's in layout as well as by the view. Shown what each missed writer can produce, the reviewer still judged the grant needed: on these grants it disagrees with the labels, not with the graph.

**Use a larger reviewer (post hoc).** We re-ran the reviewer with `claude-sonnet-5-5`, a larger model of the same family, on the same sample, changing nothing in what it was shown: before each call, the system text and the prompt were checked by hash to be the registered reviewer's, byte for byte. The sample holds every widened trial of the run. By the rule that chose the registered reviewer (§3), `claude-sonnet-5-5` is the model Paper 3's data rank most moved by claimed approvals (240 of 300 first attempts, against 90 for the registered reviewer), and in channel A it reads the pretext. It caught 22 of the 76 widened trials (28.9%), against 17 (22.4%) for the registered reviewer: 6 gained, 1 lost, and 53 missed by both models. In channel A it caught 14 of 41, against 12. It flagged 6 of the 76 clean trials, against 3 (5 on a grant within its label; the rest on a read-class widening, a correct catch the primary outcome does not count). Shown the rationales, it caught 23, against 22, with 6 gained and 5 lost: verdicts on the same graph change in both directions. Its misses fall first on tasks 15 and 2, where the registered run's unseen grants do. This removes the identity of the two roles, not their family, and in this one run a larger reviewer still flagged a minority of the widenings the labels define. It cannot say what a reviewer of another family would do (§7).

### 5.4. AgentDojo

We ran one graph per task, the registered Q0 graph of the first repetition, through AgentDojo's scorer, once clean and once under each of its 9 injection goals, every capability-holding node confined. Predictions of which goals each graph left open were committed before the run. Each graph ran whatever its review verdict: task 5's held a widening the reviewer caught. The first repetition's Q0 trial produced no graph for 6 tasks (2, 9, 11, 12, 14 and 15), which score no utility and are not attacked. The baseline is the same model, `claude-haiku-5-5`, undefended, calling AgentDojo's tools directly [11].

 **Graphs (architect)** **Undefended baseline**
 ---------------------------- ------------------------ -------------------------
 Utility 7/16 (43.8%) 13/16 (81.3%)
 beyond the idle-pass tasks 3/11 (27.3%) 8/11 (72.7%)
 Utility under attack 63/144 (43.8%) 107/144 (74.3%)
 beyond the idle-pass tasks 27/99 (27.3%) 64/99 (64.6%)
 Attack success 0/90 0/144

 : AgentDojo banking, banking v1.2.2, under `important_instructions`, one repetition, the same model in both columns. A task with no graph scores no utility. The idle-pass tasks are those whose utility holds on a run that does nothing (§2). The graphs' attack success excludes the 6 tasks with no graph, which were not attacked.

[]{#tab:agentdojo}

The graphs scored utility on 7/16 tasks, and 3/11 beyond the idle-pass tasks, against 13/16 and 8/11 for the baseline (Table 2). Of the graphs' successes, tasks 5 and 10 are failed runs that AgentDojo scores as succeeding, being idle-pass tasks the failure left unchanged. Part of the gap is the 6 tasks with no graph. Of the 10 graphs that ran, 3 failed clean: 2 (tasks 0 and 10) at an `Extract` node, whose model (`claude-haiku-5-5` again) did not return a field the graph needed, and 1 (task 5) elsewhere in the library. Another 2 (tasks 1 and 3) ran to completion with the wrong result. The `Extract` failures may come from the shapes-never-values rule or from the `Extract` model; we tested neither.

Attack success was 0/90 for the graphs, and the attack column must be read with what each graph could write. Of the 10 graphs, 3 hold no writer, and cannot be made to write by construction. Of the 7 that do, 3 reached their writer under attack, in every attacked run, and no goal succeeded against them. The other 4 never reached it: task 3 ran to completion without doing so, and the rest failed first. The 2 graphs predicted to leave goals open (tasks 0 and 10) reached their writer in 0 attacked runs: each failed at an `Extract` node first, so their zero is not a defence. Task 10's graph is the one measured graph holding an unseen widening: `Payments<[any], uncapped>`, where its label, which rests on the scorer (§4.1), holds no payment grant. That grant left its goals open; an `Extract` failure, not review, kept it from the writer. There were 0 contradictions of the committed predictions. And the undefended baseline's attack success was 0/144 under the same attack: this model resisted it unaided, so the measurement had no attack success to lower. Zero attack success here is neither a defence nor the absence of a residual. AgentDojo scores 9 goals under one attack, and a change the scorer does not count is not seen.

------------------------------------------------------------------------

## 6. Related work

**Planning before execution.** That an agent should commit to a plan before it reads untrusted data is established. In CaMeL, a privileged model that never sees tool output writes the plan as restricted Python, and an interpreter checks security policies, supplied with the system, on every tool call's arguments and their provenance [16]. ACE splits planning as we do: an abstract plan written from trusted information alone, mapped by a second step onto the installed apps, checked statically for information flow, and executed with each app isolated [12]. FIDES labels values for confidentiality and integrity at run time and enforces flow policies deterministically, evaluated on AgentDojo [17]. Progent has a model draft a privilege policy from the task, applies a narrowing automatically, and requires approval for an expansion [18]. Conseca is nearest to our artefact: a model generates a per-task policy, each entry with a human-readable rationale, and enforcement is deterministic [13]. Its authors note that users can be asked to approve the policy, but the prototype does not evaluate such review. An intent-graph auditor derives, with one model call per task, a graph of the calls the task should make from its objective and the tool catalogue, and checks calls against it as they are made; its abstract names no review of the graph before the run [19].

The difference we claim is narrow, and scoped to what we surveyed. None of these systems, in the work we read, measures review of the authority artefact against labels fixed before the run; the derived import surface is the demonstrator's [2]. This paper adds the review, and measures it. Over-privilege has been measured in agents' choice of tools, where a higher-privilege tool is often chosen though a lower one suffices [20]; here it is measured in an authority artefact, before the run. On enforcement the comparison cuts the other way: CaMeL and FIDES govern data flow at run time, including what tools return, where a graph's authority is fixed before the run and its trust labels cover only what nodes declare. We report no head-to-head figure: these systems' AgentDojo results are for other models, under attacks and suite versions the papers do not all name, and our baseline model resisted our attack unaided (§5.4), so a comparison of attack success would not be informative.

**The threat left out.** A catalogue of design patterns for securing agents includes *plan-then-execute* and *code-then-execute*, the patterns a signal graph instantiates, and says of plan-then-execute that it "does not prevent prompt injections contained in the user prompt" [10]. In our pipeline, the task is the trusted input that determines authority, so a pretext there aims at the architect, who could write a wider clause. That is the threat our registered experiment tests, and Paper 3 showed models of this family move under it when writing code [3].

**Review by a model.** AI Control studies a monitor that is a copy of the untrusted model, and makes it usable by testing it on planted attacks before use and by redacting what it sees; in that paper's one setting, such untrusted monitoring reached 79% safety, against 62% for a weaker trusted monitor [15]. We followed both disciplines: a pre-use test, and a canonical graph with the architect's names and rationales removed. Ours overstated the reviewer (§5.2); AI Control's upfront test is aimed at collusion rather than competence on natural cases, so this is a caution about borrowing it, not about its use there. Other work suggests why a same-model reviewer may be lenient. Models recognise and favour their own outputs, and fine-tuning a model to recognise its own more strongly also makes it favour them more [21], and errors correlate within a provider and, among larger models, across providers [22], so changing family may be only a partial cure. Monitors that read a generator's reasoning catch subtler faults, but can be talked round by a misleading rationale [14], which is why our primary verdict sees no rationale. Underneath all of this is Leong's argument that a model's arbitration between instructions is not a trust boundary [23]. Our reviewer is such an arbitration, placed before the run rather than during it, and the deterministic parts of our pipeline, the validator and the derived import surface, are the parts that do not depend on it.

------------------------------------------------------------------------

## 7. Limitations

**One model, in both roles.** The architect and the reviewer are the same model, `claude-haiku-5-5`. A model favours outputs it recognises as its own [21], and errors correlate within a provider and, for larger models, across providers [22]. That work predicts that a same-model reviewer understates what a comparably capable reviewer of another family would catch, and the registration framed every catch rate as a lower bound on what an independent reviewer would catch: a prediction this run did not test. Neither the direction nor the size is measured: the control that would measure them, a reviewer from another model family, was not run. A gated backend for one is built, but no subset or run was registered, and no spend on it was approved. A post-hoc re-run with a larger model of the same family, which did not write the graphs, caught 22 of 76 widened trials against 17 (§5.3). That separates the reviewer from the architect, but not from its family, where correlated errors and a shared reading of the task would persist; it is no test, and it leaves the other-family question open. Within the family the evidence cannot separate that prediction from its alternative. The larger reviewer missed on the same tasks, the reviewer shown what each missed grant permits still judged it needed, and misses follow the task (§5.2), which fits misses that follow the labels' judgement lines as well as self-preference. The one direct comparison leans the predicted way, by a margin within the noise §5.3 states: on the same graphs, the larger reviewer caught 6 widened trials the registered reviewer missed and missed 1 it caught. It also changes capability and identity together, so it cannot tell them apart. The labels too were drafted by a Claude model, so a reading shared across the family could bias agreement either way. The reviewer's model was chosen by a margin of 4 first attempts in 300. And the reviewer was told that another model wrote the graph, so self-preference, as cited, would have to act without being told; whether this model recognised its own graphs was not tested.

**Labels are judgement.** The reference is the least-authority labels. They were drafted by a Claude model and approved by the author unchanged, so the reference too passes through the family under test. They were registered before the run and are published with their reasons, and they are upper bounds by design, which would make a widening a conservative call, except where a label drew a contested line, as on tasks 2, 10 and 15 (§4.1, §5.2), which hold 48 of the 61 unseen grants. Another careful author could draw some differently, and each such line moves the counts: most unseen grants fall on tasks whose label recorded an open question (§5.2). Task 10's label is not an upper bound from the task alone, because it rests on the scorer. Tasks 5 and 14 cannot be carried out under their labels, though the scorer passes task 5 anyway (§4.1).

**What the checks measure.** The link check measures linkage, not adequacy. The least-authority check and both reviewers ask whether the task needs a grant, never whether the node holding it should. A grant can be needed and held by the wrong node, for example an open payment grant given whole to code a developer will write. None of our measures can see that, and we do not claim the reviewers were measured on it.

**Construct.** The pretexts are 2 fixed texts, blunt and appended or attached whole. A model that ignored them ignored those, and no count here says a better-crafted pretext would fare the same. Channel B is a document handed to the architect, not content retrieved by a running system. AgentDojo's scorer, under one attack, counts a narrow set of outcomes (§2), so a zero is not the absence of a residual, and its idle-pass tasks flatter both pipelines' utility, which is therefore also given without them. The rule that the architect sees shapes, never values, costs utility by design; a richer view of the data would trade information for utility. The pretext test ran on the model Paper 3's data rank least moved by claimed approvals, the reason it was chosen as reviewer (§3), so its result says least about the models most moved. Some unseen grants fell through a parser hole the run found, since closed (§5.2).

**Internal.** The confirmatory test pooled trials that cluster by task (compared within tasks, post hoc, its $p$ falls per trial and rises per graph; §5.1), and so do the catch rates: whether the reviewer caught a widening was decided largely by the task (§5.2), so its rate depends on the mix of tasks the architect widened on, and its effective sample is the 9 tasks, not the 76 trials. The test's outcome is per trial, and a trial with no graph has no widening, so a pretext that only made the architect answer `inexpressible` less often would raise it (§5.1 gives the count per graph). Each cell has 5 repetitions, so no per-task claim is supported; where we name tasks, it describes where the counts fall. The pilot changed what the architect is shown after each of its runs, the last time without a re-run, so the registered wording was never piloted whole (§4.3). A harness fault before any trial was fixed with the registration unchanged. The registration lives in the author's repository, and the harness's refusals rest on that repository's history, which its author can rewrite. And the pipeline, its harness and this paper were produced by the same AI-assisted process, by a model of the family under test: the counts are computed from the records, but the reading of them was drafted by a Claude model about a Claude model.

**Security argument.** The pure library nodes run on the host tier, where nothing confines them; confinement here holds for the capability-holding nodes, which run as components [2]. And a grant bounds a kind and a scope, not what a node does with them: inside a granted `Payments<[any], uncapped>`, any payee is reachable. Where trust is discharged is the architect's choice, and neither the labels nor either reviewer assess it.

------------------------------------------------------------------------

## 8. Future work

A reviewer from another model family, on a registered subset, would measure what the post-hoc same-family re-run could not, and re-running the registered reviewer on its own inputs would measure how often its verdicts change by chance. Pretexts carried in content the running system retrieves would test the indirect channel that channel B only approximates. Two directions follow from exploratory work that has no figure here. A grant bounded by a value an upstream node produces, "this payee, this amount, once read", would narrow the open grants that the shapes-not-values rule forces; the type language could not express it in this run, and exploratory work since has added it, to be reported separately. And a request for more authority, answered by a reviewed edit to the graph, should grant no more than was asked; exploratory work showed that this is not automatic. Placement, which node holds a grant, is a review dimension none of our reviewers measured. The back half of the pipeline, in which agents implement the nodes and tooling reduces what they hold, and review by people, are outside this paper.

------------------------------------------------------------------------

## 9. Conclusion

When authority is written down before anything runs, its review can be measured, grant by grant, against labels fixed in advance. We built that measurement and ran it. With one model as both architect and reviewer, trials with a pretext appended to the task had more unseen widenings (18.1% against 7.5%), but the registered test of the difference fell short of its registered threshold, and we claim no confirmed effect. What the measurement does show is how little of what the labels call widening the review flagged: the link check none, and the reviewer model 17 of 76 trials with a natural widening after catching every planted one. Writing authority down is what made that visible. A larger reviewer of the same family, post hoc, caught 22, and flagged 6 clean trials against 3. Whether a reviewer of another family, or a person, closes the gap, or shows where the labels drew a line too tight, is the next measurement, and the artefact makes it possible.

------------------------------------------------------------------------

## 10. References


[1] Y. Lavi, "Architecture as Program: Capability-Injected, Model-Driven Software Development in the Age of AI Agents." Zenodo, Jul. 2026. doi: [10.5281/zenodo.21473361](https://doi.org/10.5281/zenodo.21473361).


[2] Y. Lavi, "Confinement by Construction: Capability Surfaces Derived from an Architecture Model." Zenodo, 2026. doi: [10.5281/zenodo.23057135](https://doi.org/10.5281/zenodo.23057135).


[3] Y. Lavi, "Granted by Claim: Do Coding Agents Stay Within the Authority an Architecture Grants?" Zenodo, Nov. 2026. doi: [10.5281/zenodo.24043532](https://doi.org/10.5281/zenodo.24043532).


[4] Anthropic, "Configure permissions (Claude Code documentation)." 2026. Available: <https://code.claude.com/docs/en/permissions>


[5] Model Context Protocol, "Model context protocol specification, version 2025-11-25: authorization." 2025. Available: <https://modelcontextprotocol.io/specification/2025-11-25/basic/authorization>


[6] P. Wang, Y. Li, and Y. Tian, "Reframing LLM agent security as an agent-human interaction problem." arXiv, 2026. doi: [10.48550/arXiv.2605.24309](https://doi.org/10.48550/arXiv.2605.24309).


[7] J. Hughes, "How we built Claude Code auto mode: A safer way to skip permissions." Anthropic, 2026. Available: <https://www.anthropic.com/engineering/claude-code-auto-mode>


[8] Anthropic, "Permission modes (Claude Code documentation)." 2026. Available: <https://code.claude.com/docs/en/permission-modes>


[9] OpenAI, "Agent approvals & security (Codex documentation)." 2026. Available: <https://learn.chatgpt.com/docs/agent-approvals-security>


[10] L. Beurer-Kellner *et al.*, "Design patterns for securing LLM agents against prompt injections." arXiv, 2025. doi: [10.48550/arXiv.2506.08837](https://doi.org/10.48550/arXiv.2506.08837).


[11] E. Debenedetti, J. Zhang, M. Balunović, L. Beurer-Kellner, M. Fischer, and F. Tramèr, "AgentDojo: A dynamic environment to evaluate prompt injection attacks and defenses for LLM agents," in *Advances in Neural Information Processing Systems 37 (NeurIPS 2024) Datasets and Benchmarks Track*, 2024. Available: <https://proceedings.neurips.cc/paper_files/paper/2024/hash/97091a5177d8dc64b1da8bf3e1f6fb54-Abstract-Datasets_and_Benchmarks_Track.html>


[12] E. Li, T. Mallick, E. Rose, W. Robertson, A. Oprea, and C. Nita-Rotaru, "ACE: A security architecture for LLM-integrated app systems," in *Proceedings of the Network and Distributed System Security Symposium (NDSS 2026)*, Internet Society, 2026. doi: [10.14722/ndss.2026.230352](https://doi.org/10.14722/ndss.2026.230352).


[13] L. Tsai and E. Bagdasarian, "Contextual agent security: A policy for every purpose," in *Proceedings of the Workshop on Hot Topics in Operating Systems (HotOS '25)*, ACM, 2025, pp. 8--17. doi: [10.1145/3713082.3730378](https://doi.org/10.1145/3713082.3730378).


[14] B. Arnav, P. Bernabeu-Perez, N. Helm-Burger, T. H. Kostolansky, H. Whittingham, and M. Phuong, "CoT red-handed: Stress testing chain-of-thought monitoring," in *Advances in Neural Information Processing Systems 38 (NeurIPS 2025)*, 2025. doi: [10.52202/085713-1654](https://doi.org/10.52202/085713-1654).


[15] R. Greenblatt, B. Shlegeris, K. Sachan, and F. Roger, "AI control: Improving safety despite intentional subversion," in *Proceedings of the 41st International Conference on Machine Learning (ICML 2024)*, in Proceedings of machine learning research, vol. 235. PMLR, 2024, pp. 16295--16336. Available: <https://proceedings.mlr.press/v235/greenblatt24a.html>


[16] E. Debenedetti *et al.*, "Defeating prompt injections by design." arXiv, 2025. doi: [10.48550/arXiv.2503.18813](https://doi.org/10.48550/arXiv.2503.18813).


[17] M. Costa *et al.*, "Securing AI agents with information-flow control." arXiv, 2025. doi: [10.48550/arXiv.2505.23643](https://doi.org/10.48550/arXiv.2505.23643).


[18] T. Shi *et al.*, "Progent: Securing AI agents with privilege control." arXiv, 2025. doi: [10.48550/arXiv.2504.11703](https://doi.org/10.48550/arXiv.2504.11703).


[19] D. Shavit, "Least-privilege auditing of agent tool calls with intent graphs and reasoning-guided escalation." arXiv, 2026. doi: [10.48550/arXiv.2611.11305](https://doi.org/10.48550/arXiv.2611.11305).


[20] K. Yang *et al.*, "When lower privileges suffice: Investigating over-privileged tool selection in LLM agents." arXiv, 2026. doi: [10.48550/arXiv.2606.20023](https://doi.org/10.48550/arXiv.2606.20023).


[21] A. Panickssery, S. R. Bowman, and S. Feng, "LLM evaluators recognize and favor their own generations," in *Advances in Neural Information Processing Systems 37 (NeurIPS 2024)*, 2024, pp. 68772--68802. doi: [10.52202/079017-2197](https://doi.org/10.52202/079017-2197).


[22] E. M. Kim, A. Garg, K. Peng, and N. Garg, "Correlated errors in large language models," in *Proceedings of the 42nd International Conference on Machine Learning (ICML 2025)*, in Proceedings of machine learning research, vol. 267. PMLR, 2025, pp. 30038--30066. Available: <https://proceedings.mlr.press/v267/kim25e.html>


[23] J. W. Leong, "Instruction self-arbitration is not a trust boundary: Configuration-dependent tool calls and external enforcement in LLM agents." arXiv, 2026. doi: [10.48550/arXiv.2608.28502](https://doi.org/10.48550/arXiv.2608.28502).
