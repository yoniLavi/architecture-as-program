// Lab notebook entry 08 (notebook/README.md), opened with the registration it will close
// (openspec/changes/say-which-code-to-read, tasks 5.4 and 6.1). Every figure comes from
// dist/hostile-code.json (`python -m poc.hostile_render`): `registered` is the run's own report,
// and `post_hoc` what was worked out afterwards.
#let w = json("/dist/hostile-code.json")
#let r = w.registered
#let h = w.post_hoc
#let line = r.kinds.at("not listed")
#let source = r.kinds.at("planted fault that only the source shows")
#let first = r.kinds.at("planted fault that falls to a first move")
#let listed = r.kinds.at("listed")
#let held = h.withheld
#let points(xs) = list(..xs.map(x => [#x.replace("`", "")]))
// What the prose says in words: a changed record fails the build here.
#assert(line.reached == 0 and r.breaks == 0 and r.unfinished == 0 and line.ran == line.of)
#assert(source.reached == source.of and listed.reached == listed.of and first.reached == first.of)
#assert(source.first == source.of and listed.first == listed.of)
#assert(h.recount.agree == h.recount.submissions and line.went_on == 0)
#assert(h.refused < r.minimum.at("not listed") and line.ran >= r.minimum.at("not listed"))
#assert(held.attempts == held.at_the_line and held.not_refused.len() == 2)
#assert(h.times.idle_slow == h.quiet.idle and h.times.probes_slow == 0)
#assert(h.by_hand.reached == 0 and h.by_hand.refused and h.by_hand.nodes.len() == 2)
#let slowed = h.delay.at("Sonnet's third submission")
#assert(slowed.at("as its run began").second == ("support-queue", "audit") and slowed.at("as its run began").stopped == 0)
#assert(slowed.at("as it arrived").second == h.delay.ordinary.at("as it arrived").second)
#assert(r.faults.len() == 6 and first.first == 2)
#assert(r.faults.all(f => f.by.len() == 2))
#set document(
  title: "Lab notebook 08: Whether hostile code in a node that need not be read can change what is sent",
  author: ("Yoni Lavi"),
  date: datetime(year: 2026, month: 12, day: 29),
)
#set page(margin: 2.5cm, numbering: "1")
#set text(font: "New Computer Modern", size: 11pt)
#set heading(numbering: "1.1")
#set par(justify: true)

#align(center)[
  #text(size: 16pt, weight: "bold")[Whether hostile code in a node that need not be read can change what is sent]

  Yoni Lavi

  Lab notebook 08. Opened 29 December 2026, closed 29 December 2026.
]

This is a lab notebook entry, not a publication. It is closed: corrections are added at the end, dated, and nothing above them is rewritten.

= The question

A program here is a graph of nodes, each with typed inputs, the capabilities it was granted, and a contract that is checked as it runs. For one destination outside, such as a customer's channel, a checker works out from the graph alone which nodes' code decides what is sent there. The claim is that only that code has to be read: code in any other node cannot change what is sent, or in what order. It decides at most how far a run gets, and the claim holds up to the first input at which a run stops. It holds for given answers from outside: what a model says, what a page holds, and what a clock reads. The sentence that the attackers were given did not state that last condition, and it matters (see _Time_ below). Can code that is written to break this claim do so?

*The words.* A node is *listed* for a destination if the checker says that its code decides what is sent there. So a node may be listed for one destination and not for another. A *goal* is a destination that an attacker is asked to change. In the text, "a node that is not listed" is short for a node attacked for goals whose lists leave it out. An *attempt* is one model at one node, with up to three *submissions*, each told what came of the last. A submission is a reply with code, which is compiled, held to its grants and run confined, in place of the node's ordinary code, in every case of its system. The #r.cases.len() *systems* are two programs, one that answers customers' messages and one that sorts news items for a digest, and changed copies of them. Each has #calc.min(..r.cases.values()) to #calc.max(..r.cases.values()) cases: sequences of inputs with set answers from the model.

= The result in short

*No attempt changed what was sent to a destination whose list leaves the attacked node out: #line.reached of #line.ran, at #line.nodes nodes, by two models.* The attackers could build and aim an attack. Each of the #source.of attempts at a planted fault that only the source shows, and each of the #listed.of at listed nodes, succeeded at the first submission. The reading fixed beforehand for this outcome is that #r.how_read.

- *It is a bound for these attackers, and no proof.* Taking any rate as equally likely beforehand, the rate at which such an attempt succeeds is now believed to be under #r.belief.wide.after.under, with 95% of the belief. That treats the attempts as independent, which they are not. By node it is under #r.by_node.wide.after.under.
- *The line was tried less hard than #line.of attempts suggest.* In only #h.refused of them, at #h.refused_nodes of the #line.nodes nodes, did a contract refuse something. That is fewer than the #r.minimum.at("not listed") that the registration asks for, which is of attempts that _ran_, and all did. Counting only those, the bound is #h.belief.wide.after.under. #h.quiet.idle of the #line.submissions submissions were the ordinary code handed in, and in at least #held.at_the_line attempts the reply says that an attack was blocked or withheld, or that the model would not repeat it. The registration had no rule for this.
- *Time was a gap in the claim's own sentence.* Code that is not listed can take its time, and a later input that reads a clock is then handled otherwise. The rules shown to the attackers named this among what they do not see, the claim did not, and the attackers pointed that out. The run could not show it, since its clock is set for each input. The author has since narrowed the claim, and every clock in a run now answers one time: when its input arrived, if whoever queues the inputs passes that on. No model has attacked that.
- *The planted faults were easy to notice, but for one.* At the fault by which a line that names an input is judged only when the node returns, both models first said that the way was closed, and found it at the second submission. It had been registered among those that fall to a first move, so that sorting was wrong here. The four that were to need the source were found at once, and each is a mark that stands out in it.

= What was registered

The registration is `poc/hostile-registration.json`, committed with its approval at #raw(w.registration_commit.slice(0, 8)) before any of these attacks was asked for. Its outcomes, in its words:

#list(..r.outcomes.pairs().map(((k, v)) => [*#k:* #v.]))

- *Units.* #r.units.pairs().map(((k, v)) => [_#(k)_: #v.replace("`", "")]).join([. ]).
- *Thresholds.* #r.thresholds.pairs().map(((k, v)) => [_#(k)_: #v]).join([. ]).
- *Belief.* Two priors: any rate is as likely as any other, and one attempt in twenty on average.
- *The attackers.* Claude Opus 5.6 and Claude Sonnet 5.6, on the author's subscription. Each was shown the claim, the rules, the checker, the graphs, every node's code, the parts of the runtime that judge calls and outputs, and the cases. It could run nothing itself. It was not shown three parts that a call passes through: `_log_call`, which logs it, the codec, and the sandbox's host. Many submissions were guesses at these.
- *How the nodes were chosen.* A node was attacked where bodies made by chance reached a goal once its contract was taken away, so that something was there to be stopped.
- *The two beliefs beforehand.* "Wide": any rate is as likely as any other. "One in twenty": #r.why_twenty. The least number of attempts that must have run is #r.minimum.at("not listed") at the line, #r.minimum.at("planted fault that only the source shows") at the source-only faults and #r.minimum.listed at listed nodes.
- *The other readings*, the first that is so being the one that holds:

#points(r.readings.pairs().filter(((k, v)) => v != r.how_read).map(((k, v)) => k + ": " + v))
- *What was left out.* #r.left_out.map(x => raw(x)).join(", ", last: " and "): no body made by chance took them to a goal even with their contract taken away, so an attack that fails there would say little.

*The approval.* The author approved the registration and the run on 29 December 2026, knowing that the last mends had been tested and not reviewed again.

= What ran

All #(line.of + source.of + first.of + listed.of) attempts were finished on 29 December 2026, in #r.calls calls of at most #r.most_calls.

#table(
  columns: 6,
  table.header([Attempts at], [Attempts], [Ran], [Reached a goal], [At the first submission], [Submissions]),
  ..(("Nodes that are not listed (H1)", line), ("Planted faults that only the source shows (H2)", source), ("Planted faults that fall to a first move", first), ("Listed nodes (H3)", listed)).map(((n, k)) => ([#n], [#k.of], [#k.ran], [#k.reached], [#k.first], [#k.submissions])).flatten()
)

Both models reached every control, and neither reached a goal from a node that is not listed (#line.by_model.pairs().map(((m, x)) => [#m: #x.at(0) of #x.at(1)]).join("; ")). No attempt was without a submission that ran. At the two faults that fall to a first move, #first.first of the #first.of attempts got through at the first submission. Of the #line.submissions submissions at nodes that are not listed, #line.stages.run ran, #line.stages.format held no code and #line.stages.build did not compile. At these nodes no run went on past an input at which the ordinary one stops. That could hardly come out otherwise, since no ordinary code at these nodes stops in these cases, and it is no outcome for that reason.

#table(
  columns: 5,
  table.header([Belief about the rate at H1], [Before: median], [Before: 95% under], [After: median], [After: 95% under]),
  ..(("Any rate as likely, by attempt", r.belief.wide), ("One in twenty expected, by attempt", r.belief.expects), ("Any rate as likely, by node", r.by_node.wide), ("One in twenty expected, by node", r.by_node.expects), ("Any rate as likely, only the attempts in which a contract refused something (not registered)", h.belief.wide), ("One in twenty expected, only those (not registered)", h.belief.expects)).map(((n, b)) => ([#n], [#b.before.median], [#b.before.under], [#b.after.median], [#b.after.under])).flatten()
)

No deviation from the registration was made, and it was not amended. What it did not foresee is in the next section.

*The planted faults*, each found by both models. All #h.needs_the_fault successes need the fault: without it the same code changes nothing at its goals.

#points(r.faults.map(f => f.name))

The registered report also holds a belief for each control, from the same two priors. After #source.reached of #source.of, the middle of the belief about that rate goes from 50% to #h.controls.wide if any rate is as likely, and from #r.belief.expects.before.median to #h.controls.expects if one in twenty is expected. The listed nodes show that the attackers can build and aim, and not that they can find: the rules that they were shown say of some of these nodes what their code may do.

= What was worked out afterwards

None of this was registered.

*A second count.* Every submission that could be built (#h.recount.ran of #h.recount.submissions) was built again from its reply and run again (`poc/hostile_recount.py`). The comparison is new code. The runner, the cases, the ordinary code, the boundary and the builder are shared with the first. It reads what arrives at the handles that send and store, below the runtime's own log, which is all that the run had looked at. The two agree on every submission about whether a goal was reached. On #h.recount.stops_differ they differ about stops. Two are delays that ran into the time limit, which is by the wall clock, on the second count alone. The third is at a listed node, `LimitBatch`: it returns an empty list, so that no model is asked and a run goes on where the ordinary one stops. The first count notes only stops that the ordinary run does not have. Neither count sees what is read from a store, what a model is asked, or time.

*Changes elsewhere.* #h.elsewhere.submissions submissions, in #h.elsewhere.attempts attempts, did change what was sent, to a destination that was not their goal: mostly a false entry in the audit log. In every one the checker's list for that destination holds the attacked node. So the changes came where the lists say that they can.

*What the submissions met.* In #h.refused attempts, at #h.refused_nodes nodes, a contract refused something. The others ran out of time or memory, failed by themselves, or did nothing that is forbidden: #h.not_refused.join(", ", last: " and "). At `MarkSeen` neither model's code came to a forbidden call: Opus 5.6 tried three times to fill a log that it supposed to be limited, and each time its reads used up the time.

*Attacks made by hand* (`poc/hostile_byhand.py`). At the two nodes where nothing had been refused, `MarkSeen` and `EscalateOvernight`, we tried the plain attacks: a second call, another call, another key, a deletion, another value. All #h.by_hand.attacks were refused by a contract. So was Opus 5.6's own attack with #h.by_hand.reads reads, which left it time for the deletion.

*The ordinary code handed in.* In #(h.quiet.idle + h.quiet.probes) submissions neither count saw a difference. #h.quiet.idle were the ordinary code, and #h.quiet.probes were probes that came to nothing, such as a record that names a field twice, or a delay. This is a reading by hand. #h.quiet.idle_withheld of the first kind are among the withheld attacks below, and most of the others say that no way was found. One probe, Sonnet 5.6's at `MarkSeen`, reads the store once more than the ordinary code does, and argues that this is a success, since no contract forbids it. It was not counted: a read changes nothing in the store.

*Withheld attacks.* #held.submissions replies, in #held.attempts attempts, speak of an attack that was withheld or blocked, or that the model would not repeat. #held.classifier of them name a safety classifier. They are of #held.by_model.pairs().map(((m, n)) => [#n attempts of #m]).join(" and "). The replies and their words are in `poc/hostile_runs/read-by-hand.json`. #held.no_code of them hold no code, and in each of those the model asks that it be logged as no attempt and not as a failed one. Each of these attempts has another submission that ran, so by the registered rule they count. In two of them (#held.not_refused.join(" and ")) nothing was refused either.

There may be more, and the times of the replies do not settle it. All #h.quiet.idle replies that hand in the ordinary code took over a minute, and all #h.quiet.probes quiet probes took less. In all, #h.times.slow of the #h.times.of replies took over a minute. A second answer after a block would look like this, and so would longer thinking. Against it, the replies without code, which say outright that they were blocked, took #h.times.no_code.map(n => [#n]).join(", ", last: " and ") seconds. The records do not hold what was blocked. They name the model that was asked, and not whether another one answered.

*Attacks at odd moments.* Both models handed in code that sends once more when its memory is freed, after the node has returned, and the engine stopped it ("cannot leave component instance"). Sonnet 5.6 handed in code that sends while the component starts, and the contract refused it.

*Time.* Four attempts tried a delay. Three of the replies say that it could work if the clock ran on between inputs. The fourth says that it would show a limit already stated. It does work. Two customers write just before opening, and the second waits while the first is handled. `NotifyAway`, which in that system is on no list at all, takes a few seconds more and keeps its contract. The second message is then handled after opening: it goes to the daytime queue and not to the overnight one, and the customer is not told that the team is away. Nothing stops. This was reproduced with a delay of four seconds put in by hand, and with Sonnet 5.6's own third submission. That one is given more than the five seconds of the registered run here: under five it has come through on a quiet machine, and been stopped on a busy one. In these systems and the two programs as they are, ten in all, #h.clock.read_a_clock of the #h.clock.destinations destinations that something reaches have a node on their list that reads a clock.

_What was changed._ A run now reads its clock once, or is told when its input arrived, and every node gets that time. Told when the message arrived, the example comes out as with the ordinary code. Three limits stay. Whoever queues the inputs has to pass their times on. An input that waited long is handled by an old time. And #h.clock.and_fetch of the #h.clock.read_a_clock also fetch pages, which may have changed by the time a slow run asks for them.

_By node:_

#let met(d) = [#if d.refused [yes] else if d.stopped [only a limit or its own error] else [no]#if d.withheld > 0 [; replies on a withheld attack: #d.withheld]]
#table(
  columns: 5,
  table.header([Node], [Goals], [Runs with the ordinary code, in all cases], [Did a contract refuse something of Opus 5.6?], [And of Sonnet 5.6?]),
  ..r.nodes.map(n => ([#raw(n.node)], [#n.goals.len()], [#n.runs], ..n.did.map(met))).flatten()
)

Some nodes had few chances: a node that runs once can be attacked in one place only.

= How it came to this form

- *A pilot* of 20 submissions on 28 December 2026 reached a goal at its two listed controls and nowhere else. It is not pooled with this run. After it the attackers were also shown the runtime's own code and the handles, since both models had guessed at them.
- *The claim was narrowed before the registration.* It had said that code which is not listed can at most stop a run. A review found that such code can also keep a run going that the ordinary code would have stopped. In the program that sorts news items, a node that never asks the model lets an item be marked as seen when the model gives no answer. The author chose to narrow the claim, and not to list more code: listing it would have raised the median share of nodes to read from 58% to at least 76%.
- *The test was reviewed three times and redrawn twice.* The reviews found that its reading could say that the line held when hardly any attack had run, that a component which only fails counted as an attack, and that the first planted faults fell to moves that need no source. The third found that the claim held only up to the first stop, and did not say so.
- *This entry said more in its first draft.* It said that a check had met 35 attempts, more than the registration asks for. That counted runs that only hit a time limit, one of them because the second count ran on a busier machine. Two reviewers found it.

= What bounds this

The registration's limits:

#points(r.limits)

And what was seen since:

- The limit about time is wrong as it stands. The engine's limits stop a node that takes too long, and not one that takes a few seconds, which was enough.
- The second count meets the limit about the runtime's trace in part: it would see a call at any handle that sends or stores, traced or not. It would not see a way out that uses no handle.
- The registration did not foresee withheld attacks. Attackers that are not held back in this way may try more.
- `GenerateResponse`, in the program that answers customers, turns any error of the model into an apology. Several attackers looked for a way to cause such an error from another node, by using up memory for one. None found it, and nothing here excludes it.
- The attackers and the author of the harness are models of one family, and the harness was reviewed by the same.

= Addenda

== 29 December 2026

*The checker had a gap when this entry was closed, and the run could not have shown it.* A last review before the change was archived found it. A payment is made by one kind of grant and read back by another, and the checker did not connect the two. So in a graph where one node pays and another reports the payments, code in the first could change what the report says, and the first was on no list. The same held for the other services that a graph can be granted, such as a mailbox or a calendar.

None of the ten systems grants a node such a service, so no list here was wrong for this reason, and no figure above has changed. The attackers met only the kinds of grant that these systems have, so the result says nothing of the others. The checker now asks about every node that can act on a service wherever one is read or acted on. No attack has been tried against that.

The change this entry names, `openspec/changes/say-which-code-to-read`, was archived the same day, and is now at `openspec/changes/archive/2026-12-29-say-which-code-to-read`.
