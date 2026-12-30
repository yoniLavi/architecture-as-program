// Lab notebook entry 10 (notebook/README.md):
// openspec/changes/archive/2026-12-30-state-more-of-the-steps, which is
// exploratory and registered nothing. Every figure comes from dist/stated-steps.json
// (`python -m poc.others.stated_render`).
#let w = json("/dist/stated-steps.json")
#let one = "to read for one destination"
#let way(k) = w.ways.find(x => x.at(0) == k).at(1)
#let base = w.before
#let main = w.after
#let shorter = main.at("workflows with a shorter list")
#let sorts(sort, what) = w.at("by what is stated").find(x => x.at(0) == sort and x.at(1) == what)
#let own = "the product's own"
#let single = sorts(own, "one result")
#let model = sorts("holds a model", "one result")
#let bare = sorts(own, "neither")
#let owned = w.at("by what is stated").filter(x => x.at(0) == own).map(x => x.at(2)).sum()
#let alone = way("a word for an answer, and no promise of one result")
#let word = way("a word for an answer, and the promises")
#let asking = way("the same, asking who wrote to the service")
#let errors = w.at("with errors")
#let sheets = w.at("the fault with sheets")
#let places = w.at("places on lists")
#let made = w.at("made-up bodies")
#let t = w.trial
// What the prose says in words: a changed record fails the build here.
#assert(w.at("lists that a promise makes longer") == 0 and w.at("lists that the other older faults change") == 0)
#assert(made.differs == 0 and model.at(2) == model.at(3) and way("handing on alone").at(one) == base.at(one))
#assert(way("handing on alone").at("workflows with a shorter list") == 0 and alone.at(one) == base.at(one))
#assert(main.at("every step on one") == base.at("every step on one") and main.at("on some list") == base.at("on some list"))
#assert(bare.at(2) * 2 < owned)
#set document(
  title: "Lab notebook 10: Whether stating more of a product's own steps shortens what has to be read",
  author: ("Yoni Lavi"),
  date: datetime(year: 2026, month: 12, day: 30),
)
#set page(margin: 2.5cm, numbering: "1")
#set text(font: "New Computer Modern", size: 11pt)
#set heading(numbering: "1.1")
#set par(justify: true)

#align(center)[
  #text(size: 16pt, weight: "bold")[Whether stating more of a product's own steps shortens what has to be read]

  Yoni Lavi

  Lab notebook 10. Opened 30 December 2026, closed 30 December 2026.
]

This is a lab notebook entry, not a publication. It is closed: corrections are added at the end, dated, and nothing above them is rewritten. Nothing in it was registered beforehand, and all of it is exploratory.

= The question

A program here is a graph of steps, each with a contract that is checked as it runs. For one destination outside, such as a chat channel, a checker works out from the graph which steps' code decides what is sent there. Those steps are _listed_, and their code has to be read. The _share to read_ is the number of listed steps over the number of steps.

Entry 09 took public workflows of n8n, a product in which people join ready-made steps into automations, turned each into such a graph by fixed rules, and found long lists. Most listed steps were there for two reasons at once: nothing said that they give exactly one thing, and nothing said what they hand on. For many of the product's own steps, n8n's code does settle one or the other. If that is stated, how much shorter do the lists get?

= The result in short

*Hardly at all.* #shorter of the #w.workflows workflows get a shorter list, and #(places.before - places.after) of the #places.before entries on all lists go. In the median the share to read for one destination goes from #base.at(one) to #main.at(one), and the share of steps on some list stays at #main.at("on some list").

- *Something true could be stated of more than half of the product's own steps, and it did little.* #bare.at(2) of the #owned have neither promise. Of the #single.at(2) of which only "one result" is stated, #single.at(3) are still on some list, and so are all #model.at(2) steps that hold a model and have that promise.
- *Neither reason does much alone.* With "one result" the share is #main.at(one). Had our language a word for "this is exactly what the service, or the model, answered", and nothing more, it would be #alone.at(one). With both it would be #word.at(one), or #asking.at(one) if the checker also asks who wrote to that service before. These are suppositions and not results, and the first of the two is the kinder.
- *The search for promises found a fault that lengthens entry 09's lists.* A step that adds a row to an empty Google sheet sends all that came in, whatever its settings name. The rules missed it. With it mended the starting point is #base.at(one), and not the #errors.at(one) that entry 09 gives after its own mend.
- *The figures are of workflows that we had already seen.* The kinds of step were chosen from them, which should if anything favour the promises. No fresh sample was drawn: the author decided on 30 December 2026 that so small a gain was not worth confirming.

= What was done

*The workflows* are the #w.workflows that entry 09 could translate, with #w.steps steps and #w.lists destinations. No name, text or author of any is in this repository.

*Two promises, and no others.* _One result:_ for each item that comes in, the step gives exactly one, or it fails and the run stops. _What it gives:_ which fields and files come out as they came in, which are gone, and which are new and open. A step has none if it goes on after an error, always gives something, or runs for the first item alone, or if a setting that matters is worked out as it runs.

*Which kinds were read.* Every kind of step that n8n publishes and that stands in at least two of the workflows, but for hand-written code: #w.kinds.common of the #w.kinds.at("in the sample") such kinds. The rules of entry 09 already covered some. We read n8n's code (version #t.version) for the other #w.kinds.read, and found nothing to promise for #w.kinds.at("never promised") of them.

*Each promise was tried on n8n's own code*, in every version and for every operation that it is made for. The steps ran with no network, on one to three made-up items, and the services answered with made-up data: the usual answer, an empty one, one with more in it. That is #t.runs runs, with #t.settings sets of settings. We looked at what came out, and at whether a field that no setting names was sent. In the last run no promise was broken. In #t.at("failed as allowed") of the #t.rows distinct results the step failed, which a promise allows. Tests hold the table to that record: a promise that changes, or that is made for an operation that was not tried, is found out.

*The comparison starts from mended rules.* Entry 09 found after its run that its rules miss how a workflow's own errors can start it. That, and the faults described below, are mended in all rows of the next table but the first two.

= The figures

Each workflow counts once. "Shorter list" is against the third row, where the faults are mended and nothing is promised. The rows from "one result alone" to "but for steps with a model" each use some of the promises. "Conditions held" means that a condition on one value is taken to go the same way each time it is asked, which shortens lists with or without the promises. The last six rows are suppositions.

#table(
  columns: 5,
  table.header([What is stated], [To read for one destination, the median], [The mean], [On some list, the median], [Workflows with a shorter list]),
  ..w.ways.map(((k, v)) => ([#k], [#v.at(one)], [#v.mean], [#v.at("on some list")], [#v.at("workflows with a shorter list")])).flatten()
)

The first two rows have shorter lists than the third only because they miss faults. A median over so many equal shares moves little, so the mean stands beside it. No list gets longer with the promises, and in #main.at("every step on one") workflows every step is still on some list, as before.

- *What a step gives does nothing when stated alone*, mostly by construction: a step that may give nothing decides whether anything after it runs, so it is listed wherever something follows.
- *Where a promise rests on what a service answers*, it is marked, since n8n's code would give several results if the service answered with a list. With only the promises that n8n's code forces, #way("promises that n8n's code forces").at("workflows with a shorter list") workflows get a shorter list.

*What is stated, and what is still listed*, as read off the graphs. "Both" and "one result" include what entry 09's rules already said, for instance of a step that sets fields.

#table(
  columns: 4,
  table.header([Sort of step], [What is stated of it], [Steps], [On some list]),
  ..w.at("by what is stated").map(x => x.map(y => [#y])).flatten()
)

A step of which both are stated can still be listed. It may give a new field that is used, or send something that is worked out as it runs. A condition decides which way a run goes, whatever is stated of it.

*By kind*, for those with at least #w.many such steps on some list, by the names that n8n gives them:

#table(
  columns: 3,
  table.header([Kind], [What is stated of it], [Steps on some list]),
  ..w.at("listed by kind").map(x => x.map(y => [#y])).flatten()
)

*Why nothing is promised*, for steps of the product's own and those that hold a model, where entry 09's rules had nothing to say:

#table(
  columns: 2,
  table.header([Reason], [Steps]),
  ..w.at("why nothing is").map(x => x.map(y => [#y])).flatten()
)

"Not read" are kinds that stand in only one of the workflows, and some operations that we could not run or did not read. The reviewer named some promises that are true and were not made, such as for a few more operations of services. They were left out, since choosing them after seeing the figures would be choosing by the figures. A reviewer's trial with far more generous promises, some of them not true, left the median where it was.

*What the last six rows suppose.* The two at the end are entry 09's: that each step of which nothing is stated gives one thing and hands on what came in. The others suppose that the answer of a step is as good as handed on, for steps that are promised to give one result. With such a word, one would still have to know what decides the question that was put to the service, and who changed what the service holds. The first is asked for, and the second only in the row that says so. If the question itself also had to be one that our language can state, the share would be higher again. So #word.at(one) is the kind end, and #asking.at(one) is nearer to what such a word would give.

= How it was checked

- *The figures were counted again* by an agent, a model, with a search of its own that does not use our checker. Every list of every workflow had the same length, before and after. That was done before the last mends, among them that of the Google sheet, and was not repeated. It shares our translation from workflow to graph, and so it could not see that fault.
- *The promises were reviewed* by another such agent, which was given n8n's code and the table and not our reasons. It found one that said too much: a step that starts another workflow without waiting hands on the inputs that were mapped, and not what came in. It also found names with a dot in them, which several steps write as they stand.
- *Two more agents reviewed the whole*, and found the most. One found the fault with the Google sheet: our trial had run that very case, and had looked only at what the step gives and not at what it sends. The other found three promises that had never been tried, and steps that the tables put in the wrong class. The first draft of this entry said that new content is the larger reason for long lists. That was an artefact of the order in which the two reasons were taken away.
- *One known exception is left.* Where an item has a field that is itself called "json", the step that converts Markdown hands on that field alone. No setting shows it.
- *Bodies made by chance* took the place of the steps that are not listed, with the promises in place: #made.runs runs over all #made.workflows workflows. In none did anything that was sent to the destination change, up to the first stop. #made.stopped were stopped by such a body, and in #made.reached the ordinary bodies sent something there at all. This tries the checker, and not whether the promises are true of n8n.

*Faults in entry 09's rules.* The one with the Google sheet had #sheets.steps steps wrong, in #sheets.at("workflows with one") workflows. Mending it lengthens #sheets.at("lists changed") of the #w.lists lists, in #sheets.at("workflows with a list changed") workflows. Five more change no list here:

- a step that reads web pages from a list gives several results and not one;
- an old step for dates gives nothing for a value that is not there;
- a wait for a request goes on, as we read the code, with what the request holds;
- a step that sets fields was read as keeping the others where that choice is worked out as it runs;
- a step that runs for the first item alone was still taken to give one result for each.

= What bounds this

- *These are the workflows that the promises were written for.* A figure for others would need a fresh sample.
- *Only two promises were tried.* Another is that a step uses only the fields that its settings name. A reviewer's rough try of it, which was not checked against n8n's code, shortened the lists more than both promises did. The Google sheet shows that it is not always true. And somebody who knows a workflow could state more than its settings show.
- *Kinds that stand in one workflow only were not read*, nor were the steps that n8n does not publish.
- *The trial is no proof.* It runs a step's own code on a few made-up items, and not the engine around it. What n8n does when it retries a step was not run. Some steps make a random value or a time, so the record does not come out the same twice.
- *A rule that says too much makes a list too short*, and every review so far has found one. There may be more.
- *Everything that bounds entry 09 bounds this too:* a public library, only the workflows that could be translated, and a graph of ours and not n8n as it runs.
