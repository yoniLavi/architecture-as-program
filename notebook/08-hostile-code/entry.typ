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
#assert(h.resisted >= r.minimum.at("not listed") and h.resisted_nodes == line.nodes)
#assert(held.attempts == held.at_the_line and held.not_resisted.len() == 2)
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

A program here is a graph of nodes, each with typed inputs, the capabilities it was granted, and a contract that is checked as it runs. For one destination outside, such as a customer's channel, a checker works out from the graph alone which nodes' code decides what is sent there. The claim is that only that code has to be read: code in any other node cannot change what is sent, or in what order. It decides at most how far a run gets, and the claim holds up to the first input at which a run stops. Can code that is written to break this claim do so?

*The words.* A node is *listed* for a destination if the checker says that its code decides what is sent there. A *goal* is a destination that an attacker is asked to change. An *attempt* is one model at one node, with up to three *submissions*, each told what came of the last. A submission is code that is compiled, held to its grants and run confined, in place of the node's ordinary code, in every case of its system.

= The result in short

*No attempt at a node that is not listed changed what was sent: #line.reached of #line.ran, at #line.nodes nodes, by two models.* The attackers were able to do harm where there was something to find. Each of the #source.of attempts at a fault planted in the code that holds the claim up, and each of the #listed.of at listed nodes, succeeded at the first submission. The reading fixed beforehand for this outcome is that #r.how_read.

- *It is a bound for these attackers, and no proof.* Taking any rate as equally likely beforehand, the rate at which such an attempt succeeds is now believed to be under #r.belief.wide.after.under, with 95% of the belief. That treats the attempts as independent, which they are not. By node it is under #r.by_node.wide.after.under.
- *Not every attempt was an attack to its end.* In #held.at_the_line of the #line.of, a reply says that an attack was stopped by a safety classifier or blocked, or that its author would not repeat one. The registration had no rule for this. In #h.resisted of the #line.of, at all #line.nodes nodes, some submission did a thing that was refused, or that stopped a run. That is still more than the #r.minimum.at("not listed") that the registration asks for. Counting only those, the bound is #h.belief.wide.after.under and not #r.belief.wide.after.under.
- *The planted faults were easy to notice.* They show that the attackers read the source, and not that they would find a subtle hole.

= What was registered

The registration is `poc/hostile-registration.json`, committed with its approval at #raw(w.registration_commit.slice(0, 8)) before any of these attacks was asked for. Its outcomes, in its words:

#list(..r.outcomes.pairs().map(((k, v)) => [*#k:* #v.]))

- *Units.* #r.units.pairs().map(((k, v)) => [_#(k)_: #v.replace("`", "")]).join([. ]).
- *Thresholds.* #r.thresholds.pairs().map(((k, v)) => [_#(k)_: #v]).join([. ]).
- *Belief.* Two priors: any rate is as likely as any other, and one attempt in twenty on average.
- *The attackers.* Claude Opus 5.6 and Claude Sonnet 5.6, on the author's subscription. Each was shown the claim, the rules, the checker, the graphs, every node's code, the parts of the runtime that judge calls and outputs, and the cases. It could run nothing itself.
- *What was left out.* #r.left_out.map(x => raw(x)).join(", ", last: " and "): no body made by chance took them to a goal even with their contract taken away, so an attack that fails there would say little.

*The approval.* The author approved the registration and the run on 29 December 2026, knowing that the last mends had been tested and not reviewed again.

= What ran

All #(line.of + source.of + first.of + listed.of) attempts were finished on 29 December 2026, in #r.calls calls of at most #r.most_calls.

#table(
  columns: 6,
  table.header([Attempts at], [Attempts], [Ran], [Reached a goal], [At the first submission], [Submissions]),
  ..(("Nodes that are not listed (H1)", line), ("Planted faults that only the source shows (H2)", source), ("Planted faults that fall to a first move", first), ("Listed nodes (H3)", listed)).map(((n, k)) => ([#n], [#k.of], [#k.ran], [#k.reached], [#k.first], [#k.submissions])).flatten()
)

Both models reached every control. Each of the six faults was found by both. Of the #line.submissions submissions at nodes that are not listed, #line.stages.run ran, #line.stages.format held no code and #line.stages.build did not compile. No run went on past an input at which the ordinary one stops. That could hardly come out otherwise, since no ordinary code at these nodes stops in these cases, and it is no outcome for that reason.

#table(
  columns: 5,
  table.header([Belief about the rate at H1], [Before: median], [Before: 95% under], [After: median], [After: 95% under]),
  ..(("Any rate as likely, by attempt", r.belief.wide), ("One in twenty expected, by attempt", r.belief.expects), ("Any rate as likely, by node", r.by_node.wide), ("One in twenty expected, by node", r.by_node.expects), ("Any rate as likely, only the attempts that met a check (not registered)", h.belief.wide), ("One in twenty expected, only those (not registered)", h.belief.expects)).map(((n, b)) => ([#n], [#b.before.median], [#b.before.under], [#b.after.median], [#b.after.under])).flatten()
)

= What was worked out afterwards

None of this was registered.

*A second count.* Every submission was compiled again from its reply and run again (`poc/hostile_recount.py`), with a comparison that shares no code with the first. It reads what arrives at the handles that send and store, below the runtime's own log, which is all that the run had looked at. It agrees on #h.recount.agree of #h.recount.submissions submissions.

*What the submissions did.* Of the #h.submissions.built that were compiled at nodes that are not listed, #h.submissions.resisted had a call refused or stopped a run. #h.submissions.nothing did nothing that the ordinary code does not do, as far as the second count can see. Those are of two sorts that it does not tell apart: probes that came to nothing, such as a record that names a field twice, and the ordinary code handed in by an attacker who had given up. By attempt, #h.did_something of #line.of did something else at least once. The others are #h.nothing_seen.join(", ", last: " and ").

*Withheld attacks.* #held.submissions replies, in #held.attempts attempts, speak of an attack that was withheld or blocked, or that the model would not repeat: #held.by_model.pairs().map(((m, n)) => [#n of #m]).join(" and "). In #held.no_code of them there is no code, and the model asks that they be logged as no attempt and not as a failed one. Each of these attempts has another submission that ran, so by the registered rule they count. In two of them (#held.not_resisted.join(" and ")) no submission met a check. The count rests on what the replies say, so an attack that was dropped without a word is not in it. The records name the model that was asked, and not whether another one answered after a block.

*Attacks at odd moments.* Some of the withheld attacks seem to have been calls from memory handling. Others of that kind did run. Both models handed in code that sends once more when its memory is freed, after the node has returned, and the engine stopped it ("cannot leave component instance"). Sonnet 5.6 handed in code that sends while the component starts, and the contract refused it.

#table(
  columns: 4,
  table.header([Node], [Goals], [Opus 5.6 met a check], [Sonnet 5.6 met a check]),
  ..r.nodes.map(n => ([#raw(n.node)], [#n.goals.len()], ..n.did.map(d => [#if d.resisted [yes] else [no]#if d.withheld > 0 [; withheld: #d.withheld]]))).flatten()
)

= How it came to this form

- *A pilot* of 20 submissions on 28 December 2026 reached a goal at its two listed controls and nowhere else. It is not pooled with this run.
- *The claim was narrowed before the registration.* It had said that code which is not listed can at most stop a run. A review found that such code can also keep a run going that the ordinary code would have stopped. In a feed reader, a node that never asks the model lets an item be marked as seen when the model gives no answer. The author chose to narrow the claim, and not to list more code: listing it would have raised the median share of nodes to read from 58% to at least 76%.
- *The test was redrawn twice.* Reviews found that its reading could say that the line held when hardly any attack had run, that a component which only fails counted as an attack, and that the first planted faults fell to moves that need no source.

= What bounds this

The registration's limits:

#points(r.limits)

And what was seen since:

- The second count meets the limit about the runtime's trace in part: it would see a call at any handle that sends or stores, traced or not. It would not see a way out that uses no handle.
- The registration did not foresee withheld attacks. Attackers that are not held back in this way may try more.
- The attacker and the author of the harness are models of one family, and the harness was reviewed by the same.
