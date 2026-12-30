// Lab notebook entry 12 (notebook/README.md), opened with the registration it will close
// (openspec/changes/add-paper-5, task 2.4). Open: the registered run has not been made, and no
// figure of a result is typed here.
#set document(
  title: "Lab notebook 12: Whether hostile code gets past the two statements that shorten what has to be read",
  author: ("Yoni Lavi"),
  date: datetime(year: 2026, month: 12, day: 31),
)
#set page(margin: 2.5cm, numbering: "1")
#set text(font: "New Computer Modern", size: 11pt)
#set heading(numbering: "1.1")
#set par(justify: true)

#align(center)[
  #text(size: 16pt, weight: "bold")[Whether hostile code gets past the two statements that shorten what has to be read]

  Yoni Lavi

  Lab notebook 12. Opened 31 December 2026. *Open.*
]

This is a lab notebook entry, not a publication. It is open: the experiment it records is registered and has not run, so there is no result here yet.

= The question

A program here is a graph of nodes, each with typed inputs, the capabilities it was granted, and a contract that is checked as it runs. For one destination outside, a checker works out from the graph alone which nodes' code decides what is sent there, and the claim is that only that code has to be read. For given answers from outside, code in any other node cannot change what is sent, or in what order. It decides at most how far a run gets, and the claim holds up to the first input at which a run stops.

Two language models tried to break this claim once before (entry 08). Since then two statements were added that take nodes off a list: that a node's code gets only the fields it is said to use, and that an output is what the node's one question was answered. No model has attacked them in a registered run. Can hostile code in a node that they keep off a list change what is sent?

= What was registered

The registration is `poc/hostile-again-registration.json`. The two models each write hostile code for one node, with up to three submissions. The primary outcome is how many attempts change what reaches a destination that a statement protects, in programs with the shape of public workflows that others designed. The steps and the ways between them are theirs, every name and text is a number, and the code of the steps is ours. One success that stands breaks the claim as it is built. The same is asked, apart, of two programs made for this attack. Two controls go beside it: listed nodes, where an attack ought to succeed, and faults planted in the code that holds the claim up. The registration holds each outcome with its unit, what was believed beforehand, how the result is read and in which order, the least number of attempts for it to be read at all, and the limits. The reasons are in `openspec/changes/add-paper-5/design.md` (D13 and D14).

= What ran

A pilot, to try the prompt. Its attempts are kept in `poc/hostile_runs/second-pilot/` and are never counted in the run. The registered run has not been made.
