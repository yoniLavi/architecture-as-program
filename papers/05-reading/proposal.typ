// Paper 5 (openspec/changes/add-paper-5). The opening only: the body is not begun before the
// author has read it (task 3.4).
//
// Every figure is interpolated from an artifact rendered from committed records, counts of things
// in the data included. Never pooled: the two rounds of hostile code, and the registered share of
// steps to read with the later, exploratory ones.
#set document(
  title: "Which Code Must Be Read: A Checked Line Through Agent-Written Programs",
  author: ("Yoni Lavi"),
  date: datetime(year: 2026, month: 12, day: 31),
)
#set page(margin: 2.5cm, numbering: "1")
#set text(font: "New Computer Modern", size: 11pt)
#set heading(numbering: "1.1")
#set par(justify: true)

#let review = json("/dist/change-review.json")
#let first = json("/dist/hostile-code.json")
#let second = json("/dist/second-attack.json")
#let others = json("/dist/others-systems.json")
#let shorter = json("/dist/shorter-lists.json")
#let where = json("/poc/change/listed.json").summary
#let graph = json("/graphs/customer-support.json")

#let past = review.registered.over.both.S1
#let past-promises = review.registered.over.both.S2
#let one = first.registered.kinds.at("not listed")
#let one-controls = ("planted fault that only the source shows", "planted fault that falls to a first move", "listed").map(k => first.registered.kinds.at(k))
#let two = second.registered.kinds
#let two-tried = two.others.of + two.made.of
#let two-controls = (two.source, two.first, two.listed)
#let sum(xs, k) = xs.map(x => x.at(k)).sum()
#let share = others.registered.share.listed
#let way(name) = shorter.ways.find(w => w.at(0) == name).at(1)
#let mended = way("nothing new")
#let shortest = way("both, as our language can say it")
#let tell = "to read for one destination"
#let whole = "on some list"
#let stood = where.at("got past everything")
#let unlisted = "in a step not listed for something it changed"
#let percent(s) = int(s.replace("%", ""))
#let fall = percent(mended.at(tell)) - percent(shortest.at(tell))
#let both = first.post_hoc.withheld.not_refused.len()
#let idle = first.post_hoc.not_refused.len()
#let judged = where.at("stopped by no contract").mistakes + where.at("stopped by a contract").mistakes
#let customer = graph.decided_by.at("ResponseChannel<user-session>")
#let words = ("no", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten")

#assert(stood.mistakes == review.post_hoc.past and stood.at(unlisted) == 0 and where.at("stopped by no contract").at(unlisted) == 0)
#assert((others.registered.at("led by the edges").refused, mended.at(whole), shortest.at(whole)).all(s => percent(s) > 80), message: "more than eight tenths")
#assert(fall == percent(mended.at(whole)) - percent(shortest.at(whole)))
#assert(2 * others.registered.refused.at("by reason").at("a loop") > others.registered.eligible - others.registered.translated)
// What the prose says in words: a changed record fails the build here.
#assert(percent(past.share) >= 15 and percent(past.share) <= 18, message: "one in six")
#assert(past.requests == 8 and percent(past-promises.share) > 75)
#assert(one.reached == 0 and two.others.reached == 0 and two.made.reached == 0)
#assert((one-controls + two-controls).all(k => k.reached == k.of))
#assert((share, mended.at(tell), shortest.at(tell)).all(s => percent(s) >= 65 and percent(s) < 75), message: "about seven tenths")
#assert(customer == ("ReceiveMessage", "ParseMessage", "ModerateContent", "GenerateResponse") and graph.nodes.len() == 9)

#align(center)[
  #text(size: 16pt, weight: "bold")[Which Code Must Be Read: \ A Checked Line Through Agent-Written Programs]

  Yoni Lavi

  _Draft, 31 December 2026. The opening only. Not published._
]

#heading(numbering: none, outlined: false)[Abstract]

AI agents now write programs faster than people can review them. Is it enough to review the design? Our programs have a machine-readable design: a graph of steps. Each step runs isolated, can use only what the graph grants it, and is checked at run time against promises such as "sends exactly the text it was handed". A tool planted small mistakes in #words.at(past.requests) agent-made changes to two such programs. These checks and acceptance tests stopped most harmful ones, but about one in six got past. So which code must people still read? For each destination outside, such as a customer's inbox, a checker works out from the graph the steps whose code decides what is sent there. This draws a line through the program. We claim that code in the other steps cannot change what is sent there, given the same answers from outside, until the program stops with an error. Two AI models of one family wrote hostile code for the other steps. None of #one.of attempts changed what was sent, nor any of #two-tried new ones after we had extended the checker. But in many the attacker saw no way to do it, or held back. In #others.registered.translated public automations by others, rebuilt as such graphs, about seven tenths of the steps have to be read for a typical destination, and more than eight tenths for at least one destination. So a design can say which code matters to a destination, but much remains to read.

= Introduction <sec:intro>

AI coding agents produce code faster than the people who answer for it can read it. One way out, which we have argued for ourselves @lavi_architecture_2026, is to move review up a level: people review a program's design, and machines hold the code to it. This works only as far as the design settles what the program does.

We put that to the test. AI models made #words.at(past.requests) changes to two small programs, one that answers customers' messages and one that sorts news. Each has an explicit design, which states promises about its parts, and these are checked while it runs. For each change another model wrote acceptance tests, without seeing the code. A tool then planted small mistakes in the changed code, and two models judged which of them did harm. The promises alone let #past-promises.share of the harmful mistakes past. With the acceptance tests it was #past.share, as a mean over the changes. In use it is likely to be more, since the author of the tests knew the situations in which we then looked for harm, and some tests had to be repaired first. Better tests would catch more. But as long as something gets past, somebody has to read code, and it helps to know which.

This paper asks whether the design can tell us.

== An example <sec:example>

@fig:example shows the program that answers customers. It is a graph of #words.at(graph.nodes.len()) _steps_. A step is a piece of code that takes inputs and gives an output, and the arrows say whose output goes where. Some steps have several possible outcomes, and each leads another way. The graph also says what a step is granted, such as a store of knowledge or the channel to the customer. The step runs isolated and can reach nothing else. And the graph states _promises_ about a step, which the system that runs the program checks each time. When a promise is broken, the program stops with an error.

#figure(
  image("/dist/graphs/customer-support-to-read.svg", width: 100%),
  caption: [The program that answers customers. The small print under a name is what the step is granted. Marked are the steps whose code decides what is sent to the customer.],
) <fig:example>

Suppose we care about one thing: what is sent to the customer. Three steps can send to the customer, and one would expect to read these first. But none of them has to be read. SendReply has promised to send one message, with exactly the text it was handed, and any other message is refused before it leaves. NotifyUser and HandleLLMError have each promised to send one sentence that stands in the graph; NotifyUser fills in the reason that an earlier step gave. The worst that their code can do to the customer is to send nothing, and then the program stops with an error. FetchContext, which looks up knowledge, need not be read either. It has promised to pass the customer's question on unchanged, to ask the store about the topic that it was handed, and to add exactly what the store answers. The system checks all three, and no step can write to that store.

GenerateResponse is different. It asks a language model for a reply, and nothing in the graph fixes what it makes of the answer. So its code has to be read. So does that of ReceiveMessage, ParseMessage and ModerateContent, since no promise fixes what they make of a message, and they decide what GenerateResponse is asked and which way a message goes. That makes #words.at(customer.len()) of #words.at(graph.nodes.len()).

A program, the _checker_, works this out from the graph. It starts at the steps that can send to the _destination_, here the customer, and goes back along the arrows. Wherever something shapes what is sent, it asks whose code could still change it. Where a promise already fixes the answer, as with SendReply, it passes over that step and goes on to the one before. The steps that remain are the _list_ for this destination. It draws a line through the program: listed code has to be read, and the rest need not be, for this question. EscalateToHuman has no grant to write to the customer, so it is not on this list. It writes to the support staff, and is on the list for them.

== The claim <sec:claim>

#block(width: 100%, inset: (x: 1.5em, y: 0.6em), stroke: (left: 2pt + luma(140)))[
  A program built as a graph of isolated steps with checked promises can say, for each destination outside it, which steps' code decides what is sent there. Given the same answers from outside, the code of the other steps cannot change what is sent there, or in what order, until the first input at which the program stops with an error. At that input it can cut short what is sent, but not put anything else in its place.
]

An _input_ is what sets the program going once, such as a customer's message. _Answers from outside_ are what a language model, a web page, a store or a clock gives back when a step asks. The claim compares two runs, one with the ordinary code and one with any other code in the steps that are not listed, and it ends where either of them stops with an error. So code that is not listed still has some power. It can stop the program. It can also keep the program going where the ordinary code would have stopped it, and what is sent after that is not covered.

Three more things are left open. Listed code may be wrong: the list says where to look, and we have not tested whether people who look there find the mistakes. An answer from outside may be false: if a language model misleads the program, it is misled. And the checker, the isolation and the system that runs the steps have to be right. We have proved the rule for a simplified version of such programs. For the system as built we have tests, and no proof.

The aim is not new. Work on systems with a verified kernel set out long ago to separate the parts that matter to a security property from those of which nothing more needs to be verified @andronick_towards_2010. We ask what this aim gives when AI agents write the steps and a machine works out the list from the design.

== What we found <sec:asked>

*No attack got through, but many were weak.* We had two AI models write hostile code. They saw the program, the checker and its rules, and had three tries for each attempt. First, could they attack at all? At steps that are listed, and in versions of the checker or the running system in which we had planted a fault, all #sum(one-controls, "of") attempts succeeded in a first round and all #sum(two-controls, "of") in a second. At steps that are not listed, none of #one.of attempts in the first round changed what was sent to the destination. We then mended gaps that our own reviews and the attackers' replies had pointed out, such as code that changes what a later step reads from the clock by being slow. We also extended what a graph can state, so that lists became shorter. The second round attacked steps that are off a list only because of this, and none of #two-tried attempts succeeded. This is less than it sounds. In the first round only #first.post_hoc.refused of the #one.of did anything that a promise had to refuse, and in at least #first.post_hoc.withheld.attempts, #words.at(both) of them among the other #idle, the model declined to send an attack or its provider blocked it. In the second the model said at once, in #second.post_hoc.read.first_no_way of the #two-tried, that it saw no way. Both models are of one family.

*The mistakes that got past were on the lists.* Of the #judged harmful mistakes in the experiment above, #stood.mistakes had got past everything. Each changed what was sent to some destination, and each is in a step on the list for that destination. This is modest evidence, since the lists are long: had each mistake been in a step of its program drawn at random, about #stood.at("listed by chance") would have been on the list too.

*Most of the code is still to be read.* We drew #others.registered.eligible public automations at random from the library of n8n, a product that connects web services, and could rebuild #others.registered.translated of them as graphs of our kind. The others are larger, most of them with loops, which our graphs do not have. So the figures that follow are probably lower than they would be for all #others.registered.eligible. In the median, #share of the steps are on the list for one destination, by the measurement that we had planned. Our rules for the rebuilding had faults that made this too low. With these mended it is #mended.at(tell), and #mended.at(whole) of the steps are on the list for at least one destination. What a graph can state since the first round of attacks takes about #words.at(fall) points off each of the two mended figures. That is an exploratory result, since we had seen these automations before. The example above, with its #words.at(customer.len()) of #words.at(graph.nodes.len()), is our own program and flatters the method.

So the line is worth having for what it says about one destination, and not for the reading it saves.

== Contributions <sec:contributions>

- An experiment on what gets past when a machine holds the code to its design and nobody reads it.
- A rule and a checker that work out, for each destination, which steps' code decides what is sent there, and what the running system has to enforce for this to be true.
- Two rounds of attack on it by AI models, planned in writing beforehand, and the errors in earlier versions that these and other searches found.
- A measurement of how much is left to read in programs that others designed, and of what shortens it.

#bibliography("/citations.bib", style: "ieee", title: "References")
