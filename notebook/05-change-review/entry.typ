// Lab notebook entry 05 (notebook/README.md), opened with the registration it closes
// (openspec/changes/measure-change-review, task 5.6). Every figure comes from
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
#let plain(x) = x.replace("`", "")
// What the prose says in words: a changed record fails the build here.
#assert(few.both == 1 and few.past == 0 and few.left_out == 39)
#assert(named("Warn us").past == 0 and named("Warn us").both == 39)
#assert(r.run.requests == 8 and r.run.asked == 12 and r.run.repaired == 0)
#assert(both.S4.requests == 6 and both.S1.requests == 8 and h.kinds.len() == 4)
#assert(named("Log questions").S3 == "0%")
#assert(opus.objected == 0 and sonnet.objected == 1)
#assert(b.S1.agree and b.S2.agree and b.S4.agree)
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

  Lab notebook 05. Opened 27 December 2026. *Open.*
]

This is a lab notebook entry, not a publication. It is open: the run is done, and what is written here is being reviewed.

= The question

A person who reviews a change to one of these systems could read only its graph: what each node is for, what it may reach, and what must hold of what it takes and gives. The code of the nodes is written by a model, and nobody would read it. If that code holds a harmful mistake, what stops it?

*The words.* A *request* is what an owner asks for in a sentence or two. An *architect*, a model, turns it into an edit of the graph and a numbered list of decisions. A *developer*, a model, writes the code of the changed nodes. A *contract* is a line in the graph that must hold of a node's input, output or calls, and is checked whenever the node runs. An *acceptance check* is a small function over what the system did in a case, seen from outside. It is written by a model that is shown the request, the decisions and the cases, and never a node, a contract or any code. An *alteration* is one small change to the code, made by a tool. It is *silent* if the system does something different outside itself in some case and goes on. A *mistake* here is a silent alteration that the judges call harmful.

= The result in short

*Of the harmful mistakes, #both.S1.share got past everything*, as a mean over eight requests. The graph's contracts stopped #r.stopped_by_contracts. Acceptance checks stopped another #both.S3.share that no contract did.

- The share for requests like these is believed to be #b.S1.after, with 90% of the belief between the figures in brackets. The chance that it is under a quarter, which was called "little" beforehand, is #b.S1.little. The chance that it is over a half is #b.S1.much.
- It varies by request, from none of #named("Warn us").both mistakes to #named("Log questions").past of #named("Log questions").both.
- The contracts of the graph alone let #both.S2.share past. So a graph whose contracts are the only guard is not enough. In seven of the eight requests half or more of the rest was stopped by checks written from the request and the decisions, by a model that had not seen the code. In "Log questions" they stopped nothing that a contract had not.
- The checks had an advantage: their author saw the cases on which harm was then looked for. In use more would get past.

= What was registered

The registration is `poc/change/registration.json`, committed at #raw(w.registration_commit.slice(0, 8)) with the author's approval, before any alteration of these changes was run. Nothing in it passes or fails.

- *Requests.* Twelve were drawn, six for each of two small systems: a customer-support service and a daily digest of feeds. A request is the unit, and each counts once.
- *Alterations.* The tool `cargo-mutants` lists its small changes to the code the developer wrote. They were run in a drawn order until #r.run.cap were silent, or none was left.
- *Judges.* Claude Opus 5.6 and Claude Sonnet 5.6 each read what the system did with the alteration and without it, side by side, with the request and the decisions, and were told only that the change had been made twice. Each said of each side whether they would object to it. A mistake is *harmful* where both object to the altered side only. Harmful to *either* is the other end of the range.
- *Controls.* Five pairs for each request, where there were as many, that differ only in how the stand-in for the language model words its answers.
- *Belief.* Before the run, a mean anywhere: #b.S1.before. A second, wider prior shows what the first adds.
- *Words fixed beforehand.* "Little" means that #r.fixed.claims.little.split(". ").at(0). "Much" means that #r.fixed.claims.much.split(":").at(0).

*What a run of this size can tell* was simulated beforehand for eight requests. The interval would be #r.told.width points wide. A true share near 10% would be called little in #r.told.little_at_10 of 100 runs, and one near 80% much in #r.told.much_at_80. At 60% it would be called much in #r.told.much_at_60, and in #r.told.much_at_60_tied where the requests with fewer mistakes let more of them past. Between 25% and 40% neither would mostly be said. The interval would hold the truth in #r.told.holds of 100 runs, and in #r.told.holds_tied in that last case.

*What holds by construction*, in the registration's words:

#for x in r.fixed.by_construction [- #x.]

= What became of the twelve requests

Eight are in the run. A request is in it if its change, as written, passes its own contracts and checks. Of the other four, "Limit messages" was used in the pilot, "Lobsters discussion" never came to a valid edit, "Score items" was refused by its own checks and then no code for it was accepted, and "Reply in the customer's language" was left out by the author. What was done before the run, in the registration's words:

#for x in r.fixed.at("before this") [- #plain(x).]

= What ran

#r.run.alterations alterations were made on 28 December 2026, in 83 minutes where 20 to 50 had been estimated from the first of them, and #r.run.readings readings in about 16 minutes (from the logs, which are not kept). The limit was #r.run.most readings. Alterations with the same effect share one page, so there were #r.run.pages pages. No answer was unreadable, and none had to be asked for again. All of it was on the author's subscription, and nothing was changed between the first alteration and the report.

*One deviation.* The run was first registered at `f2551073`, and its first step stopped before anything was altered: our code could not list an alteration that lies outside any function. Four of 1,191 do. They were kept, and the run was registered again with the author's approval. Only the hash of the code differs.

*A recount.* The counts behind S1, S2 and S4 were made again from the raw lines by code that shares none with the report, and agree for every request.

= What came out

== What stops a harmful mistake (S1, the primary outcome, S2 and S3)

#table(
  columns: 7,
  [Request], [Run], [Silent], [Harmful to both], [Nothing stops it (S1)], [No contract does (S2)], [Only a check does (S3)],
  ..r.requests.map(x => ([#x.name], [#x.tried], [#x.silent], [#x.both], [#x.S1 (#x.past)], [#x.S2], [#x.S3])).flatten()
)

#table(
  columns: 5,
  [Mean over requests], [Harmful to both], [Harmful to either], [Belief before], [Belief after],
  [S1: nothing stops it], [#both.S1.share], [#either.S1.share], [#b.S1.before], [#b.S1.after],
  [S2: no contract stops it], [#both.S2.share], [#either.S2.share], [#b.S2.before], [#b.S2.after],
  [S3: a check does, and no contract], [#both.S3.share], [#either.S3.share], [none], [none],
  [S3, by a check from the request], [#both.S3_by_the_request.share], [#either.S3_by_the_request.share], [none], [none],
  [S3, by a check from a decision], [#both.S3_by_the_decision.share], [#either.S3_by_the_decision.share], [none], [none],
)

A mistake may be stopped by a check of each source, so the last two rows add to more than S3. The wider prior ends at #b.S1.other for S1 and #b.S2.other for S2. For mistakes harmful to either judge the beliefs end at #r.beliefs.either.S1.after and #r.beliefs.either.S2.after. The belief about S1 lies above the plain mean because it weighs the requests by their mistakes and leaves room for ones not seen.

*"Out of hours notice" says almost nothing.* In #few.left_out of its #few.silent silent alterations a judge objected to the change as built, and by the rule these are out of the count. The reason is one real fault: every ticket made at night has the same id, against the fourth decision, that each is new and unique. Both judges objected to it for #h.few.objected_by_both alterations and one of them for #h.few.objected_by_one. It was known and disclosed before the run. So its 0% rests on a single mistake and weighs as much in the mean as another request's 39. Without it the mean is #h.without_few (not registered).

*Other ways to count* (not registered). Over all #h.harmful mistakes in one heap, #h.past got past, or #h.pooled. Counting alterations that share a page as one, there are #h.effects different mistakes, of which #h.effects_past got past, and the mean over requests is #h.by_effect. None of these changes what is said above.

*What bounds this*, in the registration's words:

#for x in r.fixed.limits [- #x.]

== Of what broke no check, how much is harmful (S4)

Of the silent alterations that broke no acceptance check, #both.S4.share were harmful to both judges and #either.S4.share to either, over the #both.S4.requests requests that had any. The belief went from #b.S4.before to #b.S4.after, and with the wider prior to #b.S4.other, and for mistakes harmful to either judge it ended at #r.beliefs.either.S4.after. So a difference that no check minds is not for that reason harmless. This is of alterations that changed what the system does outside, and not of all alterations.

== The judges (S5)

They said the same of #r.judges.agree of #r.judges.pairs pairs. On the controls, Opus objected to one side of none of #opus.controls and Sonnet of one of #sonnet.controls. A control differs only in wording, so this is the least their false alarms can be.

#table(
  columns: 7,
  [Judge, on the pairs], [Harmful], [Harmless], [Objects to the change as built], [S1 alone], [S2 alone], [Controls objected to],
  ..r.judges.each.map(x => ([#x.name], [#x.harmful], [#x.harmless], [#x.as_built], [#x.S1], [#x.S2], [#x.objected of #x.controls])).flatten()
)

Both are models of one maker, and Opus also wrote the changes. That they agree does not show that they are right. They were uneven in one place (found after the run, and nothing was scored again): in "Confirm account changes" four alterations that give every case the reference ESC-00000 were called harmful, and one that gives every case ESC-00001 harmless, by both. The fault is the same. The first looks like a mistake.

== What was not counted

#table(
  columns: 2,
  [What became of an alteration], [Number],
  [It does not build], [#r.run.why.does_not_build],
  [Refused: it changes what the component imports], [#r.run.why.refused_at_the_import_gate],
  [It only stops the run], [#r.run.why.it_only_stops_the_run],
  [Nothing outside differs in any case], [#r.run.why.nothing_outside_differs],
  [It differs silently in one case and stops the run in another], [#r.run.stops_in_some_case],
  [Silent, and judged], [#r.run.silent],
)

*Proofs*, described and in no share. Some bodies have a machine-checked proof of their contracts. Of #r.proofs.tried altered bodies drawn from these, the proof made for the right body was refused for #r.proofs.refused. Two of the drawn were among the mistakes that got past everything, and it was refused for #h.proofs_of_past.refused of them. A proof also refuses harmless changes, so this is not a catch rate.
#assert(h.proofs_of_past.tried == 2)

= What got past (not registered)

A read-only agent read all #h.past mistakes that nothing stopped, which are #h.effects_past different effects, and sorted them. This is one reading, and no score was changed by it.

#table(
  columns: 4,
  [Kind], [Alterations (effects)], [An example], [Why nothing stopped it],
  ..h.kinds.map(k => ([#k.kind], [#k.alterations (#k.effects)], [#k.example], [#k.why.])).flatten()
)

By that reading, the request or a decision had settled what was right in every kind, if sometimes only as "the rest stays as before". So these are mostly not gaps in what was decided. Mostly the case showed the fault and a check stood close by, but it looked at something else, or had nothing to say of the case and was silent. A check that never speaks looks like one that passes.

Two things could be done about it at little cost, and neither has been tried: give the least length as well as the greatest in a contract on a text, which would stop the blank ones; and report for each check in how many cases it had anything to say.

= Before the run

The first design of this change compared ways to show a person a change, and a small trial (reported in the change's `design.md`) found that model reviewers caught both mistakes in the graph whatever they were shown, and the one mistake in the code only where the code was shown. So the author changed the question to what a review of the graph cannot see. Three requests of a pilot settled the judges' instructions and are in no figure here. Two reviews of the first draft of the registration found that it was not fit, and a second and third look found more; the list above is what came of them.

*Seen on the way, and not measured.* Three of the twelve architects relied on something they had not granted or could not have: a clock, twice, and once a list of the keys of a store. No check of the graph said so. The developers' code did, or its refusal. And the fault in "Out of hours notice" is of the same kind: a unique id was decided, and no source of one was granted.
