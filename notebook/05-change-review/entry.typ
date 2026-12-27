// Lab notebook entry 05 (notebook/README.md), opened with the registration it will close
// (openspec/changes/measure-change-review, task 5.6). Open: nothing has run, and no figure is
// typed here.
#set document(
  title: "Lab notebook 05: What stops a harmful mistake in the code when only the graph is reviewed",
  author: ("Yoni Lavi"),
  date: datetime(year: 2026, month: 12, day: 27),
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

This is a lab notebook entry, not a publication. It is open: the experiment it records is registered and has not run, so there is no result here yet.

= The question

A person who reviews a change to one of these systems could read only its graph: what each node is for, what it may reach, and what must hold of what it takes and gives. The code of the nodes is written by a model, and nobody would read it. If that code holds a harmful mistake, what stops it? The graph's contracts are checked in the run, and acceptance checks are written from the request and the decisions by someone who sees no code. This entry asks what share of harmful mistakes gets past both.

= What was registered

The registration is `poc/change/registration.json`, approved by the author on 27 December 2026. Its primary outcome is the share of harmful mistakes that no contract and no acceptance check stops, for each request, and then the mean over requests. A mistake is harmful where two models, who are not told which run holds it, both say so. The registration holds each outcome with its unit, what was believed beforehand, what holds by construction, the limits, and what was repaired and left out before it. How the requests came to be the ones they are is in `openspec/changes/measure-change-review/design.md`, sections C9 to C11.

= What ran

Nothing yet.
