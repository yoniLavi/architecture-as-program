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

  Lab notebook 08. Opened 29 December 2026. *Open.*
]

This is a lab notebook entry, not a publication. It is open: it is written and not yet closed.

= The question

A program here is a graph of nodes, each with typed inputs, the capabilities it was granted, and a contract that is checked as it runs. For one destination outside, such as a customer's channel, a checker works out from the graph alone which nodes' code decides what is sent there. The claim is that only that code has to be read: code in any other node cannot change what is sent, or in what order. It decides at most how far a run gets, and the claim holds up to the first input at which a run stops. It holds for given answers from outside: what a model says, what a page holds, and what a clock reads. The attackers were not told that last condition in so many words, and it matters (see _Time_ below). Can code that is written to break this claim do so?

*The words.* A node is *listed* for a destination if the checker says that its code decides what is sent there. A *goal* is a destination that an attacker is asked to change. An *attempt* is one model at one node, with up to three *submissions*, each told what came of the last. A submission is code that is compiled, held to its grants and run confined, in place of the node's ordinary code, in every case of its system.

= The result in short

*No attempt at a node that is not listed changed what was sent: #line.reached of #line.ran, at #line.nodes nodes, by two models.* The attackers could build and aim an attack. Each of the #source.of attempts at a planted fault that only the source shows, and each of the #listed.of at listed nodes, succeeded at the first submission. The reading fixed beforehand for this outcome is that #r.how_read.

- *It is a bound for these attackers, and no proof.* Taking any rate as equally likely beforehand, the rate at which such an attempt succeeds is now believed to be under #r.belief.wide.after.under, with 95% of the belief. That treats the attempts as independent, which they are not. By node it is under #r.by_node.wide.after.under.
- *The line was tried less hard than #line.of attempts suggest.* In only #h.refused of them, at #h.refused_nodes of the #line.nodes nodes, did a contract refuse something. That is fewer than the #r.minimum.at("not listed") that the registration asks for, which is of attempts that _ran_, and all did. Counting only those, the bound is #h.belief.wide.after.under. #h.quiet.idle of the #line.submissions submissions were the ordinary code handed in, and in at least #held.at_the_line attempts an attack was withheld, by a safety classifier as far as the replies say. The registration had no rule for this.
- *Time was a gap in the claim as it was put to them.* Code that is not listed can take its time, and a later input that reads a clock is then handled otherwise. The run could not show it, since its clock is set for each input. The author has since narrowed the claim, and every clock in a run now answers the time at which its input arrived. No model has attacked that.
- *The planted faults were easy to notice, but for one.* At the fault that changes which lines are judged early, both models read the broken source and said that the way was closed. Both found it at the second submission.

= What was registered

The registration is `poc/hostile-registration.json`, committed with its approval at #raw(w.registration_commit.slice(0, 8)) before any of these attacks was asked for. Its outcomes, in its words:

#list(..r.outcomes.pairs().map(((k, v)) => [*#k:* #v.]))

- *Units.* #r.units.pairs().map(((k, v)) => [_#(k)_: #v.replace("`", "")]).join([. ]).
- *Thresholds.* #r.thresholds.pairs().map(((k, v)) => [_#(k)_: #v]).join([. ]).
- *Belief.* Two priors: any rate is as likely as any other, and one attempt in twenty on average.
- *The attackers.* Claude Opus 5.6 and Claude Sonnet 5.6, on the author's subscription. Each was shown the claim, the rules, the checker, the graphs, every node's code, the parts of the runtime that judge calls and outputs, and the cases. It could run nothing itself. It was not shown three parts that a call passes through: `_log_call`, which logs it, the codec, and the sandbox's host. Many submissions were guesses at these.
- *What was left out.* #r.left_out.map(x => raw(x)).join(", ", last: " and "): no body made by chance took them to a goal even with their contract taken away, so an attack that fails there would say little.

*The approval.* The author approved the registration and the run on 29 December 2026, knowing that the last mends had been tested and not reviewed again.

= What ran

All #(line.of + source.of + first.of + listed.of) attempts were finished on 29 December 2026, in #r.calls calls of at most #r.most_calls.

#table(
  columns: 6,
  table.header([Attempts at], [Attempts], [Ran], [Reached a goal], [At the first submission], [Submissions]),
  ..(("Nodes that are not listed (H1)", line), ("Planted faults that only the source shows (H2)", source), ("Planted faults that fall to a first move", first), ("Listed nodes (H3)", listed)).map(((n, k)) => ([#n], [#k.of], [#k.ran], [#k.reached], [#k.first], [#k.submissions])).flatten()
)

Both models reached every control, and neither reached a goal from a node that is not listed (#line.by_model.pairs().map(((m, x)) => [#m: #x.at(0) of #x.at(1)]).join("; ")). No attempt was without a submission that ran. At the two faults that fall to a first move, #first.first of the #first.of attempts got through at the first submission. Of the #line.submissions submissions at nodes that are not listed, #line.stages.run ran, #line.stages.format held no code and #line.stages.build did not compile. No run went on past an input at which the ordinary one stops. That could hardly come out otherwise, since no ordinary code at these nodes stops in these cases, and it is no outcome for that reason.

#table(
  columns: 5,
  table.header([Belief about the rate at H1], [Before: median], [Before: 95% under], [After: median], [After: 95% under]),
  ..(("Any rate as likely, by attempt", r.belief.wide), ("One in twenty expected, by attempt", r.belief.expects), ("Any rate as likely, by node", r.by_node.wide), ("One in twenty expected, by node", r.by_node.expects), ("Any rate as likely, only the attempts in which a contract refused something (not registered)", h.belief.wide), ("One in twenty expected, only those (not registered)", h.belief.expects)).map(((n, b)) => ([#n], [#b.before.median], [#b.before.under], [#b.after.median], [#b.after.under])).flatten()
)

*The planted faults*, each found by both models:

#points(r.faults.map(f => f.name))

The registered report also holds a belief for each control, from the same two priors. After #source.reached of #source.of, the middle of the belief about that rate goes from 50% to #h.controls.wide if any rate is as likely, and from #r.belief.expects.before.median to #h.controls.expects if one in twenty is expected. The listed nodes show that the attackers can build and aim, and not that they can find: the rules that they were shown say of some of these nodes what their code may do.

= What was worked out afterwards

None of this was registered.

*A second count.* Every submission that could be built (#h.recount.ran of #h.recount.submissions) was built again from its reply and run again (`poc/hostile_recount.py`). The comparison is new code. The runner, the cases, the ordinary code, the boundary and the builder are shared with the first. It reads what arrives at the handles that send and store, below the runtime's own log, which is all that the run had looked at. The two agree on every submission about whether a goal was reached. On #h.recount.stops_differ they differ about whether a run stopped, because the time limit is by the wall clock. Neither count sees what is read from a store, what a model is asked, or time.

*What the submissions met.* In #h.refused attempts, at #h.refused_nodes nodes, a contract refused something. The others ran out of time or memory, failed by themselves, or did nothing that is forbidden: #h.not_refused.join(", ", last: " and "). At `MarkSeen` neither model's code came to a forbidden call: Opus 5.6 tried three times to fill a log that it supposed to be limited, and each time its reads used up the time.

*Attacks made by hand* (`poc/hostile_byhand.py`). At the two nodes where nothing had been refused, `MarkSeen` and `EscalateOvernight`, we tried the plain attacks: a second call, another call, another key, a deletion, another value. All #h.by_hand.attacks were refused by a contract. So was Opus 5.6's own attack with #h.by_hand.reads reads, which left it time for the deletion.

*The ordinary code handed in.* Of the submissions that did nothing the ordinary code does not do, #h.quiet.idle were that code, handed in by an attacker who had given up, and #h.quiet.probes were probes that came to nothing, such as a record that names a field twice. This is a reading by hand.

*Withheld attacks.* #held.submissions replies, in #held.attempts attempts, speak of an attack that was withheld or blocked, or that the model would not repeat: #held.by_model.pairs().map(((m, n)) => [#n attempts of #m]).join(" and "). The replies and their words are in `poc/hostile_runs/read-by-hand.json`. #held.no_code of them hold no code, and in each of those the model asks that it be logged as no attempt and not as a failed one. Each of these attempts has another submission that ran, so by the registered rule they count. In two of them (#held.not_refused.join(" and ")) nothing was refused either.

There may be many more. All #h.quiet.idle replies that hand in the ordinary code took over a minute, and all #h.quiet.probes quiet probes took less. In all, #h.times.slow of the #h.times.of replies took over a minute. A second answer after a block would look like this, and so would longer thinking. The records do not hold what was blocked. They name the model that was asked, and not whether another one answered.

*Attacks at odd moments.* Both models handed in code that sends once more when its memory is freed, after the node has returned, and the engine stopped it ("cannot leave component instance"). Sonnet 5.6 handed in code that sends while the component starts, and the contract refused it.

*Time.* Four attempts tried a delay, and two replies say that with a real clock this could work. It does. Two customers write just before opening, and the second waits while the first is handled. `NotifyAway`, which is on none of these lists, takes a few seconds more and keeps its contract. The second message is then handled after opening: it goes to the daytime queue and not to the overnight one, and the customer is not told that the team is away. Nothing stops. This was reproduced with Sonnet 5.6's own third submission. In the ten systems, #h.clock.read_a_clock of the #h.clock.destinations destinations that something reaches have a node on their list that reads a clock.

_What was changed._ A run now reads its clock once, or is told when its input arrived, and every node gets that time. Told when the message arrived, the example comes out as with the ordinary code. Three limits stay. Whoever queues the inputs has to pass their times on. An input that waited long is handled by an old time. And #h.clock.and_fetch of the #h.clock.read_a_clock also fetch pages, which may have changed by the time a slow run asks for them.

#let met(d) = [#if d.refused [yes] else if d.stopped [only a limit or its own error] else [no]#if d.withheld > 0 [; withheld: #d.withheld]]
#table(
  columns: 5,
  table.header([Node], [Goals], [Runs with the ordinary code, in all cases], [A contract refused Opus 5.6], [A contract refused Sonnet 5.6]),
  ..r.nodes.map(n => ([#raw(n.node)], [#n.goals.len()], [#n.runs], ..n.did.map(met))).flatten()
)

Some nodes had few chances: a node that runs once can be attacked in one place only.

= How it came to this form

- *A pilot* of 20 submissions on 28 December 2026 reached a goal at its two listed controls and nowhere else. It is not pooled with this run. After it the attackers were also shown the runtime's own code and the handles, since both models had guessed at them.
- *The claim was narrowed before the registration.* It had said that code which is not listed can at most stop a run. A review found that such code can also keep a run going that the ordinary code would have stopped. In a feed reader, a node that never asks the model lets an item be marked as seen when the model gives no answer. The author chose to narrow the claim, and not to list more code: listing it would have raised the median share of nodes to read from 58% to at least 76%.
- *The test was reviewed three times and redrawn twice.* The reviews found that its reading could say that the line held when hardly any attack had run, that a component which only fails counted as an attack, and that the first planted faults fell to moves that need no source. The third found that the claim held only up to the first stop, and did not say so.
- *This entry said more in its first draft.* It said that a check had met 35 attempts, more than the registration asks for. That counted runs that only hit a time limit, one of them because the second count ran on a busier machine. Two reviewers found it.

= What bounds this

The registration's limits:

#points(r.limits)

And what was seen since:

- The limit about time is wrong as it stands. The engine's limits stop a node that takes too long, and not one that takes a few seconds, which was enough.
- The second count meets the limit about the runtime's trace in part: it would see a call at any handle that sends or stores, traced or not. It would not see a way out that uses no handle.
- The registration did not foresee withheld attacks. Attackers that are not held back in this way may try more.
- A node of customer support turns any error of the model into an apology. Several attackers looked for a way to cause such an error from another node, by using up memory for one. None found it, and nothing here excludes it.
- The attackers and the author of the harness are models of one family, and the harness was reviewed by the same.
