// Lab notebook entry 07 (notebook/README.md): stage 1 of openspec/changes/write-checks-as-rules, which is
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
// What the prose says in words: a changed record fails the build here.
#assert(w.changes == 8 and w.writings.len() == 6 and w.better == 3 and w.worse == 2)
#assert(float(w.less_as_rules) < w.least and now.unseen == rules.unseen)
#assert(rules.tied == 0 and rules.left_out == 0 and now.system_wrong + rules.system_wrong == 0)
#assert(w.channel.map(x => x.writing) == ("as now 1", "as rules 1", "as rules 2") and w.channel.all(x => x.past == w.channel.at(0).past))
#assert(w.channel.at(0).silent == 0 and w.tickets_silent == 6 and w.struck_out == 4)
#assert(w.requests.filter(x => x.now.tied > 0).len() == 6 and w.requests.map(x => x.past_all).sum() == 22)
#assert(night.past_all == 6 and stack.past_all == 12 and log.rules.unseen == (3, 0, 3) and log.now.unseen == (0, 0, 0))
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

  Lab notebook 07. Opened 28 December 2026.
]

This is a lab notebook entry, not a publication. It is open. Everything in it is exploratory: nothing was registered, and it closes no registration.

= The question

Entry 06 ran the acceptance checks of eight changes on cases that their author had not seen. Many more harmful mistakes would have got past there than on the cases the checks were written on, and all of the rise was in three requests, in which most checks name one of those first cases or a link in one. So we asked: if the author is told to write each check as a rule for any case, and a check tied to a first case is sent back, do the checks let less past on the unseen cases?

*The words* are entry 06's. A *change* is what models made of an owner's *request*. An *acceptance check* is a small function over what the changed system did in a case, seen from outside. A *mistake* is a small alteration of the code that two model judges had both called harmful by what it does on the unseen cases, each effect counted once. A check is *tied* if its code names a first case, or holds a text that stands in a first case and in nothing else its author was shown. A check *speaks* in a case if it says yes or no of the unaltered change there.

= The result in short

*Asking for rules made almost no difference overall.* As a mean over the eight requests and three sets of checks for each, #now.unseen of the mistakes got past on the unseen cases with today's instruction, and #rules.unseen with the new one. The difference is #w.less_as_rules points. The author had fixed beforehand that less than #w.least points would end the matter, and it did: the registered run on new requests that was to follow was dropped.

- *It does not show that the instruction is useless.* It helped in three requests and hurt in two, and sets of checks written under one instruction differ by more than the two instructions do.
- *Two faults blur it, and both are ours:* the new instruction was worded too widely, and neither author was told on which channel the digest goes.
- *What the new instruction did do* is what it asked for. No check was tied, against #now.tied of #now.checks, and false alarms were about half as many.
- *So this entry gives no advice* on how to ask for checks. Entry 06's split between requests stands as it was: a pattern seen afterwards, not explained by this.

= What was done

*Two instructions.* "As now" is the text that entry 05 used, to the byte. "As rules" is the same text with two points added:

#quote(block: true)[#list(..w.added.map(x => [#x]))]

A refused check went back to its author once, in both arms, with the reason. Only in the second is a tied check refused. Both authors saw the same request, decisions, records and first cases, so what is compared is the instruction with its refusal.

*The author of the checks* was Claude Opus 5.6, asked three times under each instruction for each change, since one set may be lucky.

*The mistakes and the cases* are entry 06's: #w.harmful mistakes, with the runs that were recorded there. No code was run again and nothing was judged again. The checks of entry 05 were first asked of those records and gave the recorded verdict for every alteration, on both sets of cases. For the first cases this took one repair: a made-up number in the audit record had differed from one start to the next.

*Counting.* A mistake is stopped if a check speaks against it in a case in which that check does not speak against the unaltered change. The contracts and stopped runs of entry 06 count for both arms alike. No check was mended. Where one speaks against the unaltered change, Opus was asked, without being told that there were two instructions, whether the check or the system is wrong.

*The rule for "tied"* was tried first on entry 05's checks, against one reading of them by the agent that ran the experiment. It agrees on every one, after three kinds of word were taken out for which it had been wrong, so that is no test of it. By that reading #(w.reading.tied + w.reading.partly) of them are tied, where entry 06 counted #w.reading.by_entry_06 by a narrower rule.

*Approval and cost.* The author approved the change on 28 December 2026, with the least difference worth going on for, before any check was written. It took #w.calls calls of at most #w.most, on the author's subscription.

= What came out

== What got past, by request

The number of mistakes that got past on the unseen cases, for each of the three sets of checks:

#table(
  columns: 6,
  table.header([Request], [Mistakes], [As now], [As rules], [Tied checks, as now], [Past all six sets]),
  ..w.requests.map(x => ([#x.name], [#x.harmful], [#row(x.now.unseen)], [#row(x.rules.unseen)], [#x.now.tied of #x.now.checks], [#x.past_all])).flatten()
)

And on the first cases, which the author had seen:

#table(
  columns: 3,
  table.header([Request], [As now], [As rules]),
  ..w.requests.map(x => ([#x.name], [#row(x.now.first)], [#row(x.rules.first)])).flatten()
)

- *Tied checks turned up in six of the eight requests*, and not only in the three of entry 06. In two of the six the sets as now do well on the unseen cases all the same.
- *"Carry over"* is where the new instruction looks best. Most of that is one set of the three: #row(carry.now.unseen) got past as now, and #row(carry.rules.unseen) as rules.
- *Some requests rest on few mistakes.* A single mistake is a large part of the share in "Log questions", "Confirm account changes" and "Queue must-read papers".

== One set of checks against another

#table(
  columns: 4,
  table.header([Set], [Past on the first cases], [Past on the unseen], [Mean over requests, unseen]),
  ..w.writings.map(x => ([#(if x.arm == "now" [As now] else [As rules]) #x.rep], [#x.first of #w.harmful], [#x.unseen of #w.harmful], [#x.share])).flatten()
)

The three sets under one instruction lie further apart than the two means do. On the first cases the means are #now.first as now and #rules.first as rules.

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

Every check that spoke against the unaltered change was read as a false alarm. That reading is by one model, which had also written the checks and, for entry 05, the changes. Most tied checks are silent on the unseen cases, as one would expect.

= Two faults of ours

*The new instruction was worded too widely.* It says that a check is refused if it holds a text that stands in a case and in nothing else its author was shown. Read as written, that takes in words that every case has, such as the name of the field for a case's steps or the mark that opens an item in a feed. The rule that does the refusing lets those pass, but the author was not told so. #rules.put_together of the checks as rules put such words together from parts, as in `"step" + "s"`, and #now.put_together of those as now do. We did not measure what this cost. With those parts joined, a few hold `.pdf` or a phrase of the stand-in's, and none a particular item.

*The author is not told on which channel the digest goes.* The feed service sends its digest as a notice. The instruction names replies and notices as two kinds of call, and neither author is told which one the digest is. In "Weekly look back" #w.channel.len() of the six sets look for it among replies alone, and in each of them #w.channel.at(0).past of the #weekly.harmful mistakes got past. In the other three it is #row(w.right_channel_past). Two of the #w.channel.len() sets are as rules, so this hurts that arm more, by what looks like chance. In those two, #w.channel.at(1).silent of #w.channel.at(1).checks and #w.channel.at(2).silent of #w.channel.at(2).checks such checks are silent on every first case. In the one as now none is silent, and they speak without looking at what matters. Without this request the means are #w.without_weekly.now as now and #w.without_weekly.rules as rules, which is also under #w.least points.

= What no set of checks stopped

#w.requests.map(x => x.past_all).sum() of the #w.harmful mistakes got past all six sets, and #(night.past_all + stack.past_all) of those are in two requests. This is one reading of them.

- *"Out of hours notice".* The #night.past_all are wrong ticket numbers. Every set has a check on the ticket that is silent in every case, as entry 06 found of the first checks.
- *"Check security items".* The #stack.past_all are mostly of how the digest is laid out and how an item is summed up. In #w.struck_out of the six sets the check that the rest of the message is unchanged speaks against the unaltered change in all #w.stack_cases unseen cases, because the stand-in for the language model words its summaries differently after the change. A check that is wrong of the unaltered change says nothing of a mistake, so those mistakes get past.

In both, a report of the cases in which each check speaks, and of those in which it speaks against the change it was written for, would have shown the fault before any mistake was made. That report is now made for every set (under `poc/change/rules/asked/`), and has not been tried as something an author is shown.

= What bounds this

- *It is a second look at one sample.* The pattern was found on these very mistakes, so they cannot confirm it, and no belief is stated from them.
- The mistakes were chosen by harm on the unseen cases, and the changes by having passed entry 05's checks.
- One model wrote all the checks, for two small systems, with a stand-in for the language model.
- The unseen cases were written by a model, and are no sample of use. The judges are models, and in entry 05 they called nearly every visible difference harmful.
- The alterations are small changes made by a tool, and not the mistakes that a model makes.
- *The two faults were seen after the result.* Mending them and asking again on the same eight changes was offered to the author, and set aside: it would be a second try after seeing the first.
