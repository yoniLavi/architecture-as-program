// Lab notebook entry 09 (notebook/README.md), opened with the registration it will close
// (openspec/changes/try-lists-on-others-systems, task 3.3). Open: nothing has run, and no figure is
// typed here.
#set document(
  title: "Lab notebook 09: How much of a system that others designed would have to be read",
  author: ("Yoni Lavi"),
  date: datetime(year: 2026, month: 12, day: 29),
)
#set page(margin: 2.5cm, numbering: "1")
#set text(font: "New Computer Modern", size: 11pt)
#set heading(numbering: "1.1")
#set par(justify: true)

#align(center)[
  #text(size: 16pt, weight: "bold")[How much of a system that others designed would have to be read]

  Yoni Lavi

  Lab notebook 09. Opened 29 December 2026. *Open.*
]

This is a lab notebook entry, not a publication. It is open: the measurement it records is registered and has not run, so there is no result here yet.

= The question

A program here is a graph of nodes, each with typed inputs, the capabilities it was granted, and a contract that is checked as it runs. For one destination outside, such as a customer's channel, a checker works out from the graph alone which nodes' code decides what is sent there. Only that code has to be read. Every system on which this was tried so far was one that we designed ourselves. In systems that others designed, what share of the steps would have to be read, and is it more than in ours?

= What was registered

The registration is `poc/others-registration.json`. The systems are workflows from the public library of n8n, a product in which people join ready-made steps into automations. They are taken in an order that a seed fixes, and each is turned into a graph of ours by fixed rules (`poc/others/RULES.md`), which write a contract line only for what a step's settings say. The primary outcome is the share of a workflow's steps that are on the list for a destination: the median, each workflow counting once. Every step is counted as code that somebody wrote, though most are the product's own. The registration holds each outcome with its unit, what was believed beforehand, how the result is read and in which order, the limits, and the hash of every file that the figures rest on.

The rules were made on the library's 30 most viewed workflows, which are never in the sample. Nothing of any workflow but its number, its hash, its size and its figures is kept in this repository. The reasons are in `openspec/changes/try-lists-on-others-systems/design.md`.

= What ran

Nothing yet.
