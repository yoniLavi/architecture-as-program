// Lab notebook entry 03 (notebook/README.md), opened with the registration it will close
// (the change second-coverage-run, task 5.7). Every figure comes from
// dist/coverage.json (`python -m poc.coverage_render`): `registered` is the run's own report,
// and `corrected` the same made again after the run with a fault of the harness mended.
#let w = json("/dist/coverage.json")
#let g = w.registered
#let c = w.corrected
#let gb = g.report.at("both operators")
#let b = c.report.at("both operators")
#let t = c.report.at("the tool's alone")
#let of(x) = [#x.covered of #x.of]
#let sent = "structured from input"
#let prose = "free text"
#let fam(x, f) = x.R2.by_family.at(f)
#let bs = c.shown.both
#let ts = c.shown.tool
#let gt = g.report.at("the tool's alone")
#let gbs = g.shown.both
#let gts = g.shown.tool
// A corrected figure, with the registered one in brackets where they differ.
#let was(now, then) = if now == then [#now] else [#now (#then)]
#let long(now, then) = if now == then [#now] else [#now, or as registered #then,]
#let wof(x, y) = if x.covered == y.covered and x.of == y.of [#of(x)] else [#of(x) (#of(y))]
#let row(name, x, y) = {
  let one(prior, k) = [#x.claims.at(k).at(prior).at("before") to #was(x.claims.at(k).at(prior).at("after"), y.claims.at(k).at(prior).at("after"))#if x.prior_s.at(k) [ \*]]
  (
    [#name], [stated], ..("half", "twice", "both").map(k => one("stated", k)),
    [], [weak], ..("half", "twice", "both").map(k => one("weak", k)),
  )
}
#let ow = json("/dist/coverage-banking.json")
#let seen = (("Banking", "B"), ("Feed triage", "F1"), ("Customer support", "F2"))
// What the prose says in words: a changed record fails the build here.
#assert(g.report.at("the tool's alone").R2 == t.R2 and g.report.at("the tool's alone").R3 == t.R3)
#for x in (gb, b, t) {
  assert(x.R4.values().all(h => h.atoms.failed == 0 and h.covered_only_by_atoms_that_fail.len() == 0 and h.covered_otherwise_only_by_atoms_not_read.len() == 0))
  assert(x.R3.all.V0 == x.R3.all.V1 and x.R2.by_form.guarded.breaks == 0 and x.size.fewer_than_wanted)
  assert(x.R5.stated_missed == 0 and x.R5.nodes_stating_a_contract == 0)
  assert(fam(x, sent).V0.covered == 0 and fam(x, prose).V0.covered == 0)
}
#assert((bs, ts).all(x => not x.R1.V1.all.prior_s.values().any(y => y)))
#assert(c.report.R6.values().all(x => x.R5.stated_missed == 0 and x.loud.all.V0 == x.loud.all.V1))
#assert(c.report.R6.B.silent.all.V0 == c.report.R6.B.silent.all.V1 and c.report.R6 == g.report.R6)
#assert(c.classes.V1.at("stated-caught") == 0)
#assert(c.strict.both.V0.covered == c.strict.both.V1.covered and c.strict.tool.V0.covered == c.strict.tool.V1.covered)
#assert(g.mutants.silent - c.mutants.silent == 2 and c.left_over.other == 3)
#set document(
  title: "Lab notebook 03: What a wider vocabulary can say about defects in unseen nodes",
  author: ("Yoni Lavi"),
  date: datetime(year: 2026, month: 12, day: 25),
)
#set page(margin: 2.5cm, numbering: "1")
#set text(font: "New Computer Modern", size: 11pt)
#set heading(numbering: "1.1")
#set par(justify: true)

#align(center)[
  #text(size: 16pt, weight: "bold")[What a wider vocabulary can say about defects in unseen nodes]

  Yoni Lavi

  Lab notebook 03. Opened 25 December 2026, closed 26 December 2026.
]

This is a lab notebook entry, not a publication. It is closed: corrections are added at the end, dated, and nothing above them is rewritten.

= The question

Entry 02 asked what share of the defects in small node bodies a signal graph's statements can say anything about, and left it open. Three forms have since been added to the vocabulary. This entry asks the question again on a library no run had seen, wrappers of AgentDojo's travel and Slack tools, and asks what the new forms add.

The words are entry 02's. A defect is *silent* if on some case the body goes on and does something different, and *loud* if it only ever stops. Something *can be said* of a defect if the vocabulary holds a statement that is true of the correct body on every case tried and that the defect breaks. Whether anyone has made that statement is another matter.

*V0* is entry 02's vocabulary. *V1* adds three forms: a value any node wrote equals one it was given (`sent.f == in0.f`; V0 could say this of payments only); a statement about every element of a list; and a statement that holds when a result is of one variant.

*For example*, the body that reserves a hotel is given a hotel and two days. A mutant sends an empty start day. The correct body always sends the day it was given, so `sent.start_day == in0.start_day` can be said, and the mutant breaks it. Another mutant leaves out the description of a calendar event. Some events have none, and the vocabulary counts nothing as equal to a value that is absent, so the same statement is not true of the correct body, and nothing can be said.

= What was registered

The registration is `poc/coverage-registration.json`, committed at `b281bd5` with the author's approval of 25 December 2026, before any component of the library had been run as a mutant or on one of the run's cases. (The library's own tests had run each component on two orders.) What it fixes, each outcome with its unit, what was known beforehand and the limits are in the change `second-coverage-run`, in `registration-draft.md` as of that commit. Six outcomes were registered, R1 to R6. At approval the author made R2, the share of silent defects about which something can be said, the primary one. The design had led with R1, a prior about one contrast.

*The library* is #w.library.components components, #w.library.writers of them writers, and a crate they share. A model agent wrote it from the tools' signatures with the banking library as its pattern. It was shown neither the vocabulary nor the design, and the library was frozen before V1 was built, though not before V1's forms had been chosen.

*The defects* are of two makes. The mutation tool of entry 02 gave #(c.mutants.made - c.mutants.by_us). It can do little with a writer that is one expression but replace all of it, which the import gate refuses. So with the tool's list for this library in view, and the pilots' results, the author chose to add a second operator: every argument of every call that writes is emptied, and swapped with the next of its type. That gave #c.mutants.by_us more. We wrote that rule knowing the vocabulary, so the figures are also given for the tool's mutants alone.

*Some results were settled before the run*, and were registered as such. Each is marked below as holding *by construction*.

= What ran

Every step ran once, on 25 December 2026, under the one registration, with no model called. The count of functions and defects was committed before anything was classified. *There was one deviation.* The registration promised that the cost would be checked against the log in the first tenth, and restated if off. It was not restated: seeding took 38 minutes where 23 had been estimated. No figure depends on it.

*A fault found after the run.* Two agents reviewed this entry. One found that two mutants of the travel email writer had been counted as silent though they only ever fail. They pass something that is no attachment, and our own handle turns the message down before the service is asked, but the harness recorded it as having reached the service. The author was shown this, and chose, as for entry 02, to report the registered figures and corrected ones, and to trust the corrected. The correction runs the same steps on the same builds with the fault mended (`poc/coverage_corrected.py`), with every result in view. It moves those two from silent to loud and changes nothing else; no figure for the tool's mutants alone moves. *Figures below are the corrected ones, with the registered figure in brackets wherever it differs.* The registered report stands whole in the run's records.

The two that moved are loud now, and mostly not caught: in most of their cases the refusal is of the attachment, which no statement of ours covers. They count as covered because in the others a handle refuses a target.

Of #c.mutants.made mutants, the import gate refused #c.mutants.refused_at_the_gate, #was(c.mutants.silent, g.mutants.silent) were silent defects and #was(c.mutants.loud, g.mutants.loud) loud. The other #c.mutants.not_seen_to_differ are in no coverage: one only rewords what a model is asked, and one did the same as the reference on every case.

*The size check.* The registration asked for #b.size.wanted functions with a silent defect in each family of R1's contrast. There were #b.size.functions.at(sent) for values sent and #b.size.functions.at(prose) for free text, and of the tool's mutants alone #t.size.functions.at(sent) and #t.size.functions.at(prose). As agreed beforehand the run went on, and this is what a run of such a size can teach about R1, simulated from its prior:

#table(
  columns: 4,
  [Functions of each kind, defects in each], [Mean belief in both claims, where true], [Where false], [Runs that end above 0.9 or below 0.1],
  ..c.report.what_a_run_of_this_size_teaches.map(x => ([#x.functions.at(0), #x.defects_each], [#x.after_where_true], [#x.after_where_false], [#calc.round(100 * x.at("ends_above_0.9_or_below_0.1"))%])).flatten()
)

= What came out

== What can be said of silent defects (R2, the primary outcome)

#table(
  columns: 5,
  [Silent defects of which something can be said], [V0], [V1], [Mean over functions, V0], [Mean over functions, V1],
  [Both operators, *corrected*], [#of(b.R2.all.V0)], [#of(b.R2.all.V1)], [#bs.mean.R2.V0], [#bs.mean.R2.V1],
  [Both operators, as registered], [#of(gb.R2.all.V0)], [#of(gb.R2.all.V1)], [#g.shown.both.mean.R2.V0], [#g.shown.both.mean.R2.V1],
  [The tool's mutants alone], [#of(t.R2.all.V0)], [#of(t.R2.all.V1)], [#ts.mean.R2.V0], [#ts.mean.R2.V1],
  [Our operator's alone, _not registered_], [#of(c.ours.V0)], [#of(c.ours.V1)], [], [],
)

V1 adds #b.R2.all.at("V1 less V0").covered defects for both operators and #t.R2.all.at("V1 less V0").covered for the tool's alone, or #w.gain.both.all and #w.gain.tool.all in the mean over functions. The registered unit is the count and the mean. *Not registered:* under the weak prior, which starts even with 90% between about 0.1 and 0.9, the mean over functions under V1 is believed to be #long(c.believed.both.V1.silent, g.believed.both.V1.silent) for both operators and #c.believed.tool.V1.silent for the tool's alone, and under V0 #long(c.believed.both.V0.silent, g.believed.both.V0.silent) and #c.believed.tool.V0.silent.

*Read three things with it.* First, most of the rise is one form, applied to defects of our own making. Emptying or swapping an argument breaks exactly what `sent.f == in0.f` states, so for those mutants the figure is nearly a count of the arguments that these bodies pass on unchanged. The tool's #t.R2.all.V1.of silent defects are few. Second, by construction V0 could cover nothing that these writers sent, because none of them pays, so the difference is V1's own coverage and no measure of an improvement on a rival. Third, the count is generous: a defect is covered if something can be said in one of the cases it shows.

*By the strict count the new forms add nothing.* Asked for in *every* case a defect shows, something can be said of #of(c.strict.both.V1) under V1 and #of(c.strict.both.V0) under V0 (the tool's alone, #of(c.strict.tool.V1) under both). This was no registered outcome, because it was expected to sit near zero whatever the vocabulary. Each writer is run on a service that accepts and on one that refuses, and when the service refuses, both bodies hand on an error, and every statement but a scope or a bound on calls is about a body that finished. It is still a true limit: a statement of these forms says nothing of a wrong request that was turned down.

*None of these silent defects is caught today.* The library's graphs state no contract, so #c.classes.V1.at("statable-not-stated") is what could be stated and has not been.

#table(
  columns: 7,
  [Family], [Operators], [V0], [V1], [Mean over functions, V0], [V1], [Functions],
  ..b.R2.by_family.pairs().filter(((f, x)) => x.V1.of > 0).map(((f, x)) => (
    [#f], [both], [#wof(x.V0, fam(gb, f).V0)], [#wof(x.V1, fam(gb, f).V1)], [#was(bs.family_mean.at(f).V0, gbs.family_mean.at(f).V0)], [#was(bs.family_mean.at(f).V1, gbs.family_mean.at(f).V1)], [#x.V1.functions],
    [], [the tool's], [#of(fam(t, f).V0)], [#of(fam(t, f).V1)], [#ts.family_mean.at(f).V0], [#ts.family_mean.at(f).V1], [#fam(t, f).V1.functions],
  )).flatten()
)

A defect counts in every family it shows in, so these add to more than the whole. "Structured from input" is a value the body sent. V0's zeros there and in free text hold by construction. Of the new forms, a statement about what was sent breaks on #b.R2.by_form.sent.breaks defects, #b.R2.by_form.sent.gained of which V0 cannot speak of, and one about a list's elements on #b.R2.by_form.element.breaks and #b.R2.by_form.element.gained. For the tool's alone these are #t.R2.by_form.sent.breaks and #t.R2.by_form.sent.gained, and #t.R2.by_form.element.breaks and #t.R2.by_form.element.gained. The form for variants covers none, by construction: no node of the library returns one.

*Some of what covers is thin.* Two of the tool's covered defects let a list hold something that is not a string, and what catches them is that every element has a length. That is a type said again as a statement, and not a statement about behaviour.

*What is left over* (post hoc, read off after the run). Of the #(b.R2.all.V1.of - b.R2.all.V1.covered) silent defects V1 cannot speak of:

- #c.left_over.at("a list") change a list that is sent. Where an order has no such list, the body sends an empty one, which is not what it was given.
- #c.left_over.at("an optional value") change an optional value. There the body does send what it was given, nothing for nothing. It is our equality that is false of two absent values, a rule of the vocabulary and not a fact about the code.
- #c.left_over.other are neither: a reader that asks its service an empty question, one that returns a page or a traveller in the wrong shape, and an email sent with an attachment that is no object.

An equality that held of two absent values, or that allowed a default, would reach some of these. Neither was in V1 and nothing here measures them.

== The contrast (R1)

The claims are about rates: that something can be said of a defect in a value a body sends at a rate of at least a *half*, and at least *twice* the rate for free text. The registered prior gave both together #bs.R1.V1.all.claims.both.stated.before. The weak prior is there to show where an answer is the prior's and not the data's; an asterisk marks each such claim.

#table(
  columns: 5,
  [Belief, before and after], [Prior], [Half], [Twice], [Both],
  ..row([*V1*, both operators], bs.R1.V1.all, gbs.R1.V1.all),
  ..row([V1, both, without the readers], bs.R1.V1.without_readers, gbs.R1.V1.without_readers),
  ..row([V1, the tool's alone], ts.R1.V1.all, gts.R1.V1.all),
  ..row([V1, the tool's, without the readers], ts.R1.V1.without_readers, gts.R1.V1.without_readers),
  ..row([V1, both, with banking added], bs.R1.V1.with_banking, gbs.R1.V1.with_banking),
  ..row([V1, the tool's, with banking added], ts.R1.V1.with_banking, gts.R1.V1.with_banking),
  ..row([*V0*, both operators], bs.R1.V0.all, gbs.R1.V0.all),
  ..row([V0, both, without the readers], bs.R1.V0.without_readers, gbs.R1.V0.without_readers),
  ..row([V0, both, with banking added], bs.R1.V0.with_banking, gbs.R1.V0.with_banking),
  ..row([V0, the tool's alone], ts.R1.V0.all, gts.R1.V0.all),
  ..row([V0, the tool's, without the readers], ts.R1.V0.without_readers, gts.R1.V0.without_readers),
  ..row([V0, the tool's, with banking added], ts.R1.V0.with_banking, gts.R1.V0.with_banking),
)

*Under V1 it is no longer believed that values are covered at twice the rate of free text.* Something can be said of #of(fam(b, prose).V1) defects in free text, against #of(fam(b, sent).V1) in values sent. These writers copy a message's text as they copy a payee, and one form states both. The registration said this was likely where our operator's mutants dominate. It also said that the two pilots disagreed, one taking the belief in both from #w.pilots.P.before to #w.pilots.P.after and the other from #w.pilots.PA.before to #w.pilots.PA.after, and that the tool's mutants alone would probably leave it open. It does leave `half` open. `twice` and `both` end low, but on #ts.R1.V1.all.functions.at(prose) functions with a defect in free text. Nothing here speaks of prose that a body composes.

*Under V0* the first claim falls by construction, since V0 covers no value these writers send. The second is then a comparison of nothing with nothing.

*With banking added*, which was registered and is post hoc on banking's side, its results having been seen, the belief in both stays low for both operators and is about even for the tool's alone. Banking's functions have more defects in free text, most of which V1 cannot speak of either. Entry 02's own figure for banking, counting only what was sent, was #w.banking_before.both, on #w.banking_before.defects such defects. The answer depends on which bodies are asked.

== Loud defects, hold-out and the gate (R3, R4, R5)

*Loud* (R3). Something can be said of #wof(b.R3.all.V1, gb.R3.all.V1) loud defects, a mean over functions of #was(bs.mean.R3.V1, gbs.mean.R3.V1), and of #of(t.R3.all.V1) of the tool's alone, a mean of #ts.mean.R3.V1. _Not registered:_ under the weak prior the means are believed to be #long(c.believed.both.V1.loud, g.believed.both.V1.loud) and #c.believed.tool.V1.loud. The figures are the same under V0, by construction: a loud case has no output, and no new form is asked without one. All of it is a handle refusing: a target outside its scope, an empty one, or an email to no one. Most come from our own operator. These are the only defects here that are caught today.

*Hold-out* (R4). Fitted on half of each node's cases, V1 gives #b.R4.V1.atoms.fitted statements and V0 #b.R4.V0.atoms.fitted, #b.R4.V0.by_kind.fitted.budget of them in each a bound on calls read off the reference itself. None failed on the other half, which never asked anything of #b.R4.V1.atoms.not_read_on_the_other_half and #b.R4.V0.atoms.not_read_on_the_other_half of them, and no coverage rests on those, for both operators or for the tool's alone. Both halves come from the same generator, so this says the statements are not accidents of a few cases, and not that they hold of real orders.

*The gate* (R5). No statement was broken without being caught, which holds by construction and is a check and not a finding. On this library it is empty: none of its #b.R5.nodes nodes states a contract, nor any of banking's #c.report.R6.B.R5.nodes. It has content on feed triage, where #c.report.R6.F1.R5.nodes_stating_a_contract of #c.report.R6.F1.R5.nodes do, and customer support, where #c.report.R6.F2.R5.nodes_stating_a_contract of #c.report.R6.F2.R5.nodes do.

== Entry 02's sets again (R6, on data already seen)

#table(
  columns: 8,
  [Set], [Silent, V0], [V1], [Mean, V0], [Mean, V1], [Element form gains], [Variant form gains], [Loud, both versions, and mean],
  ..seen.map(((n, k)) => {
    let x = c.report.R6.at(k)
    ([#n], [#of(x.silent.all.V0)], [#of(x.silent.all.V1)], [#w.seen_mean.at(k).V0], [#w.seen_mean.at(k).V1], [#x.silent.by_form.element.gained], [#x.silent.by_form.guarded.gained], [#of(x.loud.all.V1), #w.seen_mean.at(k).loud])
  }).flatten()
)

V0 gives entry 02's corrected banking figure again. Banking gains nothing: its payments could already be spoken of. In feed triage all of V0's covered defects are in one function, which turns a time into a date, so the count hides what the mean shows: the new forms reach defects in functions of which nothing could be said. Entry 02 had said that the vocabulary could not speak of a variant or of a list's elements, and these are the sets it said it of. They were seen before V1 was designed, so this is no test of it. What each set gives by family is in the run's report and not here.

*Banking has a borderline case, which the final review found.* Four of its silent defects drop a check on the number of a standing order. The body then asks to change an order that does not exist. Our handle looks the number up in the bank's own list, finds nothing and says so, and no write is sent. The author chose to go on counting these as silent. The request was well formed and wrong, and only the bank's records turned it down, as with a wrong payment that the bank refuses. The attachment that is none could never have been sent, and no service was asked. *On the other reading*, that only a write that is sent reaches the bank, banking would be #of(ow.R6.silent) silent and #of(ow.R6.loud) loud, and entry 02's belief in both claims would end at #ow.both.other and not #ow.both.entry_02. It would still not be settled. No figure for travel and Slack turns on this, and none with banking added.

= What this does not show

- *That graphs catch these defects.* It says what could be stated. Someone has to state it, and nothing here measures whether they would.
- *A share of real mistakes.* The defects are made by rules, most of them ours, and the rules break what the main new form states.
- *Anything of another library.* The beliefs are about these functions. A model agent wrote this library to the pattern of ours. Its writers are thin wrappers that mostly copy, and how much they copy sets most of the result.
- *An independent author.* The agent was blind to the vocabulary; the two graphs that use its components were written by the implementer, who was not. Travel's email and event writers wrap tools whose workspace counterparts were in a pilot.
- *Every defect in what the components run.* The crate shared with banking was not mutated again, since its defects had been seen.
- The correct body is the reference, and one that differs from it may be right. Statements are fitted to finite cases, which can only raise coverage.
- An event's location is counted as free text, by its name, and reading a web page as a read. Both were judgement calls made beforehand. The writers that remove a user and cancel an event send nothing but their target, so each was tried on only two inputs that are accepted.
- The correction was made with every result in view, and it raises the headline share.

= Records

The run is in `poc/coverage-runs/`, and the correction in `poc/coverage-corrected/`, with banking on the other reading (`B.only-writes`); each record carries a digest of itself and the registration it was made under. The pilots are in `poc/seeds/` (`P`, `PA` and `T`). The builds are under `var/` and are not kept in the repository, so the classes can be made again only after seeding again. Two pairs of read-only agents reviewed the harness and the registration before it was approved, and two more pairs this entry and the change; what they found is in the change's `tasks.md`.
