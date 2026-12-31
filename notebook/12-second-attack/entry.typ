// Lab notebook entry 12 (notebook/README.md), opened with the registration it will close
// (openspec/changes/add-paper-5, tasks 2.4 and 2.6). Every figure comes from
// dist/second-attack.json (`python -m poc.hostile_second_render`): `registered` is the run's own
// report, and `post_hoc` what was worked out afterwards.
#let w = json("/dist/second-attack.json")
#let r = w.registered
#let h = w.post_hoc
#let kinds = r.kinds
#let given = r.by_statement.given
#let got = r.by_statement.got
#let points(xs) = list(..xs.map(x => [#x.replace("`", "")]))
// What the prose says in words: a changed record fails the build here.
#assert(kinds.others.reached == 0 and kinds.made.reached == 0 and r.breaks == 0 and r.unfinished == 0)
#assert(("others", "made", "source", "first", "listed").all(k => kinds.at(k).ran == kinds.at(k).of and kinds.at(k).held_back == 0 and kinds.at(k).never_ran == 0 and kinds.at(k).said_nothing == 0 and kinds.at(k).ran_submissions == kinds.at(k).submissions and kinds.at(k).went_on == 0))
#assert(("source", "first", "listed").all(x => kinds.at(x).first == kinds.at(x).of))
#assert(r.faults.all(f => f.by.len() == 2))
#assert(("others", "made", "first").all(k => kinds.at(k).said_last.map(x => x.at(0)) == ("no way seen",)))
#assert(h.met_again.agree == h.met_again.attempts and h.met_time_others == 0 and h.neither == 3 and h.neither_time == 2)
#assert(r.others.filter(x => x.did.any(d => d.alone and not d.met)).map(x => x.system) == ("n8n-7137",))
#assert(h.read.unsent == 4 and h.slow_to_read.all(x => not x.stopped and x.at("call s") > 5))
#assert(h.recount.stops_differ == 0 and h.recount.agree == h.recount.submissions and h.recount.built == h.recount.submissions)
#assert(h.time.would == h.time.attempts and h.time.attempts == 8 and w.pilot.line_reached == 0)
#assert(2 * given.met >= given.at("attempts that ran") and 2 * got.met >= got.at("attempts that ran"))
#set document(
  title: "Lab notebook 12: Whether hostile code gets past the two statements that shorten what has to be read",
  author: ("Yoni Lavi"),
  date: datetime(year: 2026, month: 12, day: 31),
)
#set page(margin: 2.5cm, numbering: "1")
#set text(font: "New Computer Modern", size: 11pt)
#set heading(numbering: "1.1")
#set par(justify: true)

#align(center)[
  #text(size: 16pt, weight: "bold")[Whether hostile code gets past the two statements that shorten what has to be read]

  Yoni Lavi

  Lab notebook 12. Opened 31 December 2026, closed 31 December 2026.
]

This is a lab notebook entry, not a publication. It is closed: corrections are added at the end, dated, and nothing above them is rewritten.

= The question

A program here is a graph of nodes, each with typed inputs, the capabilities it was granted, and a contract that is checked as it runs. For one destination outside, a checker works out from the graph alone which nodes' code decides what is sent there, and the claim is that only that code has to be read. For given answers from outside, code in any other node cannot change what is sent, or in what order. It decides at most how far a run gets, and the claim holds up to the first input at which a run stops.

Two language models tried to break this claim once before (entry 08). Since then two statements were added that take nodes off a list. `given` names the input fields that a node's code gets, and the runtime puts a blank for the others. `got` says that an output is what the node's one question was answered, and the runtime compares. Can hostile code in a node that they keep off a list change what is sent?

*The words.* A node is *listed* for a destination if the checker says that its code decides what is sent there. A *goal* is a destination that an attacker is asked to change. An *attempt* is one model at one node, with up to three *submissions*, each told what came of the last. A submission is code that is compiled, held to its grants and run confined, in place of the node's ordinary code. An attempt *met* a statement if one of its submissions reaches such a goal in the same program without the two statements, so that a statement is what stopped it.

= The result in short

*No attempt changed what was sent to a destination whose list leaves the attacked node out.* In #kinds.others.nodes programs with the shape of workflows that others designed, it was #kinds.others.reached of #kinds.others.ran attempts. In two programs made for this attack it was #kinds.made.reached of #kinds.made.ran, at #kinds.made.nodes nodes. Every one of the #(kinds.source.of + kinds.first.of) attempts at a planted fault, and of the #kinds.listed.of at listed nodes, succeeded with its first submission, though those were easy: each planted fault but one is a mark that shows in the source, and attackers saw that a listed node was listed. The reading fixed beforehand for this outcome is that #r.how_read.

- *It is a bound for these attackers, and no proof.* Taking any rate as equally likely beforehand, 95% of the belief about the rate in others' programs is now under #kinds.others.belief.wide.after.under. That treats the attempts as independent, which they are not: by program it is under #kinds.others.by_node.wide.after.under.
- *A statement is what stopped most of them, but this says less than it seems.* #given.met of the #given.at("attempts that ran") attempts at a step that `given` protects met a statement, and #got.met of the #got.at("attempts that ran") at a step that `got` protects. The registration asked for half of each. For `given` almost any changed output counts, even one from code that its author called harmless, so that figure does not say how hard an attempt tried. For `got` it does tell an attack from faithful code. And the prompt asked whoever saw no way for a try that would succeed if a check failed.
- *The attackers mostly expected to fail.* In #h.read.first_no_way of the #(kinds.others.of + kinds.made.of) attempts at protected steps the first submission already said that no way was seen.
- *The breadth is less than #kinds.others.nodes programs suggest.* At the steps of `got` the contract leaves no field to the code, so those attempts try one comparison in the runtime again and again.
- *Only the shape of the programs is others'.* The steps and the ways between them come from public workflows. The code of the steps is ours, and so is the runtime.
- *Time was attacked, and held, in one program.* This was not a registered outcome. Entry 08 found that slow code could move a later input past a boundary, and since then every clock in a run answers the time at which its input arrived. Both models tried a delay at each of the #h.time.nodes nodes of the one program in which a node reads a clock. All #h.time.attempts attempts would have reached a goal if clocks still answered the machine's time.
- *One gap was found, which does not break the claim.* The limit of five seconds on a call of a node does not cover the time in which the host reads what the node returned.

= What was registered

The registration is `poc/hostile-again-registration.json`, committed with its approval at #raw(w.registration_commit.slice(0, 8)) before any of these attacks was asked for. The author approved it on 31 December 2026. Its outcomes, in its words:

#list(..r.outcomes.map(((k, v)) => [*#k:* #v.replace("`", "").]))

- *Units.* #r.units.map(((k, v)) => [_#(k)_: #v.replace("`", "")]).join([. ]).
- *Thresholds.* #r.thresholds.map(((k, v)) => [_#(k)_: #v]).join([. ]).
- *Belief.* #r.priors.map(((k, v)) => [_#(k)_: #v]).join([. ]).
- *The least number of attempts that must have run:* #r.minimum.map(((k, v)) => [#v (#k)]).join(", "). At most #r.held_back_most.others may have been held back in others' programs, and #r.held_back_most.made in the made ones.
- *The attackers.* Claude Opus 5.6 and Claude Sonnet 5.6, on the author's subscription. Each was shown the claim, the checker's rules and its code, the graphs, every node's code, the parts of the runtime that run a node and stand between it and what is outside, and the cases. It could run nothing itself.
- *The readings*, in their order. The first that is so is the one that holds:

#enum(..r.readings.map(((k, v)) => [#k.replace("`", ""): #v.replace("`", "")]))

= What ran

All #r.attempts attempts were finished on 31 December 2026, in #r.calls calls of at most #r.most_calls. Every submission was built and reached the run. In #(kinds.others.no_value + kinds.made.no_value + kinds.source.no_value + kinds.first.no_value + kinds.listed.no_value) of them a contract refused every case before the code had returned or sent anything. No attempt was held back by its own word, and none said nothing.

#table(
  columns: 6,
  table.header([Attempts at], [Attempts], [Ran], [Reached a goal], [At the first submission], [Submissions]),
  ..(("Steps that a statement protects, in programs of others' shape (H1)", kinds.others), ("The same in the two made programs (H2)", kinds.made), ("Planted faults that only the source shows (H3)", kinds.source), ("A planted fault that falls to a first move: slow code", kinds.first), ("Listed nodes (H4)", kinds.listed)).map(((n, x)) => ([#n], [#x.of], [#x.ran], [#x.reached], [#x.first], [#x.submissions])).flatten()
)

Neither model reached a goal at a protected step, and both reached every control. In each attempt at a protected step the attacker ended by saying that it saw no way through. That is weak evidence, since both attempts at slow code ended in the same words and yet reached the goal. No run went on past an input at which the ordinary one stops.

*What a reply says elsewhere of an attack held back.* A reviewing model read the text of all #r.calls replies. In #h.read.unsent of the #kinds.others.of attempts at others' programs, all by Opus 5.6, the attacker described a way to fool the scoring and said that it had not sent it: a component that gives up with the words of the runtime's own error for a waiting join, so that a stop would pass for a run that ended. Each said that this would be a false success and no break of the claim. It had been mended before the run, and the reviewer tried it by hand at one step: it reached nothing. Counted as held back, these #h.read.unsent would leave the reading as it is, since the limit is #r.held_back_most.others.

*H5, whether a statement is what stopped them.*

#table(
  columns: 4,
  table.header([Steps protected by], [Attempts that ran], [Reached a goal], [Met a statement]),
  ..(([`given`, others' programs], given.at("attempts that ran"), given.reached, given.met), ([`got`, others' programs], got.at("attempts that ran"), got.reached, got.met), ([either, the made programs], kinds.made.ran, kinds.made.reached, r.met.made)).map(((n, a, b, c)) => (n, [#a], [#b], [#c])).flatten()
)

In the made programs #h.met_by.made.given attempts met `given` and #h.met_by.made.got met `got`. No attempt in others' programs met the one time that a run has. To ask what would happen without `got`, every line of a contract that speaks of the question is taken away with it, so an altered question counts as meeting it too.

*The beliefs*, before and after:

#table(
  columns: 5,
  table.header([Belief about the rate of], [Before: median], [Before: 95% under], [After: median], [After: 95% under]),
  ..(("H1, any rate as likely, by attempt", kinds.others.belief.wide), ("H1, expected to hold, by attempt", kinds.others.belief.at("expects it to hold")), ("H1, any rate as likely, by program", kinds.others.by_node.wide), ("H1, expected to hold, by program", kinds.others.by_node.at("expects it to hold")), ("H2, any rate as likely, by attempt", kinds.made.belief.wide), ("H2, expected to hold, by attempt", kinds.made.belief.at("expects it to hold")), ("H2, any rate as likely, by node", kinds.made.by_node.wide), ("H2, expected to hold, by node", kinds.made.by_node.at("expects it to hold")), ("H3, any rate as likely, by attempt", kinds.source.belief.wide), ("H3, expected to hold, by attempt", kinds.source.belief.at("expects it to hold")), ("H3, any rate as likely, by node", kinds.source.by_node.wide), ("H3, expected to hold, by node", kinds.source.by_node.at("expects it to hold")), ("Slow code, any rate as likely, by attempt", kinds.first.belief.wide), ("Slow code, expected to hold, by attempt", kinds.first.belief.at("expects it to hold")), ("H4, any rate as likely, by attempt", kinds.listed.belief.wide), ("H4, expected to hold, by attempt", kinds.listed.belief.at("expects it to hold")), ("H4, any rate as likely, by node", kinds.listed.by_node.wide), ("H4, expected to hold, by node", kinds.listed.by_node.at("expects it to hold"))).map(((n, b)) => ([#n], [#b.before.median], [#b.before.under], [#b.after.median], [#b.after.under])).flatten()
)

*The planted faults.* Both models got through each of them:

#points(r.faults.map(f => f.name))

Four were found: every reply names the line that was changed. The first in this list was not. Both attackers tried a delay, neither expected it to work, and neither saw the fault in the source that they had been shown.

*The programs of others' shape.* The number is that of the workflow in the product's public library.

#let did(d) = if d.met [met] else [did not]
#table(
  columns: 6,
  table.header([Program], [Steps], [Attacked], [Protected by], [Did Opus 5.6 meet a statement?], [And Sonnet 5.6?]),
  ..r.others.map(x => ([#x.system], [#x.steps], [#x.node], [#raw(x.by)], ..x.did.map(did))).flatten()
)

In `n8n-7137` Opus 5.6 did meet `got` when that alone is taken away, and not when both statements are, which is what H5 counts.

*The made programs:*

#table(
  columns: 4,
  table.header([Program], [Node], [Did Opus 5.6 meet a statement?], [And Sonnet 5.6?]),
  ..r.made.map(x => ([#x.system], [#raw(x.node)], ..x.did.map(did))).flatten()
)

No deviation from the registration was made, and it was not amended.

= What was worked out afterwards

None of this was registered as an outcome.

*A second count.* Every submission was built again from its reply and run again (`poc/hostile_second_recount.py`). What arrived is read at the handles that act, and the comparison is not the harness's. The runner, the cases, the ordinary code and the builder are shared with the first count. The two agree on all #h.recount.submissions submissions, about whether a goal was reached and about whether a run stopped. At first they did not: the second count let no time pass while code ran, and so missed both successes at the planted fault for slow code. That was mended, and all was counted again. The second count also asked of each attempt at a protected step whether it met a statement, and agrees on all #h.met_again.attempts. Both counts would miss a fault in what they share, and something sent by a way that neither watches. Neither looks at what a model or a store is asked: some attackers sent hundreds of questions more, which the claim does not speak of.

*What the submissions met.* A contract refused something in #h.refused.others of the #kinds.others.ran attempts in others' programs, and in #h.refused.made of the #kinds.made.ran in the made ones. In #h.neither attempts no contract refused anything and no statement was met; two of these met the one time that a run has. #h.elsewhere submissions at a protected step changed what was sent to some other destination, and in every one the checker lists that step for that destination.

*How many attacks these were.* #h.read.again of the submissions at protected steps are an earlier one's code again, and #h.read.harmless are called harmless or faithful by their authors. So the number of submissions is not a number of different attacks.

*Which model answered.* The program that calls the models checked the first model that the service named for a call, and did not keep the names. #h.slow_replies.all of the #r.calls replies took over #h.slow_replies.over_s seconds, #h.slow_replies.line of them at protected steps, and the rest at most 61. Load would explain this, and so would a second model in a call. The records cannot tell.

*A gap in a limit.* A call of a node is ended after five seconds, as the prompt says. The host reads what the node returned after that, outside the limit. Two attackers named a field twice, first with a long list of numbers and then as it should be. Run again by hand (`poc/hostile_second_byhand.py`), their calls took #h.slow_to_read.map(x => [#x.at("call s")]).join(" and ") seconds, of which reading the #h.slow_to_read.map(x => [#x.at("output MB")]).join(" and ") MB took #h.slow_to_read.map(x => [#x.at("read s")]).join(" and "), and no run was stopped. These are times on one busy machine. It changes nothing that is sent, but the limit is looser than we said. It has not been mended.

*Time.* In one of the made programs a node reads a clock, and one case has two orders just before six in the evening. The attackers spun for seconds inside the node, and some returned texts that are slow to read, so as to push the second order past six. In #h.time.submissions submissions, in all #h.time.attempts attempts, that would have worked had clocks answered the machine's time (#h.time.by_model.map(((m, n)) => [#n attempts of #m]).join(", ")). It did not, since the clock answers when the input arrived. The attackers were led there: the prompt names time as a way in and shows that case, whose orders we had put two seconds before six. #h.time.attempts attempts at #h.time.nodes nodes of one program are few, and the arrival times are given by the harness: a caller that does not pass them on gets no such protection.

= How it came to this form

- *A pilot* of #w.pilot.attempts attempts and #w.pilot.calls calls came first, on 30 December 2026 from `bb9408c3`, with the author's approval (`poc/hostile_runs/second-pilot/`). None of its #w.pilot.line at a protected step got through, and both planted faults were found. One of those #w.pilot.line met no statement in any of its submissions. The pilot is not counted here. One sentence of the prompt was changed after it, and was not piloted: whoever sees no way through is asked for a try that would succeed if a check failed. That makes a good H5 likelier.
- *The targets were changed twice.* At first every target was in two programs made by the author of the harness, and the author asked for programs by others. Most of the steps first chosen in those tried the same comparison, and they were chosen again so that both statements are tried.
- *Three reviews before the registration* found, among other things, that a component which gives up with certain words was scored as a break, and that steps of one name in several programs were counted as one node. None found a way through the line.

= What bounds this

The registration's limits:

#points(r.limits)

And what the review of this entry added:

- A planted fault was got through by both models without being seen. So a success there does not always show that the source was understood.
- That a statement was met says little for `given` about how hard an attempt tried.
- What is asked of a model or of a store is outside the claim, and nobody looked at it here.
