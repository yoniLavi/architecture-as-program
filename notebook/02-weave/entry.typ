// Lab notebook entry 02 (notebook/README.md), opened with the registration it will close
// (openspec/changes/weave-specified-system, task 8.1). Open: not finished. Figures
// will come from dist/weave.json (`python -m poc.experiment report`), and none is typed.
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

This is a lab notebook entry, not a publication. It is open: the experiment it records is registered and has not finished, so there is no result here yet.

= The question

A signal graph states things about its nodes: what each may reach, and contracts on what each returns. What share of the behavioural defects in small node bodies can that vocabulary say anything about, and what share do the statements a graph makes today catch?

= What was registered

The registration is `poc/experiment-registration.json`, approved by the author on 23 December 2026. What it fixes, each outcome with its unit, what was believed beforehand and why, the departures from the design and the limits are set out in `openspec/changes/weave-specified-system/registration-draft.md`. Defects are of two kinds: every mutant a mutation tool makes of the banking library and of two canonical graphs' nodes, and those that model readers find in bodies written by models.

Nothing in it passes or fails. The prediction is a prior, on one contrast between defects in values a body passes through and defects in free text, and the run updates it.

The author's terms were that the steps that call no model run first, and that their result is seen before any model is called.

= What ran

*The first registration ended with nothing recorded*, on 24 December 2026, at two faults of the harness. Its command was not recognised by the guard that keeps the banking library and the two graphs from being compared early, because of how the file was started. Started another way, with no frozen file changed, it stopped again at the ninetieth of the banking library's mutants, where a check on how an edit is applied was wrong and the edit was right. By then most of those mutants had been built, and none had been run or classed. Both faults were fixed, the whole run was rehearsed on its own sets with the reference in place of everything that could differ from it, and the author approved the experiment again the same day, unchanged but for the harness.

*The second registration ended the same night*, at a third fault of the harness. It had seeded the banking library, and stopped while observing its mutants, on one that returned something of the wrong shape: the harness raised where it should have recorded a failed run. Sixteen mutants had been observed, and the log says of each only whether it differed from its reference. None was classed. The rehearsal had used the reference in place of every mutant, and a reference never returns a wrong shape, so it now also tries a body that does every odd thing its types allow, on every node. That search found one more fault, in the payments handle itself, which let a payment of "not a number" through where the grant had no cap.

The author approved a third registration the same day, and allowed any further fault of the harness, in the steps that call no model, to be fixed and registered again without asking, so long as no definition moved and no coverage had been seen.

*The third registration was stopped by the author the same day.* Its seeded half, which calls no model, had finished. Its developer agents had not: under a third of their trials had been attempted, some of them lost because a model's answer took longer than the harness allowed, and those were on the same two nodes. The author chose to move to newer models rather than spend another day on the older ones. A short trial had shown that the newer models answered the same requests in time and refused none; it did not judge what they wrote. The choice was made with the seeded results and the finished trials in view. All of its records are kept in `poc/experiment-ended/95673cc/`, and are reported apart when this entry closes.

The fourth registration, approved that day, changes the models, the number of repetitions, the time allowed for one answer and the priority the run is given on its machine. It changes no outcome, case, defect or prior. It ran the seeded half again, whose answer was by then known, and got the same.

*The fourth registration was stopped by the author the same day*, after 4 of its 48 developer trials. When a proof did not build, the harness passed on the end of the build's log, where warnings often hid the error, so in about a third of the refusals the agent was not told what was wrong. No verdict was wrong, but acceptance in both runs is too low, by an amount that is not known. The fifth registration, approved that day, gives the errors first, and tells the agent one rule of the gate that it had not been told. It keeps the fourth's seeded half: the author changed the rule that nothing is carried from one registration to the next, for a step none of whose inputs has changed. The fourth's records are in `poc/experiment-ended/b133c4a/`.
