// Lab notebook entry 11 (notebook/README.md):
// openspec/changes/archive/2026-12-30-shorten-lists-by-two-statements, which is
// exploratory and registered nothing. Every figure comes from dist/shorter-lists.json
// (`python -m poc.others.moves_render`).
#let w = json("/dist/shorter-lists.json")
#let one = "to read for one destination"
#let shorter = "workflows with a shorter list"
#let way(k) = w.ways.find(x => x.at(0) == k).at(1)
#let base = way("nothing new")
#let promised = way("entry 10's promises")
#let uses = way("what a step uses, with the promises")
#let lone = way("what a step uses, without the promises")
#let answered = way("what was answered, with the promises")
#let both = way("both, with the promises")
#let built = way("both, as our language can say it")
#let unmodelled = way("both, but for what a model answered")
#let made(k) = w.at("made-up bodies").find(x => x.at(0) == k).at(1)
#let ours(k) = w.ours.find(x => x.at(0) == k)
#let short = w.at("one step too short")
#let pct(s) = int(s.replace("%", ""))
// What the prose says in words: a changed record fails the build here.
#assert(built.at(shorter) < both.at(shorter) and built.at(one) == "69%" and both.at(shorter) < w.yardstick.workflows and pct(both.at(one)) > pct(w.yardstick.median))
#assert(w.at("lists made longer") == 0 and w.at("ours rest on an answer") == 0)
#assert(made("both held").differs == 0 and made("uses not held").differs > 0 and made("answers not held").differs > 0)
#assert(w.ours.len() == 8 and w.ours.filter(x => x.at(2) > x.at(5)).len() == 3)
#assert(w.ours.all(x => x.at(2) - x.at(5) <= 1 and x.at(3) == x.at(5)))
#assert(w.ours.all(x => x.at(1) == w.ours.at(0).at(1)))
#assert(answered.at(shorter) > uses.at(shorter))
#set document(
  title: "Lab notebook 11: Whether two more statements shorten what has to be read",
  author: ("Yoni Lavi"),
  date: datetime(year: 2026, month: 12, day: 30),
)
#set page(margin: 2.5cm, numbering: "1")
#set text(font: "New Computer Modern", size: 11pt)
#set heading(numbering: "1.1")
#set par(justify: true)

#align(center)[
  #text(size: 16pt, weight: "bold")[Whether two more statements shorten what has to be read]

  Yoni Lavi

  Lab notebook 11. Opened 30 December 2026, closed 30 December 2026.
]

This is a lab notebook entry, not a publication. It is closed: corrections are added at the end, dated, and nothing above them is rewritten. Nothing in it was registered beforehand, and all of it is exploratory.

= The question

A program here is a graph of steps, each with a contract that is checked as it runs. For one destination outside, such as a chat channel, a checker works out from the graph which steps' code decides what is sent there. Those steps are _listed_, and their code has to be read. The _share to read_ is the number of listed steps over the number of steps.

Entries 09 and 10 rebuilt public workflows of n8n, a product in which people join ready-made steps into automations, as such graphs, and found long lists. Two things that are often true of a step could not be said in our language:

- *What it uses.* Once a step is listed, the checker asks who made everything that comes in to it, used or not. A step that posts one field of twenty puts the makers of all twenty on the list.
- *What was answered.* A step that asks something outside and hands on the answer unchanged was said to decide it, though whoever answered did.

How much shorter do the lists get if both can be said, and can they be held in a run, so that nobody has to take them on trust?

= The result in short

*Somewhat shorter, and less than we had hoped.* In the median the share to read for one destination goes from #promised.at(one), with the promises of entry 10, to #built.at(one). #built.at(shorter) of the #w.workflows workflows get a shorter list than with nothing stated, against #promised.at(shorter) with the promises alone.

- *More was measured than was built.* Of the #w.said.answered steps that give what was answered, #w.said.at("by a model") ask a model. The other #w.said.at("by a service") tell a service to do something, such as to post a message, and hand on its receipt. Our language has no grant for such services, so that cannot be stated in it today. If it could, the median would be #both.at(one), and #both.at(shorter) workflows would have a shorter list.
- *It misses the yardstick*, either way, which we wrote down before measuring, though after a rough try, with looser conditions, that met it: a shorter list in at least half of the workflows (#w.yardstick.workflows), and a median of #w.yardstick.median or less.
- *Much can be stated for little.* We stated all that we could, #w.said.together things in all in our language, and #w.entries.at("fewer than with the promises") entries left the lists beyond what the promises do. That is about #w.entries.at("statements for each") for each entry. Fewer may be enough: we did not look for the smallest set. And an answer takes several lines of contract: how many calls, what each argument is, and what is handed on.
- *One workflow gives a large part of that.* #w.entries.at("from one workflow") of those entries are model steps of a single workflow of #w.entries.at("its steps") steps. In the median and the count of workflows it counts once, like any other.
- *What was answered does more than what a step uses:* #answered.at(shorter) workflows against #uses.at(shorter), each with the promises. It can be said of far fewer steps, #w.said.answered against #w.said.uses. The first count takes in the receipts.
- *Both can be held in a run*, and are now part of the language, the checker and the runtime. In our own graphs one node leaves each of three lists, and the other five lists stay as they were.

= What was done

*The workflows* are the #w.workflows that entry 09 could translate, with #w.steps steps. No name, text or author of any is in this repository. We had seen them all before.

*What may be said of a step* was read from n8n's code and its settings. A step uses only what its settings name, if its code looks at nothing else. It gives what was answered, if it asks once, its question is stated in full, and its code puts nothing of its own in the answer. For any step in doubt nothing is said.

*Each was tried on n8n's own code*, with no network and made-up answers. We changed every field that a step is not said to use, and looked at whether anything that it sends or gives changed, apart from what it hands on. We ran #w.trial.cases cases of ours in every version of the step, and changed fields in the #w.trial.changed of which something is said. Then we ran #w.trial.settings different pairs of settings and answers from the workflows themselves, with made-up values. In the last run no step used more than was said. Some of the pairs failed to run, and show nothing. Counted by the steps that have them, and by answer, those are #w.trial.failed of #w.trial.steps.

*Then the two were built.* A node can state which fields its code is given (`given`), and the runtime puts a fixed blank in place of the others. So the statement holds because the code never sees the rest. Where a step also hands on fields that its code is not given, the runtime has to supply them, which our graphs can ask for. A contract can also say that an output is what a call answered (`got`), and the runtime compares the two before the output goes on. The checker then asks who decided the question that was put, and who may have changed what the service holds. The author had decided to build both whatever the figures were.

= The figures

Each workflow counts once. Every row starts from the rules of entry 09 with their known faults mended. "Shorter list" is against the first row. Every row with answers takes in the receipts, but for "both, as our language can say it".

#table(
  columns: 6,
  table.header([What is stated], [To read for one destination, the median], [The mean], [On some list, the median], [Entries on all lists], [Workflows with a shorter list]),
  ..w.ways.map(((k, v)) => ([#k], [#v.at(one)], [#v.mean], [#v.at("on some list")], [#v.at("entries on lists")], [#v.at(shorter)])).flatten()
)

- *What a step uses does little without the promises* (#lone.at(shorter) workflows). What was answered has no such row: it needs the promise that a step gives one result.
- *All that was answered here is a model's reply or a receipt.* No step that reads something is among them. The commonest reason to say nothing of a step is that it may give none, or several results.
- *What a model answered counts as an answer here.* It is given and not judged, so a list says nothing of whether it is right. Without that the median is #unmodelled.at(one), and #unmodelled.at(shorter) workflows have a shorter list.

*Why nothing is said of a step's use of what comes in:*

#table(
  columns: 2,
  table.header([Reason], [Steps]),
  ..w.at("why not, what it uses").map(x => x.map(y => [#y])).flatten()
)

*Why it is not said that a step gives what was answered:*

#table(
  columns: 2,
  table.header([Reason], [Steps]),
  ..w.at("why not, what was answered").map(x => x.map(y => [#y])).flatten()
)

*Which steps are still on some list*, with everything stated, receipts too:

#table(
  columns: 2,
  table.header([Sort of step], [Steps]),
  ..w.at("still listed").map(x => x.map(y => [#y])).flatten()
)

== Our own graphs

Four graphs make two programs, customer support and a digest of news feeds, of #w.ours.at(0).at(1) nodes each. The table gives how many nodes have to be read for each destination.

#table(
  columns: 7,
  table.header([What is sent to], [Nodes], [Neither stated], [What a node uses], [What was answered], [Both], [Off the list]),
  ..w.ours.map(x => x.map(y => [#y])).flatten()
)

The node that looks up background for a reply leaves two lists. Either statement alone would do that. As the graphs ship, the code that writes the reply is not given what was looked up, so no list of ours rests on an answer: the whole gain comes from what a node uses. It is no typical gain. The code never read what was looked up, and `given` only shows that.

= How it was checked

- *Bodies made by chance* took the place of the steps that are not listed with everything stated, receipts too, #made("both held").runs runs for each of three conditions. With both statements held, none changed what was sent, up to the first stop. With the use of inputs not held #made("uses not held").differs did, and with the answers not held #made("answers not held").differs. So the runtime does have to hold both. Of the runs with both held, #made("both held").reached sent anything to the destination at all, and #made("both held").stopped were stopped. This asks whether the lists follow from the statements. It does not ask whether these are true of n8n, and a stand-in held them and not the runtime that we built since.
- *That is weak evidence.* Of #short.tried lists that we made one step too short on purpose, the same trial noticed #short.seen.
- *A small model of the rule* is proved in Lean with both statements in it. It is a model, and not the checker. It leaves out a node that changes what it then asks about, among other things that its text lists.
- *The first figures were too good*, by three workflows and about a point in the median. A review found that a web request hands on all that came in when the answer is a file, and that some steps ask more than once or put a setting beside the answer. Our trial had passed them all: it had never answered with a file, and had answered with values that were also settings.
- *Reviews of what was built found lists that were too short*, which is the dangerous error. Code that both writes to a store and reads it picks which comes first. A payment bound to one payee by an outer graph tells the inner graph's code who that is, by refusing others; this gap was older. And the checker followed the wrong field where data gains its mark of distrust on the way. A fourth gap, the order of one node's calls to two services, was suspected and closed too. All were mended before the code was committed, and neither our lists nor the figures above moved.
- *A last review* found that a page may show what another node posted, which the checker now asks about, and that a graph could be accepted which no code can satisfy. It put both statements into the #w.workflows workflows as our checker reads them, with one word added for a receipt, and got the lists of our measurement to the step. It also ran made-up graphs with every unlisted node changed, and nothing sent to the destination differed.
- *The reviews also found right code that was stopped:* a node that fetches a page could not have a contract line about its calls.

= What bounds this

- *These are workflows that we had seen*, and the conditions were written for them. A figure for others would need a fresh sample.
- *It is of a workflow rebuilt as a graph of ours*, with every step confined, and not of n8n as it runs. Whether a statement is true of n8n rests on our reading and the trial.
- *A list says whose code decides, for given answers.* It does not say that an answer is true, or harmless. More now rests on that, where a list is shorter because of an answer.
- *A stop still tells something.* Code that is not listed can stop a run, or let it go on where an error was meant to stop it.
- *On the host tier a hostile body can get round it all.* There the runtime hands over blanks and compares answers too. But a node that runs as plain Python can change in place a list that another node was given too, make its own call be refused by an argument that no contract sees, and read what a shared handle keeps of earlier calls.
- *Our tests were blind to many planted faults at first:* to more than half of those in the conditions for n8n, and to several in what was built. New tests see those that were planted again, but for one that a second check also stops.
- *A line on an answer cannot be proved yet.* The generator of statements for Lean refuses it, so it is held in the run alone.
- *Every review so far has found a statement or a rule that said too much.* There may be more.
- *Everything that bounds entries 09 and 10 bounds this too.*
