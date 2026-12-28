// Lab notebook entry 06 (notebook/README.md), opened with the registration it closes
// (openspec/changes/archive/2026-12-28-check-on-unseen-cases, tasks 4.3 and 5.3). Every figure comes from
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
#let sure = named("Confirm account changes")
#let new = h.on_the_new_cases
#let (bound, free) = h.tied
#assert(bound.names == ("Carry over", "Check security items", "Queue must-read papers") and free.names.len() == 5)
#assert(free.tied == 1)
#let sim(m, s) = r.fixed.told.find(x => x.mean == m and x.spread == s and not x.tied)
#let of100(x) = calc.round(x * 100)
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
#assert(night.before.past == 0 and night.before.harmful == 1 and sure.past == 0 and papers.past == 0)
#assert(new.stopped_only_here == r.a_first_check_speaks and r.requests.all(x => x.wrote == 16))
#assert(r.requests.filter(x => x.cases == x.wrote).len() == 2 and r.papers_objected.opus < r.papers_objected.sonnet)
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

  Lab notebook 06. Opened 28 December 2026, closed 28 December 2026.
]

This is a lab notebook entry, not a publication. It is closed: corrections are added at the end, dated, and nothing above them is rewritten.

= The question

Entry 05 asked what stops a harmful mistake in the code of a change when people review only its graph. It looked for harm on the same cases that the author of the acceptance checks had been shown, so the checks had an advantage that they would not have in use. This entry looks for harm on new cases, whose author saw only what the owner had asked for. Of the mistakes that do harm there, how many did nothing stop before release? And of those, how many does a contract stop in use?

*The words.* A *request* is what an owner asks for in a sentence or two, and a *change* is what models made of it: an edit of the system's graph, with numbered decisions, and the code. A *contract* is a line in the graph that is checked whenever a part of the system runs. An *acceptance check* is a small function over what the system did in a case, seen from outside, and is used before a release. The *first cases* are entry 05’s, which the checks' author was shown. The *new cases* are this entry's. An *alteration* is one small change to the code, made by a tool. A *mistake* here is an alteration that the judges call harmful by what it does on the new cases. It was *stopped before release* if on the first cases it broke a check or a contract, or stopped a run.

= The result in short

*Of the mistakes that do harm on the new cases, nothing had stopped #both.once.T1.share before release*, as a mean over eight requests (#both.once.T1.past of #both.once.T1.of in all, each effect counted once). That is the registered figure. *It does not say how much the checks owed to the first cases*, and we saw this only when the entry was reviewed. "Stopped" is read from the first cases, where the checks' author had looked. Two other figures from the same records speak of it, and neither was registered with that meaning.

- *The first cases had missed little that the new ones show.* Only #both.once.T3.past of the #both.once.T1.of mistakes had done nothing different on the first cases.
- *Many checks work only on the cases they were written on.* Had the same checks and contracts been used on the new cases, #new.missed of the same mistakes would have got past (#new.in_all of #both.once.T1.of), and not #both.once.T1.share. All of that rise comes from three requests, in which most checks name one of the first cases, or a link in one. There #bound.before got past before release, and #bound.here would on the new cases. In the other five, where checks are written as rules for any case, it is #free.before and #free.here.
- *So how a check is written seems to matter much.* This split was seen after the run, on three requests and five, and was not registered.
- *"Little gets past" is likely, and not safe to say.* The share is believed to be #b.once.wide.after, with 90% of the belief between the figures in brackets. The chance that it is under a quarter, which was called "little" beforehand, is #b.once.wide.little. By Opus's judgements alone it is #h.beliefs.at("Opus alone").little (not registered).
- *That entry 05 had #r.entry_05.once is no confirmation.* Three requests moved far, in opposite directions, for reasons of their own (below).
- *No contract stopped any of the #both.once.T1.past in use.* Few were expected, since a mistake that a contract had stopped on the first cases is not among them.

= What was registered

The registration is `poc/change/unseen-registration.json`, committed at #raw(w.registration_commit.slice(0, 8)) before any registered alteration was run on a new case. Nothing in it passes or fails.

- *What is entry 05’s:* the eight changes, their code and checks, and the #r.alterations alterations that had been run there and did not only stop the run.
- *The new cases.* Claude Sonnet 5.6 was given the request, what a case may hold, and what the changed system may reach, such as a store called "queued". So it saw a little of the edit. It saw no decision, code, contract, check or first case. It wrote #r.requests.at(0).wrote for each change, and none repeats a first one.
- *Judges*, as in entry 05: Claude Opus 5.6 and Claude Sonnet 5.6 each read what the system did with the alteration and without it, side by side, and were told only that the change had been made twice. A mistake is harmful where both object to the altered side only.
- *T1, the primary outcome:* of the mistakes that do harm on the new cases, those that nothing stopped before release.
- *T2:* of those, the ones that a contract stops in use on a new case. *T3:* of those, the ones that had done nothing different outside on the first cases.
- *Counting.* Alterations that do the same on both sets of cases are one mistake. Every alteration counted is given beside it. The share is taken for each request, and then the mean.
- *Belief.* Beforehand, a mean anywhere: #b.once.wide.before. A second prior starts from entry 05: #b.once.entry_05.before. It counts the same changes twice, and shows only what that adds.
- *Words fixed beforehand.* "Little" means that #r.fixed.claims.little, and "much" that #r.fixed.claims.much.

*What a run of this size can tell*, by the simulation made for entry 05: the interval holds the truth in #of100(sim(0.25, 1.5).holds) to #of100(sim(0.4, 0.7).holds) of 100 runs, for the cases simulated with means of 25% and 40%, and is #of100(sim(0.25, 0.7).width) to #of100(sim(0.4, 1.5).width) points wide. A true share of 10% would be called little in #of100(sim(0.1, 1.5).little) to #of100(sim(0.1, 0.7).little) of 100 runs, and one of just 25% in #of100(sim(0.25, 0.7).little) to #of100(sim(0.25, 1.5).little). A word counts as said where the belief in it is 0.8 or more.

*What holds by construction*, in the registration's words:

#points(r.fixed.by_construction)

*The approval.* The author approved the change and its size, and then, on 28 December 2026 while travelling, the run itself before the registration was final: "#r.fixed.approval.words". The author had not read the registration.

= The new cases

#table(
  columns: 4,
  table.header([Request], [New cases], [In which what was asked happens], [Written again]),
  ..r.requests.map(x => ([#x.name], [#x.cases], [#x.asked_for_in], [#x.again])).flatten()
)

*Four of the eight sets were written twice, before any alteration was run on them.* In the first writing what the owner had asked for hardly happened. The systems use a stand-in for the language model that goes by fixed words, and the writer had not been told which. For "Check security items" our instructions had not even said that a case may hold the owner's list of software. The second time the writer was told both. For six changes one to four cases were set aside, in which a new component asks the model and the model fails.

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

== Beside entry 05

On its own cases #r.entry_05.once got past everything with each effect once, and #r.entry_05.every with every alteration. The registration has these given beside T1, without a claim that a difference is due to the cases alone. That they are close says little, since three requests moved far and the moves cancel:

#table(
  columns: 5,
  table.header([Request], [Past in entry 05], [Past here: T1], [Left out in entry 05], [Left out here]),
  ..r.requests.map(x => ([#x.name], [#x.before.past of #x.before.harmful], [#x.past of #x.harmful], [#x.before.left_out], [#x.left_out])).flatten()
)

- *"Out of hours notice".* The change as built gives every ticket made at night the same number, against a decision that each is new. In entry 05 a judge objected to that in nearly every pair, so nearly all were left out. Here the judges mostly did not object to it. Some do not mention it, and many excuse it as an effect of the test setup, some of them because the made-up audit numbers repeat too. So many more mistakes count, and #number.effects of the #both.once.T1.past are other wrong numbers. Without those #number.effects, T1 is #h.without_the_numbers (not registered).
- *"Confirm account changes".* Nothing that got past in entry 05 does anything different on the new cases. There most of it was the reference of a case handed to staff, and no new case hands one over.
- *"Queue must-read papers".* A judge objected to the change as built in the pairs that had got past before, in most of them only Sonnet, so these are left out.

Without "Out of hours notice" the two shares are #h.without_the_faulty_before in entry 05 and #r.without_the_faulty.T1.share here.

== The same checks on the new cases (not registered)

#table(
  columns: 5,
  table.header([Request], [Past on the first cases: T1], [Would get past on the new], [Checks (tied to the first cases)], [Speak on the first, on the new]),
  ..r.requests.map(x => ([#x.name], [#x.past of #x.harmful], [#x.missed_here of #x.harmful (#x.missed_here_share)], [#x.checks (#x.tied)], [#x.speak_first, #x.speak_new])).flatten()
)

The mean is #new.missed. Of the mistakes that were stopped before release, #new.stopped_only_before would not be on the new cases, and of those that were not, #new.stopped_only_here would be. The same shows without any judge: of the alterations that do something different and go on, #h.breaks_no_check.first.share broke no check on the first cases, and #h.breaks_no_check.new.share on the new.

A check speaks if it says yes or no of the unaltered change in at least one case. It is tied here if its code names one of the first cases, or a link in one. #h.checks.tied of the #h.checks.checks checks are, and #bound.tied of these are in three requests. ("Carry over" holds one check twice.) A tied check has nothing to say of a case it does not know. Some others are silent because no new case gives them occasion.

#table(
  columns: 5,
  table.header([Requests, their mistakes in one heap], [Checks tied], [Harmful], [Past on the first cases], [Would get past on the new]),
  ..(("Most checks tied: three", bound), ("The other five", free)).map(x => ([#x.at(0)], [#x.at(1).tied of #x.at(1).checks], [#x.at(1).harmful], [#x.at(1).before (#x.at(1).past)], [#x.at(1).here (#x.at(1).missed_here)])).flatten()
)

*How far this goes.* It is not registered, and rests on three requests against five, which differ in more than how their checks are written. That each of these mistakes shows on the new cases, by how they were chosen, works against the #new.missed and not for it. The model that wrote the checks was asked for ones that follow from the request and the decisions. It was not told that they would meet other cases, so a check that names a case is no fault by what it was asked. It was also used as it was meant: before a release, on those cases.

== What else was to be given beside T1


*Acceptance checks did all the stopping before release.* All #r.stopped_by.checks mistakes that were stopped had broken a check on the first cases. A contract had stopped #r.stopped_by.contracts of them as well, and none alone. Entry 05 found the same of its own cases.

*Other counts.* Without the alterations that put the tool's own word in place of a text it is #r.without_the_word.T1.share. By #r.alone.map(x => x.name + " alone it is " + x.T1).join(", and by "). Opus is higher mostly for "Queue must-read papers", where it accepted the change as built more often than Sonnet did. On its judgements the belief ends at #h.beliefs.at("Opus alone").after (not registered). In #r.stops_in_some_case alterations the run stops in some new case. Of the #both.once.T1.past, a first check speaks against #r.a_first_check_speaks on a new case, which is not counted as a stop.

*Pairs left out.* Where a judge objects to the change as built, a pair says nothing of the alteration and is in no share. That is so for #r.requests.map(x => x.left_out).sum() alterations, in four requests, and #r.requests.map(x => x.left_out_untold).sum() of them had not been stopped before release. #papers.left_out_untold of those are in "Queue must-read papers", so its #papers.T1 rests on #papers.harmful mistakes and says little. What they would have added is not known. Were all #r.requests.map(x => x.left_out).sum() harmful, the mean would be #h.with_all_left_out_harmful. Were only those that had been stopped, it would be #h.with_only_the_stopped_left_out_harmful. Were only those that nothing had stopped, it would be #h.with_the_unstopped_left_out_harmful, with #h.papers_with_them.past of #h.papers_with_them.of in that request, and the chance of "little" #h.beliefs.at("left out and not stopped is harmful").little (none of this registered).

*What bounds this*, in the registration's words:

#points(r.fixed.limits)

Those that give a direction mostly say that T1 is lowered. Two things raise it or could, and were not foreseen: the judges excused the fault of "Out of hours notice", which let its wrong numbers count, and alterations of one small function count as several mistakes where what they do differs.

== What a contract stops in use (T2)

None of the #both.once.T1.past, and none of the #either.every.T1.past when every alteration that either judge calls harmful is counted. So there was none in which the wrong call had been made first, either. T2 asks only about contracts that had been silent before and speak on a new case. It does not say that contracts stop nothing in use.

== The judges

They said the same of #r.agree of #r.read_by_both pairs. On #r.alone.at(0).controls control pairs, which differ only in how the stand-in words its answers, neither objected to one side only. Both are models of one maker. Opus wrote the changes, and Sonnet the new cases. That they agree does not show that they are right.

= What got past (not registered)

The agent that ran the experiment read the #both.once.T1.past mistakes and sorted them. This is one reading, by a reader with a stake in it, and no count was changed by it.

#table(
  columns: 4,
  table.header([Kind], [Mistakes], [An example], [Why nothing stopped it]),
  ..h.kinds.map(k => ([#k.kind], [#k.effects], [#k.example], [#k.why.])).flatten()
)

By that reading more cases would have helped mostly with one kind of the five, the edges of dates and counts: there a first check does speak on a new case against four of the five. With the others a case had shown the mistake, for all but one of them, and the checks did not look at it or had nothing to say.

*A check that never speaks.* "Out of hours notice" has a check that every ticket number is new, written from the decision that says so. It looks for the number in what a run returns, and a run returns only the record of the audit. So it was silent in every case, in entry 05 as here, and what it hid was a fault in the change as built: the numbers are not new. The developer's own comment in the code says so. Had it looked in the right place, that change would have failed its own check wherever two cases came in one night. Nothing told us, because a check that is silent looks like one that passes. Entry 05 proposed to report in how many cases each check had anything to say. That would have shown this one.

*A gap between a request and a decision.* The owner of "Queue must-read papers" asked that the same paper never be queued twice. The architect decided that a paper from arXiv is known by its number, and any other by its link. In a new case a paper came again under a link with a mark added for tracking, and was queued twice. The code does what the decision says, and the decision is narrower than the request. Sonnet objected to the change as built in #r.papers_objected.sonnet of its readings and Opus in #r.papers_objected.opus, and every one of those objections speaks of a paper that came twice. That is why so many pairs of that request were left out. It is the sort of thing that a review of the graph and its decisions could see, and nothing here measures whether it would.
