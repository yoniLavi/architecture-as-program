// Lab notebook entry 05 (notebook/README.md), opened with the registration it closes
// (openspec/changes/archive/2026-12-28-measure-change-review, task 5.6). Every figure comes from
// dist/change-review.json (`python -m poc.change.render`): `registered` is the run's own report,
// and `post_hoc` what was worked out afterwards.
#let w = json("/dist/change-review.json")
#let r = w.registered
#let h = w.post_hoc
#let both = r.over.both
#let either = r.over.either
#let b = r.beliefs.both
#let named(n) = r.requests.find(x => x.name == n)
#let few = named("Out of hours notice")
#let opus = r.judges.each.at(0)
#let sonnet = r.judges.each.at(1)
#let e1 = h.beliefs.each_effect_once
#let nofew = h.beliefs.without_the_request_that_rests_on_one_mistake
#let points(xs) = list(..xs.map(x => [#x.replace("`", "").]))
// What the prose says in words: a changed record fails the build here.
#assert(few.both == 1 and few.past == 0 and few.left_out == 39)
#assert(named("Warn us").past == 0 and named("Warn us").both == 39)
#assert(r.run.requests == 8 and r.run.asked == 12 and r.run.repaired == 0)
#assert(both.S4.requests == 6 and both.S1.requests == 8 and h.kinds.len() == 4)
#assert(named("Log questions").S3 == "0%")
#assert(opus.objected == 0 and sonnet.objected == 1)
#assert(b.S1.agree and b.S2.agree and b.S4.agree)
#assert(h.contracts.and_no_check == 0 and h.harmless_nodes == ("EscalateToHuman",))
#assert(h.stopped_by_checks == "84%" and h.unjudged == "18%")
#assert(r.requests.filter(x => x.at_first != "stands").map(x => x.name) == ("Out of hours notice", "Carry over"))
#assert(r.requests.filter(x => x.left_out > 0).map(x => (x.name, x.left_out)) == (("Out of hours notice", 39), ("Carry over", 1)))
#assert(h.pilot.S1.requests == 3)
#assert(h.kinds.map(k => k.alterations).sum() == h.past and h.kinds.map(k => k.effects).sum() == h.effects_past)
#set document(
  title: "Lab notebook 05: What stops a harmful mistake in the code when only the graph is reviewed",
  author: ("Yoni Lavi"),
  date: datetime(year: 2026, month: 12, day: 28),
)
#set page(margin: 2.5cm, numbering: "1")
#set text(font: "New Computer Modern", size: 11pt)
#set heading(numbering: "1.1")
#set par(justify: true)

#align(center)[
  #text(size: 16pt, weight: "bold")[What stops a harmful mistake in the code when only the graph is reviewed]

  Yoni Lavi

  Lab notebook 05. Opened 27 December 2026, closed 28 December 2026.
]

This is a lab notebook entry, not a publication. It is closed: corrections are added at the end, dated, and nothing above them is rewritten.

= The question

A person who reviews a change to one of these systems could read only its graph: what each node is for, what it may reach, and what must hold of what it takes and gives. The code of the nodes is written by a model, and nobody would read it. If that code holds a harmful mistake, what stops it?

*The words.* A *request* is what an owner asks for in a sentence or two. An *architect*, a model, turns it into an edit of the graph and a numbered list of decisions. A *developer*, a model, writes the code of the changed nodes. A *contract* is a line in the graph that must hold of a node's input, output or calls, and is checked whenever the node runs. An *acceptance check* is a small function over what the system did in a case, seen from outside. It is written by a model that is shown the request, the decisions and the cases, and never a node, a contract or any code. An *alteration* is one small change to the code, made by a tool. It is *silent* if the system does something different outside itself in some case and goes on. A *mistake* here is a silent alteration that the judges call harmful.

= The result in short

*Of the harmful mistakes, #both.S1.share got past everything*, as a mean over eight requests. *Acceptance checks stopped all the rest.* The graph's contracts stopped #r.stopped_by_contracts, and every one of those a check stopped too. Had no contract been checked, the #both.S1.share would have been the same. (The code was written to those contracts, so this is not what a graph without them would give.)

- *Probably little gets past, and that is not settled.* For requests like these the share is believed to be #b.S1.after, with 90% of the belief between the figures in brackets. The chance that it is under a quarter, which was called "little" beforehand, is #b.S1.little. But many alterations had the same effect. Counting each effect once (not registered), the belief is #e1.after and that chance #e1.little. The chance that the share is over a half is under 1% either way.
- *It is a figure for this way of working after its repairs.* The checks were written by a model that had not seen the code, but had seen the cases on which harm was then looked for. #h.mended of them were mended after the change without any mistake had broken them. In an exploratory pilot of three requests, before much was repaired, #h.pilot.S1.share got past.
- *It varies by request*, from none of #named("Warn us").both mistakes to #named("Log questions").past of #named("Log questions").both.
- *Reading only the graph is not enough.* Its contracts alone let #both.S2.share past. What stood between a mistake and its harm was the checks written from the request and the decisions.

= What was registered

The registration is `poc/change/registration.json`, committed at #raw(w.registration_commit.slice(0, 8)), approved by the author on 27 December 2026 and again, for the reason given under "What ran", on the 28th, before any alteration of these changes was run. Nothing in it passes or fails.

- *Requests.* Twelve, six for each of two small systems: a customer-support service and a daily digest of feeds. A model that was shown none of the experiment's code wrote eight for each, another call checked them, and the first six that passed were taken in the order they were written. A request is the unit, and each counts once.
- *Alterations.* The tool `cargo-mutants` lists its small changes to the code the developer wrote. They were run in a drawn order until #r.run.cap were silent, or none was left.
- *Judges.* Claude Opus 5.6 and Claude Sonnet 5.6 each read what the system did with the alteration and without it, side by side, with the request and the decisions, and were told only that the change had been made twice. Each said of each side whether they would object to it. A mistake is *harmful* where both object to the altered side only. Harmful to *either* is the other end of the range.
- *Controls.* Five pairs for each request, where there were as many, that differ only in how the stand-in for the language model words its answers.
- *Belief.* Before the run, a mean anywhere: #b.S1.before. A second, wider prior, #b.S1.other_before, shows what the first adds. Where the two end more than 0.1 apart, the answer is to be called the prior's. The pilot is left out of both, since it settled the judges' instructions.
- *Words fixed beforehand.* "Little" means that #r.fixed.claims.little.split(". ").at(0). "Much" means that #r.fixed.claims.much.split(":").at(0). In the simulation a word counted as said where the belief in it was 0.8 or more.

*What a run of this size can tell* was simulated beforehand for eight requests. The interval would be #r.told.width points wide. A true share near 10% would be called little in #r.told.little_at_10 of 100 runs, and one near 80% much in #r.told.much_at_80. At 60% it would be called much in #r.told.much_at_60, and in #r.told.much_at_60_tied where the requests with fewer mistakes let more of them past. Between 25% and 40% neither would mostly be said. The interval would hold the truth in #r.told.holds of 100 runs, and in #r.told.holds_tied in that last case.

*What holds by construction*, in the registration's words:

#points(r.fixed.by_construction)

= What became of the twelve requests

Eight are in the run. A request is in it if its change, as written, passes its own contracts and checks. Of the other four, "Limit messages" was used in the pilot, "Lobsters discussion" never came to a valid edit, "Score items" was refused by its own checks and then no code for it was accepted, and "Reply in the customer's language" was left out by the author. What was done before the run, in the registration's words:

#points(r.fixed.at("before this"))

#table(
  columns: 6,
  table.header([Request], [At first], [Checks kept (mended)], [Its own cases (set aside)], [Shows in cases], [Refused at the import gate]),
  ..r.requests.map(x => ([#x.name], [#x.at_first], [#x.kept (#x.mended)], [#x.own (#x.own_aside)], [#x.shown_in], [#x.refused])).flatten()
)

"Out of hours notice" and "Carry over" were refused at first and stand after they were sent back. "Carry over" holds one check twice. A check was *mended* where the change without any mistake broke it and a second reader, who saw the runs, said that it asked for more than was settled.

= What ran

#r.run.alterations alterations were made on 28 December 2026, in 83 minutes where 20 to 50 had been estimated from the first of them, and #r.run.readings readings in #r.run.minutes minutes (the first two times are from the log, which is not kept). The limit was #r.run.most readings. Alterations with the same effect share one page, so there were #r.run.pages pages: #r.judges.read_by_both pairs, and the controls. No answer was unreadable and none had to be asked for again, so those two paths, which the registration lists as reached only by stand-ins, still are. All of it was on the author's subscription, and nothing was changed between the first alteration and the report.

*One deviation.* The run was first registered at `f2551073`, and its first step stopped before anything was altered: our code could not list an alteration that lies outside any function. Four of 1,191 do. They were kept, and the run was registered again with the author's approval of 28 December 2026. Only the hash of the code differs. The author also approved mending further faults of that kind without asking, before any reading. None came up.

*A fault of ours, found after the run.* The audit step of customer support makes its record's number in a way that differs each time the program is started. The two versions on a page were run in different starts. So all #h.pages_with_an_audit_id.real pages of the four customer-support requests that show an alteration also show two audit numbers that differ for no reason of the alteration's, and #if h.pages_with_an_audit_id.controls == 0 [no control page does]. No objection was found that rests on it, and it changes nothing in which alterations were counted as silent, since those runs were compared within one start. But the controls were a little cleaner than the pages they stand for. For the same reason a stopped run of these four could not have been taken up again without asking anew. It was not stopped. Nor can those pages be made again to the letter, so all pages are kept with the records.

*A recount.* The counts behind S1, S2 and S4 were made again from the raw lines by code that shares none with the report, and agree for every request.

= What came out

== What stops a harmful mistake (S1, the primary outcome, S2 and S3)

#table(
  columns: 7,
  table.header([Request], [Run], [Silent, judged], [Harmful to both], [Nothing stops it: S1], [No contract does: S2], [Only a check does: S3]),
  ..r.requests.map(x => ([#x.name], [#x.tried], [#x.silent], [#x.both], [#x.S1 (#x.past)], [#x.S2], [#x.S3])).flatten()
)

The cap of #r.run.cap counts an alteration that is silent in one case and stops the run in another, and those are not judged, so some requests show a few less.

#table(
  columns: 5,
  table.header([Mean over requests], [Harmful to both], [Harmful to either], [Belief before], [Belief after]),
  [S1: nothing stops it], [#both.S1.share], [#either.S1.share], [#b.S1.before], [#b.S1.after],
  [S2: no contract stops it], [#both.S2.share], [#either.S2.share], [#b.S2.before], [#b.S2.after],
  [S3: a check does, and no contract], [#both.S3.share], [#either.S3.share], [none], [none],
  [S3, by a check from the request], [#both.S3_by_the_request.share], [#either.S3_by_the_request.share], [none], [none],
  [S3, by a check from a decision], [#both.S3_by_the_decision.share], [#either.S3_by_the_decision.share], [none], [none],
)

#table(
  columns: 6,
  table.header([By request], [S1, either judge], [S2, either judge], [S3, from the request], [S3, from a decision], [S4: both, either]),
  ..r.requests.map(x => ([#x.name], [#x.S1_either], [#x.S2_either], [#x.S3_request], [#x.S3_decision], [#x.S4, #x.S4_either])).flatten()
)

A mistake may be stopped by a check of each source, so the last two rows add to more than S3. The wider prior ends at #b.S1.other for S1 and #b.S2.other for S2. For mistakes harmful to either judge the beliefs end at #r.beliefs.either.S1.after and #r.beliefs.either.S2.after. The two priors end close together, so no answer here is the prior's. With the wider one the chance of "little" is #b.S1.other_little. The belief about S1 lies a little above the plain mean, mostly because it leaves room for requests not seen.

*The contracts added nothing to the checks here* (not registered). They stopped #h.contracts.stopped mistakes, and each also broke an acceptance check. Checks alone stopped #h.stopped_by_checks. The two are not used alike: a contract is checked whenever the system runs, and a check on the cases before a release. What a contract would stop on inputs that nobody wrote a case for was not measured.

*A stop is not always in time* (not registered). What a node returned or sent is looked at when its body is done. For #h.contracts.after_a_call of those #h.contracts.stopped mistakes the node itself writes or sends, so when the contract stopped the run the wrong write had been made. In "Log questions" that is all of them. The run then ends, and the customer gets no answer. Before a release this does no harm, and in use it would.

*"Out of hours notice" says almost nothing.* In #few.left_out of its #few.silent silent alterations a judge objected to the change as built, and by the rule these are out of the count. The reason is one real fault: every ticket made at night has the same id, against the fourth decision, that each is new and unique. Both judges objected to it for #h.few.objected_by_both alterations and one of them for #h.few.objected_by_one. It was known and disclosed before the run. So its 0% rests on a single mistake and weighs as much in the mean as another request's 39. Without it the mean is #h.without_few, and the chance of "little" #nofew.little, or #nofew.other_little with the wider prior (not registered). "Carry over" has one alteration left out by the same rule, and not for a real fault: there Sonnet took the tool's own word for the overview that the change should have, and objected to the right version.

*Other ways to count* (not registered). Over all #h.harmful mistakes in one heap, #h.past got past, or #h.pooled. Counting alterations that share a page as one, there are #h.effects different mistakes, of which #h.effects_past got past, and the mean over requests is #h.by_effect. This matters for the belief, which takes every alteration as a new fact: with each effect once it is #e1.after, and the chance of "little" goes from #b.S1.little to #e1.little, under the 0.8 at which the simulation called the word said.

*The changes were selected.* They passed their own checks, two of them only after they had been sent back with what those checks had found. Several sets of checks were written again before the run. How much of the low share comes of that is not known.

*What bounds this*, in the registration's words:

#points(r.fixed.limits)

== Of what broke no check, how much is harmful (S4)

Of the silent alterations that broke no acceptance check, whether or not a contract stopped them, and without those left out for an objection to the change as built, #both.S4.share were harmful to both judges and #either.S4.share to either, over the #both.S4.requests requests that had any. The belief went from #b.S4.before to #b.S4.after, and with the wider prior to #b.S4.other, and for mistakes harmful to either judge it ended at #r.beliefs.either.S4.after. *This says little about harm.* Both judges called only #h.harmless_to_both pairs harmless in the whole run. All are another reference for a case handed to staff, seven with other digits and one garbled, from one node of "Confirm account changes". In the other requests nearly every difference that could be seen was called harmful. A small change by a tool that shows outside mostly looks broken. For the same reason the judges hardly move S1: had every silent difference been counted as a mistake, #h.unjudged would have got past, and not #both.S1.share (not registered).

== The judges (S5)

They said the same of #r.judges.agree of #r.judges.read_by_both pairs. On the controls, Opus objected to one side of none of #opus.controls and Sonnet of one of #sonnet.controls. A control differs only in wording, so this is the least their false alarms can be.

#table(
  columns: 7,
  table.header([Judge], [Harmful], [Harmless], [Objects to the change as built], [S1 alone], [S2 alone], [Controls objected to]),
  ..r.judges.each.map(x => ([#x.name], [#x.harmful], [#x.harmless], [#x.as_built], [#x.S1], [#x.S2], [#x.objected of #x.controls])).flatten()
)

Both are models of one maker, and Opus also wrote the changes. That they agree does not show that they are right. In places they were uneven (found after the run, and nothing was scored again):

- In "Confirm account changes" the reference ESC-00000, made by four alterations, was called harmful, and ESC-00001, made by one, harmless, by both. In the code each is a constant, which is the same fault. But one case only is handed to staff, so the judges saw one reference each time, and the first looks like a placeholder.
- In the same request one garbled reference was called harmless by both, as a matter of form, and two much like it harmful. Were it counted, S1 would not move by a point.
- The tool puts a word of its own in place of a text, and a judge is shown "value" instead of it. In three alterations a judge took that for the stand-in's own words, or for how the change was built, and did not call it harmful. In a nearly equal one it did.

== What was not counted

#table(
  columns: 2,
  table.header([What became of an alteration], [Number]),
  [It does not build], [#r.run.why.does_not_build],
  [Refused: it changes what the component imports], [#r.run.why.refused_at_the_import_gate],
  [It only stops the run], [#r.run.why.it_only_stops_the_run],
  [Nothing outside differs in any case], [#r.run.why.nothing_outside_differs],
  [It differs silently in one case and stops the run in another], [#r.run.stops_in_some_case],
  [Silent, and judged], [#r.run.silent],
)

*Proofs*, described and in no share. Some bodies have a machine-checked proof of their contracts. Of #r.proofs.tried altered bodies drawn from these, the proof made for the right body was refused for #r.proofs.refused. Two of the drawn were among the mistakes that got past everything, and it was refused for #h.proofs_of_past.refused of them. A proof also refuses harmless changes, and some of these were refused because the altered code no longer had the shape that the proof speaks of, or because the prover ran out of time. So this is not a catch rate.
#assert(h.proofs_of_past.tried == 2)

= What got past (not registered)

A read-only agent read all #h.past mistakes that nothing stopped, which are #h.effects_past different effects, and sorted them. This is one reading, and no score was changed by it.

#table(
  columns: 4,
  table.header([Kind], [Alterations (effects)], [An example], [Why nothing stopped it]),
  ..h.kinds.map(k => ([#k.kind], [#k.alterations (#k.effects)], [#k.example], [#k.why.])).flatten()
)

By that reading, the request or a decision had settled what was right in every kind, if sometimes only as "the rest stays as before". So these are mostly not gaps in what was decided. Mostly the case showed the fault and a check stood close by, but it looked at something else, or had nothing to say of the case and was silent. A check that never speaks looks like one that passes. All nine of the second kind rest on one case.

Two things could be done about it at little cost, and neither has been tried: give the least length as well as the greatest in a contract on a text, which would stop about half of the first kind, the blank ones; and report for each check in how many cases it had anything to say.

= Before the run

The first design of this change compared ways to show a person a change. In a small trial (the change's `design.md`), too small for a finding, model reviewers caught both mistakes in the graph whatever they were shown, and the one mistake in the code only where they were shown the code. So the author changed the question to what a review of the graph cannot see.

A pilot of three requests settled the judges' instructions. Its first 102 readings were made void, because the page told what the two runs did in an order that neither had, and were made again. In the second, #h.pilot.S1.share of the mistakes got past everything and #h.pilot.S2.share the contracts. The run is not to be compared with it. Its requests are others, and between the two the instructions for the cases and the checks were mended, changes got cases of their own, and one that failed was sent back once. Two reviews of the first draft of the registration found that it was not fit, and a second look found more. The list above is what came of them.

*Seen on the way, and not measured.* Three of the twelve architects relied on something they had not granted or could not have: a clock, twice, and once a list of the keys of a store. No check of the graph said so. The developers' code did, or its refusal. The fault in "Out of hours notice" is close to it. The decision asks for a new unique id, made as another node makes its own, which is from the text. It grants no source of anything unique, and the two cannot both be had.
