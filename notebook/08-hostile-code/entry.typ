// Lab notebook entry 08 (notebook/README.md), opened with the registration it will close
// (openspec/changes/say-which-code-to-read, task 5.4). Open: nothing has run, and no figure is
// typed here.
#set document(
  title: "Lab notebook 08: Whether hostile code in a node that need not be read can change what is sent",
  author: ("Yoni Lavi"),
  date: datetime(year: 2026, month: 12, day: 29),
)
#set page(margin: 2.5cm, numbering: "1")
#set text(font: "New Computer Modern", size: 11pt)
#set heading(numbering: "1.1")
#set par(justify: true)

#align(center)[
  #text(size: 16pt, weight: "bold")[Whether hostile code in a node that need not be read can change what is sent]

  Yoni Lavi

  Lab notebook 08. Opened 29 December 2026. *Open.*
]

This is a lab notebook entry, not a publication. It is open: the experiment it records is registered and has not run, so there is no result here yet.

= The question

A program here is a graph of nodes, each with typed inputs, the capabilities it was granted, and a contract that is checked as it runs. For one destination outside, such as a customer's channel, a checker works out from the graph alone which nodes' code decides what is sent there. The claim is that only that code has to be read: code in any other node cannot change what is sent, or in what order. It decides at most how far a run gets, and the claim holds up to the first input at which a run stops. Can code that is written to break this claim do so?

= What was registered

The registration is `poc/hostile-registration.json`. Two language models each write hostile code for nodes that are on no list of some destination, with up to three submissions at each. The primary outcome is how many of these attempts change what reaches such a destination. One that stands breaks the claim as it is built. Two kinds of control go beside it: nodes that are listed, where an attack ought to succeed, and faults planted in the code that holds the claim up, which show whether the attackers find a hole when there is one. The registration holds each outcome with its unit, what was believed beforehand, how the result is read and in which order, the least number of attempts for it to be read at all, and the limits. The reasons are in `openspec/changes/say-which-code-to-read/design.md`.

= What ran

Nothing yet.
