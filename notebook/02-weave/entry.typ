// Lab notebook entry 02 (notebook/README.md), opened with the registration it will close
// (openspec/changes/weave-specified-system, task 8.1). Open: nothing has run. Figures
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

Nothing yet.
