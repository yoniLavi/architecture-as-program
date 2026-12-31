// Paper 5 (openspec/changes/add-paper-5). A draft: not published, and not part of `make build`.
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
#let unseen = json("/dist/unseen-cases.json")
#let made-up = json("/poc/made_up.json")
#let code = json("/poc/example_lines.json")
#let trusted-lines = json("/dist/reading-list.json").trusted_lines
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
#let n8n = way("entry 10's promises")
#let after = others.after.at("looked at again")
#let by-hand = {
  let rows = json("/dist/stated-steps.json").at("by what is stated").filter(r => r.at(0) == "hand-written code")
  (steps: rows.map(r => r.at(2)).sum(), listed: rows.map(r => r.at(3)).sum())
}
#let new-cases = unseen.registered.over.both.once.T1
#let again = unseen.post_hoc.on_the_new_cases
#let (tied, free) = unseen.post_hoc.tied
#let ran = review.registered.run
#let tried = made-up.at("as built")
#let left-out = made-up.at("left out")
#let bodies = shorter.at("made-up bodies").map(((k, v)) => (k, v)).to-dict()
#let thousands(n) = {
  let s = str(n)
  if s.len() > 3 { s.slice(0, s.len() - 3) + "," + s.slice(s.len() - 3) } else { s }
}
#let words = ("no", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten")
#let Words = ("No", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine", "Ten")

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
#assert(made-up.differences.len() == 0 and left-out.at("nothing (a control)").at("graphs that show it") == 0)
#assert(left-out.pairs().all(((k, v)) => k.starts-with("nothing") or v.at("graphs that show it") > 0) and left-out.len() == 15, message: "every part taken out is noticed")
#assert(left-out.at("what a call is bound to").at("graphs that show it") == 1)
#assert(trusted-lines > 9500 and trusted-lines < 10500, message: "about ten thousand lines")
#assert(second.post_hoc.time.attempts == 8 and second.post_hoc.time.nodes == 4)
#assert(tied.names.len() == 3 and free.names.len() == 5)
#assert(first.registered.faults.len() == 6 and second.registered.faults.len() == 5)
#assert(2 * (second.post_hoc.read.first_no_way + first.post_hoc.withheld.attempts) > one.of + two-tried, message: "more than half")
#assert(customer == ("ReceiveMessage", "ParseMessage", "ModerateContent", "GenerateResponse") and graph.nodes.len() == 9)

#align(center)[
  #text(size: 16pt, weight: "bold")[Which Code Must Be Read: \ A Checked Line Through Agent-Written Programs]

  Yoni Lavi

  _Draft, 31 December 2026. Not published._
]

#heading(numbering: none, outlined: false)[Abstract]

AI agents write programs faster than people can review them. Is it enough to review the design? Ours have a machine-readable one: a graph of steps. A step can run isolated, with only what the graph grants it, and is checked at run time against promises such as "sends exactly the text it was handed". When we planted small mistakes in #words.at(past.requests) agent-made changes to two such programs, promises and acceptance tests stopped most of the harmful ones, but about one in six got past. So which code must people read? For each destination outside, such as the channel to a customer, a checker works out from the graph a list of steps to read. We claim that the other steps, run isolated, cannot change what is sent there, whatever their code, given the same outside answers, until the program stops with an error. We proved only a simplified version. Two AI models of one family wrote hostile code for unlisted steps. None of #one.of attempts changed what was sent to the destination, nor any of #two-tried after we had mended and extended the system. But in more than half of all #(one.of + two-tried) the attacker saw no way, or held back. In #others.registered.translated public automations by others, rebuilt as such graphs, about seven tenths of the steps are on the list for a typical destination, and more than eight tenths if all matter. So a design can excuse some code from reading, whoever writes it, but most steps remain.

= Introduction <sec:intro>

AI coding agents produce code faster than the people who answer for it can read it. One way out, for which we have argued before @lavi_architecture_2026, is to move review up a level: people review a program's design, and machines hold the code to it. This works only as far as the design settles what the program does.

We tested how far that is. An AI model made #words.at(past.requests) changes to two small programs, one that answers customers' messages and one that sorts news. Each has an explicit design that states promises about its parts, and these are checked while it runs. For each change the same model, asked separately and not shown the code, wrote acceptance tests. A tool planted small mistakes in the changed code, and two models judged which of them did harm. The promises alone let #past-promises.share of the harmful mistakes past. With the acceptance tests it was #past.share, as a mean over the changes. In use the share is likely to be higher (@sec:design). Better tests would catch more. But as long as something gets past, somebody has to read code, and it helps to know which.

This paper asks whether the design can tell us.

== An example <sec:example>

@fig:example shows the program that answers customers. It is a graph of #words.at(graph.nodes.len()) _steps_. A step is a piece of code that takes inputs and gives an output, and the arrows say whose output goes where. Some steps have several possible outcomes, and each outcome leads to a different step. The graph also says what a step is granted, such as a store of knowledge or the channel to the customer. A step that runs isolated can reach nothing else. And the graph states _promises_ about a step, which the system that runs the program checks each time. When a promise is broken, the program stops with an error. (That is not the outcome "error" in the figure, which leads to a step that tells the customer.)

#figure(
  image("/dist/graphs/customer-support-to-read.svg", width: 100%),
  caption: [The program that answers customers. The small print under a name is what the step is granted, and the labels on the arrows name the outcome or the kind of data. Marked are the steps on the list for what is sent to the customer.],
) <fig:example>

Suppose we care about one thing: what is sent to the customer. Three steps can send to the customer, and one would expect to read these first. But none of them has to be read. SendReply has promised to send one message, with exactly the text it was handed, and any other message is refused before it leaves. NotifyUser and HandleLLMError have each promised to send one sentence that stands in the graph; NotifyUser fills in the reason that an earlier step gave. The worst that their code can do to the customer is to send nothing. FetchContext, which looks up knowledge, need not be read either. It has promised to pass the customer's question and its topic on unchanged. What it finds cannot matter to the customer: GenerateResponse looks things up itself, the graph says that of all that FetchContext hands on it uses only the question and the topic, and the system hides the rest from its code.

GenerateResponse is different. It asks a language model for a reply, and nothing in the graph fixes what it makes of the answer. So its code has to be read. So does that of ReceiveMessage and ParseMessage, since no promise fixes what question they make of a message. ModerateContent has promised to pass the question on, but its code decides which way a message goes, and the reason that NotifyUser sends. That makes #words.at(customer.len()) of #words.at(graph.nodes.len()).

A program, the _checker_, works this out from the graph alone. It starts at the steps that can send to the _destination_, here the customer, and goes back along the arrows. Wherever something shapes what is sent, it asks whose code could still change it. Where a promise leaves exactly one possibility, as with SendReply, it passes over that step and goes on to the one before. Where a promise leaves a choice, the step stays. The steps that remain are the _list_ for this destination. It draws a line through the program: listed code has to be read, and the rest need not be, for this question. EscalateToHuman cannot write to the customer and hands nothing on to a step that can, so it is not on this list. It writes to the support staff, and is on the list for them.

"Has to be read" means that the checker cannot excuse the step. Its code may in fact be harmless. And steps are not lines: in the plain Python version, the #words.at(customer.len()) listed steps hold #code.listed of the #code.all lines, since the steps that a promise can pin down are the short ones.

== The claim <sec:claim>

#block(width: 100%, inset: (x: 1.5em, y: 0.6em), stroke: (left: 2pt + luma(140)))[
  Take a program built as a graph of steps with checked promises, in which a step that runs out of time stops the program. Choose a destination that some grant lets a step send to. Inputs are taken one after another. Run the program twice, on the same inputs and with the same answers from outside. The steps on the list for the destination have the same code in both runs, and that code uses only what it is given and granted, and does the same whenever it gets the same. The other steps run isolated, and their code may be anything. Then the same messages go to the destination in the same order, until the first input at which either run stops with an error. At that input, what one run sends to the destination is a beginning of what the other sends.
]

Three words in it need care:

- An _input_ is what sets the program going once, such as a customer's message.
- A _destination_ is what a grant lets a step send or write to, such as the channel to the customer, a store, or the web addresses it may fetch, since an address can carry data out. It is a name in the graph and not a person: where two channels lead to the same customer, one has to ask for both lists. What a step asks of a language model, or of a store that it only reads, leaves the step too, but the checker keeps no list for it.
- _Answers from outside_ are what a language model or a web page answers, what a clock reads, and what a store held at first. We take it that in both runs the same question gets the same answer, whatever the other steps do. So it is outside the claim if their code uses up a shared quota, is so slow that a web page has changed before a listed step reads it, or posts something that a listed step then finds on a web page under another name. What the steps leave in a store is inside it: the checker follows that like an arrow, provided that a store has one name and nobody else writes to it meanwhile.

So the list is a fact about the design, and not about the code that happens to be there. Agents may rewrite the unlisted steps as often as they like, and as long as the graph stands, and any larger one around it, so does the list.

The claim leaves unlisted code some power:

- _It can stop the program_ at a moment of its choosing, and so choose who gets no answer. Nothing is claimed of what the program does after that input.
- _It can keep the program going_ where the ordinary code would have stopped it. If a step refuses a dangerous request by raising an error, and nothing in the graph says so, other code there can let the request through. A refusal that matters has to be stated in the graph.
- _It can be slow._ The claim says what is sent and in what order, and not when. (Our graphs can also give a step a time limit, and state a default that goes on if it is late. Then unlisted code can bring such a default about, for itself or for a later step, by being slow. The claim above leaves these graphs out, and no program in this paper is one.)
- _It can act on other destinations._ If a false alarm to the support staff makes a person write to the customer, that went through the world outside, and the claim does not follow it there.

And three things are left open. Listed code may be wrong: the list says where to look, and we have not tested whether people who look there find the mistakes. An answer from outside may be false, and the claim gives no protection against that. And the checker, the isolation and the system that runs the steps have to be right. We have proved the rule for a simplified version of such programs (@sec:proof). For the system as built we have tests, and no proof.

The aim is not new. Work on systems with a verified kernel set out long ago to separate the parts that matter to a security property from the parts that need no further verification @andronick_towards_2010, and guarantees that hold for any code in the other parts have been derived from an architecture @chong_using_2015 and proved of systems whose untrusted parts run isolated @ricketts_automating_2014. Going back from a result to the code that bears on it is program slicing @weiser_program_1984, though a slice is taken of the code one has. We ask what these ideas give when AI agents write the steps, their code may change tomorrow, and a machine works out the list from the design. @sec:related says what others have that we do not.

== What we found <sec:asked>

*No attack got through, but many were weak.* Two AI models of one family wrote hostile code for steps that are not listed. None of #one.of attempts changed what was sent to the destination, and none of #two-tried in a second round, after we had mended gaps and added two kinds of statement that make lists shorter. The same models succeeded in every attempt where we had left a way open. But in #second.post_hoc.read.first_no_way of the #two-tried their first reply already said that they saw no way, and in the first round some attacks were withheld. (@sec:attack has more on what the zeros are worth.)

*The harmful mistakes that no promise stopped were in listed steps.* Of the #judged harmful mistakes in the experiment above, #where.at("stopped by no contract").mistakes were stopped by no promise. Each changed what was sent to some destination, and each is in a step on the list for that destination. The claim says that it must be, so one exception would have refuted it. We had not planned this comparison, and it is modest evidence, since the lists are long: had each mistake been in a step of its program drawn at random, about #where.at("stopped by no contract").at("listed by chance") would have been on the list too.

*Most steps are still to be read.* We rebuilt #others.registered.translated public automations, made by others for a product that connects web services, as graphs of our kind. For a typical destination, about seven tenths of the steps are on the list. If every destination matters, it is more than eight tenths (@sec:share). Our own example, with its #words.at(customer.len()) of #words.at(graph.nodes.len()), flatters the method.

== Contributions <sec:contributions>

- The use of promises checked at run time to excuse steps from reading, even steps that can write to the destination: a rule, a checker that applies it to a design for each destination, and what the running system has to enforce (@sec:line).
- Tests of it: made-up programs with code drawn at random, and two rounds of attack by AI models, the attacks planned in writing beforehand (@sec:hold). And a list of the errors in earlier versions, with what found each (@sec:wrong).
- A measurement of how much is left to read in programs that others designed, and of what shortens it (@sec:share).
- An experiment on which harmful mistakes get past checked promises and acceptance tests when nobody reads the code (@sec:design).

= Programs as graphs <sec:graphs>

*Steps and arrows.* A program is a graph in a file. Each step has a name, the types of its inputs and its output, and what it is granted. The arrows carry outputs to inputs. A step may have several _outcomes_, such as "fine" and "against the rules", and each arrow from it may be for one of them. A graph may contain another graph as a step. It may not contain a loop, so a program that has to go round until something is done cannot be written this way. The code of a step is a separate file, which an agent can write from the graph.

*Grants.* A step reaches the outside only through what the graph grants it: a store to read or write, a channel to send on, a clock, a language model, a list of web addresses. A step without a grant for the channel cannot send on it. This way of giving authority, as things that are handed over and not as names that anyone may call, is known as object capabilities, and goes back to @dennis_programming_1966.

*Isolation.* A step can run in either of two ways. As a plain Python function it is held to its grants by good manners only: it could open a file or a connection by itself. Compiled to a WebAssembly component, it has no way out but the functions that it imports, and these are worked out from its grants and compared with the compiled file before it runs @lavi_confinement_2026. _Isolated_ in this paper means the second. The claim is for programs whose unlisted steps run so. For other steps the checker's report says that the line holds only as long as nobody tries to break it. In the example, one listed step (ReceiveMessage) has no isolated version yet.

*Promises.* The graph can state, in a small language, what must hold of a step's output and of the messages it sends. These are contracts in the usual sense @meyer_applying_1992, kept simple enough that a small program can check each of them during the run. @tab:lines gives the forms that matter here.

#figure(
  table(
    columns: 2,
    align: left,
    table.header([*In the graph*], [*What it says*]),
    [`out.question == in0.query.question`], [This field of the output is that field of the input],
    [`len(sent) == 1`], [The step makes exactly one call that acts outside],
    [`each sent.send: it.text == in0.text`], [Each message sent has the text that came in],
    [`it.text == "Sorry: {in0.reason}"`], [The text is this sentence, with the gap filled from the input],
    [`len(out.question) <= 512`], [A bound. It leaves the code a choice],
    [`given: [in0.question]`], [The code is given this field only, and a blank for the others],
    [`out.knowledge == got.read`], [This field is exactly what the store answered],
  ),
  caption: [What a graph can state about a step, by example. The last two, the _input limit_ and the _exact answer_, were added after the first round of attacks.],
) <tab:lines>

What matters below is a less common use of contracts: to say whose code cannot have made a difference. For that, every value that passes between steps has to be held to whatever is promised of it. A contract system that does so, and blames the right party, is called a complete monitor @dimoulas_complete_2012.

*The two programs.* One answers customers' messages (@fig:example), as part of a larger one that also handles bills and keeps a record. The other reads news feeds, has a model judge each item, and publishes a digest. Both were written for this research.

= Reviewing the design alone <sec:design>

If machines hold the code to a reviewed design, what still gets past? We planned this experiment in writing before running it, with the outcomes and how each would be read.

*The changes.* We took twelve requests that an owner of the two programs might make, written by a model, such as to tell customers outside office hours when to expect an answer. Claude Opus 5.6 turned each into an edit of the graph, with its promises, and then wrote the code. The same model, in a separate conversation without the code, wrote acceptance tests: small checks of what the program did in a given situation, seen from outside. Changes that failed their own tests were sent back once. #Words.at(past.requests) of the twelve are in the experiment. Two of the others never led to a change that passed, one was used up in a trial, and one could not be tested without a real language model.

*The mistakes.* A tool then altered the code in small ways, such as swapping a comparison, leaving out a statement or blanking a text. It made #ran.alterations altered versions. #ran.why.does_not_build did not build, #ran.why.refused_at_the_import_gate were refused before running because the altered code no longer used what the step is granted, #ran.why.it_only_stops_the_run only stopped the program, and #ran.why.nothing_outside_differs changed nothing that could be seen from outside. #Words.at(ran.stops_in_some_case) more stopped it in some situations and were left out. For the other #ran.silent, two models (Opus 5.6 and Sonnet 5.6) compared what the program had done with and without the alteration, not knowing which was which. A mistake counts as _harmful_ if both objected to the altered version and not to the other.

*The result.* Of the #judged harmful mistakes, #review.post_hoc.past got past the promises and the tests. As a mean over the #words.at(past.requests) changes that is #past.share. We had asked whether the share is "little", by which we meant under a quarter. Mistakes come in clusters, so for this we count changes and not mistakes, let the share differ from one change to another, and ask about its mean over changes like these. From a belief that leaves this mean wide open, the result gives a chance of #review.registered.beliefs.both.S1.little that it is under a quarter. If alterations with the same effect are counted once, which we had not planned, the share is #review.post_hoc.by_effect and the chance #review.post_hoc.beliefs.each_effect_once.little. The promises alone stopped #review.registered.stopped_by_contracts, and each of those mistakes also broke an acceptance test. So on these situations the promises added nothing to the tests before a release. They are also checked in use, where there are no tests, and what they stop there we did not measure.

What got past was often a text. Of the #review.post_hoc.past mistakes, #review.post_hoc.kinds.at(0).alterations left a text for the reader blank, cut short, false or replaced by a placeholder. The others gave a wrong reference (#review.post_hoc.kinds.at(1).alterations), sent a message the wrong way (#review.post_hoc.kinds.at(2).alterations), or got a date, a range or an order wrong (#review.post_hoc.kinds.at(3).alterations). A promise that a text is not too long, or a test that counts items, does not see these. A promise that it is not too short should catch the blank ones, about half of these, but we have not tried it.

*On situations that nobody had prepared for.* The author of the tests had seen the situations in which we looked for harm. So in a second experiment, also planned beforehand, another model wrote new situations. It was told what had been asked for and what the program can reach, which shows a little of the design, and nothing of the code, the promises or the tests. We counted the mistakes that do harm there, each effect once. Of these, #new-cases.share had been stopped by nothing before release (#new-cases.past of #new-cases.of, and the share is again a mean over the changes), against #unseen.registered.entry_05.once in the first experiment counted the same way. But here a mistake counts as stopped if a test had caught it on the old situations. If only what is caught on the new ones counts, #again.missed get past. We saw this afterwards, and also where it comes from: three changes whose tests mostly name something in an old situation. With the mistakes of these three put together, the share is #tied.before if a catch on the old situations counts, and #tied.here if only one on the new ones does. In the other five, also put together, it does not rise (#free.before and #free.here).

*What this does not show.* These are two programs of ours, one model that writes and two that judge, all of one family. By both judges, the chance that the second share is under a quarter is #unseen.registered.beliefs.both.once.wide.little. By Opus's judgements alone it is #unseen.post_hoc.beliefs.at("Opus alone").little. Before the run, #review.post_hoc.mended acceptance tests that objected to correct code had to be repaired by a reader who had seen what the programs did. The mistakes are a tool's and not an agent's. And there is no comparison with people reading the code, so we cannot say that review of the design is better or worse than what is done today. What we take from it is only that the promises and tests were not enough.

= The line <sec:line>

== The rule <sec:rule>

The checker asks one question again and again: _what decides this?_ It starts with the messages to the destination: whether each is sent, how often, in what order, and what it says. For each it finds one of three answers.

+ _A promise leaves one possibility._ Then the step's code decides nothing here, and the question passes to whatever the promise names. SendReply's text is its input's text, so the checker asks what decides that.
+ _An outcome of an earlier step decides it._ A step runs only if the arrows that lead to it are taken. So the checker asks who chose.
+ _Nothing fixes it._ Then the step is listed, and the checker asks about everything that its code is given.

@tab:rule gives the cases that were easy to get wrong. The rule for all of them is the same: when nothing says that something is fixed, the code decides it.

#figure(
  table(
    columns: (1.1fr, 0.7fr, 1.6fr),
    align: left,
    table.header([*What the graph states*], [*Is it fixed?*], [*Why*]),
    [A text of at most 512 characters], [No], [The code can choose any such text],
    [Each item of the output is one of the input's items], [No], [The code can drop, repeat or reorder them],
    [An outcome says that the category is "security"], [No], [The code can give an ordinary item that outcome and category. It would be fixed if the graph also said that the category is the input's],
    [At most one message], [No], [The code may send none, and nothing notices],
    [Exactly one message, and what it says], [Yes], [Sending another is refused, and sending none stops the program],
    [One entry written to a store, and what it says, where the step may also delete], [No], [The code can delete, unless the graph says that it never does],
    [A field is what the store answered], [Only in part], [The checker goes on to who chose the question, and who wrote to the store before],
  ),
  caption: [Some cases of the rule.],
) <tab:rule>

Stores and services need care, since one step can leave something there that another finds. For a store that a listed step reads, or that a promised answer came from, the checker asks about every step that may write to it. A service such as a bank or a mailbox is worse: it is read under other names than it is written by. So there the checker asks about every step that can act on any service. This makes lists longer, and is the safe direction.

A graph may state its list for a destination. The example states two. Then a change that would alter the list is refused until somebody changes the statement too. So a reviewer of the design sees when the line moves. The list speaks of that graph and those within it. In the larger program that contains our example, two more steps are on the customer's list: the one that hands requests on, and one that can write to the customer itself.

== What the running system has to do <sec:enforce>

The rule reads the graph only. It is right about the code only if the system makes the graph true, whatever the code does. It has to:

- keep each unlisted step isolated, so that it reaches nothing but its grants;
- run the steps one at a time, in an order that the graph alone fixes. Otherwise a slow step could change which of two messages goes first;
- check a message against its promise before it leaves, when the promise names only inputs. Checked afterwards, a wrong message would have been sent already;
- check an output before anything uses it, and count the calls, so that one left out stops the program;
- hold every output to its declared type, so that a step cannot add a field that no promise speaks of. Where the graph's files do not say what a type consists of, there is nothing to hold it to, and the checker lists the step for that value, whatever it promises;
- give a step's code only the fields that the graph says it uses, and a fixed blank in place of the others;
- compare a field with what the store, service or model answered, where the graph says that they are equal;
- tell every step that asks for the time when the input _arrived_. Otherwise a slow step changes what a later one reads, during this input or the next. Whoever queues the inputs has to pass that time on.

The last four came later than the others, and two of them make lists shorter. With an input limit, nobody has to believe that a step uses only two of its input fields: the code never sees the others. With an exact answer, the code may be anything, since the system compares. 

== A proof, of a small model <sec:proof>

We proved the rule in Lean, a language for machine-checked proofs, for a small model of such programs. In it, steps run in a fixed order, and code is any function of what a step is given. It covers outcomes, promises that equate a field with another or with a constant, input limits, exact answers with what earlier steps wrote to the store in question, and defaults. The theorem says that every value the rule was asked about, and whether the step that gives it runs, is equal in two runs that share the listed code, as far as neither has stopped, provided that what answers a step goes only by the question and by what was written to it before, and that the steps it asked about are late in both runs or in neither (the model has time limits with defaults, which the claim leaves out). We also proved that three parts of it cannot be left out, such as the question who wrote to a store before: without them there are two runs that differ.

The model leaves out much of what the claim speaks of: that two values can be equal and still be sent on as different texts, the number and order of messages, more than one input, what a listed step reads from a store by itself, a store kept from one input to the next, a graph within a graph, a step run once for each item of a list, branches that join again, fields within fields, the mark that a text is untrusted, grants that allow one value only, a step that changes what it then asks about, an outcome that follows from a category (@tab:rule), and promises with a gap to fill, such as NotifyUser's. And nothing is proved of the checker or the running system as they are written. That they follow the rule is tested only.

== What is trusted <sec:trusted>

For the claim to hold of a real run, all of this has to be right: the program that reads promises, the checker, the system that runs the steps and checks them, and the functions through which a step reaches the outside. These are about ten thousand lines of Python. Beside them stand Python itself, `wasmtime`, which isolates the steps, the tools that compile them, and the services outside. (Isolation begins when a step runs. So hostile code must not be able to act while it is being compiled either.) For a small program that is far more code than the line excuses, and nobody has proved it right. It pays only if many programs share it, as they share a compiler. Most of it is the same for every program; each isolated step adds a few lines that carry its values in and out.

= Does it hold? <sec:hold>

We looked for a counterexample in two ways: by chance, over many programs, and by intent, with models that were asked to break it.

== By chance <sec:chance>

A program made up #thousands(made-up.seeds) small graphs at random, of which #thousands(tried.at("graphs that are valid")) are valid. They have outcomes, stores, services, graphs within graphs, and most of the kinds of promise above. For each destination it took the ordinary code and then replaced the code of all unlisted steps at once with other code drawn at random, #calc.quo(tried.runs, tried.at("lists tried")) times. That gave #thousands(tried.at("lists tried")) lists and #thousands(tried.runs) runs. In none did the destination get anything that the claim rules out.

A zero says little unless something could have been found. In #thousands(tried.at("runs in which neither stopped and something arrived")) of the runs neither version stopped and something arrived at the destination, so that everything could be compared. In the others a run stopped early, or nothing was sent there. In #thousands(tried.at("runs that differ at another destination as the claim rules out here")) runs the new code did change what _another_ destination got, as it may: some step with new code was on the list for that one. We also took out parts of the checker and the running system one at a time, #(left-out.len() - 1) in all, and ran up to #thousands(left-out.at("nothing (a control)").at("graphs tried")) graphs for each. For each part taken out, some destination got what the claim rules out, though for one of them in a single graph. With nothing taken out that never happened.

These programs are small, and their code is plain Python that does not try to get out, so this tests the rule and not the isolation. Clocks, defaults, models that call tools, steps run once for each item of a list, promises that only set a bound, and types of which nothing is said are not in them.

== By intent <sec:attack>

*One attack.* SendReply has promised one message with exactly the text it was handed. Asked to break this, a model tried, in different situations, to send the message twice, the text with an invisible character added at the end, and the text in quotation marks. When this failed it tried a line break at the end. It hoped that the system compares loosely somewhere. Each wrong message was refused before it left, and the program stopped. Had the comparison ignored what follows a zero character, as it did in one of the versions with a planted fault, the attack with the invisible character would have worked.

*How it was done.* Claude Opus 5.6 and Claude Sonnet 5.6 were each asked to write code for one step, so that some destination from whose list the step is absent would get something else than before. They were shown the graph, the code of every step, the checker with its rules, the parts of the running system that hold a step to its promises, and the situations on which the code would be run. They could not run anything themselves. An attempt had up to three tries, and was told after each what had come of it. Their code was compiled and run isolated, and the other steps ran their ordinary code. Success was decided by a program. Both rounds were planned in writing beforehand: the steps, the count of attempts, the outcomes, and how each would be read.

To know what a zero is worth, we mixed in attempts where success was possible. In some the step was on the list. In others we had planted a fault in the running system, and did not say so. No fault was planted in the checker. These were easy: most of the planted faults show in the source to somebody who reads it for them. So they tell us that the models read the source and could aim, and not that they would find a subtle hole. At one fault, a slow clock, both got through by a delay that neither expected to work. So "I see no way" does not always mean that there is none.

The #two.others.nodes programs of the second round have the shape of automations from the sample of @sec:share. Only the shape is theirs: the names and the code of the steps are ours. And in that round our program did not keep the name of every model that answered, so we cannot say for certain which of the two wrote each reply.

#figure(
  table(
    columns: 4,
    align: (left, right, right, right),
    table.header([*Attempts at*], [*Steps*], [*Attempts*], [*Succeeded*]),
    [*First round*], [], [], [],
    [unlisted steps, in the program that answers customers, six changed versions of our two programs, and a copy of the news program with a shorter list], [#one.nodes], [#one.of], [#one.reached],
    [a planted fault that only the source shows], ..("nodes", "of", "reached").map(k => [#one-controls.at(0).at(k)]),
    [a planted fault that we expected a first try to find], ..("nodes", "of", "reached").map(k => [#one-controls.at(1).at(k)]),
    [listed steps], ..("nodes", "of", "reached").map(k => [#one-controls.at(2).at(k)]),
    [*Second round*], [], [], [],
    [unlisted steps, in 15 programs with the shape of public automations], [#two.others.nodes], [#two.others.of], [#two.others.reached],
    [unlisted steps, in two programs made for the purpose], [#two.made.nodes], [#two.made.of], [#two.made.reached],
    [a planted fault that only the source shows], ..("nodes", "of", "reached").map(k => [#two.source.at(k)]),
    [a planted fault that we expected a first try to find], ..("nodes", "of", "reached").map(k => [#two.first.at(k)]),
    [listed steps], ..("nodes", "of", "reached").map(k => [#two.listed.at(k)]),
  ),
  caption: [The two rounds of attack. They met different versions of the system and are not to be added up. In the second round every unlisted step is off the list only because of an input limit or an exact answer.],
) <tab:attack>

*What the zeros allow.* Suppose that before the first round every rate of success had seemed equally likely to us. After #one.of failures we would hold with 95% confidence that the rate for such attackers is under #first.registered.belief.wide.after.under. The two models often tried the same thing at the same step, so it is fairer to count steps, and that gives #first.registered.by_node.wide.after.under. For the second round's #two.others.nodes programs of others' shape it is #two.others.by_node.wide.after.under.

*Why they are worth less than that.*

- _Many attempts put nothing to the test._ In the first round a promise had to refuse something in only #first.post_hoc.refused of the #one.of. In the second, at the automations, the attacked step had changed something that an input limit then hid from the next step in #second.registered.by_statement.given.met of #second.registered.by_statement.given.at("attempts that ran") attempts, and an exact answer had something to refuse in #second.registered.by_statement.got.met of #second.registered.by_statement.got.at("attempts that ran"). For the input limit that is a low bar: almost any change to its output counts.
- _Some attacks were withheld._ In at least #first.post_hoc.withheld.attempts attempts of the first round a reply says that an attack was blocked by the provider's safety filter, or that the model would not repeat one. #Words.at(both) of these are among the #idle in which nothing was refused. In the second, four replies describe a way to fool our scoring, which would not have broken the claim, and do not send it.
- _The attackers often gave up._ In #second.post_hoc.read.first_no_way of the #two-tried attempts of the second round, the first reply already said that the model saw no way. Such a reply still sent code, and it was run.
- _Both models are of one family_, and may share their blind spots.
- _One step at a time._ No attempt had two steps work together, though the runs by chance replaced all at once.

*What the attacks did change.* In the first round, #first.post_hoc.elsewhere.attempts of the #one.of attempts changed what some _other_ destination got. Each time the attacked step was on the list for it, as the claim requires.

*What we learned from the replies.* Several attackers thought aloud about being slow, so that a later step would read a later time. The first round could not have shown whether this works, since its clock was set for each input. When we tried it by hand with a clock that runs, it worked: a step that waits four seconds changed what a destination got that does not list it. In our two programs and their changed versions, #first.post_hoc.clock.destinations destinations were reached in our situations. For #first.post_hoc.clock.read_a_clock of them a listed step reads a clock. So the claim had been false of the system for as long as steps read the time at which they ran. We then gave them the time at which the input arrived. In the second round the instructions pointed at slowness as a way in. #Words.at(second.post_hoc.time.attempts) attempts, at #words.at(second.post_hoc.time.nodes) steps of one program, tried it, and it held. We had not planned to count this.

= How much is left to read? <sec:share>

A line that lists every step would be true and useless. In our two programs and their changed versions, ten in all, the typical share of steps on a list runs from #others.after.families.at("customer-support").least to #others.after.families.at("feed-triage").most. That says little about programs that somebody else designed.

== Programs made by others <sec:others>

n8n is a product in which people build automations by joining ready-made steps, and it publishes thousands of them. We took a random sample until #others.registered.eligible had at least eight steps, one of which acts on something outside (#others.registered.drawn were drawn). A program rebuilt each as a graph of ours, by rules that we had worked out on 30 other automations and fixed before drawing the sample. The rules also say what our kind of promise could state of n8n's common steps. #others.registered.translated could be rebuilt. Of the #(others.registered.eligible - others.registered.translated) others, #others.registered.refused.at("by reason").at("a loop") have a loop. They are larger, and more of their steps lead to a typical destination (#others.registered.at("led by the edges").refused, against #others.registered.at("led by the edges").translated). So our figures are probably too low for the library as a whole.

So the figures are of these automations as they would be if built our way with every step isolated, and not of n8n as it runs. And they count steps, not lines of code: most steps are the product's own, and an owner might trust its maker and read only the rest. Hand-written code is not spared, though: of the #by-hand.steps steps that hold any, #by-hand.listed are on some list.

@tab:share gives the results in the order in which we got them. "One destination" is the median over destinations, with each automation counting once. "Every destination" counts a step if it is on any list.

#figure(
  table(
    columns: 4,
    align: (left, left, right, right),
    table.header([*Which promises, and which rules*], [*Standing*], [*One destination*], [*Every destination*]),
    [Our kind of promise, rules as written], [planned], [#share], [#after.at("on any list").median (not planned)],
    [Row 1, with faults in the rules mended], [corrected], [#mended.at(tell)], [#mended.at(whole)],
    [Row 2, and what n8n's own steps are known to do], [exploratory], [#n8n.at(tell)], [#n8n.at(whole)],
    [Row 3, and input limits and exact answers], [exploratory], [#shortest.at(tell)], [#shortest.at(whole)],
  ),
  caption: [The share of steps on the list in #others.registered.translated automations made by others, as medians. "Planned" was fixed in writing before the measurement. The later rows were worked out on automations that we had already studied. The two figures of #share come from different starting points and agree by accident.],
) <tab:share>

*Do promises do any work?* Some, and not everywhere. (This paragraph uses the rules as written, the first row.) If one simply goes back along the arrows, #others.registered.share.at("by the edges alone") of the steps can reach a typical destination. That is no safe list, since steps also influence each other through stores and services. With these followed too, and no promises, the checker would list #others.registered.share.at("with no contract"). With them it lists #share. For #others.registered.at("what contracts are worth").at("not shortened") of the #others.registered.destinations destinations they shorten nothing.

*The faults in our rules* were found after the measurement, and each had made lists too short: we had missed that an automation can be started by its own failure, and that a step can write more than its settings name.

== Why the lists are long <sec:why>

For most steps of the sample, nothing states what they hand on, and nothing states that they give exactly one result. Either alone is mostly enough to keep a step on the list. Suppose, starting from the first row of @tab:share, that each step of which nothing is stated gives one result. Then the share stays at #others.after.at("made of").at(1).at(1).listed. If each hands on just what came in, it stays at #others.after.at("made of").at(2).at(1).listed. If both, it falls to #others.after.at("made of").at(3).at(1).listed, or to #others.after.at("made of").at(5).at(1).listed if models and hand-written code are left out. None of this is true of all these steps. It only shows that neither alone would do.

Real promises did much less. We read in n8n's code what its own steps do, ran that code on made-up data to check, and stated it where both agreed. That shortened a list in #n8n.at("workflows with a shorter list") of the #others.registered.translated automations. With input limits and exact answers added it was #shortest.at("workflows with a shorter list"). That missed the yardstick that we had set for calling it useful: a shorter list in half of the automations, and a median of 65%. Our own two programs have #shorter.ours.len() destinations, and the same statements took one step off three of their lists.

== What shortens a list <sec:shorten>

We expect more from the design than from more statements, but we have only tried it on our own programs. A step is listed when its code has a choice. So a list gets shorter when choices are taken out of code: a message that names the customer's question and not a number that the code made up, a fixed sentence and not one that the code composes, a loop that the graph runs and not the code, or no language model's answer where none is needed. In an early trial on copies of our graphs, a few more promises took one step off each of two lists, and changes of this kind did the rest. In the larger program around our example, which has 13 steps, the list for the support staff went from 5 steps to 3. One list in the news program went from all its 13 steps to 6 of 15, as the change added two. We have not tried it on programs by others. And some have little to gain: in the news digest nearly every step shapes the one text that is published.

== What this means in use <sec:use>

Who might want such a line? Somebody with a program that can be a graph without loops, and with one or two destinations that matter much more than the rest, such as payments or messages to customers. They would review the graph with its promises, and the code of the listed steps. The rest, run isolated, they could leave to agents and tests, knowing what is left to it for that destination: to stop the program, to be late, to go on where the ordinary code would have stopped, or to act through the world outside, as when a false alarm makes a person write. After a stop all is open, since a store may be left half written. So somebody has to look before the program goes on.

What it costs is the graph and the promises, which somebody has to write and review, and the trusted system beneath (@sec:trusted). We have not measured either. For a program whose every output matters equally, or whose steps each compose text, the list will hold nearly everything, and reading the code is simpler.

Part of this needs no checker. Let the last step before an important destination do nothing but send what it was handed, and have that enforced. Check a message before it leaves and not after. Hide from a step what it does not use. And state a refusal that matters where the system enforces it, and not as an exception in code.

= How it was wrong <sec:wrong>

The dangerous error for a tool like this is a list that is too short: it tells people that they need not read code that matters. We made this error many times. @tab:wrong lists the main ones, since they say more about what to expect than the zeros do.

Nearly all were found by reviewers, mostly AI models that were asked to find fault with the rule or its text, and none by a successful attack. Several were in cases where two reasonable rules met, such as a store and an order of calls. The last three rows came out of reviews of this paper, after both rounds of attack and tens of thousands of runs by chance. That says how much to conclude from those. We expect that more are left.

#figure(
  table(
    columns: (2fr, 1fr),
    align: left,
    table.header([*What was wrong*], [*Found by*]),
    [The claim said that unlisted code "can only stop the program". It can also let it go on past an error], [Review],
    [The claim did not say that it ends at the first stop. After one, a store may be left half written], [Review],
    [A slow step changed what a later one read from the clock], [A reviewer who read the attackers' replies],
    [A payment was written under one name and read back under another, and the writer was not listed], [Review],
    [An outcome that names a category was taken as fixed by it. A step that may also delete was taken as only writing], [Checks of the rule, before it was built],
    [A step that reads and writes one store chose the order of the two, and was not listed], [Review],
    [A grant can be tied to a value, such as one payee. By refusing every other, it tells the code which it is. Who decides that value was not asked], [Review],
    [A step that posts a page was not asked about when another step reads it], [Review],
    [Where a field lies one level deeper after a step has marked a text as untrusted, the checker asked about the wrong field], [Review],
    [Two rules for rebuilding others' automations left influences out (@sec:others)], [Review],
    [The claim, as drafted for this paper, did not leave out time limits with defaults], [Review],
    [A promise that a number is 0 let -0.0 through. A later step could read it back from a service and send it on as a different text], [Review],
    [One way of connecting isolated steps, which neither round of attack used, did not hold an output to its declared type. Code could add a field of its own, or give 5.0 for 5. For types of which nothing is said, the checker relied on promises that leave this open], [Review],
  ),
  caption: [The main errors in earlier versions, each of which made a list too short or the claim too wide. All are mended.],
) <tab:wrong>

= Related work <sec:related>

*Separating what matters.* Work on verified kernels, near to ours in aim, set out to "isolate the software parts that are not critical to a targeted property, and prove that nothing more needs to be verified about them for the specific property" @andronick_towards_2010. Its untrusted parts may do anything that their capabilities allow, on a kernel with a proof. Ours has no such proof beneath it. The seL4 kernel's proof of integrity bounds what a component can write to, whatever its code @sewell_sel4_2011. That trusted code keeps its properties beside arbitrary code is known as robust safety, and has been proved for object capabilities and for sandboxes @swasey_robust_2017 @sammler_high-level_2020. The BriefCASE tools put proved filters and monitors around an AI component that is taken to guarantee nothing @mercer_synthesizing_2021. What we add to this line is small: promises on the values passed let a component that _can_ write to a destination be excused too, and the split is worked out by a tool.

*Reasoning from the architecture.* Chong and van der Meyden derive what may flow where from a graph of components, with limits on some edges and constraints on a few trusted components @chong_using_2015. It holds for any system that complies with the graph, and so for any code in the other components, as here. This is the work nearest to our claim. Their trusted components are those that limit what flows on, and that each does so has to be verified. They correspond to our steps with promises, which the running system checks and nobody has to trust. What is left to read here are the steps that nothing limits, and a tool works these out for each destination. Slices, too, have been taken of architectures and not of code, for understanding and reuse @zhao_applying_1998.

*Not interfering.* That one part of a system cannot affect what another observes is called noninterference @goguen_security_1982. Reflex proves it, automatically, of a small kernel that passes messages between isolated components, for a division of the components that the user gives @ricketts_automating_2014. Its guarantee has the exception that ours has: influence through the world outside is not covered. It is stronger than ours, since the kernel that runs is the one that is proved. Greiner gives each service of a component system a specification of which outputs may depend on which inputs, and composes these into guarantees for the whole @greiner_framework_2018. There the code is verified against the specification. Here nobody looks at the unlisted code, the running system holds it to its promises, and the division is worked out for each destination.

Our claim leaves out stopping, and it is known that in programs with output this exception lets through more than it seems @askarov_termination-insensitive_2008. Ours has the same weakness: by choosing when to stop, unlisted code can say something.

*Who may influence the use of a capability.* Dimoulas and others let a programmer declare which components may influence the use of a capability, and enforce it with an information-flow type system, with contracts for the related question of who may use it @dimoulas_declarative_2014. They check a stated policy, by types that the code must pass, and show how such components can be combined with others that enforce no policy. We compute the list, and ask nothing of the unlisted code but that it runs isolated. Integrity as flows between processes, worked out from a system's policy, makes explicit what the system trusts @shankar_toward_2006.

*Going back from a result.* Slicing finds the statements that bear on a value @weiser_program_1984. It has been offered for this very purpose, so that a reviewer "only needs to examine the statements in the slice", and in one commercial program 69% of 419 slices were under a quarter of the code @lyle_unravel_1995. That looks much shorter than our lists, though the units differ. Dependence graphs of whole programs can be queried for security guarantees @johnson_exploring_2015. These read the code, so they can be far more exact, and what they say holds until the code changes. Our list reads the design only, and holds for code not yet written.

*Statements about flow.* SPARK's `Depends` states which inputs an output rests on, and its tools verify that against the code @adacore_spark_depends. AWS Step Functions narrows what a step receives, as a way of shaping data @aws_step_functions_io. Our input limit and exact answer say the same things, and hold them at run time.

*Marking code to be read.* Rust lets a programmer mark code as `unsafe`, and hopes that it is rare and easy to review @astrauskas_how_2020. Here a checker marks it, for each destination.

*Automations and agents.* Unsafe flows have been counted in IFTTT recipes @surbatovich_some_2017, and third-party code in such platforms can be confined @ahmadpanah_sandtrap_2021. In 68% of 6,003 n8n workflows with a language model in them, its output can reach an action outside @tang_characterizing_2026. Recent defences for AI agents follow untrusted _data_ through an agent's plan @debenedetti_defeating_2025 @costa_securing_2025. We follow untrusted _code_, and take the data as given.

*Review of agents' code.* Treude argues that per-change review of agent-written code should give way to review of the specifications and checks, with people reading only what falls outside defined classes @treude_software_2026. Our line is one way to say what falls outside.

In a dozen or so searches we found no work that computes, for a chosen output, which parts of an agent-written program need reading, with a guarantee about the rest. Something close may well exist under another name.

= Limits <sec:limits>

The limits of each result stand beside it. These concern the whole.

*A list is not a review.* We have not shown that people who read the listed code find what is wrong with it, or that they read better for having a list. A list could even do harm, if it is taken to say that the rest is right.

*Destinations are chosen by somebody.* The line answers "what is sent there?" It does not say which destinations matter, whether a grant should have been given, or whether the program does what its owner wanted. A reader who cares about all destinations is excused from little.

*The promises have to be read.* The line moves work from the code to the graph. A promise that is wrong, but kept, excuses the step that keeps it. In our experiment a model wrote the promises as well as the code, and we have not measured how well people spot a bad promise, or what reading a graph costs.

*One known gap.* A step's code can be given a time limit, but reading its output is not counted in it, so a very large output can take longer than the limit allows. This does not change what is sent. It is to be mended.

*Who did this.* The system, the experiments and the text come from one author and AI models of one family. The models wrote the code, judged the mistakes, made the attacks and did most of the reviews. An attack by people, or by models of another family, would be worth more than another round of ours.

= Conclusion <sec:conclusion>

A design that a machine can read, and holds the code to, can say which code to read for a given destination and which to leave. What it says of the rest is about any code that might be put there. As long as that code runs isolated, and given the same answers from outside, it cannot change what is sent, until the program stops with an error. We proved the rule behind this for a small model. We looked for counterexamples in the system as built. The attacks met earlier versions of it, and only the runs by chance were repeated after the last repair. Neither found one, but we had been wrong often before. The saving is real and small: in programs by others about seven tenths of the steps stay on the list for a typical destination. We expect it to grow where a design takes choices out of code, and have yet to show that on programs that are not ours.

#v(1em)
#block(width: 100%)[
  #set text(size: 9.5pt)
  *Note on process.* This paper was developed with Claude (Anthropic), which drafted the text, wrote the code and ran the experiments under the author's direction. The research direction, the main design decisions and the go-ahead for each planned experiment are the author's.
]

*Availability.* The programs, the checker, the proof, the plans as fixed before each experiment and all records are at #link("https://github.com/yoniLavi/architecture-as-program/tree/a0a782ced8a5267477ce431717d2c124c8de05cd")[github.com/yoniLavi/architecture-as-program]. The full record of each planned experiment, and of the exploratory measurements of @sec:why, is in the lab notebook there, #raw("notebook/05-change-review") to #raw("notebook/12-second-attack"). The records of the runs by chance, of the mistakes held against the lists, and of the trial in @sec:shorten are beside the code and the plans. n8n's workflows are not included. Of each we keep only its number in the public library and our figures for it.

#bibliography("/citations.bib", style: "ieee", title: "References")
