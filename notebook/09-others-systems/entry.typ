// Lab notebook entry 09 (notebook/README.md), opened with the registration it will close
// (openspec/changes/archive/2026-12-30-try-lists-on-others-systems, tasks 3.3 and 5.1). Every figure comes from
// dist/others-systems.json (`python -m poc.others.render`): `registered` is the run's own report,
// `plan` the registration, and `after` what was worked out afterwards.
#let w = json("/dist/others-systems.json")
#let r = w.registered
#let p = w.plan
#let a = w.after
#let share = r.share
#let worth = r.at("what contracts are worth")
#let mine = a.families.at("customer-support")
#let feed = a.families.at("feed-triage")
#let own = a.spread.at("each workflow's own share")
#let had = a.spread.at("had the refused been translated, at")
#let made = a.at("made of")
#let given(k) = made.find(x => x.at(0) == k).at(1)
#let back = a.at("other readings").at(3).at(1)
#let error = a.at("looked at again").at("had an error been followed")
#let again = a.at("looked at again")
#let any = again.at("on any list")
#let drawn = again.at("the worth of contracts, drawn again")
#let lead = a.at("where many lead")
#let points(xs) = list(..xs.map(x => [#x.replace("`", "")]))
#let why = r.refused.at("by reason")
#let refused = r.eligible - r.translated
// What the prose says in words: a changed record fails the build here.
#assert(r.reading == "longer" and r.eligible == p.wanted)
#assert(a.at("made-up bodies").differs == 0 and r.at("with a step that names one on another way") == 0)
#assert(a.at("other readings").slice(0, 3).all(x => x.at(1).listed == share.listed and x.at(1).at("of the list with no contract") == worth.at("of the list with no contract")))
#assert(a.at("second reader").at("same steps") == 12 and a.at("second reader").at("steps only the reader's") == 0 and a.at("second reader").at("steps only ours") == 3)
#assert(a.ours.len() == 10 and mine.systems == 5 and feed.systems == 5)
#assert(p.amendments.len() == 1 and r.at("set aside").at("cannot be read: KeyError") == 1)
#assert(a.ours.filter(o => o.listed != o.at("with no contract")).len() == 3)
#assert(r.at("of single destinations").at("without a figure for held conditions") == 0)
#set document(
  title: "Lab notebook 09: How much of a system that others designed would have to be read",
  author: ("Yoni Lavi"),
  date: datetime(year: 2026, month: 12, day: 30),
)
#set page(margin: 2.5cm, numbering: "1")
#set text(font: "New Computer Modern", size: 11pt)
#set heading(numbering: "1.1")
#set par(justify: true)

#align(center)[
  #text(size: 16pt, weight: "bold")[How much of a system that others designed would have to be read]

  Yoni Lavi

  Lab notebook 09. Opened 29 December 2026, closed 30 December 2026.
]

This is a lab notebook entry, not a publication. It is closed: corrections are added at the end, dated, and nothing above them is rewritten.

= The question

A program here is a graph of nodes, each with typed inputs, the capabilities it was granted, and a contract that is checked as it runs. For one destination outside, such as a customer's channel, a checker works out from the graph alone which nodes' code decides what is sent there. Only that code has to be read to know what is sent there, and in what order: for given answers from outside, up to the first input at which a run stops, and if the other nodes run confined. Every system on which this was tried so far was one that we designed ourselves. In systems that others designed, what share of the steps would have to be read, and is it more than in ours?

*The words.* A step is *listed* for a destination if the checker says that its code decides what is sent there. The *share to read* is the number of listed steps over the number of steps. A step's *contract* is what is stated of it, such as that it hands on a field as it came in. A value or a way that no contract settles is *open*.

= The result in short

*For one destination of a typical workflow that others designed, #share.listed of the steps would have to be read.* That is of #r.translated workflows that could be translated, out of #r.eligible with at least 8 steps, for which #r.drawn had to be drawn. Of a typical workflow #any.median of the steps are on the list of some destination. A fault in the rules, found after the run, makes the two figures #error.listed and #error.at("on any list"). The registered reading is that #r.at("how it is read"). The belief that the first figure is at most 55% went to #r.belief.expected.after.at("at most 0.55") by both priors.

- *The comparison with ours says little.* It is with 50%, the median over the destinations of our own ten systems, with each system counted once. The registration said that eight of the ten are changes to two programs, and not what follows from it. The five that answer customers have medians of #mine.least to #mine.most, and the five that sort news items #feed.least to #feed.most. No system of ours has a median near 50%. The #share.listed of others is far above our first group and at the low end of our second. And of ours _more_ of the steps are on some list: #a.at("ours on any list"). These are medians: each system of the second group has one short list too, and each of the first a long one. So the low median of the first program is a fact about that program, and no measure of what a graph gives in general. This was worked out after the run.
- *The lists are long because little is known of the steps.* Most listed steps are there for two reasons at once: nothing says that they give exactly one thing, and nothing says what they hand on. If either is supposed away, the share stays at #given("give one thing").listed or #given("hand on what came in").listed. If both are, it falls to #given("both").listed, and to #given("both, but for models and hand-written code").listed if they are supposed away for the product's own steps alone. No such promise is true of all these steps, so these figures say what the lists are made of, and not what could be had.
- *Whether contracts shorten a list "clearly" is not settled.* In the median a list is #worth.at("of the list with no contract") as long as it would be for the same graph with no contract, and the line for "clearly" was fixed at 85%. With the workflows drawn again at random from these, a rough measure and no registered belief, #drawn.at("over 0.85") of the draws fall beyond that line, where the reading would be that contracts shorten the list by little. #worth.at("not shortened") of the #worth.of lists are not shortened at all.
- *#r.at("refused share") were refused*, #why.at("a loop") of the #refused for a loop. The result says nothing direct of these. They are larger, and in them more of the steps lead to a destination, which is partly built in: in a loop each step leads to every other. Even so #share.listed is probably too low for the library as a whole.
- *The rules have a fault that was found after the run.* n8n starts a workflow's error trigger when the workflow itself fails, so the steps that can fail decide whether something is sent. The rules took it as a start from outside, and those lists are too short. With it mended the share is #error.listed for one destination, and #error.at("on any list") of the steps are on some list.
- *It is no statement about n8n as it runs.* There a step is not confined, and no contract is checked. The figures are of the same workflow rebuilt as a graph of ours.
- *Workflows differ widely.* #own.at("at most 0.55") of #own.of have at most 55% to read, and #own.at("over 0.75") more than 75%. In #own.at("all of it") it is every step.

= What was registered

The registration is `poc/others-registration.json`, committed with its approval before any workflow of the sample was fetched. The systems are workflows from the public library of n8n, a product in which people join ready-made steps into automations. They are taken in an order that a seed fixes, and each is turned into a graph of ours by fixed rules (`poc/others/RULES.md`), which write a contract line only for what a step's settings say, or for what its kind is known to do. Nothing of any workflow but its number, its hash, its size and its figures is kept in this repository.

A workflow is eligible with at least 8 steps to read, one of which acts outside. The run was to go on until #p.wanted were eligible, or #p.most fetched. The outcomes, in the registration's words:

#list(..p.outcomes.pairs().map(((k, v)) => [*#k:* #v.label. _Unit:_ #v.unit. _What it is:_ #v.kind.]))

*How it is read*, the first that is so:

#list(..p.readings.map(((k, v)) => [_#(k):_ #v]))

*Why these thresholds.* #p.at("why these thresholds").pairs().map(((k, v)) => [_#(k):_ #v]).join([. ]).

*Belief beforehand.* Two priors. _Expected:_ #p.priors.expected.because. _Wide:_ #p.priors.wide.because.

*Limits stated beforehand:*

#points(p.limits)

*The approval.* The author approved the registration and the run on 29 December 2026, knowing that the last mends of the rules had been tested and not reviewed again.

= What ran

The library says that it has #r.index.said workflows, and its pages gave #r.index.seen, of which #r.index.free are free. #r.drawn were fetched on 29 December 2026 for #r.eligible that are eligible. Set aside were #r.at("set aside").at("fewer than 8 steps that run") with fewer than 8 steps to read, #r.at("set aside").at("no trigger") with no trigger that is joined to a step, and one file that could not be read, since four of its steps have no name.

#for m in p.amendments [*One amendment, before anything was fetched*, made by #m.by. The author did not approve it beforehand. What changed: #m.what. Why: #m.why. It changed #m.changes. ]

In the reading that was then used, #r.at("never given") of those that the library counts were not given. They cannot be in the sample.

There was no other deviation. No rule was changed after the fetch.

*O1, O2 and O4, by size (O7).* Each workflow counts once.

#table(
  columns: 6,
  table.header([Steps in the workflow], [Workflows], [To read (O1)], [With no contract], [From which edges lead there], [Had every condition on one value been held (O4)]),
  ..(("All", (workflows: r.translated) + share), ..r.sizes).map(((k, v)) => ([#k], [#v.workflows], [#v.listed], [#v.at("with no contract")], [#v.at("by the edges alone")], [#v.at("if conditions were held")])).flatten()
)

Counting every destination alike, the median share to read is #r.at("of single destinations").median, over #r.destinations destinations. It goes from #r.at("of single destinations").at("least and most").first() to #r.at("of single destinations").at("least and most").last(). For #r.at("of single destinations").at("nothing to read") destinations the list is empty. By construction O4 is at most O1. No list had to stand in for it.

No translated workflow has a step that names one on another way, which the limits asked to be reported. In #again.at("workflows with such a step") of the #r.eligible eligible workflows there are steps that no trigger reaches, #again.at("steps that no trigger reaches") in all. The rules leave them out.

*O2, what contracts are worth.* It is at most 100% by construction. A list is #worth.at("of the list with no contract") of the one with no contract, and #worth.at("of the steps that edges lead from") of the number of steps from which edges lead to the destination. The last is no share: #worth.at("as long as the edges' or longer") of #worth.of lists are as long as that number (#r.at("just as long")) or longer (#r.longer). They can be longer since the checker also follows what one step stores and another reads, and takes a step that may write to a service as one that may read from it. With that last rule taken away, which was not registered, the share to read would be #back.listed.

*O3, what was refused.*

#table(
  columns: 2,
  table.header([Reason], [Workflows]),
  ..why.pairs().sorted(key: ((k, v)) => -v).map(((k, v)) => ([#k], [#v])).flatten()
)

#table(
  columns: 3,
  table.header([Steps in the workflow], [Refused], [Of]),
  ..r.at("refused sizes").map(((k, v)) => ([#k], [#v.at(0)], [#v.at(1)])).flatten()
)

By the edges alone, #r.at("edges of").refused of the steps lead to a destination in the refused workflows, and #r.at("edges of").translated in the others. In a loop every step leads to every other. In those refused for something else it is #r.at("refused but for a loop").

*O5, what is listed.* A step may decide several things, so the first table adds up to more than the second.

#table(
  columns: 2,
  table.header([What a listed step decides], [Steps on lists]),
  ..r.at("what is listed").decides.pairs().map(((k, v)) => ([#k], [#v])).flatten()
)

#table(
  columns: 2,
  table.header([What kind of step it is], [Steps on lists]),
  ..r.at("what is listed").kinds.pairs().map(((k, v)) => ([#k], [#v])).flatten()
)

*O6, the workflow as it runs today.* If only hand-written code has to be read, and the product's own steps are trusted, #r.at("hand-written steps").listed of #r.at("hand-written steps").of such steps are on a list (#r.at("hand-written share")), each counted once for each destination of its workflow. #r.at("hand-written steps").at("workflows with any") of the #r.translated workflows have any.

*The belief about O1.*

#table(
  columns: 5,
  table.header([Prior], [Before: middle], [Before: 90% between], [After: middle], [After: 90% between]),
  ..r.belief.pairs().map(((k, v)) => ([#k], [#v.before.middle], [#v.before.from and #v.before.to], [#v.after.middle], [#v.after.from and #v.after.to])).flatten()
)

The belief that the median is at most 55% goes from #r.belief.expected.before.at("at most 0.55") to #r.belief.expected.after.at("at most 0.55") by the first prior, and from #r.belief.wide.before.at("at most 0.55") to #r.belief.wide.after.at("at most 0.55") by the second, to the nearest percent. The #r.belief.expected.before.at("at most 0.55") is too high: the prior was drawn in 40 pieces, which spreads it, and worked out exactly it is about 2%. After the run that makes no difference. This is a belief about workflows of this library that our rules can translate, and not about those that were refused.

= What was worked out afterwards

None of this was registered.

*Ours, one by one.* The 50% is the median over all destinations of ten systems, each system counting once. The systems are two programs and four changes to each.

#table(
  columns: 7,
  table.header([System], [Nodes], [Destinations], [To read, the median], [With no contract], [Lists that contracts shorten], [On any list]),
  ..a.ours.map(o => ([#o.system], [#o.nodes], [#o.destinations], [#o.listed], [#o.at("with no contract")], [#o.at("lists that contracts shorten")], [#o.at("on any list")])).flatten()
)

Contracts shorten the median in only three of the ten. That does not mean that they are worth nothing in the others: in the first program they shorten the list for the customer in every system, and the median lies on another destination.

*The workflow as a whole.* A step that is on no list decides nothing of what is sent anywhere. It can still stop a run, or let one go on where an error was meant to stop it. In the median #any.median of a workflow's steps are on some list, and in #any.at("every step") of #r.translated workflows every step is. For our own ten the median is #a.at("ours on any list"). With the fault described below mended, it is #error.at("on any list") for others, and every step in #error.at("every step on one") workflows.

*A second count.* An agent that had not seen the report's code counted every registered figure again from the records. All agree but the belief beforehand, as said above.

*A second reader.* The design asks for one that has not seen the code, to draw 12 of the graphs from the rules alone. They were drawn by a seed from those that were translated, so no refusal was checked. It was a model, a subagent of the kind that wrote the rules, so it is no independent judge of whether the rules are right. It counted the same number of steps in all #a.at("second reader").workflows, and #a.at("second reader").at("same lists") of #a.at("second reader").lists lists were the same. In the other #(a.at("second reader").lists - a.at("second reader").at("same lists")), ours had one step more. Three steps account for them. Two send a value that a condition takes as true or false, which the rules leave open and the reader missed. The third is a web request whose address is worked out as it runs, where the rules do not say whether its call is stated. No list of ours was the shorter.

*Other readings of the rules.* The reader named places that can be read in two ways. We measured the whole sample again with three of them read the other way. To the nearest percent neither median moves. A median over so many equal shares moves little, so the mean stands beside it. The last row is no reading of the rules but a change of one, which a reviewer asked about: a step that may write to a service is always taken as one that may read from it.

#table(
  columns: 5,
  table.header([Read the other way], [Workflows that differ], [To read, the median], [The mean], [Of the list with no contract]),
  [As registered], [], [#a.at("as registered").listed], [#a.at("as registered").mean], [#a.at("as registered").at("of the list with no contract")],
  ..a.at("other readings").slice(0, 4).map(((k, v)) => ([#k], [#v.at("workflows that differ")], [#v.listed], [#v.mean], [#v.at("of the list with no contract")])).flatten()
)

*What the lists are made of.* In each row more is supposed of the steps of which nothing is stated: that they give one thing for each that they are given, that this is what came in by their first input, or both. A step of which something is stated stays as it was, and so do the conditions.

#table(
  columns: 3,
  table.header([Supposed that they], [To read, the median], [The mean]),
  ..made.map(((k, v)) => ([#k], [#v.listed], [#v.mean])).flatten()
)

*A page that is only fetched* counts as something sent, since its address can carry data out. That is so of #again.at("had pages that are only fetched been no destination").at("destinations left out") of the #r.destinations destinations. Without them the share is #again.at("had pages that are only fetched been no destination").listed.

*After an error.* #again.at("had an error been followed").at("eligible with such a trigger") of the #r.eligible eligible workflows have an error trigger, and #error.at("translated with such a trigger") of the translated ones. By n8n's documentation it runs when the same workflow fails in ordinary use. A reviewer found that some lists were too short for it. Taking every step of the other ways as one that decides whether the way after an error runs, #error.at("lists that grow") lists grow. The median goes from #share.listed to #again.at("had an error been followed").listed, the mean from #a.at("as registered").mean to #error.mean, and the share on some list from #any.median to #error.at("on any list"). The registered figure stands as it was measured, and no rule was changed. In the same way, a trigger that watches a service to which its own workflow writes may start it again. #again.at("started by a service that it writes to") of the eligible workflows have one, and the rules do not follow it. In the four that looked most likely to matter, the reviewer found no list that is shorter for it, and did not finish one of them.

*Values that were replaced.* In some workflows a value was replaced before they were published, by the library or by the author. An expression in such a place reads as fixed text, which makes a list too short. We cannot tell how many there are. One made-up address stands in #again.at("files with the address user@example.com") of the #again.files files that were fetched.

*Bodies made by chance* took the place of the steps that are not listed, in all #a.at("made-up bodies").workflows translated graphs: #a.at("made-up bodies").runs runs. In none did anything that was sent to the destination change, up to the first stop. #a.at("made-up bodies").stopped runs were stopped by such a body. In #a.at("made-up bodies").reached the ordinary bodies sent something there at all, and the others test little. This tries the checker on graphs that it was not made on. It does not show that a graph is what the workflow does: the fault above is one that it could not see.

*Had the refused been translated.* If every step had to be read in them, the median over all #r.eligible would be #had.at("all their steps"). At the share from which edges lead to a destination it would be #had.at("their edges' share"), and at half #had.half, which would change the reading. The last is unlikely. In the translated workflows there are #lead.lists destinations to which at least #lead.many of the steps lead. The median share to read for those, each workflow counting once, is #lead.median, and for only #lead.at("at most half") of them is it at most half.

= How it came to this form

- *The rules were made on the library's #p.seen most viewed workflows*, which are never in the sample. By the final rules the median there was 73%. They are in no figure above.
- *They were reviewed three times before the registration, and each review found that some lists were too short.* The first two found that a setting left out of an export was read as nothing, when it has a default. The third found steps that send all that comes in without a setting that says so, and that the answer a caller gets from the last step was no destination. All were mended before anything was fetched.
- *The check of the approval called a function that does not exist*, and a test had hidden it by putting a stand-in there. It was found while another test was written, before the run.
- *Many tests could not fail.* Reviews after the run found that 19 cases, on what a step sends though no setting says so, passed with the rule taken away, and that some thirty rules could be taken away unnoticed. The tests were mended and new ones written, and each fault that the reviews planted is now caught. No rule had to change for it.
- *This entry said more in its first draft.* It said that the rule by which most steps may give nothing was not the reason for long lists, since taking it away moves little. The other reason was still there. It also said that in three of our systems the wiring alone makes the lists short. It said that a step on no list need not be read for anything, which is more than the claim says, and it gave no word of confinement. And its first mend for errors missed some of the lists. Reviewers found all of these.
- *The first draft of the registration compared with 47%*, which counts each destination of ours alike. It was put right to 50%, which counts each system once, as here. That this 50% is the middle of two separate groups was seen only after the run.

= What bounds this

- *These are not the systems that people run.* A public library holds examples and showpieces.
- *Contracts were worked out by rule from settings.* Somebody who knows a workflow could state more, and an architect who designs for short lists could wire it otherwise. The figure says what comes for free, and not what could be reached.
- *A rule that says too much would make a list too short.* Three reviews before the run and one after it found such rules, and there may be more. The second reader checks that the code follows the rules, and not that n8n does.
- *Some values were replaced before we saw them*, which can make a list too short. We do not know how often.
- *The share is no measure of effort.* A listed step may be one line or a thousand, and most of these are the product's own.

= Addenda

== 30 December 2026

*The rules have another fault that makes lists too short.* It was found after this entry was closed, when the promises of n8n's own steps were read in its code and tried on it, for notebook entry 10. A step that adds a row to a Google sheet sends the columns that its settings name. If the sheet is empty, though, it sends all that came in, whatever its settings say. The rules took such a call as stated. So steps before it that decide what else came in were left off lists.

The rules had this wrong in 34 steps of 25 workflows. Mending it lengthens 21 of the #r.destinations lists, in 10 workflows. With this and the error trigger mended, the median share to read for one destination goes from 71% to 73%, and the mean from 68% to 69%. In the median the share on some list stays at 88%. The registered figures stand as they were measured, with both faults in them.

*Five more faults change no list here:*

- A step that reads web pages from a list gives several results, and the rules took it to give one. One that makes a table gives one for all.
- An old version of the step for dates gives nothing for a value that is not there.
- A wait for a request or a form goes on, as we read the code, with what the request holds, and not with what came in.
- A step that sets fields was read as keeping the others where that choice is worked out as it runs.
- A step that is set to run for the first item alone was still taken to give one result for each.

`poc/others/RULES.md` stays as it was registered, and the mends are in `poc/others/stated.py`. Bodies made by chance could not have shown any of these, since they try the graph and not what n8n does.
