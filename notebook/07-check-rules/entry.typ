// Lab notebook entry 07 (notebook/README.md): stage 1 of
// openspec/changes/archive/2026-12-28-write-checks-as-rules, which is
// exploratory and registered nothing. Every figure comes from dist/check-rules.json
// (`python -m poc.change.rules_render`).
#let w = json("/dist/check-rules.json")
#let now = w.arms.now
#let rules = w.arms.rules
#let named(n) = w.requests.find(x => x.name == n)
#let of(arm) = w.writings.filter(x => x.arm == arm)
#let row(xs) = xs.map(x => [#x]).join(", ")
#let weekly = named("Weekly look back")
#let stack = named("Check security items")
#let night = named("Out of hours notice")
#let carry = named("Carry over")
#let log = named("Log questions")
#let total(k) = w.requests.map(x => x.at(k)).sum()
#let alarms(a, n) = a.alarms_by_request.at(n)
// What the prose says in words: a changed record fails the build here.
#assert(w.changes == 8 and w.writings.len() == 6 and w.better == 3 and w.worse == 2)
#assert(float(w.less_as_rules) < w.least and rules.tied == 0 and rules.left_out == 0)
#assert(now.system_wrong + rules.system_wrong == 0 and w.tickets_silent == 6 and w.range_checks_silent == 6)
#assert(w.channel.map(x => x.writing) == ("as now 1", "as rules 1", "as rules 2") and w.channel.all(x => x.past == w.channel.at(0).past))
#assert(w.requests.filter(x => x.now.tied > 0).len() == 6 and w.requests.filter(x => x.some == 0).map(x => x.name) == ("Out of hours notice", "Warn us"))
#assert(log.rules.unseen == (3, 0, 3) and log.now.unseen == (0, 0, 0) and w.struck_out == 4)
#assert(named("Log questions").some == 3 and named("Queue must-read papers").some == 3 and named("Confirm account changes").some == 2)
#assert(rules.against.first + rules.against.unseen > now.against.first + now.against.unseen)
#set document(
  title: "Lab notebook 07: Whether asking for checks as general rules makes them hold on unseen cases",
  author: ("Yoni Lavi"),
  date: datetime(year: 2026, month: 12, day: 28),
)
#set page(margin: 2.5cm, numbering: "1")
#set text(font: "New Computer Modern", size: 11pt)
#set heading(numbering: "1.1")
#set par(justify: true)

#align(center)[
  #text(size: 16pt, weight: "bold")[Whether asking for checks as general rules makes them hold on unseen cases]

  Yoni Lavi

  Lab notebook 07. Opened 28 December 2026, closed 28 December 2026.
]

This is a lab notebook entry, not a publication. It is closed: corrections are added at the end, dated, and nothing above them is rewritten. Everything in it is exploratory: nothing was registered, and it closes no registration.

= The question

Entry 06 ran the acceptance checks of eight changes on cases that their author had not seen. Many more harmful mistakes would have got past there than on the cases the checks were written on, and all of the rise was in three requests, in which most checks name one of those first cases or a link in one. So we asked: if the author is told to write each check as a rule for any case, and a check tied to a first case is sent back, do the checks let less past on the unseen cases?

*The words* are entry 06's. A *change* is what models made of an owner's *request*. An *acceptance check* is a small function over what the changed system did in a case, seen from outside. A *mistake* is a small alteration of the code that two model judges had both called harmful by what it does on the unseen cases, each effect counted once. A check is *tied* if its code names a first case, or holds a text that stands in a first case and in nothing else its author was shown. A check *speaks* in a case if it says yes or no of the unaltered change there.

= The result in short

*Asking for rules made almost no difference to how much gets past on the unseen cases.* As a mean over the eight requests, and three sets of checks for each, it is #w.all_eight.now.unseen of the mistakes with today's instruction and #w.all_eight.rules.unseen with the new one. The difference is #w.less_as_rules points. The author had fixed beforehand that less than #w.least points would end the matter, and it did: the registered run on new requests that could have followed was dropped.

- *It does not show that the instruction is useless.* It did better in three requests and worse in two, and sets of checks written under one instruction differ by more than the two instructions do. Of the #w.harmful mistakes only #total("some") tell one set from another.
- *That small difference hides two that pull apart.* With the new instruction less was lost from the first cases to the unseen ones, and more got past on the first cases to begin with (below).
- *Faults of ours blur it.* The new instruction was worded too widely, and in two requests the author was not told where to look for what a check needs.
- *So this entry gives no advice* on how to ask for checks. It also weakens what entry 06 made of its own pattern: in one of the three requests behind it, the rise is at least as large with checks that are not tied.

= What was done

*Two instructions.* "As now" is the text that entry 05 used, to the byte. "As rules" is the same text with two points added:

#quote(block: true)[#list(..w.added.map(x => [#x]))]

A refused check went back to its author once, in both arms, with the reason. Only in the second is a tied check refused. Both authors saw the same request, decisions, records and first cases, so what is compared is the instruction with its refusal.

*The author of the checks* was Claude Opus 5.6, asked three times under each instruction for each change, since one set may be lucky.

*The mistakes and the cases* are entry 06's: #w.harmful mistakes, with the runs that were recorded there. No code was run again and nothing was judged again. The checks of entry 05 were first asked of those records and gave the recorded verdict for every alteration, on both sets of cases. For the first cases this took one repair: a made-up number in the audit record had differed from one start to the next.

*Counting.* The notebook gives exploratory results as counts. Shares are given here too, because the rule for going on was set on one. A mistake is stopped if a check speaks against it in a case in which that check does not speak against the unaltered change. The contracts and stopped runs of entry 06 count for both arms alike. No check was mended. Where one speaks against the unaltered change, Opus was asked, without being told that there were two instructions, whether the check or the system is wrong. It was shown the first such case of each set of cases, and not the others.

*The rule for "tied"* was tried first on entry 05's checks, against one reading of them by the agent that ran the experiment. It agrees on every one, but only after it had been mended on them: at first it took eleven more for tied, all for one word that every case has. So that is no test of it. By that reading #(w.reading.tied + w.reading.partly) of them are tied, where entry 06 counted #w.reading.by_entry_06 by a narrower rule.

*Approval and cost.* The author approved the change on 28 December 2026, with the least difference worth going on for, before any check was written. When the result was put to the author, the message said that rules had helped in two requests. It is three. The mean, on which the rule stands, was given rightly. It took #w.calls calls of at most #w.most, on the author's subscription.

= What came out

== What got past, by request

The number of mistakes that got past on the unseen cases, for each of the three sets of checks:

#table(
  columns: 6,
  table.header([Request], [Mistakes], [As now], [As rules], [Tied checks, as now], [Stopped by some sets and not by others]),
  ..w.requests.map(x => ([#x.name], [#x.harmful], [#row(x.now.unseen)], [#row(x.rules.unseen)], [#x.now.tied of #x.now.checks], [#x.some])).flatten()
)

Of the #w.harmful, a contract or a stopped run tells of #total("told") whatever the checks say, every set stops #total("all"), and no set stops #total("none"). The other #total("some") are what the comparison rests on. In "Out of hours notice" and "Warn us" there are none, so those two only thin the mean.

And on the first cases, which the author had seen:

#table(
  columns: 3,
  table.header([Request], [As now], [As rules]),
  ..w.requests.map(x => ([#x.name], [#row(x.now.first)], [#row(x.rules.first)])).flatten()
)

- *Tied checks turned up in six of the eight requests*, and not only in the three of entry 06. In two of the six the sets as now do well on the unseen cases all the same.
- *"Carry over"* is where the new instruction looks best. Most of that is one set of the three: #row(carry.now.unseen) got past as now, and #row(carry.rules.unseen) as rules.
- *Three of the five requests that moved rest on two or three mistakes each:* "Log questions", "Confirm account changes" and "Queue must-read papers". The other two are the one set in "Carry over" and the fault in "Weekly look back" told below.

== From the first cases to the unseen (worked out after the result)

#table(
  columns: 5,
  table.header([Mean share past], [As now, first], [As now, unseen], [As rules, first], [As rules, unseen]),
  ..(("All eight requests", w.all_eight), ("Without \"Check security items\"", w.without_security), ("Without \"Weekly look back\"", w.without_weekly)).map(x => ([#x.at(0)], [#x.at(1).now.first], [#x.at(1).now.unseen], [#x.at(1).rules.first], [#x.at(1).rules.unseen])).flatten()
)

Checks as rules lose less on the way to the unseen cases, and outside "Check security items" they lose nothing. But they let more past on the first cases, much of it in "Weekly look back", and the two nearly cancel. Which requests to leave out was chosen after seeing the figures.

== One set of checks against another

#table(
  columns: 4,
  table.header([Set], [Past on the first cases], [Past on the unseen], [Mean over requests, unseen]),
  ..w.writings.map(x => ([#(if x.arm == "now" [As now] else [As rules]) #x.rep], [#x.first of #w.harmful], [#x.unseen of #w.harmful], [#x.share])).flatten()
)

The three sets under one instruction lie further apart than the two means do.

== The checks

#table(
  columns: 3,
  table.header([Over all sets], [As now], [As rules]),
  ..(
    ("Checks", "checks"), ("Tied", "tied"), ("Silent on every first case", "silent_first"), ("Silent on every unseen case", "silent_unseen"),
    ("Of those, tied", "tied_silent_unseen"),
    ("Speak against the unaltered change, first cases", "false_first"), ("The same, unseen cases", "false_unseen"),
    ("Of both, the system was wrong", "system_wrong"), ("Sent back", "refused"), ("Of those, for being tied", "refused_tied"), ("Left out in the end", "left_out"),
  ).map(x => ([#x.at(0)], [#now.at(x.at(1))], [#rules.at(x.at(1))])).flatten()
)

*That no check as rules is tied holds by construction*, since a tied one is sent back or left out. As first written, #rules.refused_tied of the #rules.checks were. And the rule for "tied" lets one thing by: `reply exactly`, a phrase by which some first cases steer the stand-in for the language model. It passes because the instruction explains it. #rules.phrase of the checks as rules hold it and #now.phrase of those as now, and #rules.phrase_silent and #now.phrase_silent of these are silent on every unseen case.

*False alarms.* Every check that spoke against the unaltered change was read as a false alarm. Fewer checks as rules do so, #(rules.false_first + rules.false_unseen) against #(now.false_first + now.false_unseen), counted once for each set of cases. But they do so in more cases, #(rules.against.first + rules.against.unseen) against #(now.against.first + now.against.unseen). Most of the fall in checks is in two requests: "Warn us" goes from #alarms(now, "Warn us") to #alarms(rules, "Warn us") and "Carry over" from #alarms(now, "Carry over") to #alarms(rules, "Carry over"). The reading is by one model, which had also written the checks and, for entry 05, the changes. That it found the system wrong in none does not say that the changes are right. One has a known fault, and every check that asks about it is silent (below).

= Faults of ours

*The new instruction was worded too widely.* It says that a check is refused if it holds a text that stands in a case and in nothing else its author was shown. Read as written, that takes in words that every case has, such as the name of the field for a case's steps or the mark that opens an item in a feed. The rule that does the refusing lets those pass, but the author was not told so. #rules.put_together of the checks as rules put such words together from parts, as in `"step" + "s"`, and #now.put_together of those as now do. We did not measure what this cost. With the parts joined, five checks of one set would be refused, for `.pdf` or for the stand-in's phrase with what follows it in a case.

*The author is not told on which channel the digest goes.* The feed service sends its digest as a notice. The instruction names replies and notices as two kinds of call, and neither author is told which one the digest is. In "Weekly look back" #w.channel.len() of the six sets look for it among replies alone, and in each of them #w.channel.at(0).past of the #weekly.harmful mistakes got past. In the other three it is #row(w.right_channel_past). Two of the #w.channel.len() sets are as rules, so it weighs more on that arm. We see no reason in the instruction for that. On the first cases, #w.channel.at(1).silent of #w.channel.at(1).checks and #w.channel.at(2).silent of #w.channel.at(2).checks such checks of those two are silent. In the set as now none is silent, and #w.channel.at(0).against of #w.channel.at(0).checks speak against the unaltered change.

*Nor is the author told where a ticket's number can be seen.* In "Out of hours notice" every set looks for it in what a run returns. A run returns only the record of the audit, and the number stands in an event. The records that the author is shown do not say so, and one decision can be read as saying the opposite. So a check in every set is silent in every case.

= What no set of checks stopped

#total("none") of the #w.harmful mistakes got past all six sets, and #(night.none + stack.none) of those are in two requests. This is one reading of them.

*"Out of hours notice".* The #night.none are wrong ticket numbers. The silent check above would not have stopped most of them had it looked in the right place. The change as built has a fault of its own, told in entry 06: it gives every ticket made at night the same number, against a decision that each is new. A check that numbers are there and are new speaks against the unaltered change wherever two tickets come in one night, and passes any fixed number where one does. Of the #night.none it would stop #w.tickets_empty, in which the number is empty. What it would have shown is the fault in the change.

*"Check security items".* #(stack.none - w.wrong_verdicts) of the #stack.none are in how the digest is laid out and how an item is summed up, and #w.wrong_verdicts are in the verdicts themselves. In one of those three, software that is affected is never reported so.

- *The verdicts.* In all six sets the checks of when an item is affected, by its range, are silent on every unseen case.
- *The rest of the message.* In #w.struck_out of the six sets the check that it is unchanged speaks against the unaltered change in all #w.stack_cases unseen cases, and so can say nothing of a mistake. It asks that the summaries be word for word as before. The stand-in words them differently after the change, and the instruction does warn that its wording may change. The other two sets have no check that looks at the whole message in these cases.
- *No tied check is needed for this.* As rules, #row(stack.rules.first) got past on the first cases and #row(stack.rules.unseen) on the unseen, though none of the checks is tied. Entry 06 counted this request among the three whose rise goes with tied checks. Here at least, that cannot be all of it.

*A report of where each check speaks, and speaks against the change*, would have pointed at most of this before any mistake was made. But on the first cases it would have pointed at #(now.flagged + rules.flagged) of the #(now.checks + rules.checks) checks, and to be pointed at is not to be mended: an author who is not told where the ticket's number stands cannot put that check right. It has not been tried.

= What bounds this

- *It is a second look at one sample.* The pattern was found on these very mistakes, so they cannot confirm it, and no belief is stated from them.
- The mistakes were chosen by harm on the unseen cases, and the changes by having passed entry 05's checks.
- One model wrote all the checks, for two small systems, with a stand-in for the language model.
- The unseen cases were written by a model, and are no sample of use. The judges are models, and in entry 05 they called nearly every visible difference harmful.
- The alterations are small changes made by a tool, and not the mistakes that a model makes.
- *The faults were seen after the result*, and the third only when this entry was reviewed. Mending the first two and asking again on the same eight changes was offered to the author, and set aside: it would be a second try after seeing the first.
