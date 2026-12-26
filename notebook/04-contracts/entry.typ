// Lab notebook entry 04 (notebook/README.md), opened with the registration it closes
// (the change measure-stated-contracts, task 4.7). Every figure comes from
// dist/contracts.json (`python -m poc.authoring_render`): `registered` is the run's own report,
// and `post_hoc` what was worked out afterwards.
#let w = json("/dist/contracts.json")
#let p = w.registered.primary
#let s = w.registered.secondary
#let o = w.registered.without
#let h = w.post_hoc
#let arms = (("Opus 5.6", "opus"), ("Sonnet 5.6", "sonnet"))
#let forms = (("language", "language"), ("free", "free"))
#let first = h.functions.at(0)
#let own = h.the_graphs_own
#let sw = h.strictly_without
// What the prose says in words: a changed record fails the build here.
#assert(p.opus.language.caught.n == "1" and p.sonnet.language.caught.n == "1")
#assert(first.node == "start_run" and w.run.refused == 0 and w.run.malformed == 0)
#assert(own.statements.filter(x => x.breaks > 0).map(x => x.text) == ("len(date) == 10",))
#assert(w.run.contracts == 600 and w.run.empty.secondary <= 216 and p.opus.free.contracts == 42)
#assert(p.rule.language.n == "0" and p.rule.free.n == "0")
#for g in (p, s, o) { for (_, m) in arms { for (_, a) in forms {
  assert(g.at(m).at(a).belief.false.agree and g.at(m).at(a).belief.caught.agree)
  assert(g.at(m).at(a).statements.unusable == 0 and g.at(m).at(a).absent_only == 0)
} } }
#for (_, m) in arms { assert(p.at(m).past_the_ceiling == 0 and s.at(m).past_the_ceiling == 0) }
#set document(
  title: "Lab notebook 04: Contracts written by models that have not seen the code",
  author: ("Yoni Lavi"),
  date: datetime(year: 2026, month: 12, day: 26),
)
#set page(margin: 2.5cm, numbering: "1")
#set text(font: "New Computer Modern", size: 11pt)
#set heading(numbering: "1.1")
#set par(justify: true)

#align(center)[
  #text(size: 16pt, weight: "bold")[Contracts written by models that have not seen the code]

  Yoni Lavi

  Lab notebook 04. Opened 26 December 2026. *Open.*
]

This is a lab notebook entry, not a publication. The run it records is finished, and the entry is not yet closed.

= The question

Entry 03 asked what a graph's statements could say about hidden defects in small node bodies, if someone stated them. The graphs of that library stated none. This entry asks what happens when a model states them, given only what an architect has: the node's purpose, its signature, its types, its parameters and what it may call. How often is a statement wrong of correct code, and how many hidden defects do the right ones catch?

*The words.* A *contract* here is the set of statements one model writes about one node in one attempt. A statement is judged by running it on fixed cases, never by a model. It is *false* if the correct body breaks it on some case, *vacuous* if no case asks anything of it, and otherwise *true*. A *silent* defect is a change to the body that goes on and does something different on some case. A true statement *catches* it if the changed body breaks the statement. A false statement catches nothing.

*Two forms* were asked for. In the *language* form a statement is a line of the graph's own contract language, such as `sent.text == in0.text`: the text sent is the text received. In the *free* form it is a small Python function over what went in, what came out and what was called. Neither form is shown what a call answered, or the text of a prompt. The second is there to tell a limit of the language from a limit of the writer.

= The result in short

On the nodes that compute something, *models' contracts were rarely wrong, and in the graph's language they caught almost nothing*: 1 of #p.opus.free.defects silent defects, for either model. Free checks caught #p.opus.free.caught.n (Opus) and #p.sonnet.free.caught.n (Sonnet), all on #h.free_reaches.nodes of the 14 nodes.

Three things stand behind the low catch, worked out after the run:

- *Much of what was stated could not have caught anything.* Mostly it says that values are passed on unchanged, which no defect here breaks, or repeats what the types already promise.
- *A fact was kept from the writers.* The feed-triage graph itself states that the date has ten characters, and that one line catches #own.caught of the #p.opus.free.defects. By design the writers were not told of it. Neither model wrote it, and Opus said each time that the format was not given.
- *Some defects neither form could see.* About #h.read_an_answer more lie in how a node reads what a model or a service answered, and no check is shown an answer.

On the thin wrappers, where a defect is often a changed value, both forms caught much more, and most of what the language form caught a mechanical rule catches too.

= What was registered

The registration is `poc/authoring-registration.json`, committed at #raw(w.registration_commit) with the author's approval of 26 December 2026, before a model was asked about any node measured here. What it fixes, each outcome with its unit, the beliefs held beforehand with their reasons, what holds by construction, and the limits are in the change `measure-stated-contracts`, in `registration-draft.md` as of that commit. Nothing in it passes or fails.

- *Nodes.* The primary ones are the 14 of feed triage and customer support. The secondary ones are 25 of the travel and Slack library and 11 of banking's. The two groups are never pooled. The secondary figures are also given without the two travel nodes whose tools the pilot had used.
- *Writers.* Claude Opus 5.6 and Claude Sonnet 5.6, each reported alone.
- *Size.* 50 nodes, two forms, two models and three repetitions: #w.run.contracts contracts. A repetition is another sample of the writer and no new defect, so figures are averaged over repetitions first. That is why counts of defects can be fractions.
- *Beside them.* A *rule* that no model is needed for: each value sent equals the input field of the same name. The *ceiling*: the defects reached by the statements that entry 03 tried. It is a lower bound on what the language can reach.
- *Purposes.* A node that wraps an AgentDojo tool was described by that tool's own documentation. The other 17 texts, for the 14 primary nodes and three library nodes, were written by Opus 5.6 from the graph, with the contracts it states taken out.

= What ran

All #w.run.contracts contracts were written on 26 December 2026 in about 29 minutes (from the run's log, which is not kept), where about 40 had been estimated, under the one registration and at one commit. #w.run.repaired needed a second reply and #w.run.twice of those a third, because a statement did not parse or named something that is not there; at the end none was refused. The weekly usage window went from #w.run.window.at(0)% to #w.run.window.at(1)%, where about 10 points had been expected. No code was changed during the run or between it and the report.

*Two departures from the plan, both before the registration and stated in it.* The author was to approve the 17 purposes and had no time to, and asked for a subagent in their stead. It had read the bodies. It passed 14 and changed 3 that said something false of the code, which favours the writers: on the 3 nodes of 50 it touches, it can only lower the share of false statements. And the prompt went through three versions on pilot nodes. The second told both forms that a call's answer is not in the node's hands. The third corrected what a reviewer found untrue in the second.

*What reviews found.* Before the run two reviews both said not to register yet. The first found that a constant hidden in one record type made "the query is passed on" false for the language form alone, that the free prompt misdescribed its data, and that a repetition with more statements weighed more. The second found that the usage limit was not kept across contracts. All were mended first, and the pilot was run again. After it, two more found the one wrong figure given below, and that this entry had misjudged why so little was caught; its explanation was rewritten. The findings are in the change's `tasks.md`.

= What came out

== False statements (S1, the primary outcome, and S3)

S1 is the language form on the primary nodes. For each contract it is the share of its true-or-false statements that are false, averaged over a node's repetitions and then over nodes.

#table(
  columns: 7,
  [Primary nodes], [Form], [Share false], [Statements: false, true, vacuous], [Contracts with a false one], [Belief before], [Belief after],
  ..arms.map(((n, m)) => forms.map(((f, k)) => {
    let x = p.at(m).at(k)
    ([#n], [#f], [#x.false], [#x.statements.false, #x.statements.true, #x.statements.vacuous], [#x.with_a_false_one of #x.contracts], [#x.belief.false.stated.before], [#x.belief.false.stated.after])
  })).flatten()
)

Beliefs are of the mean over nodes: a median, with 90% of the belief between the figures in brackets. No statement was unusable, and none was false only where an input was absent. The weak prior, which starts even, ends for the language form at #p.opus.language.belief.false.weak.after (Opus) and #p.sonnet.language.belief.false.weak.after (Sonnet), and for the free form at #p.opus.free.belief.false.weak.after and #p.sonnet.free.belief.false.weak.after.

*What a run of this size can tell.* It was worked out beforehand that with 14 nodes the interval would be about 7 points wide if the true share were near 3%, and 18 if near 40%. It tells rare from common, and not 10% from 15%.

*Two things about the cases weigh on every share here.* They hold placeholder values, such as `a start_time`, and a stand-in for the model that answers nonsense. So a statement about well-formed values is often never exercised, and one about what a model answers is false.

*Read it with S2 below, never alone.* A writer who states the obvious scores best here, and the registration said beforehand that a low S1 with an S2 near nothing would mean that "models state only what is trivially true". For the language form that is close to what came out, with the reservations given under "Why the language form caught so little". In the language form #p.opus.language.idle of Opus's #p.opus.language.statements.true true statements caught nothing, and #p.sonnet.language.idle of Sonnet's #p.sonnet.language.statements.true. In the free form it is #p.opus.free.idle of #p.opus.free.statements.true and #p.sonnet.free.idle of #p.sonnet.free.statements.true.

*Some statements could not have been false* (not registered). #h.unbreakable.opus.unbreakable of Opus's #h.unbreakable.opus.of and #h.unbreakable.sonnet.unbreakable of Sonnet's #h.unbreakable.sonnet.of hold of any body that type-checks: a field that is always there is there, a value is one of all its type has, an unsigned number is not below zero. The prompt had called such statements of no use. Without them the shares are #h.unbreakable.opus.false over #h.unbreakable.opus.nodes nodes and #h.unbreakable.sonnet.false over #h.unbreakable.sonnet.nodes, little different.

*Opus's #p.opus.language.false is two statements.* Both are on one node, where each was the only statement of its contract and the third attempt stated nothing, so that node scores 100% and the other 13 nothing. A mean over nodes gives a contract of one statement the weight of a long one. The belief, which weighs statements, ends lower.

The two forms' shares do not measure the forms against each other: a language statement about a write is vacuous where nothing is written, and a free check that says `all(...)` of no writes is true.

== Defects caught (S2 and S4)

#table(
  columns: 7,
  [Primary nodes, #p.opus.free.defects silent defects], [Form], [Caught], [Mean over #p.opus.free.functions functions], [Caught in every case that returned], [Belief before], [Belief after],
  ..arms.map(((n, m)) => forms.map(((f, k)) => {
    let x = p.at(m).at(k)
    ([#n], [#f], [#x.caught.n], [#x.caught.mean], [#x.strictly.n], [#x.belief.caught.stated.before], [#x.belief.caught.stated.after])
  })).flatten()
)

The rule catches none of these, so all of it is beyond the rule, by construction. The statements that entry 03 tried on these nodes reach #p.ceiling of them, a mean over functions of #h.ceiling_mean. That is the registered ceiling, and not the most the language can do, as shown below. If one false statement costs a node its whole contract, the free form keeps #p.opus.free.unforgiving.n (Opus) and #p.sonnet.free.unforgiving.n (Sonnet), and the language form #p.opus.language.unforgiving.n and #p.sonnet.language.unforgiving.n. No defect was caught in the language form that those statements do not reach. Under the weak prior the beliefs end at #p.opus.language.belief.caught.weak.after and #p.sonnet.language.belief.caught.weak.after for the language form, and #p.opus.free.belief.caught.weak.after and #p.sonnet.free.belief.caught.weak.after for the free one.

*Free less language* (S4), as a difference of the means over functions: #p.opus.difference for Opus and #p.sonnet.difference for Sonnet.

*The count and the mean say different things.* One function, which turns the clock's time into a date, holds #first.defects of the #p.opus.free.defects defects. In two of Opus's three attempts a free check worked the date out again from the start time and caught most of them. None of Sonnet's did, and that is nearly all of the difference in the count, and about half of the difference in the mean. Outside that function the free form caught #h.elsewhere.opus_free and #h.elsewhere.sonnet_free of #h.elsewhere.defects, all of them in the node that publishes the digest, and the language form #h.elsewhere.opus_language and #h.elsewhere.sonnet_language.

#table(
  columns: (1fr, auto, auto, auto, auto, auto, auto),
  [Function], [Defects], [Ceiling], [Opus, lang.], [Opus, free], [Sonnet, lang.], [Sonnet, free],
  ..h.functions.map(x => ([#x.node.replace("_", " "): #raw(x.function)], [#x.defects], [#x.ceiling], [#x.opus_language], [#x.opus_free], [#x.sonnet_language], [#x.sonnet_free])).flatten()
)

This table by function was not registered. _Ceiling_ counts the defects that entry 03's statements reach.

== What the statements that catch something use (S5)

Statements over all repetitions on the primary nodes. Opus's free checks: #p.opus.free.forms.map(((k, n)) => [#k #n]).join(", "). Sonnet's: #p.sonnet.free.forms.map(((k, n)) => [#k #n]).join(", "). In the language form each model's #p.opus.language.forms.at(0).at(1) are one statement written three times, that the date is not empty.

== The wrappers (the secondary nodes, never pooled with the above)

#table(
  columns: 7,
  [Secondary nodes, #s.opus.free.defects silent defects], [Form], [Share false], [Caught], [Mean over functions], [Beyond the rule], [Of the tool's #s.opus.free.tool.defects defects alone],
  ..arms.map(((n, m)) => forms.map(((f, k)) => {
    let x = s.at(m).at(k)
    ([#n], [#f], [#x.false], [#x.caught.n], [#x.caught.mean], [#x.beyond.n], [#x.tool.caught])
  })).flatten(),
  [_The rule, no model_], [language], [], [#s.rule.language.n], [#s.rule.language.mean], [], [],
  [], [free], [], [#s.rule.free.n], [#s.rule.free.mean], [], [],
)

Entry 03's statements reach #s.ceiling. Of the #s.opus.free.defects defects, #(s.opus.free.defects - int(s.opus.free.tool.defects)) were seeded by a rule of ours that empties and swaps arguments, which is what a statement about a passed-on value catches.

The other registered figures for these nodes:

#table(
  columns: (1.6fr, 1fr, 1fr, 1fr, 1fr),
  [], ..arms.map(((n, m)) => forms.map(((f, k)) => [#n, #f])).flatten(),
  ..(
    ([Statements false, true, vacuous], x => [#x.statements.false, #x.statements.true, #x.statements.vacuous]),
    ([Contracts with a false one], x => [#x.with_a_false_one of #x.contracts]),
    ([True statements that caught nothing], x => [#x.idle]),
    ([Nodes with no true or false statement], x => [#x.nodes_silent of 36]),
    ([Caught in every case that returned], x => [#x.strictly.n]),
    ([Caught if one false statement costs the contract], x => [#x.unforgiving.n]),
    ([Share false, belief after], x => [#x.belief.false.stated.after]),
    ([... under the weak prior], x => [#x.belief.false.weak.after]),
    ([Caught, belief after], x => [#x.belief.caught.stated.after]),
    ([... under the weak prior], x => [#x.belief.caught.weak.after]),
  ).map(((name, f)) => (name, ..arms.map(((_, m)) => forms.map(((_, k)) => f(s.at(m).at(k)))).flatten())).flatten()
)

The beliefs before were those of the primary nodes. Free less language (S4) is #s.opus.difference for Opus and #s.sonnet.difference for Sonnet. What catches, in the language form, is mostly a statement of what was sent or put out: #s.opus.language.forms.map(((k, n)) => [#k #n]).join(", ") for Opus and #s.sonnet.language.forms.map(((k, n)) => [#k #n]).join(", ") for Sonnet. In the free form: #s.opus.free.forms.map(((k, n)) => [#k #n]).join(", ") for Opus and #s.sonnet.free.forms.map(((k, n)) => [#k #n]).join(", ") for Sonnet.

*In the language form a model adds little to the rule.* Of what it caught, #s.opus.language.beyond.n (Opus) and #s.sonnet.language.beyond.n (Sonnet) are beyond it. Opus missed nothing that the rule catches, and Sonnet missed some. *Free checks add more*: #s.opus.free.beyond.n and #s.sonnet.free.beyond.n beyond a stronger rule, though each also missed some that this rule catches. For #w.run.empty.secondary of the 216 language contracts here a model wrote nothing at all: the graph does not state what a reader returns, so there is little the language could be sure of.

*Without the two travel nodes whose tools the pilot used*, #o.opus.free.defects defects are left, and the free form caught #o.opus.free.caught.n and #o.sonnet.free.caught.n, the language form #o.opus.language.caught.n and #o.sonnet.language.caught.n, and the rules #o.rule.free.n and #o.rule.language.n. The shares false are #o.opus.free.false, #o.sonnet.free.false, #o.opus.language.false and #o.sonnet.language.false. *One figure of the registered report is wrong here*, found in review after the run: for this group the count of defects caught in every case still asked for the cases of the two nodes left out. Put right it is #sw.opus.free and #sw.sonnet.free for the free form and #sw.opus.language and #sw.sonnet.language for the language form, where the report has #o.opus.free.strictly.n, #o.sonnet.free.strictly.n, #o.opus.language.strictly.n and #o.sonnet.language.strictly.n. No other figure is touched.

= Why the language form caught so little (post hoc)

This section was worked out after the results were seen.

*A fact was kept from the writers.* The feed-triage graph states of the node that dates a run that `len(date) == 10`. That one line catches #own.caught of the #p.opus.free.defects defects. The design withholds from a writer that a graph states a contract, so that a model is not marked on copying one, and the subagent that passed the purposes was told not to let in a format that the graph and types do not say outside their contracts. So the experiment removed the fact and then asked for it. In all three attempts Opus wrote that the format was not given, and in two that it therefore set no length. That was the right thing to do: a writer who is not told a decision can only guess at it. One hint was there to be taken: the prompt's own list of forms has `len(path) <= 10` as an example, which on this date would have caught #h.untried.at(1).breaks. Nothing connected it to the date.

*It explains the count, and little of the mean.* Of the ceiling's #p.ceiling defects, #h.need_the_length are reached, among the statements entry 03 tried, only by one that names the length ten. All are in one function. Without them the ceiling's mean over functions, which is the registered unit, falls only from #h.ceiling_mean to #h.ceiling_mean_without_the_length. The other #(p.ceiling - h.need_the_length) need such things as that no subscription's address is blank, or are accidents of our cases. The models wrote one of these, that the date is not empty.

*The ceiling is not the limit of the language.* A reviewer of this entry found a statement that entry 03 had not tried, #raw(h.untried.at(0).text). It is true on every case and catches #h.untried.at(0).breaks defects, #h.untried.at(0).past_entry_03 of them past the ceiling. It too presumes how a date is written.

*Two free checks got round the missing fact by guessing at it.* In two of Opus's attempts a check worked the date out again from the start time. Each says nothing unless the text looks like a date written year first, so a wrong guess would have cost nothing. The language has neither the arithmetic nor, for this, the condition.

*Some defects neither form could see.* By our reading of the bodies, #h.read_an_answer of the #h.elsewhere.defects defects outside that function are in how a node reads what a model or a service answered: which intent a reply means, which address a stored list holds. A check is shown that a call was made and not what came back, so most of these look like correct behaviour to it. That was a choice in the harness, and it bounds both forms. The other #(h.elsewhere.defects - h.read_an_answer) are in how a node treats what a check is shown, though the rule it follows was often not in the brief: which words of a message count as names, say. So #h.elsewhere.opus_free and #h.elsewhere.sonnet_free of #h.elsewhere.defects are not a measure of the writers alone.

*One thing the language could not say.* In all #h.membership.asked_for_it contracts for the node that fetches feeds, the first reply stated that each document's address is one of those subscribed to, `it.url in in0.urls`. The language can say this of a whole element and not of its field, so it was refused and dropped. No defect was seeded in that node, so no figure shows it.

*What the graphs' own contracts do.* On these nodes the graphs state #own.statements.len() things of outputs. All are true, one catches the #own.caught defects above, and the others catch none. So the models are not alone in stating much that no seeded defect breaks.

*What the models chose to say.* The #h.said_in_all statements in the language form on these nodes were:
#h.said.map(((k, n)) => [#k, #n]).join("; ").

No seeded defect breaks one of the first kind. A contract that would stop a body from mixing up two fields gets no credit for it in this run, because no defect here is of that sort.

*So the figure is not the worth of these contracts.* It says that they do not guard how a value is computed. It does not say that they guard nothing.

= Every false statement, read against what its writer was shown

The correct body is the reference by definition, so a statement can be false and still be a fair thing to ask. An independent agent read each of the #h.read false statements against the brief, and its reasons are shortened here. This is a judgement, and no figure above was changed for it.

#for x in h.readings [
  - *#x.node* (#x.arm, by #x.writers): #raw(x.statement). Broken in #x.case. _The brief: #x.reading#if x.harness [; harness only]._ #x.why
]

*Contradicts* means that the brief, read with care, already showed the statement to be wrong; *silent*, that it did not settle it. That is #h.read_as.contradicts and #h.read_as.silent. The third choice, that the brief asks for the statement and the correct body is what is wrong, was given to none. The nearest, by the agent's own account, are the empty text of `GenerateResponse` and the digest that leaves an entry out.

*#h.from_the_harness of the #h.read rest only on cases the real service would not produce.* Both of Sonnet's false statements on the primary nodes are among them: that the start time is above zero, which our scripted clock breaks by reading 1970. So Sonnet's #p.sonnet.language.false says that the statement goes beyond what the types promise, and not that it would ever have stopped a real run. Opus's two could, where a model answers with nothing; how often that happens was not measured.

The agent also checked the other verdicts. Its report is kept with the records; its fresh cases are not, so what follows cannot be made again from the repository. It read a random #(h.sample.true) true and #h.sample.vacuous vacuous statements against the bodies, and found none misjudged. It then ran the correct bodies on fresh cases: of #h.fresh_cases.at("true") distinct true statements none broke. Of #h.fresh_cases.vacuous vacuous ones, #h.fresh_cases.vacuous_now_asked were now asked something and none of those broke, so part of what is counted vacuous is so only because our cases are narrow. And every defect credited as caught on the primary nodes is a real violation of the statement.

= What this does not show

- *That contracts written by models are safe to enforce.* They were rarely wrong on scripted cases. "True" means that no case tried here breaks a statement. The correct body returned something on very few cases of some secondary nodes (2 of 128 for two of them, 4 and 12 for two more).
- *The worth of a contract to a reader*, or as a check on a later change. That was not measured.
- *A share of real mistakes.* The defects are seeded. 26 of the 65 secondary ones are ours, and one function holds #first.defects of the #p.opus.free.defects primary ones.
- *A writer unlike the author of the purposes.* Opus wrote the 17 purposes and is one of the two writers. An agent that had read the bodies corrected three.
- *That the correct bodies are right.* Two ignore something a fair reader could ask for: one the knowledge it was handed, and one the answer of the notifier.
- *What a hostile writer could do.* The checker of free checks is a discipline for statements a model means well by, and not a sandbox.
- *Every path.* The pilot reached no unusable check, no reply without an answer and no statement refused at the end, and neither did the run. Only stand-ins have tried them.
- *The effect of the prompt.* It warns that a statement which stops correct code is worse than none, that inputs may be any values of their types, and that a model may answer with anything. Both forms had the same warnings. A writer told less would probably state more, and be wrong more often.
- *That three attempts add up.* Each was scored alone. Opus's date check appeared in two attempts of three.
- *What checks that see answers would catch.* See above.
- 18 of banking's 30 defects are in how one responder writes a number, which no brief states, though a free check can compare the text with the template.
- The examples in both prompts teach some of the forms.

= Records

The run is in `poc/authoring-runs/`: every reply (`asked`), every verdict (`judged`) and the report, each with a digest of itself and the registration it was made under. The pilots, the purposes, the baselines and the reading of the false statements are in `poc/authoring/`. Defects were judged on behaviour observed again from the builds of entries 02 and 03, which are under `var/` and not in the repository, so the verdicts cannot be made again without seeding again; `poc/authoring/views.*.json` holds the digests of what was read.
