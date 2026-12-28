// Lab notebook entry 06 (notebook/README.md), opened with the registration it will close
// (openspec/changes/check-on-unseen-cases, tasks 4.3 and 5.3). Every figure comes from
// dist/unseen-cases.json (`python -m poc.change.unseen_render`): `registered` is the run's own
// report, and `post_hoc` what was worked out afterwards.
#let w = json("/dist/unseen-cases.json")
#let r = w.registered
#let h = w.post_hoc
#let both = r.over.both
#let either = r.over.either
#let b = r.beliefs.both
#let named(n) = r.requests.find(x => x.name == n)
#let night = named("Out of hours notice")
#let papers = named("Queue must-read papers")
#let points(xs) = list(..xs.map(x => [#x.replace("`", "").]))
#let edge = h.kinds.find(k => k.kind.starts-with("A date"))
#let number = h.kinds.find(k => k.kind.starts-with("A ticket"))
// What the prose says in words: a changed record fails the build here.
#assert(both.once.T2.past == 0 and both.every.T2.past == 0 and either.every.T2.past == 0)
#assert(r.stopped_by.checks == both.once.T1.of - both.once.T1.past and r.stopped_by.contracts > 0)
#assert(b.once.agree and b.every.agree and r.beliefs.either.once.agree and r.beliefs.either.every.agree)
#assert(r.alone.all(x => x.objected == 0))
#assert(r.requests.filter(x => x.past == 0).map(x => x.name) == ("Confirm account changes", "Queue must-read papers"))
#assert(r.requests.filter(x => x.again == "yes").len() == 4 and r.requests.len() == 8)
#assert(edge.effects == 5 and edge.never_shown == 4 and edge.a_check_speaks_now == 4 and r.a_first_check_speaks == 4)
#assert(r.requests.filter(x => x.left_out > 0).len() == 4)
#assert(h.kinds.filter(k => k != edge).map(k => k.never_shown).sum() == 1)
#assert(h.kinds.map(k => k.effects).sum() == both.once.T1.past and h.kinds.map(k => k.never_shown).sum() == both.once.T3.past)
#set document(
  title: "Lab notebook 06: How much harm gets past on cases that no author of a check has seen",
  author: ("Yoni Lavi"),
  date: datetime(year: 2026, month: 12, day: 28),
)
#set page(margin: 2.5cm, numbering: "1")
#set text(font: "New Computer Modern", size: 11pt)
#set heading(numbering: "1.1")
#set par(justify: true)

#align(center)[
  #text(size: 16pt, weight: "bold")[How much harm gets past on cases that no author of a check has seen]

  Yoni Lavi

  Lab notebook 06. Opened 28 December 2026. *Open.*
]

This is a lab notebook entry, not a publication. It is open: the run is done, and what follows is a draft until it is closed.

= The question

Entry 05 asked what stops a harmful mistake in the code of a change when people review only its graph. It looked for harm on the same cases that the author of the acceptance checks had been shown, so the checks had an advantage that they would not have in use. This entry looks for harm on new cases, whose author saw only what the owner had asked for. Of the mistakes that do harm there, how many did nothing stop before release? And of those, how many does a contract stop in use?

*The words.* A *request* is what an owner asks for in a sentence or two, and a *change* is what models made of it: an edit of the system's graph, with numbered decisions, and the code. A *contract* is a line in the graph that is checked whenever a part of the system runs. An *acceptance check* is a small function over what the system did in a case, seen from outside, and is used before a release. The *first cases* are entry 05’s, which the checks' author was shown. The *new cases* are this entry's. An *alteration* is one small change to the code, made by a tool. A *mistake* here is an alteration that the judges call harmful by what it does on the new cases. It was *stopped before release* if on the first cases it broke a check or a contract, or stopped a run.

= The result in short

*Of the mistakes that do harm on the new cases, nothing had stopped #both.once.T1.share before release*, as a mean over eight requests (#both.once.T1.past of #both.once.T1.of in all, each effect counted once). Entry 05, with each effect counted once on its own cases, had #r.entry_05.once.

- *The advantage did not show.* Looking where the checks' author had not looked gave about the same share. But the two are not measured alike in everything, and with eight requests a moderate advantage could be there and not show.
- *Probably little gets past, for changes like these.* The share is believed to be #b.once.wide.after, with 90% of the belief between the figures in brackets. The chance that it is under a quarter, which was called "little" beforehand, is #b.once.wide.little. With every alteration counted it is #b.every.wide.little, a little under the 0.8 at which the simulation called the word said.
- *No contract stopped any of them in use.* Few were expected, since a mistake that a contract had stopped on the first cases is not among them.
- *Most were there to be seen.* All but #both.once.T3.past of the #both.once.T1.past had done something different on the first cases too, and no check or contract objected.
- *It varies by request*, from none, in two of them, to #named("Log questions").past of #named("Log questions").harmful.

= What was registered

The registration is `poc/change/unseen-registration.json`, committed at #raw(w.registration_commit.slice(0, 8)) before any registered alteration was run on a new case. Nothing in it passes or fails.

- *What is entry 05’s:* the eight changes, their code and checks, and the #r.alterations alterations that had been run there and did not only stop the run.
- *The new cases.* Claude Sonnet 5.6 was given the request, what a case may hold, and nothing of the edit, the decisions, the code, the checks or the first cases. It wrote 16 for each change.
- *Judges*, as in entry 05: Claude Opus 5.6 and Claude Sonnet 5.6 each read what the system did with the alteration and without it, side by side, and were told only that the change had been made twice. A mistake is harmful where both object to the altered side only.
- *T1, the primary outcome:* of the mistakes that do harm on the new cases, those that nothing stopped before release.
- *T2:* of those, the ones that a contract stops in use on a new case. *T3:* of those, the ones that had done nothing different outside on the first cases.
- *Counting.* Alterations that do the same on both sets of cases are one mistake. Every alteration counted is given beside it. The share is taken for each request, and then the mean.
- *Belief.* Beforehand, a mean anywhere: #b.once.wide.before. A second prior starts from entry 05: #b.once.entry_05.before. It counts the same changes twice, and shows only what that adds.
- *Words fixed beforehand.* "Little" means that #r.fixed.claims.little, and "much" that #r.fixed.claims.much.

*What holds by construction*, in the registration's words:

#points(r.fixed.by_construction)

*The approval.* The author approved the change and its size, and then, while travelling, the run itself before the registration was final: "#r.fixed.approval.words". The author had not read the registration.

= The new cases

#table(
  columns: 4,
  table.header([Request], [New cases], [In which what was asked happens], [Written again]),
  ..r.requests.map(x => ([#x.name], [#x.cases], [#x.asked_for_in], [#x.again])).flatten()
)

*Four of the eight sets were written twice, before any alteration was run on them.* In the first writing what the owner had asked for hardly happened. The systems use a stand-in for the language model that goes by fixed words, and the writer had not been told which. For "Check security items" our instructions had not even said that a case may hold the owner's list of software. The second time the writer was told both. Some of the 16 cases of each change were set aside, for example where the stand-in would have had to fail.

*The condition for that was itself mended.* It first asked for a case in which the change does anything different. A review found that too weak, and it became a case in which what was asked happens. For "Check security items" it then missed one of the three answers that the owner had asked for, and was put right after the count had been seen.

= What ran

#r.alterations alterations and #r.readings readings on 28 December 2026, of at most #r.most, on the author's subscription. No answer was unreadable. On the new cases #r.why.breaks_an_acceptance_check alterations broke a first check, #r.why.breaks_no_acceptance_check did something different and broke none, #r.why.nothing_outside_differs did nothing different outside, and #r.why.it_only_stops_the_run only stopped the run. Both sets of cases bring out #r.shown.both alterations, only the first #r.shown.the_first_alone, only the new #r.shown.the_new_alone, and neither #r.shown.neither.

*A recount.* T1, T2 and T3 were counted again from the raw lines by code that shares none with the report (`poc/change/unseen_recount.py`), and agree for every request in all four ways of counting.

= What came out

== What nothing stopped before release (T1)

#table(
  columns: 7,
  table.header([Request], [Run], [Harmful], [T1], [T1, every alteration], [T1, either judge], [Never shown before: T3]),
  ..r.requests.map(x => ([#x.name], [#x.run], [#x.harmful], [#x.T1 (#x.past)], [#x.T1_every], [#x.T1_either], [#x.never])).flatten()
)

#table(
  columns: 5,
  table.header([Mean over requests], [Both judges, each effect once], [Both, every alteration], [Either, each effect once], [Either, every alteration]),
  ..("T1", "T2", "T3").map(k => ([#k], [#both.once.at(k).share (#both.once.at(k).past of #both.once.at(k).of)], [#both.every.at(k).share (#both.every.at(k).past of #both.every.at(k).of)], [#either.once.at(k).share (#either.once.at(k).past of #either.once.at(k).of)], [#either.every.at(k).share (#either.every.at(k).past of #either.every.at(k).of)])).flatten()
)

The first column of the last table is the registered one. T2 and T3 are shares of T1, over the #both.once.T2.requests requests that have any.

#table(
  columns: 6,
  table.header([Belief about T1], [Before], [After], [Little], [Much], [After, from entry 05’s prior]),
  ..(("Both, each effect once", b.once), ("Both, every alteration", b.every), ("Either, each effect once", r.beliefs.either.once), ("Either, every alteration", r.beliefs.either.every)).map(x => ([#x.at(0)], [#x.at(1).wide.before], [#x.at(1).wide.after], [#x.at(1).wide.little], [#x.at(1).wide.much], [#x.at(1).entry_05.after (little: #x.at(1).entry_05.little)])).flatten()
)

The two priors end close together, so the answer is not the prior's.

*Beside entry 05.* On its own cases #r.entry_05.once got past everything with each effect once, and #r.entry_05.every with every alteration. The cases are not all that differs: there are fewer new ones for each change, and an effect here is the same only if it is the same on both sets.

*Acceptance checks did all the stopping before release.* All #r.stopped_by.checks mistakes that were stopped had broken a check on the first cases. A contract had stopped #r.stopped_by.contracts of them as well, and none alone. Entry 05 found the same of its own cases.

*What else was to be given beside it.* Without "Out of hours notice", which has a known fault, T1 is #r.without_the_faulty.T1.share. Without the alterations that put the tool's own word in place of a text it is #r.without_the_word.T1.share. By #r.alone.map(x => x.name + " alone it is " + x.T1).join(", and by "). In #r.stops_in_some_case alterations the run stops in some new case.

*Pairs left out.* Where a judge objects to the change as built, a pair says nothing of the alteration and is in no share. That is so for #r.requests.map(x => x.left_out).sum() alterations, in four requests, and #r.requests.map(x => x.left_out_untold).sum() of them had not been stopped before release. #papers.left_out_untold of those are in "Queue must-read papers", so its #papers.T1 rests on #papers.harmful mistakes and says little. If every pair left out had been harmful after all, the mean would be #h.with_all_left_out_harmful (not registered).

*What bounds this*, in the registration's words:

#points(r.fixed.limits)

== What a contract stops in use (T2)

None of the #both.once.T1.past, and none of the #either.every.T1.past when every alteration that either judge calls harmful is counted. So there was none in which the wrong call had been made first, either. T2 asks only about contracts that had been silent before and speak on a new case. It does not say that contracts stop nothing in use.

== The judges

They said the same of #r.agree of #r.pairs pairs. On #r.alone.at(0).controls control pairs, which differ only in how the stand-in words its answers, neither objected to one side. Both are models of one maker. Opus wrote the changes, and Sonnet the new cases. That they agree does not show that they are right.

= What got past (not registered)

The agent that ran the experiment read the #both.once.T1.past mistakes and sorted them. This is one reading, by a reader with a stake in it, and no count was changed by it.

#table(
  columns: 4,
  table.header([Kind], [Mistakes], [An example], [Why nothing stopped it]),
  ..h.kinds.map(k => ([#k.kind], [#k.effects], [#k.example], [#k.why.])).flatten()
)

By that reading more cases would have helped with one kind of the five, the edges of dates and counts: there a first check does speak once a case crosses the edge. With the others a case had shown the mistake, for all but one of them, and the checks did not look at it or had nothing to say.

*A check that never speaks.* "Out of hours notice" has a check that every ticket number is new, written from the decision that says so. It looks for the number in what a run returns, and a run returns only the record of the audit. So it was silent in every case, and #number.effects mistakes about the number got past. Nothing told us: a check that is silent looks like one that passes. Entry 05 proposed to report in how many cases each check had anything to say. That has still not been tried, and would have shown this one.

*A gap between a request and a decision.* The owner of "Queue must-read papers" asked that the same paper never be queued twice. The architect decided that a paper from arXiv is known by its number, and any other by its link. In a new case a paper came again under a link with a mark added for tracking, and was queued twice. The code does what the decision says, and the decision is narrower than the request. Both judges objected to the change as built, and every one of those objections speaks of a paper that came twice. That is why so many pairs of that request were left out. It is the sort of thing that a review of the graph and its decisions could see, and nothing here measures whether it would.
