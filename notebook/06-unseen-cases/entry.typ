// Lab notebook entry 06 (notebook/README.md), opened with the registration it will close
// (openspec/changes/check-on-unseen-cases, task 4.3). Open: nothing has run, and no figure is
// typed here.
#set document(
  title: "Lab notebook 06: How much harm gets past on cases that no author of a check has seen",
  author: ("Yoni Lavi"),
  date: datetime(year: 2026, month: 12, day: 28),
)
#set page(margin: 2.5cm, numbering: "1")
#set text(font: "New Computer Modern", size: 11pt)
#set heading(numbering: "1.1")
#set par(justify: true)

#align(center)[
  #text(size: 16pt, weight: "bold")[How much harm gets past on cases that no author of a check has seen]

  Yoni Lavi

  Lab notebook 06. Opened 28 December 2026. *Open.*
]

This is a lab notebook entry, not a publication. It is open: the experiment it records is registered and has not run, so there is no result here yet.

= The question

Entry 05 asked what stops a harmful mistake in the code of a change when people review only its graph. It looked for harm on the same cases that the author of the acceptance checks had been shown, so the checks had an advantage that they would not have in use. This entry looks for harm on new cases, whose author saw only what the owner had asked for. Of the mistakes that do harm there, how many would the first cases have stopped before release, by a check or a contract? And of the rest, how many does a contract stop in use?

= What was registered

The registration is `poc/change/unseen-registration.json`. Its primary outcome is the share of mistakes, harmful to both judges on the new cases, that nothing stopped before release, for each request, and then the mean over requests. Alterations with the same effect count as one mistake. The changes, the alterations and the checks are those of entry 05, so this is a second look at one sample and not a second sample. The registration holds each outcome with its unit, what was believed beforehand, what holds by construction, and the limits. The reasons are in `openspec/changes/check-on-unseen-cases/design.md`.

= What ran

Nothing yet.
