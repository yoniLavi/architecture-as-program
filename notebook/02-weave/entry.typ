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
#let fix = w.corrected.mended
#let fs = fix.summary
#let fd = fix.display
#let sent = w.corrected.sent_only
#let cmp = dv.compared
#let base(n) = r.readers.at(n).baseline
#let sum-over(k) = r.cost.values().map(c => c.at(k)).sum()
#let refused(k) = r.cost.values().map(c => c.refusals.at(k, default: 0)).sum()
#let caught(n) = sd.at(n).silent.classes.at("stated-caught")
#let opus = dd.by_model.at("claude-opus-5-6")
#let sonnet = dd.by_model.at("claude-sonnet-5-6")
#let total(m) = m.values().sum(default: 0)
#let rd = dv.reader_defects
#let statable(d) = rd.at(d).values().map(c => c.at("statable-not-stated", default: 0)).sum()
#assert(fs.loud.coverage_on_every_case.covered == 0 and sd.B.loud.coverage_on_every_case.covered == 0)
#assert(fs.silent.classes.at("stated-caught") == 0 and fix.beliefs.contrast.seen.both)
#assert(sd.B.silent.atom_kinds.provenance == 1 and fs.silent.atom_kinds.provenance == 1)
#assert(base("B").bodies_that_differ == 0 and not both("F1").seen.both and not both("F2").seen.both)
#assert(cmp.same_program_by_node.keys() == ("SendMoney", "UpdateScheduledTransaction", "UpdateUserInfo"))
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
#assert(cmp.differ == 0 and dd.unexplained == 0)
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

  Lab notebook 02. Opened 23 December 2026, closed 24 December 2026.
]

This is a lab notebook entry, not a publication. The experiment has run and two agents have reviewed this account of it. It is closed: from here on it changes only by dated addenda.

= The question

A signal graph states things about its nodes: what each may reach, and contracts on what each returns. What share of the behavioural defects in small node bodies can that vocabulary say anything about, and what share do the statements a graph makes today catch?

= What was registered

The registration is `poc/experiment-registration.json`, first approved by the author on 23 December 2026 and last on 24 December. What it fixes, each outcome with its unit, what was believed beforehand and why, the departures from the design and the limits are set out in `openspec/changes/weave-specified-system/registration-draft.md`. Defects are of two kinds: every mutant a mutation tool makes of the banking library and of two canonical graphs' nodes, and those that model readers find in bodies written by models.

Nothing in it passes or fails. The prediction is a prior, on one contrast between defects in values a body passes through and defects in free text, and the run updates it.

The author's terms were that the steps that call no model run first, and that their result is seen before any model is called. From the fourth registration on they were to run through every step.

Two choices were made after the pilot had been seen: to judge silent and loud defects apart, and the contrast that the prior is about, which the author chose on a pilot count that was later found wrong and put right before registration.

Two words are used throughout. A defect is *silent* if on some case the body goes on and does something different, and *loud* if it only ever stops. And something *can be said* of a defect if the vocabulary holds a statement that is true of the correct body on every case tried and that the defect breaks; it is *caught today* if the graph already makes such a statement.

= What ran

*The first registration ended with nothing recorded*, on 24 December 2026, at two faults of the harness. Its command was not recognised by the guard that keeps the banking library and the two graphs from being compared early, because of how the file was started. Started another way, with no frozen file changed, it stopped again at the ninetieth of the banking library's mutants, where a check on how an edit is applied was wrong and the edit was right. By then most of those mutants had been built, and none had been run or classed. Both faults were fixed, the whole run was rehearsed on its own sets with the reference in place of everything that could differ from it, and the author approved the experiment again the same day, unchanged but for the harness.

*The second registration ended the same night*, at a third fault of the harness. It had seeded the banking library, and stopped while observing its mutants, on one that returned something of the wrong shape: the harness raised where it should have recorded a failed run. Sixteen mutants had been observed, and the log says of each only whether it differed from its reference. None was classed. The rehearsal had used the reference in place of every mutant, and a reference never returns a wrong shape, so it now also tries a body that does every odd thing its types allow, on every node. That search found one more fault, in the payments handle itself, which let a payment of "not a number" through where the grant had no cap.

The author approved a third registration the same day, and allowed any further fault of the harness, in the steps that call no model, to be fixed and registered again without asking, so long as no definition moved and no coverage had been seen.

*The third registration was stopped by the author the same day.* Its seeded half, which calls no model, had finished. Its developer agents had not: #third.attempted of 80 trials had been attempted, and #third.lost of them were lost because a model's answer took longer than the harness allowed, all on the same two nodes. Of the #third.trials recorded, #third.accepted were accepted. The author chose to move to newer models rather than spend another day on the older ones. A short trial had shown that the newer models answered the same requests in time and refused none (#w.spike.calls calls); it did not judge what they wrote. The choice was made with the seeded results and the finished trials in view. All of its records are kept in `poc/experiment-ended/95673cc/`, and no figure below includes them.

The fourth registration, approved that day, changes the models, the number of repetitions, the time allowed for one answer and the priority the run is given on its machine. It changes no outcome, case, defect or prior. It did redraw the twenty bodies sampled for calibration, since the draw is over names that hold the model and the repetition; that was not noticed until the review of this entry. It ran the seeded half again, whose answer was by then known, and got the same.

*The fourth registration was stopped by the author the same day*, after 4 of its 48 developer trials. When a proof did not build, the harness passed on the end of the build's log, where warnings often hid the error, so in #fourth.unexplained of that run's #fourth.proof_refusals refused proofs, and #third.unexplained of the third's #third.proof_refusals, the agent was not told what was wrong. No verdict was wrong, but acceptance in both runs was probably lowered, by an amount that is not known. The fifth registration, approved that day, gives the errors first, and tells the agent one rule of the gate that it had not been told. It keeps the fourth's seeded half: the author changed the rule that nothing is carried from one registration to the next, for a step none of whose inputs has changed. The files that only put the steps in order had changed, and are left out of that check by judgement. The fourth's records are in `poc/experiment-ended/b133c4a/`.

*The fifth registration ran every step to its report* on 24 December 2026, with no failed call: #dd.trials developer trials, #dv.readings readings of #(r.readers.values().map(x => x.bodies).sum()) bodies, and a comparison of the accepted bodies of each of #cmp.statements statements. It was registered with the seeded results already known, so those were blind only in the third. What the developers and readers did was not known, except for the trials of the two runs before.

*One deviation.* The registration has the author judge the confirmed defects in twenty sampled bodies. The author declined, on 24 December 2026, and a fresh model agent judged them instead, shown only the code, the tasks and the findings.

*A fault found after the run.* Two agents reviewed this entry before it closed. One found that the harness took text that was not JSON for a node's output, where the graph's own adapter raises and the run fails. Four of the banking library's mutants do nothing but fail in that way, and had been counted as silent, with something to be said of each. The author was shown this, and chose to report the registered figures and corrected ones, and to trust the corrected. The correction runs the same steps on the same builds with the fault mended (`poc/experiment_corrected.py`), with every result in view. The pilot, made again in the same way, did not change, and the two graphs do not pass through that code.

= What came out

== Seeded defects

The tool made #dv.mutants.B mutants of the banking library, #dv.mutants.F1 of feed triage's nodes and #dv.mutants.F2 of customer support's. This table is the registered outcome O1, with what the graphs catch today beside it, and the correction in its own row.

#table(
  columns: 5,
  [Set], [Silent defects], [Something can be said], [In every case they show], [Caught today],
  [Banking, *corrected*], [#fs.silent.coverage.of], [#fs.silent.coverage.covered], [#fs.silent.coverage_on_every_case.covered], [0],
  [Banking, as registered], [#sd.B.silent.coverage.of], [#sd.B.silent.coverage.covered], [#sd.B.silent.coverage_on_every_case.covered], [#caught("B")],
  [Feed triage], [#sd.F1.silent.coverage.of], [#sd.F1.silent.coverage.covered], [#sd.F1.silent.coverage_on_every_case.covered], [#caught("F1")],
  [Customer support], [#sd.F2.silent.coverage.of], [#sd.F2.silent.coverage.covered], [#sd.F2.silent.coverage_on_every_case.covered], [#caught("F2")],
)

*Banking.* Something can be said of #of(fs.silent.coverage) silent defects, once corrected. The mean over functions is #fd.mean, and is believed to be #fd.median (90% between #fd.low and #fd.high); as registered it was #shown.B.mean, believed to be #shown.B.median (#shown.B.low to #shown.B.high). The count is generous: one silent case about which something can be said covers a defect whatever its others show, and by the stricter count it is #fs.silent.coverage_on_every_case.covered. One of the #fs.silent.coverage.covered rests on a provenance statement alone, a kind that no pilot had reached. That none is caught today was known before the run, since no banking graph states a contract on an output: it is a check and not a finding.

*Feed triage.* All #sd.F1.silent.coverage.covered covered defects are in one function, which turns a time into a date, and what catches them is a contract that the date is ten characters long. That function has #sd.F1.silent.by_function.at("node_start_run::date_of").of silent defects, and the rest give a wrong date of the right length. Of the #sd.F1.silent.coverage.covered, only #sd.F1.silent.coverage_on_every_case.covered are caught in every case they show. In every other function nothing can be said of any. So the share over defects says little here: the mean over functions is #shown.F1.mean, believed to be #shown.F1.median (#shown.F1.low to #shown.F1.high).

*Customer support.* Nothing can be said of any of the #sd.F2.silent.coverage.of silent defects (believed mean #shown.F2.median, #shown.F2.low to #shown.F2.high).

*Loud defects* (O1b) are #of(fs.loud.coverage) in the banking library, corrected, and #of(sd.B.loud.coverage) as registered (believed mean #w.estimates.loud_B), all by the scope of a grant and none in every case. The two graphs' nodes had none.

*The other registered figures, as registered.* With defects that only change a prompt (O1s), the silent figures are #of(sd.B.silent_with_unobservable), #of(sd.F1.silent_with_unobservable) and #of(sd.F2.silent_with_unobservable). With mutants that the derived import gate refuses, silent and loud together, they are #of(sd.B.together_with_gate_refused), #of(sd.F1.together_with_gate_refused) and #of(sd.F2.together_with_gate_refused). #sd.B.silent_caught_only_where_loud silent banking defects are caught only in cases where they are loud, and are not counted. No statement that was made was broken without being caught (O3), which holds by construction. What can be said and is not yet (O4) is all of the silent share for every banking subject, and none for feed triage's one.

== The prior, and what became of it

The prior was about the banking library, and about means over functions: that something can be said of a silent defect in a value a body passes through at a rate of at least a half, and at a rate at least twice that for free text.

#table(
  columns: 5,
  [Belief that both hold], [Before], [After], [Before, weak prior], [After, weak prior],
  [Banking, *corrected*], [#fd.claims.both.stated.before], [#fd.claims.both.stated.after], [#fd.claims.both.weak.before], [#fd.claims.both.weak.after],
  [Banking, as registered], [#shown.B.claims.both.stated.before], [#shown.B.claims.both.stated.after], [#shown.B.claims.both.weak.before], [#shown.B.claims.both.weak.after],
  [Feed triage], [#shown.F1.claims.both.stated.before], [#shown.F1.claims.both.stated.after], [#shown.F1.claims.both.weak.before], [#shown.F1.claims.both.weak.after],
  [Customer support], [#shown.F2.claims.both.stated.before], [#shown.F2.claims.both.stated.after], [#shown.F2.claims.both.weak.before], [#shown.F2.claims.both.weak.after],
)

*The run does not settle it.* Corrected, the belief that both hold hardly moved from the stated prior, and stands below even. Of the two claims alone, the first went from #fd.claims.half.stated.before to #fd.claims.half.stated.after and the second from #fd.claims.twice.stated.before to #fd.claims.twice.stated.after. The rise as registered was the harness's fault: the four defects it wrongly counted were all of the first kind and all covered.

What the defects themselves show is thin. Corrected, #of(fs.silent.by_family.at("structured from input")) are covered among values passed through, over #fix.beliefs.contrast.functions.at("structured from input") functions with a mean of #fd.passed, and #of(fs.silent.by_family.at("free text")) in free text, over #fix.beliefs.contrast.functions.at("free text") with a mean of #fd.prose. Both claims are true of those defects. As registered the first mean was #shown.B.passed. A defect counts in each family it shows in.

*It also turns on a definition.* The family of values passed through takes in whatever a service answered, as well as what a body sent. Counting only what was sent, after the run, the belief ends at #sent.display.claims.both.stated.after under the stated prior and #sent.display.claims.both.weak.after under the weak one. But that is #of(sent.summary.silent.by_family.at("structured from input")) defects in #sent.beliefs.contrast.functions.at("structured from input") functions. An answer that goes from below even to high on what is filed where is no answer yet. The registered comparison of two priors does not show this.

On the two graphs the claim that both hold is false of the defects themselves. Feed triage's belief rose all the same, from #both("F1").functions.at("structured from input") functions of the first kind. In customer support there are #both("F2").defects.at("structured from input") defects of the first kind and #both("F2").defects.at("free text") of the second, and the two priors disagree by more than was registered, so that answer is the prior's and not the data's.

== Defects that readers found

Two models read bodies written by models, and a report counted only if running the body showed a difference from the reference in the part it named (O2).

#table(
  columns: 6,
  [Set], [Bodies], [Reports], [Confirmed], [Distinct, by body and part], [Something can be said],
  [Banking library], [#r.readers.B.bodies], [#r.readers.B.reports], [#r.readers.B.confirmed], [#r.readers.B.distinct_defects], [#r.readers.B.coverage.silent.covered],
  [Feed triage], [#r.readers.F1.bodies], [#r.readers.F1.reports], [#r.readers.F1.confirmed], [#r.readers.F1.distinct_defects], [#r.readers.F1.coverage.silent.covered],
  [Customer support], [#r.readers.F2.bodies], [#r.readers.F2.reports], [#r.readers.F2.confirmed], [#r.readers.F2.distinct_defects], [#r.readers.F2.coverage.silent.covered],
)

The believed means over nodes are #w.estimates.readers_F1 for feed triage and #w.estimates.readers_F2 for customer support. Another #r.readers.F1.differs_elsewhere and #r.readers.F2.differs_elsewhere reports differed only in a part they did not name.

*Confirmed is a low bar.* #base("F1").bodies_that_differ of feed triage's #r.readers.F1.bodies bodies differ from the reference on some case of their own, and #base("F2").bodies_that_differ of customer support's #r.readers.F2.bodies, so a report can be confirmed by a difference that is not the one it describes. The review of this entry found that so in at least seven of the #(r.readers.values().map(x => x.distinct_defects).sum()), having looked at only some. The reference is also one implementation, and differing from it is not being wrong. The sample meant to measure that held #(r.calibration.defects + r.calibration.acceptable) findings, of which the judging agent called #r.calibration.defects a defect and #r.calibration.acceptable acceptable variation. *No person has checked any of them.*

*Customer support's #statable("F2") are two causes.* In #rd.F2.FetchContext.at("statable-not-stated") a question is cut at a number of bytes where the limit is of characters, and a contract could say that the question is unchanged. The other #rd.F2.GenerateResponse.at("statable-not-stated") make one more round of look-ups than the reference does, which only a bound on calls taken from the reference's own behaviour can tell. The task its writer was given sets no such bound, so whether those are defects is open. Nor is a bound on calls a contract on an output, and the graph states none.

*The defects are not independent.* They are counted by body and part, and the same few mistakes recur, the limit in bytes above all. All are filed as silent, but in four the only part a reader named is that the body stopped.

*In the banking library there was nothing to find.* None of the #r.readers.B.bodies bodies differs from the reference on any case, and neither reader reported anything. So nothing is learned there of what can be said.

== What the developer agents did

This is the registered outcome O6, for each node over #r.cost.SendMoney.trials trials.

#table(
  columns: 6,
  [Node], [Accepted], [Attempts], [Refused at the proof], [Model seconds], [Lines of statement],
  ..r.cost.pairs().map(((n, c)) => ([#n], [#c.accepted], [#c.attempts], [#c.refusals.at("proof", default: 0)], [#calc.round(c.model_seconds)], [#c.statement_lines])).flatten()
)

In all #dd.accepted of #dd.trials trials were accepted within five attempts, after #refused("proof") refusals at the proof and #refused("translate") at the translation. *Not registered, and described only:* Opus 5.6 had #opus.accepted of #opus.trials accepted, #opus.accepted_first at the first attempt, and Sonnet 5.6 #sonnet.accepted of #sonnet.trials, #sonnet.accepted_first at the first. The third registration's older models had #third.accepted of #third.trials, but the feedback, the brief and the time allowed changed as well as the models, and that run's slowest trials are missing from its count. The difference is credited to none of these alone.

*No two accepted bodies of one statement were seen to behave differently* (O5): #cmp.differ of #cmp.of pairs. That is weak evidence. #cmp.same_program of the pairs are the same program but for spacing and comments, all in the three banking writers, whose statements leave one call to make. #cmp.only_prompts_or_labels more differ in what they ask the model, which a scripted model cannot answer differently, and which the comparison sets aside. Where a statement fixes the output, as for `DropSeen`, no difference was possible.

= What this does not show

- The seeded defects are what one mutation tool makes of small functions. They are a census of those, and no sample of the defects that people or models write.
- The remaining choices in O1 all raise it. A defect takes its best class over the nodes that share a function, and what can be said is fitted to finite cases.
- The seeded and the readers' figures are not comparable. The first counts a statement broken anywhere in what a body does, and the second only a statement about the part a reader named.
- Developers, readers, the agent that judged the sample and the agents that reviewed this entry are one family of models. They give diversity and not independence.
- The vocabulary has no way to speak of which variant a result is, or of a list's elements. Several nodes are left with nothing but a bound on their calls, so a low figure there is a fact about the vocabulary.
- The corrected figures were made with every result in view. The reviewers were asked to break the results as they stood, and those were favourable, so a fault that lowers a figure may have been looked for less.

= Records

The registered run is in `poc/experiment-runs/`, the correction in `poc/experiment-corrected/`, and what the second, third and fourth registrations left, with the short trial, in `poc/experiment-ended/`. The run's records each carry a digest of themselves and the registration they were made under; the seeded half's name the fourth. The answers of the agent that judged the sample are in `calibration-answers.json`, which carries neither, and what it was shown and said is summed up in `tasks.md` and not kept whole.

= Addenda

== 24 December 2026

The change this entry names, `openspec/changes/weave-specified-system`, was archived the same day, and is now at `openspec/changes/archive/2026-12-24-weave-specified-system`. The files named under it are there. Nothing else here has changed.

== 26 December 2026

#let ow = json("/dist/coverage-banking.json")

*Four of banking's silent defects are a borderline case, and entry 02 did not say so.* The review of notebook entry 03 found it. The four drop a check on the number of a standing order, so the body asks to change an order that does not exist. Our own handle looks the number up in the bank's list, finds nothing and tells the body so, and no write is sent. They were counted as silent, on the ground that the bank was asked. The author looked at this and kept it, because the request was well formed and wrong, and only the bank's records turned it down.

On the other reading, that only a write that is sent reaches the bank, the four are loud. Something could then be said of #ow.other.silent.covered of #ow.other.silent.of silent defects, where the corrected figure is #ow.entry_02.silent.covered of #ow.entry_02.silent.of, and the belief in both claims would end at #ow.both.other and not #ow.both.entry_02. It is not settled on either. No figure above has changed. This entry now also reads `dist/coverage-banking.json`, made from `poc/coverage-corrected/B.only-writes.json` with every result in view.
