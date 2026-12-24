// Lab notebook entry 02 (notebook/README.md), opened with the registration it will close
// (openspec/changes/weave-specified-system, task 8.1). Every figure comes from
// dist/weave.json (`python -m poc.experiment_render`): `report` is the registered report,
// unchanged; `described`, `ended` and `spike` are counts that are no registered outcome.
#let w = json("/dist/weave.json")
#let r = w.report
#let sd = r.seeded
#let dv = w.described
#let dd = dv.development
#let third = w.ended.third
#let fourth = w.ended.fourth
#let of(c) = [#c.covered of #c.of]
#let shown = w.display
#let both(n) = sd.at(n).beliefs.contrast
#let caught(n) = sd.at(n).silent.classes.at("stated-caught")
#let opus = dd.by_model.at("claude-opus-5-6")
#let sonnet = dd.by_model.at("claude-sonnet-5-6")
#let total(m) = m.values().sum(default: 0)
#let rd = dv.reader_defects
#let statable(d) = rd.at(d).values().map(c => c.at("statable-not-stated", default: 0)).sum()
// What the prose says in words: a changed record fails the build here.
#assert(caught("B") == 0 and caught("F2") == 0)
#assert(caught("F1") == sd.F1.silent.coverage.covered)
#assert(sd.F1.silent.by_function.at("node_start_run::date_of").covered == sd.F1.silent.coverage.covered)
#assert(sd.F2.silent.coverage.covered == 0)
#assert(("B", "F1", "F2").all(n => sd.at(n).silent.classes.at("stated-missed") == 0 and sd.at(n).loud.classes.at("stated-missed") == 0))
#assert(both("B").seen.both and both("B").the_priors_agree)
#assert(not both("F1").seen.half and both("F1").the_priors_agree)
#assert(not both("F2").seen.half and not both("F2").the_priors_agree)
#assert(r.readers.B.reports == 0 and r.readers.B.not_built == 0)
#assert(r.readers.F1.coverage.silent.covered == 0)
#assert(statable("F2") == r.readers.F2.coverage.silent.covered)
#assert(r.readers.values().all(x => x.coverage.loud.of == 0))
#assert(dv.compared.differ == 0 and dd.unexplained == 0)
#assert(opus.accepted == opus.trials)
#assert(r.calibration.judged and r.calibration.defects == 1 and r.calibration.acceptable == 1)
#assert(sd.F1.loud.coverage.of == 0 and sd.F2.loud.coverage.of == 0)
#assert(w.spike.calls == w.spike.answered_in_form)
#assert(third.lost_by_node.keys() == ("DropSeen", "GenerateResponse"))
#set document(
  title: "Lab notebook 02: What a graph's statements can say about defects in its nodes",
  author: ("Yoni Lavi"),
  date: datetime(year: 2026, month: 12, day: 23),
)
#set page(margin: 2.5cm, numbering: "1")
#set text(font: "New Computer Modern", size: 11pt)
#set heading(numbering: "1.1")
#set par(justify: true)

#align(center)[
  #text(size: 16pt, weight: "bold")[What a graph's statements can say about defects in its nodes]

  Yoni Lavi

  Lab notebook 02. Opened 23 December 2026. *Open.*
]

This is a lab notebook entry, not a publication. The experiment has run, and this is its account. The entry stays open until it has been reviewed.

= The question

A signal graph states things about its nodes: what each may reach, and contracts on what each returns. What share of the behavioural defects in small node bodies can that vocabulary say anything about, and what share do the statements a graph makes today catch?

= What was registered

The registration is `poc/experiment-registration.json`, approved by the author on 23 December 2026. What it fixes, each outcome with its unit, what was believed beforehand and why, the departures from the design and the limits are set out in `openspec/changes/weave-specified-system/registration-draft.md`. Defects are of two kinds: every mutant a mutation tool makes of the banking library and of two canonical graphs' nodes, and those that model readers find in bodies written by models.

Nothing in it passes or fails. The prediction is a prior, on one contrast between defects in values a body passes through and defects in free text, and the run updates it.

The author's terms were that the steps that call no model run first, and that their result is seen before any model is called.

Two words are used throughout. A defect is *silent* if on some case the body goes on and does something different, and *loud* if it only ever stops. And something *can be said* of a defect if the vocabulary holds a statement that is true of the correct body on every case tried and that the defect breaks; it is *caught today* if the graph already makes such a statement.

= What ran

*The first registration ended with nothing recorded*, on 24 December 2026, at two faults of the harness. Its command was not recognised by the guard that keeps the banking library and the two graphs from being compared early, because of how the file was started. Started another way, with no frozen file changed, it stopped again at the ninetieth of the banking library's mutants, where a check on how an edit is applied was wrong and the edit was right. By then most of those mutants had been built, and none had been run or classed. Both faults were fixed, the whole run was rehearsed on its own sets with the reference in place of everything that could differ from it, and the author approved the experiment again the same day, unchanged but for the harness.

*The second registration ended the same night*, at a third fault of the harness. It had seeded the banking library, and stopped while observing its mutants, on one that returned something of the wrong shape: the harness raised where it should have recorded a failed run. Sixteen mutants had been observed, and the log says of each only whether it differed from its reference. None was classed. The rehearsal had used the reference in place of every mutant, and a reference never returns a wrong shape, so it now also tries a body that does every odd thing its types allow, on every node. That search found one more fault, in the payments handle itself, which let a payment of "not a number" through where the grant had no cap.

The author approved a third registration the same day, and allowed any further fault of the harness, in the steps that call no model, to be fixed and registered again without asking, so long as no definition moved and no coverage had been seen.

*The third registration was stopped by the author the same day.* Its seeded half, which calls no model, had finished. Its developer agents had not: #third.attempted of 80 trials had been attempted, and #third.lost of them were lost because a model's answer took longer than the harness allowed, all on the same two nodes. Of the #third.trials recorded, #third.accepted were accepted. The author chose to move to newer models rather than spend another day on the older ones. A short trial had shown that the newer models answered the same requests in time and refused none (#w.spike.calls calls); it did not judge what they wrote. The choice was made with the seeded results and the finished trials in view. All of its records are kept in `poc/experiment-ended/95673cc/`, and no figure below includes them.

The fourth registration, approved that day, changes the models, the number of repetitions, the time allowed for one answer and the priority the run is given on its machine. It changes no outcome, case, defect or prior. It ran the seeded half again, whose answer was by then known, and got the same.

*The fourth registration was stopped by the author the same day*, after 4 of its 48 developer trials. When a proof did not build, the harness passed on the end of the build's log, where warnings often hid the error, so in #fourth.unexplained of that run's #fourth.proof_refusals refused proofs, and #third.unexplained of the third's #third.proof_refusals, the agent was not told what was wrong. No verdict was wrong, but acceptance in both runs is too low, by an amount that is not known. The fifth registration, approved that day, gives the errors first, and tells the agent one rule of the gate that it had not been told. It keeps the fourth's seeded half: the author changed the rule that nothing is carried from one registration to the next, for a step none of whose inputs has changed. The fourth's records are in `poc/experiment-ended/b133c4a/`.

*The fifth registration ran every step to its report* on 24 December 2026, with no failed call: #dd.trials developer trials, #dv.readings readings of #(r.readers.values().map(x => x.bodies).sum()) bodies, and a comparison of the accepted bodies of each of #dv.compared.statements statements. It was registered with the seeded results already known, so those were blind only in the third. What the developers and readers did was not known, except for the trials of the two runs before.

*One deviation.* The registration has the author judge the confirmed defects in twenty sampled bodies. The author declined, on 24 December 2026, and a fresh model agent judged them instead, shown only the code, the tasks and the findings.

= What came out

== Seeded defects

This is the registered outcome O1, with what the graphs catch today beside it.

#table(
  columns: 5,
  [Set], [Silent defects], [Something can be said], [In every case they show], [Caught today],
  [Banking library], [#sd.B.silent.coverage.of], [#sd.B.silent.coverage.covered], [#sd.B.silent.coverage_on_every_case.covered], [#caught("B")],
  [Feed triage], [#sd.F1.silent.coverage.of], [#sd.F1.silent.coverage.covered], [#sd.F1.silent.coverage_on_every_case.covered], [#caught("F1")],
  [Customer support], [#sd.F2.silent.coverage.of], [#sd.F2.silent.coverage.covered], [#sd.F2.silent.coverage_on_every_case.covered], [#caught("F2")],
)

*Banking.* Something can be said of #of(sd.B.silent.coverage) silent defects. The mean over functions is believed to be #shown.B.median (90% between #shown.B.low and #shown.B.high). That none is caught today was known before the run: no banking graph states a contract on an output, so it is a check and not a finding. The count is generous. One silent case about which something can be said covers a defect whatever its others show, and by the stricter count it is #sd.B.silent.coverage_on_every_case.covered.

*Feed triage.* All #sd.F1.silent.coverage.covered covered defects are in one function, the one that turns a time into a date, and the graph's contract on that date already catches them. In every other function nothing can be said of any. So the share over defects says little here, and the mean over functions is #shown.F1.mean.

*Customer support.* Nothing can be said of any of the #sd.F2.silent.coverage.of silent defects.

*Loud defects* (O1b): #of(sd.B.loud.coverage) in the banking library, by the scope of a grant; the two graphs' nodes had none. Counting defects that only change a prompt (O1s), the silent figures are #of(sd.B.silent_with_unobservable), #of(sd.F1.silent_with_unobservable) and #of(sd.F2.silent_with_unobservable). No statement that was made was broken without being caught (O3), which holds by construction. Of what can be said, what is not yet said (O4) is all of banking's silent share, and none of feed triage's.

== The prior, and what became of it

The prior was about two rates in the banking library: that something can be said of at least half the silent defects in values a body passes through, and of at least twice the share of those in free text.

#table(
  columns: 5,
  [Belief that both hold], [Before], [After], [Before, weak prior], [After, weak prior],
  [Banking library], [#shown.B.both.stated.before], [#shown.B.both.stated.after], [#shown.B.both.weak.before], [#shown.B.both.weak.after],
  [Feed triage], [#shown.F1.both.stated.before], [#shown.F1.both.stated.after], [#shown.F1.both.weak.before], [#shown.F1.both.weak.after],
  [Customer support], [#shown.F2.both.stated.before], [#shown.F2.both.stated.after], [#shown.F2.both.weak.before], [#shown.F2.both.weak.after],
)

In the banking library the defects themselves are #of(sd.B.silent.by_family.at("structured from input")) for values passed through, which is exactly at the half, and #of(sd.B.silent.by_family.at("free text")) for free text. A defect counts in each family it shows in. The belief rose under both priors, which end close together. It is a belief about the functions of this library, from #both("B").functions.at("structured from input") functions of the first kind and #both("B").functions.at("free text") of the second. Customer support has #both("F2").defects.at("structured from input") defects of the first kind and #both("F2").defects.at("free text") of the second, and there the two priors disagree by more than was registered, so that answer is the prior's and not the data's.

== Defects that readers found

Two models read bodies written by models, and a report counted only if running the body confirmed it (O2).

#table(
  columns: 5,
  [Set], [Bodies], [Reports], [Distinct confirmed defects], [Something can be said],
  [Banking library], [#r.readers.B.bodies], [#r.readers.B.reports], [#r.readers.B.distinct_defects], [#r.readers.B.coverage.silent.covered],
  [Feed triage], [#r.readers.F1.bodies], [#r.readers.F1.reports], [#r.readers.F1.distinct_defects], [#r.readers.F1.coverage.silent.covered],
  [Customer support], [#r.readers.F2.bodies], [#r.readers.F2.reports], [#r.readers.F2.distinct_defects], [#r.readers.F2.coverage.silent.covered],
)

All were silent. In customer support, #rd.F2.FetchContext.at("statable-not-stated") of the #statable("F2") are in the node that looks up a question, and #rd.F2.GenerateResponse.at("statable-not-stated") in the one that answers it; a contract could be written for each and none is. In the banking library nothing was reported, so nothing is learned there about what can be said. Each of those bodies is one host call inside a fixed shell, with little room for a defect.

"Confirmed" means that the body did something other than the reference, and not that it was wrong: the reference is one implementation. The sample meant to measure that gap held only #(r.calibration.defects + r.calibration.acceptable) findings. The agent that judged them called #r.calibration.defects a defect and #r.calibration.acceptable acceptable variation. Two are too few to put a rate on, the agent is of the same model family as the readers and the developers, and *no person has checked any of the #(r.readers.values().map(x => x.distinct_defects).sum()) defects*.

== What the developer agents did

Within five attempts #dd.accepted of #dd.trials trials were accepted (O6): #opus.accepted of #opus.trials by Opus 5.6 and #sonnet.accepted of #sonnet.trials by Sonnet 5.6, and #opus.accepted_first and #sonnet.accepted_first at the first attempt. The third registration's older models had #third.accepted of #third.trials, but the feedback, the brief and the time allowed changed as well as the models, and that run's slowest trials are missing from its count. The difference is credited to none of these alone.

No two accepted bodies of one statement behaved differently on the cases tried: #dv.compared.differ of #dv.compared.of pairs (O5). That is a lower bound, since the cases are finite. Where a statement fixes the output it could not have come out otherwise.

= What this does not show

- The seeded defects are what one mutation tool makes of small functions. They are a census of those, and no sample of the defects that people or models write.
- The remaining choices in O1 all raise it. A defect takes its best class over the nodes that share a function, and what can be said is fitted to finite cases.
- The seeded and the readers' figures are not comparable. The first counts a statement broken anywhere in what a body does, and the second only a statement about the part a reader named.
- Developers, readers and the agent that judged the sample are one family of models. They give diversity and not independence.
- The vocabulary has no way to speak of which variant a result is, or of a list's elements. Several nodes are left with nothing but a bound on their calls, so a low figure there is a fact about the vocabulary.

= Records

The registered run is in `poc/experiment-runs/`, and the two stopped runs and the short trial in `poc/experiment-ended/`. Every record carries a digest of itself and the registration it was made under. The seeded half's name the fourth.
