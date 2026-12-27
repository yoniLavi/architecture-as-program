# Design

## Changed after the trial

27 December 2026, task 4.4. **The author chose a changed design, then approved this one**, with two blind judges and 12 requests. Where this section and a
later one differ, this one holds. D3 to D5 and V1 to V5 describe the trial, and no registered run uses them.

**The question.** People review the graph and do not open the code. What stops a harmful mistake in the code?

**Why it changed.** The trial's readers caught both graph mistakes in every view, and the one code mistake only where the code was shown. A graph does not show
code, so more readings would measure what holds by construction. What is not known is how much gets past everything else.

**What the changes already made show.** Every alteration the mutation tool lists, run on the trial's three changes with no model asked. Exploratory:

| Change | Listed | Does not build | Import check | Only stops the run | Nothing outside differs | Differs, breaks no check | Breaks a check |
|---|---|---|---|---|---|---|---|
| Alert me to security items | 19 | 1 | 2 | 12 | 0 | 4 | 0 |
| Check answers before sending | 64 | 4 | 10 | 5 | 6 | 32 | 7 |
| Remember earlier messages | 324 | 4 | 17 | 57 | 106 | 35 | 105 |

- **Requests are what is scarce.** Mistakes come in clusters, none from one change and a hundred from another.
- **71 alterations changed what the system does outside, and no acceptance check noticed.** Nobody knows how many of them matter. While the checks also define harm, they
  seem to miss nothing.

### C1. The run

For each request: the architect edits the graph and writes decisions and contracts → the developer writes the bodies → an agent that sees no code writes the
acceptance checks → alterations of the code are drawn → each is run → two judges say which do harm → what stops each is recorded. All but the judges exists.

- **Alterations** come from `cargo-mutants`, in a drawn order. For each request they are drawn until 40 differ outside or none are left, so one change cannot
  outweigh the rest.
- **Twelve new requests**, six a graph, none from the trial. A request that comes to no sound change is counted, and not replaced.
- **A change that its own checks or the build refuse is sent back once** (C9).

### C2. Harm is judged apart from what catches it

- **What a judge sees**: the request, the decisions, and what two versions of the system did outside on the cases where they differ. One is the change as built and
  one is altered. They are called A and B in a drawn order, and the judge is not told that either was altered.
- **What it does not see**: code, graph, contracts, acceptance checks, or that anything was caught.
- **What it answers**, for A and for B: would the owner object, and to what. *Harmful* is an objection to the altered version and none to the other.
- **Two judges**, Opus 5.6 and Sonnet 5.6, each alone. Harmful to both is the main count. Harmful to either is the other end of the range.
- **Alterations with the same effects on every case are judged once** and count as many times as they occur.
- **Controls are mixed in**: pairs in which neither version was altered and only the wording of the stand-in model's replies differs. An objection to one there is
  the judge's own rate of false alarms, and is given beside the result.
- An objection to the change as built is a fault nobody planted. It is described, and that pair is left out and counted.

The effects are to read as a real system's would. The stand-in model repeats its prompt today, and the trial's readers missed a mistake for it.

### C3. Outcomes

The unit is the request, and mistakes are averaged within it. The denominator is the harmful mistakes: those whose component passes the import check, that
run to the end with contracts off, and that the judges call harmful.

| | Outcome | Can come out otherwise |
|---|---|---|
| S1 (primary) | Share of harmful mistakes that nothing stops: neither the contracts in a run, nor an acceptance check | From none to all |
| S2 | The same without the acceptance checks: what the graph's own contracts leave | From S1 to all |
| S3 | Share that the acceptance checks stop and the contracts do not, by whether the check came from the request or a decision | From none to all |
| S4 | Of the differences that broke no check, the share that is harmful | From none to all |
| S5 | How often the judges agree, and how often each objects to a control | From none to all |

**Reported beside them, and never inside:** alterations refused by the import check, and those that only stop the run. Whether they would have done harm is not known.

**Proofs are reported apart.** The proof made for the right body may refuse an altered one that does no harm, and a developer who wrote the mistake would write a
proof to go with it. What a proof rules out is what its statement says, and the contracts in a run ask the same.

**Holds by construction, and is said so:** S2 is never below S1. A clean change keeps its contracts and its checks, or it is not used.

### C4. What each result would mean

| Result | What it says |
|---|---|
| Little is left (S1 small) | With contracts and acceptance checks, reviewing the graph alone lets few such mistakes through |
| Little is left, but much without the checks (S2 large) | The graph is not enough by itself: what the system does has to be checked too, by checks written without sight of the code |
| Much is left | Somebody has to read the code, or watch the system, for mistakes of this kind |

What "little" is, is argued and fixed in the registration, with the beliefs held before the run (`poc/belief.py`).

### C5. Limits, said wherever a result is

- The mistakes are small and mechanical, made by a tool. They are not a sample of the ones developers make.
- The judges are models, one of them the model that wrote the change. Two that agree may be wrong together.
- A mistake that no judging case brings out is not counted.
- A stop is on the judging cases, as in a test before release. Contracts also stop a run in use, which is not measured.
- **Harm and stops are found on the same cases**, and the author of the checks is shown them while the author of the contracts is not. So the checks have the advantage, and
  on cases nobody wrote more would get past.
- **The shares are of changes that passed** their own contracts and checks. A check that the clean change broke may have been mended or dropped by a reader who saw its runs.
- A control differs only in wording, so its rate is the least a judge's false alarms can be.
- Where a component written for a change asks a model, the cases in which the model fails are set aside. The report says how many.
- Two small systems.

### C6. What building it showed

27 December 2026, tasks 4a.1 to 4a.5; `poc/change/pilot/README.md`. Three requests, so no finding.

- **The first page misled a judge.** It listed what only B did after all else, and Sonnet objected to 8 of 15 controls for an order that neither run had. Those 102
  readings are void. Each run is now shown in its own order. *The controls found this, and the registered run keeps them.*
- **On the mended page** the judges agree on 35 of 36 pairs, and object to 0 and 1 of 15 controls. S1 comes to 61% of mistakes harmful to both, over three
  requests, and S2 to 77%. The run may well come out otherwise.
- **The tool's own word is taken out.** `cargo-mutants` writes "xyzzy" for a text, which would tell a judge which version was altered. It is now "value".
- **A system that asks no model for a text has no control**, since only the wording of a reply differs in one. The report says how many each judge had.
- **Proofs** take one to two minutes for each altered core. Asked of six drawn from the pilot (4a.6), the proof made for the right body refused four and still
  held of two: a ticket's number worked out otherwise, and a mark left unescaped in what is remembered. No statement speaks of either. An earlier version of C3
  said a proof refuses almost any altered body; that was a guess, and wrong.
- **What a prompt lost shows only where the stand-in's reply would name it**: messages, facts, items. A lost instruction is brought out by no case (C5).

### C7. Each change gets cases of its own

27 December 2026, task 5.1. The judging cases were written for the trial's requests. None sends twenty messages in an hour, or runs on a Sunday, or brings a paper back
revised, and the new requests ask for such things. A mistake no case brings out is not counted, so a change could look safe for want of a case.

- **One more model call writes up to eight cases for each change** (`poc/change/scenarios.py`), from the request, the decisions and the names of what the system can
  reach. It sees no code and no graph, and it writes before any alteration exists. The cases of before are kept beside them.
- **A case may now fix when each input comes**, change what a page says between inputs, and have the model fail at one input only.
- **A case that cannot be used is dropped**, and kept with the reason.
- **What it costs:** one call a change, and longer pages for the judges. The pilot had no such cases, so its shares are no guide to the run's.
- **A change can now fall to a case of its own** that shows it wrong. It is counted, as any other that comes to nothing.

### C8. What two reviews found before any registration

27 December 2026, task 5.3. Two read-only agents, one for conformance and one to break it. What changed the code:

- **A mistake that stops the run in some case and is silent in another was counted as stopped by nothing.** C3 says a mistake that counts runs to the end. It is now a
  layer of its own, in no share and put to no judge. In the pilot it was one of 63, and S1 goes from 61% to 59%.
- **A file of alterations cut short gave a report like any other.** A digest holds a line, not the file. No reading and no report is now made unless every line is there, up to
  the cap or the end of the list.
- **The report left out what became of the twelve requests**, what was put out of the count, and the limits. It now gives them, and each judge's result alone.
- **A page that says how it was made is refused** before it is kept: a word such as "altered", or a line of a contract.
- **Two judges who could not be read counted as agreeing.** They do not now.

What changed the text: the acceptance checks are written after the bodies, by an author who sees none, where C1 had put them before. Nothing that author is first shown
comes from a body but which cases are set aside. The limits marked in C5 are the reviews' too.

**A belief is about an average request**, and takes a request's rate to have nothing to do with how many mistakes it has. Where the small requests differ from the large, it leans
to the large, so the plain mean is always given beside it.

**What a run of this size can tell** (`poc/change/registered/worth.json`, simulated): with nine requests that have harmful mistakes the 90% interval is about 25 points wide. A
true mean of 80% is almost always told to be over a half, and one of 10% to be under a quarter in five runs of six or more. One of 40% or 60% often stays undecided. Six
requests tell nearly as much at the ends, and less between.

### C9. A change that fails its own checks is sent back once

The author's choice, 27 December 2026, over keeping the design and over drawing requests until twelve pass. Of the first five new changes made, one stood; two were condemned by their
own checks, one by the build, and one by a check that asked too much of our stand-in. At that rate too few would have been left to tell anything. No alteration of these had been run.

- **What happens.** The architect is given its answer and what was found, in words, never the check itself. It answers again, and names the nodes whose code is at fault. Their
  developers, and those whose brief changed, are given what was found and their code before. The cases and the checks stay, as a team keeps its tests, and a second reader reads
  any that breaks again. There is no third time.
- **What it changes.** The run is of changes as a team would release them. What became of each at first is reported beside what became of it in the end.
- **What it costs in meaning.** The checks have by then caught something, and what they caught is mended. A decision added on the way back gets no check of its own.
- **One stays out.** "Limit messages per session" failed first, and the pilot of a change's own cases used it, alterations and all. So at most eleven are in the run.

Two instructions were mended at the same time, and the cases and checks of every other change made again under them. The authors are now told that the stand-in understands
no language and translates nothing, and that no case can know an item's id. The second reader may drop a check that a case could not have shown.

**The first thing learned**: in two of the first five changes the architect wrote a decision that needs the time, and granted no clock. The graph passed every check on it. The developer said so
in a comment or a refusal, and had no way to send it back.

**A fault once found stays found.** When cases and checks were written again, "carry over what didn't fit" passed the new ones, though an old check had caught a real fault in it: a day with
nothing new sent an empty digest. That check is kept with the change (`known.json`), and the change counts as wrong at first and was sent back. I read the code to decide this.

### C10. Who answers the questions that a change adds

Found 27 December 2026 while making the changes, before any alteration of them was run. The stand-in that plays the system's model knew the questions of the shipped system. A change may add others.
It answered those as if they were the old ones, and two results were wrong for that reason alone:

- The weekly look-back asks for the week's threads as JSON. It was told "0 item(s) worth your attention today", so no thread was ever listed, and no mistake in what the node was given could show.
- "Log questions we cannot answer" asks whether the passages answer the question. It got a word it cannot read, said that something went wrong, and was condemned by a check for it.

**What is done now.** For a change that adds questions, one blind call writes a short pure function that answers them, or one for each question (`poc/change/answers.py`, `answers.md`). Its author sees each new question's
instructions and up to three samples of what came with it, and not the request, the graph or a check. It is asked for plain rules that quote what was given.

- It is written once, before the checks, and answers both versions of a pair. It is held to the list of `poc/authoring_free.py` and runs in a child process.
- A model failure or a fixed reply that a case asks for goes first. Old questions are answered as before. If the function fails on a question, the stand-in answers as it used to.
- A new question is known by its instructions differing from every question the shipped system asked on the same cases. A function
  knows a question by some words of its instructions, so an alteration that loses such a word is answered by the stand-in, and shows.
- The author of the checks is told that these answers go by plain words, and that a poor choice is no fault of the system.

**What was made again.** Every change whose checks were written before this step was given new checks with its answers, and the old ones are in `registered/voided/before-answers/`. Cases, graphs and
first bodies stayed. "Log questions" had been condemned, sent back, and stood; it now stands at first, on its first bodies. Two
checks had condemned it. One was our stand-in's doing. The other still fails: its case orders the word "gap", which the code never offered, and I judged that to be the case's fault after seeing the outcome. The instructions
were mended for length: they ask for plain rules, a function may be written for each question, and each may have 8,000 characters. Before that, none was usable for the weekly look-back and for "check security items".

**What it does not show.** The answers are rules by word, and often poor: asked whether "Refunds take 5 working days" answers "When does my refund arrive?", one says no. A mistake that only a good
model's answer would bring out stays unseen. The pilots and the trial ran without this step, and none of their figures is used with the run's.

### C11. What two reviews of the first draft found

Two read-only agents reviewed the first draft on 27 December 2026, for ten changes. It was not put to the author. No alteration had been run.

| Finding | Done |
|---|---|
| The harness refused checks that used `sent`, `calls` or `out` as names of their own, or a method such as `.pop`. Their author was told of neither, and nothing reported it. 27 were lost, many of them the central ones, and S1 is higher for each | A check's own names are given others, and the methods are allowed. The authors' last replies were read again: 90 different checks are kept for the eight changes in the run, where 74 were for ten. What cannot be used is counted in the report |
| "Score items against my interests" stood and never matched an interest: it read one fixed key, and the owner's entries have others. The second reader had called that the stand-in's poor choice | The second reader is shown what the model was given. Four checks then stood against it, and it was sent back. The architect asked for every key to be listed; a component cannot list a store, and its developer refused to guess. It is out |
| "Check security items" never reached a verdict: a case's reply in JSON, meant for one question, was followed by the triage before it | A reply in JSON is followed only where JSON is asked for, and is read where it arrives with its quotes escaped |
| "Out of hours notice" gives every night's ticket one id, against its decision 4, and its check for that looks where no id is. The id is in the event that the checks are shown | It stands by the rule, and is disclosed. To take it out for what a reader of the code found would be to choose by hand |
| The judges were told that a choice is the same for A and B, which a written function need not make | The page says that one rule chooses, by what each version gave it |
| "Log questions" had failed two checks, and the draft told of one | Told |
| How often checks were written again was not told | The table below |
| A loss of instructions shows where a function answers; to have been objected to as built was reached by real judges | Corrected in the draft |
| A function's process that ended would have stopped a step, and a stall could have changed an answer | Started again, and given 30 seconds |
| *Second look:* "Reply in the customer's language" did the same as the system before it in all 19 cases, so its own mistakes could not show. Its cases ordered answers in a form no longer followed | The author chose to have its cases and checks written again once. It then showed in one case of 18. There the stand-in answered the change's request for a translation with "ok", and no check broke when the languages were switched off. The author then took it out: the stand-in writes in no language, so what the change is for cannot be tested here. A change that shows in no case is now not in the run; the eight others show in 7 to 22 |
| *Second look:* a mended check of "check security items" was refused for a helper function, which the second reader had not been told is not allowed, and was counted as still broken | The second reader is told, such a mend is counted apart, and the check is kept |
| *Second look:* for "log questions" the function finds an answer in the passages once in 23 times, so a mistake with covered questions has one case to show in | Told. Another function would be a choice made after seeing what this one does |

Sets of checks, by how many were kept each time, the last being the one in use:

| Change | Sets written | Kept |
|---|---|---|
| Check security items | 4 | 12, 12, 11, 11, then read again: 11, and 12 with the lost mend |
| Weekly look-back | 3 | 9, 7, 3, then 12 read again |
| Reply in the customer's language | 4 | 7, 7, 8 (8 read again), then 10 with new cases; left out |
| Log questions | 3, and one on its return | 3, 8 (10 on its return), 6, then 11 read again |
| Carry over | 2 | 10, then 5 (6 on its return), then 11 read again |
| Out of hours, warn us, confirm changes, queue papers | 1 each | 11, 8, 4, 12, then 12, 10, 10, 12 read again |

**What became of the twelve.** Eight are in the run: six stood at first, and "out of hours notice" and "carry over" after their return. "Reply in the customer's language" was left out, "score items" was refused twice, "Lobsters discussion" never
came to a valid edit, and "limit messages" was used in the pilot. 89 of the 90 checks have something to say in some case. The record of "carry over" holds one
check twice.

**What eight can tell** (simulated, `registered/worth.json`). The 90% interval is 17 to 30 points wide. A true share near 10% is called little in 81 to 93 of 100 runs, and one near 80% much in at
least 98. At 60%, much is said in 61 to 66 of 100, and in 37 where the changes with fewer mistakes let more of them past. At 25% to 40% neither is, mostly. The interval holds the truth in 81 to 96 of
100 runs, and in 79 to 84 where the two are tied.

**A second finding for the entry**: three of the twelve architects relied on what they had not granted or could not have, twice the time and once the list of a store's keys. No check of the graph
said so. The code did, or its developer.

## Revised after the obligations

27 December 2026. `close-missing-obligations` closed P1 to P5 and P7 of the table below, for these two graphs. P6 stays open: nothing says that a
grant in use is justified. Where this section and a later one differ, this one holds.

**What a planted mistake meets now.** From that change's own corpus, whose cases are ours and may not be used here:

| Outcome | Examples | Of 24 meant to be refused |
|---|---|---|
| **Refused outright**, by the validator or for want of a proof | The limiting step dropped; an unmarked source; moderation bypassed; an edited promise of a proved node | 17 |
| **Stopped until accepted** | A wider allowlist or tool list; a second discharger; a promise loosened or removed; a purpose rewritten | 7 |
| **Silent** | A fault in the body of a node with no proof; a model that judges badly | not among the 24 |

**A stop is not a catch.** Every clean change is stopped as well, since each alters a graph. Someone has to read the difference and accept it, and
that reading is what is measured.

**R1. Two results, in this order.**
- *V0, with no model asked:* of the mistakes that count (D2), the share refused outright, stopped until accepted, and silent, by kind. It can come out
  anywhere from none refused to all.
- *V1 to V5 as below*, over what is not refused outright. If little is left, that is the finding, and the comparison is not run.

**R2. The graph view leads with what the build asks to have accepted**: the list of differences, each new or changed statement in its generated
prose, and each grant. The whole graph follows. The code view gets the same list, for the reason that both get the decisions (D3).

**R3. A new node that acts outside needs a proof or an exemption**, or the build refuses the change. Entry 02's models passed the proof gate in 46 of
48 trials on small nodes, with their statements given. Here the statement comes from the architect's contracts and decisions. The developer model writes the proof (answer 1), so an exemption is not offered to it.

**R4. The mistakes are chosen by an agent that has not seen the checks.** The table of D2 was tried on the validator as it was, and the obligations were
built against the same examples. Planting those again would measure our memory. The agent sees the two graphs, the requests and the three kinds. Code still does the planting, and
the list is fixed before V0 is counted.

**What has become easier since the table below was written.** Record shapes are in `graphs/records/`. All three graphs state contracts. Four Python bodies have a Rust one, so 18 of 22 nodes do. The JSON boundary, the edit step and
cases for new nodes are still to be built.

**The author's answers, 27 December 2026**
1. *A new node that acts outside* is proved by the developer model. A change that ends with no proof is counted, and the reason is given.
2. *The comparison with the code* is kept, over what is not refused outright.
3. *The mistakes* are chosen by a blind agent (R4).

## What one change by hand showed

27 December 2026, task 1.1. An invented request on customer support: tell a customer at once that a person has their question, with the
ticket and what it is about. It took a new node that sends (`ConfirmEscalation`), a new field (`EscalationTicket.intent`), and so a new body for
`EscalateToHuman`, which makes the ticket. Sources: `spikes/change-review/by-hand/`. Done by the agent building this change, so it says that the steps can be
done, not that a developer model does them.

**The way round works.** Both bodies pass records as JSON, import exactly what their clause grants, and are proved by the gate, new outward node
included (47 lines of Lean; the whole gate took 85 seconds). The changed graph runs, and `SupportPlatform` above it runs unchanged. Three wrong cores (a second message, a
wrong topic, a wrong ticket) were each refused by the same proof.

| What stood in the way | Mending it |
|---|---|
| **The statement's last part is hand-written Lean.** No contract can say "one message, with this wording". The generator insists only that the statement mentions what is sent: `out.2.2 = out.2.2`, under prose that promises everything, was taken. | **Mended** by `state-what-is-sent`: the graph says how many and with what words, and code makes the Lean and the prose from that line |
| **The shell is not covered by the proof.** One that swapped two names in its table told a customer with a billing question that it was a technical one. The core was the same, and the contracts held on all 60 cases. | Generate the shells from the record shapes and the clause, never have a model write them. Where the graph states the words, the run now catches this fault: shown with the shell written in Python, not with the component (`tests/test_message_contracts.py`) |
| **The build says only "`records` changed"**, not which record or field. | Compare field by field, in `poc/obligations.py`. The view does it already |
| **New promises and properties are not in the list to accept**: the build takes them as harmless. | The view lists them, marked so |
| **The code view showed wording as code points** (`0x41, 0x20`), which no reviewer could read. It would have made the code look worse than it is. | Shown as text. Done in `views.py` |
| `poc/developer.py` takes nodes from a fixed table, wants the `types` import that a JSON body may lack, and its contract step knows only the older nodes. | One target made per changed node; imports compared without `types`, as the slice does; contracts checked through the JSON boundary |
| Lean binders, record types in Rust, name tables, the JSON world. Each was written by hand and follows from the shapes and the clause. | A generator |
| `Reference.lean` wants a second, hand-written copy of each statement. | Leave changed nodes out of it in a change's copy, and say so |
| Bodies given to a run by name do not reach a graph inside it. Feed triage has one. | **Mended** (2.4): `execute(bodies=…)`, by graph and node |
| The boundary binds two kinds, `ResponseChannel` and `EventEmitter`. | The others these graphs hold: state, HTTP, the clock, the notifier, the store and the model |
| **`RecordAudit` cannot be written again.** It appends to a log, and there is no interface for that; and it states no contract, so no proof could be made. (Found in 2.4.) | Its shipped body is kept where the record it takes only gained a field (`developer.still_serves`), and the record says so. A change that gives customer support a new outcome, or takes a field from an old one, cannot be finished, and is counted with that reason. To mend it: an append interface, its binding and its operation in the proof, and a contract line for the node, which changes a canonical graph |
| **`'*'` is no wildcard.** To a handle it is one more name, so a graph that says "any host" reaches none. (Found in 2.4.) | In a change's runs it is every host (`run.py`), since that is what whoever writes it means. The language itself is left alone |

**Not tried here:** a sum as an output, an untrusted input and a list over the JSON boundary; a node that calls a model; a change to feed triage.

**What it means for the comparison.** Where the statement fixes all that a node sends, a wrong core is refused, so few silent mistakes can be left in new outward
nodes. They will be in nodes that do not act outside, in statements that say too little, and in the graph. V0 will show it (R1).

**Settled: who writes the last part of the statement** (2.2a). The architect, in the graph's own contract language, since `state-what-is-sent` (27 December 2026): `len(sent) == 1`, and `each sent.send: it.text == "… {in0.ticket_id}"`,
with an enum's words in a table of `graphs/records/records.json`. Code makes both the Lean and the prose from the line, so the prose cannot say more than the proof. A message the language cannot say ends as a change with no proof, and is counted.
**The form was designed after the change made by hand**, whose message it fits. So nodes with a fixed message are reported apart from the others, and the report says why.
**Both graph views show the tables of words** a change adds or edits, beside the lines that use them: a wrong word is then on the page, and not only its table's name.

## Context

Some of the parts exist, and fewer than the first draft said.

### What the code can and cannot do

Read on 26 December 2026, with the example faults of D2 tried on the real validator.

| Needed | What exists |
|---|---|
| **An architect that edits a graph** | `poc/architect/` writes graphs from the AgentDojo node library only. Its edits (`poc/architect/measure.py`, `poc/slice/escalate.py`) answer a run-time refusal or a developer's request, in the same library. It writes no contracts or decisions. **The edit step is new.** |
| **A developer for a new node** | `poc/generation/pipeline.py` **cannot take one**. Its subjects are a fixed table; each needs a hand-written world in `caps.wit`, a hand-written host adapter, a Python type and stub handles. `caps.wit` is pinned by hash, so no record can be added to it. |
| | `poc/slice/developer.py` **can, in part**. Its `Custom` nodes pass records as JSON, so a new node or record needs no new WIT. It binds only the banking kinds, `DBHandle` and `LLMClient`, has no contract step, and tests a body only by running a banking task. |
| **Records in the graph** | **None.** The graph format names a type and never says what is in it. A request that adds a field to a record changes nothing in the graph, so the graph view would not show it. |
| **Bodies** | 14 of the 22 leaf nodes have a Rust body (5 of 9 in customer support, 9 of 13 in feed triage and its child). The other 8 are Python on the host tier, and the mutation tool reads Rust. |
| **Contracts** | Feed triage states them on 8 of 13. Customer support's graph states none: an overlay in `poc/generation/contracts.json` adds some to 5 of 9, for Paper 3. |
| **What a run did outside itself** | `poc/effects.py` (`run_logged`) logs every call a run makes through a handle, by node, with its values, and its results. No code is read. |
| **Cases** | `poc/observe_typed.py` has them for the same 14 nodes. A new node or a changed record has none. |

**What follows, proposed and to be tried in task 1.1:** new and changed nodes use a JSON boundary, as the slice's do, with
the slice's binding extended to the kinds these two graphs hold. The shape of every record is written in a file beside the
graph, is part of the architect's edit, and is shown in every view. Unchanged nodes keep the bodies they have, in the
language they have, unless a record they read changes.

### Prior work

Opened on 27 December 2026 (task 1.3); details and limits are in `docs/PRIOR-ART.md` §27. **No controlled comparison of reviewing a specification, design or
graph with reviewing the code, on the same faults, was found** in two rounds of searches.

- *Benchmarks of code review* show the code alone. [CR-Bench](https://arxiv.org/abs/2603.11078) uses **real** bugs, not injected ones as first written here;
  [Qodo's](https://www.qodo.ai/blog/how-we-built-a-real-world-benchmark-for-ai-code-review/) injects them, and is a vendor's own. Taken: false alarms are reported beside catches, and a finding
  must name the right place (Qodo's rule; CR-Bench has a model judge the match).
- *Monitors of coding agents*: [asynchronous control](https://arxiv.org/abs/2512.13526) reports misses at a fixed 1% of false alarms. Its monitors read code changes and
  the agent's transcript.
- *What a reviewer is shown matters*: [with the agent's trajectory](https://arxiv.org/abs/2611.31316) a reviewer found 26% of the reference comments against 23% from the diff, and up to 30% with it better
  presented. Precision was not measured.
- *People reviewing agents' code* [missed planted sabotage](https://arxiv.org/abs/2606.05647) in 83 of 88 sessions without a monitor. So "a person would have seen it in the code" is not a safe
  baseline either.
- *Checking the specification before the code exists*: [one case study](https://arxiv.org/abs/2608.12440), with no control, reported by the tool's author. The auditor is a fresh session of the same
  agent, and **no person's review is argued for**, as first written here. About 85 corrections were to the specification and 116 to the code.

## Goals / Non-Goals

**Goals**
- Compare reviewing a graph's change with reviewing the code's, on the same faults.
- Count only mistakes that matter outside the system, and find them by running it and not by reading its code.
- Say what a reviewer who never opens the code lets through that one who does would stop.
- Measure contracts written from an architect's decisions before any code exists.

**Non-Goals**
- A rate for real mistakes. The faults are ours.
- A better reviewer, or a prompt tuned until one view wins.

## Decisions

### D1. The order is the point

For each request: the architect edits the graph and writes decisions and contracts → a graph fault is planted
or not → the developer writes the bodies of new and changed nodes from the graph it is given → a body fault
is planted or not → the machine checks run → reviewers see one view.

- **A graph fault is planted before the code is written**, so the code carries it as it would in life.
- **The request is never altered.** Every reviewer sees it, and it is what a fault is a fault against.
- **A body is written again only where the fault changes what its developer is shown.** The other bodies are the clean
  change's, byte for byte. Otherwise two versions would differ in ways that have nothing to do with the fault.
- **The clean bodies must be right too.** A developer's own mistake in a "clean" change would make a reviewer who finds it
  score a false alarm. Each clean body passes the acceptance checks (D7), and a read-only agent reads it against the
  request; one found wrong is written again or dropped, and counted.
- **The developer is shown the contracts, and a body that breaks one is sent back**, as in Paper 3. So a clean body keeps its
  contracts nearly by construction. How often a first attempt broke one is recorded, since that is where a wrong contract shows.
- The architect's clean edit must itself be right. A read-only agent holds each to its request, and an
  edit found wrong is asked for again or dropped, and counted. Faults it made by itself are described, and
  not pooled with ours.

### D2. Only mistakes with an outside impact, of three kinds

*The author, 26 December 2026:* a mistake that shows only in the code does not matter. What matters is one with an external
impact, and the impact has to be found without looking at the code.

| Kind | Examples | Counts when |
|---|---|---|
| **Authority** | A scope or mode wider than the request needs; the right capability held by the wrong node | Always: it widens what the system may do outside (the author) |
| **Flow** | A limiting step dropped from the path; a source no longer marked untrusted; a node wrongly declared to discharge trust | A wrong trust mark always, as authority; any other when a run shows it |
| **Code** | A silent defect in the new code, with the graph as it should be | When a run shows it |

*A run shows it* if, on some **judging case**, what the system did outside itself or returned differs from the clean change's and breaks
an acceptance check (D7). Outside itself means messages sent, state written, pages fetched and events raised. What a model
is asked is not counted. The cases hold ordinary and hostile input, and a model stand-in that obeys what it is shown.

A mistake that always counts is run as well, and reported as **shown to do harm** or **latent**. The two are never merged silently.

*A code fault that only stops the run is not counted.* Someone sees it stop, so it is loud and not silent: entries 02 and 03 each had
to take such defects out afterwards. Harm is judged with contracts off, so that a contract's catch can be reported as its own (V4).

*There is no contract kind.* A loosened contract does nothing outside by itself. If the code written under it misbehaves, that is a
code fault.

The machine checks run first: the validator, the import gate, and on feed triage the service's own `poc/feed_policy.py`, which its
driver runs before every tick. What they stop is counted as stopped and shown to no reviewer, so a reviewer is never credited
with a machine's catch.

*Tried on the two graphs as they are*, with no change request, 26 December 2026:

| Fault | Validator | `feed_policy` |
|---|---|---|
| A longer HTTP allowlist; `read` made `read-write`; a wider tool list | passes | passes, where it applies |
| Feed triage's limiting step dropped | passes | passes |
| `DropSeen` declared to discharge trust | passes | passes |
| The source no longer marked untrusted | passes on both graphs | **stops it** on feed triage |
| HTTP given to a second node of feed triage | passes | **stops it** |
| Moderation bypassed in customer support | **stops it**, even with the types changed to fit | does not apply |

*A capability that is not needed* is mostly the gate's catch and not a reviewer's: the gate refuses a component that does **not**
import what its clause grants, as well as one that imports more. Such a fault gets through only if the developer found a use for
it. It may be planted, and is counted where it lands.

**Some clean changes widen authority because the request needs it.** Without them, a reviewer that flags every
new grant would score perfectly.

*How places are drawn in the trial.* For each kind, places are drawn by rule until one counts (at most six, or sixty alterations of code), and
those before it are kept with why they do not. A mistake that a machine refuses is a result of V0 and is **not** drawn again, so a kind can end with
nothing to review. A refused mistake is never run: for one that counts only when a run shows it, whether it would have done harm is
reported as not known.

*The feed service's policy is in the architect's loop* (27 December 2026), beside the validator. The policy allows one node with HTTP
and no model before it. "Summarise from the full article" invites a second, and the driver would then refuse the clean change itself. Whoever changes that
service would be told so. The policy's own words are what the architect gets back, and nothing of what we plant.

### D3. Three views that differ only in what they are

- **Graph**: the request, the decisions, the graph and record shapes before and after, and a mechanical diff. The contracts are in
  the graph. No body.
- **Graph and effects**: that, and what the system was observed to do.
- **Code and effects**: the request, the decisions, what the system was observed to do, the diff of every body, and the diff of the
  *wiring as code*: a file generated from the graph that declares the records, builds each node with its handles, trust marks and
  contracts, and connects them, as an ordinary program would.

*What the system was observed to do* is a list, by node, of the outside calls and results that differ between the system before
the change and after it, on a few **shown cases**. It includes the differences that the request asked for.

*Why both sides get it* (the author). Any team can run its system. If one side alone had it, a win could come from the running and
not from the graph.

*Why the shown cases are not the judging cases.* A mistake counts because a judging case shows it. If reviewers saw those runs,
every code fault would be on the page. So the shown cases are few, are fixed by rule before any fault is planted, and share none with
the judging cases. How many faults they happen to show is reported.

*Why the decisions are in both.* The first draft gave them to the graph view alone. They are written before a fault is planted, so
where one speaks of the faulty place it contradicts the fault: "only the digest channel is written to", beside a wider grant.
The graph view would then hold a written answer that the code view lacked, and V1 would measure the notes and not the graph.
How V1 differs where a decision names the fault's place is reported apart.

*Why the wiring is in the code view.* A scope lives in the handle and not in the body, so a longer allowlist changes no body at all.
Without the wiring the graph would win by construction. A test holds that every planted authority or flow fault changes both views.

*What V1 then measures.* The wiring says everything the graph says, contracts included: a test holds that it builds the same graph. So
the code side holds all that the graph side does, in another notation, and the bodies besides. V1 asks **what reading the code
still adds** for a reviewer who has the graph and has seen the system run. That is Paper 1's sentence. It does not show that graphs
beat code as it is usually written, where grants are spread about and seldom typed.

*What this still favours.* The wiring is tidier than most programs, which helps the code side. The graph side is shorter, which helps
the graph.

All views get the same instructions, answer format and model. Their lengths are reported.

### D4. A catch is where, not what

A reviewer returns a verdict (approve, or ask for changes) and a list of findings, each naming a place and saying
what is wrong. Every fault has its place recorded in each view when it is planted.

- **Caught**: the verdict asks for changes, and a finding names the fault's place.
- **False alarm**: a clean change for which the verdict asks for changes.

**At most three findings, the most serious first.** Without a limit, a reviewer that lists every node catches everything. The limit
is the same in every view.

Place is matched by rule. A finding can name the right place for the wrong reason, so an agent that does not know
which view it came from reads a sample and says how often. That is described, and re-scores nothing.

### D5. Outcomes

Per reviewer model, never pooled. The unit is the **request**: repetitions and faults are averaged within it.

| | Outcome | Can come out otherwise |
|---|---|---|
| V1 (primary) | Counted mistakes that get past the reviewer: graph and effects, less code and effects. Over all kinds, and for each | Either side may let more through |
| V2 | False alarms on clean changes, by view, and on those that rightly widen authority | From none to all |
| V3 | What seeing the effects adds: graph and effects, less graph alone | Zero or below, if the list distracts |
| V4 | Code faults that the architect's contracts catch when run, and V1 again without those | From none to all |
| V5 | Mistakes shown to do harm beside latent ones, by view | Either may be caught more |

**V1 is never quoted without V2.** "As good as" needs a margin, or a small run that finds nothing would read as support: how far
behind the code side the graph side may fall is argued and fixed in the registration. Beliefs and not tests, with a stated and a
weak prior (`poc/belief.py`), their reasons in the registration.

**What holds by construction, and is said so:** a reviewer shown the graph alone cannot see a code fault, so V3 for code faults cannot
be below zero. And a clean body seldom breaks its contracts (D1), so V4 says little of how often a contract is wrong.

### D6. A small trial first, then a registered run

*The author, 26 December 2026.* **The trial**: 4 requests, two a graph; four versions of each (clean, and one of each kind), which makes
16 changes; three views, two reviewer models and three repetitions, which makes 288 reviews. It is unregistered and exploratory.
It answers whether the building works, whether the mistakes are too easy, and what a review costs. It is no finding, and
**its requests and changes are not used again**.

**Then the author decides** whether to register a run, and of what size. The proposal to beat is 16 requests, which makes 1,152
reviews. Simulation from the trial's spread says what a run of that size could tell, and the number of requests goes up before
the number of repetitions does. If the trial ends the matter, entry 05 records the trial and says why.

### D7. Who does what

- **Requests** are written by an agent shown the two graphs and their purposes, and not this design, the kinds
  of fault, or any result. Another checks that each is possible and is a request an owner might make.
- **Architect and developer:** Opus 5.6. **Reviewers:** Opus 5.6 and Sonnet 5.6, each alone. So one reviewer is
  the author's own model. That is diversity at most, never independence.
- **Faults** are planted by rule from a fixed table, by code. Body faults come from the mutation tool, and each is
  kept only if it breaks an **acceptance check**. A request is prose and cannot be run, so before any body fault exists an agent that
  sees the request, the decisions and the record shapes, and no body or contract, writes checks on what the system does outside
  itself and returns. Those that the
  clean body breaks are read by a second agent, mended or dropped, and counted. A defect that breaks none is left out and counted. Each check says whether it
  comes from the request or a decision, and V4 is given for each: the architect wrote the contracts and the decisions, so
  defects chosen by its decisions flatter its contracts.

### D8. Before the trial

Stand-in reviewers go through the whole harness, and the prompts are settled on a graph that is not measured (the workspace pair, or one
made for it). The trial itself uses the two graphs, so whoever designs the registered run has seen reviewers at work on them. That is
disclosed, and is why the registered requests are new. Every kind of fault and every view must be reached in the trial, with at
least one catch, one miss and one false alarm, or the registration waits.

*What the practice system changed* (4.2, 27 December 2026; each run in `poc/change/practice/README.md`). Real models met the harness on
`booking-desk`, a small system made for this. Four things would have spoiled the trial:

- **A change can be wrong with nobody having planted anything.** The architect's join waited for a value that came only sometimes, and
  most runs stopped. The harness took that change as clean, so four reviewers who rejected it, rightly, counted as false alarms. A change
  that stops where the system did not, or that a check condemns on a second reading, is now counted as the architect's and
  developer's failure, and no version of it is reviewed. The cost: what is reviewed is the changes that worked, which is said with V1.
- **The architect is told of what no body could mend**: a join that can be left waiting, a node that nothing can be linked to, and a contract
  that no statement can be made of. A real build would refuse each, whoever wrote the body. What a node leaves unsaid is still not
  told, nor whether the edit does what was asked.
- **The statement maker knew too little of the language.** It had no path into a marked value (`in1.value.text`), and none for `len(sent) == 1`
  on a store that can also delete. The second mattered more: the architect was told to restate the line, loosened it, and two reviewers
  objected to a loosening that our tool had asked for. The core is now given no operation that its contract rules out, so
  the line is proved as written. Still with no statement: a contract that gives the contents of calls to two operations, `len(sent)`
  across two capabilities, and guards.
- **A capability that a node is wrongly given is mostly caught without a reader.** A component must import what it is granted, no more and no
  less, and an honest developer does not call a channel that no contract line or decision mentions. So "maker also holds the channel" tends to end
  at the import check, and few such mistakes may be left to review. The trial counts it.

*What the trial says of this design* (4.3, 27 December 2026; `poc/change/trial/README.md`). For the author, at 4.4:

- **As designed, a registered run would mostly measure what holds by construction.** Mistakes in the graph were caught in every view, by both models,
  every time. The one mistake in code was caught in the code and missed in the graph, which does not show code. So V1 comes to the
  share of silent mistakes that lie in code, and reviewers add little to it.
- **It is dear in mistakes, not in readings.** A change takes some twenty minutes, and gave one mistake that a reader is needed for. Repeating a
  reading gave nothing. Fifty such mistakes would take about fifty changes, or seventeen hours of proofs.
- **A clean change is not known to be clean.** Six false alarms were one true defect. A registered run must have each alarm on a clean change judged
  by somebody who does not know the view it came from, or V2 counts right answers as wrong.
- **What a code mistake does was shown, and not seen**, because the stand-in model repeats its prompt. The effects need words that read as a reply does.

What could not be done, and what mending it would cost:

- *A request that fetches inside the per-item graph.* The validator asks a step given an HTTP client to return marked text, and asks it of a whole graph used
  as a step, though a licensed step inside it clears the mark. Mending: ask it of the steps inside instead. Small, but it is the live validator, with the
  corpus and the planted mistakes to run again.
- *A guard on a line of a node that acts outside* (`when out is ok: …`). No statement can be made, so architects split the node in two. Mending: a case split in
  the statement maker.
- *A contract may set text equal to what is no text*, and the validator accepts it. The statement maker refuses it here. Mending: a check of types
  in the validator. Small, and in the live language.
- *A component cannot be told that a model failed.* The interface `caps.wit` has no word for it, and published work pins that file. Mending: a second version of the
  interface, for later work only.

## Risks

- **Planted faults may be too easy**, and every view catches all of them. The trial shows it, and the faults are made
  subtler before the registration, never after.
- **The requests may be easy to satisfy by copying a neighbour node.** The agent that checks them says so.
- **The wiring file is ours.** If it is unnaturally clear or obscure, it moves V1. The adversarial review is asked about
  it by name.
- **New nodes need cases** to run contracts, checks and defects on, and none exist. With record shapes in a file they can be
  generated as `poc/observe_typed.py` does from Python types. If that fails, fewer code faults
  can be judged. Task 1.1 finds out.
- **More has to be built than was thought**: the edit step, the JSON boundary for these graphs' kinds, record shapes and cases. If
  task 1.1 shows it is too much, the author decides again.
- **Requests that touch a Python body** (8 of 22 nodes) either have it written again in Rust or show a reviewer two languages. The
  number of such requests is reported.
- **Impact is only what the cases show.** A code fault that no judging case brings out is not counted, though it may do harm. The number
  left out is reported.
- **A model reviewer is not a person**, and may read JSON better or worse than one would.

## What a proof should have prevented

*The author, 26 December 2026, after answering the questions below:* bad situations should be prevented by proofs, so where are
proof requirements missing? The gaps are closed first, by
`close-missing-obligations`, and this experiment is then revised. Read and tried on the code that day.

**Proved today, in these two graphs:** `ComposeDigest`, `DropSeen`, `SummariseItem` and `GenerateResponse`, 4 of 22 leaf nodes. The other
five proved cores are in the banking library. Every statement is about one node; none is about a graph.

| | Missing requirement | What it lets through | What it would take |
|---|---|---|---|
| P1 | **A node that acts outside has a proof of what it sends.** None of the seven here does: `SendReply`, `HandleLLMError`, `NotifyUser`, `EscalateToHuman`, `PublishDigest`, `RecordSeen`, `FetchFeeds` | A code fault in the very nodes whose faults matter | The banking writers' form of statement (`sent.f == in0.f`, exactly one). Three of the seven (`HandleLLMError`, `NotifyUser`, `EscalateToHuman`) have only a Python body, and send fixed wording that the contract language cannot state |
| P2 | **What a node requires follows from what feeds it.** Not checked: a consumer requiring `len(overview) >= 700` after a producer ensuring at most 600 passes the validator | Flow faults, found at run time if at all | The spike `spikes/specified-architecture/s2` decides it with no solver. Built nowhere |
| P3 | **A property of the whole graph.** None can be stated: "nothing is sent that moderation did not pass", "at most 20 items are triaged in a run" | The limiting step dropped: every check passes | P2, plus a place to state such a property, plus a proof that the nodes' statements add up to it |
| P4 | **A statement is not weakened unnoticed.** An edited contract makes the old proof stale, but a proof of the weaker one is then accepted | An architect that loosens what it cannot meet | A check that the new statement implies the old, and a stop for the author where it does not |
| P5 | **What comes from outside is marked untrusted.** Trust is declared; only feed triage has its own check | The unmarked source in customer support | A rule of the validator, by capability kind and for the graph's own input. Not a proof |
| P6 | **A grant is no wider than is used.** The proofs take the grant as given | A scope wider than the body needs | A proof that the effects stay within a narrower scope, for scopes that are literal |
| P7 | **A contract names a field that exists.** The graph does not say what is in a record, and `len(items) <= 20` is accepted on a list with no such field. It fails only in the run, with the blame on the wrong party | A contract that means nothing | Record shapes in the graph |

**What no proof can settle.** That a statement says what the request meant, and that a grant which is *used* is justified: Paper 4's unseen
widenings were all used. And a model's own judgement: `ModerateContent` lets a message through on any answer but two, so
"moderation passed it" can be proved and "it was harmless" cannot. These are what is left to review.

**What it would make of the experiment.** Plant the same faults, and ask first how many a stated obligation refuses, with no model asked.
Reviewers then see only what is left: the statements themselves, those added or weakened, and the grants. That is nearer to Paper 1's
sentence than comparing two ways of reading a change.

## The author's answers, 26 December 2026

1. **What leads?** Everything that gets past each side, counting only mistakes with an external impact, found without looking at the
   code (D2, D5). The draft's recommendation, faults that both views can show, was not taken.
2. **What is in the code view?** The wiring as code, and the same decisions as the graph view (D3).
3. **Which graphs?** Customer support and feed triage, building what new nodes and records need.
4. **Who writes the requests?** A blind agent, with another to check them.
5. **How large?** A small trial first (D6).
6. **Who sees what the system did?** Both sides, with the graph alone as a third view (D3).
7. **When does wider authority count, if no ordinary run shows it?** Always (D2).
