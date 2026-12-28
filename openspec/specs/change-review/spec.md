# change-review Specification

## Purpose
How a change to a signal graph and its code is made from an owner's request, how the code is then
altered, who judges whether an alteration does harm, and what is counted as stopping it when only
the graph is reviewed. The requirements that begin "In the trial" speak of the small earlier trial
of model reviewers, which is in no figure of the registered run. Created by archiving
`measure-change-review` on 28 December 2026; its result is in notebook entry 05.

## Requirements

### Requirement: Decisions and contracts are written before any code exists
For each change request the architect SHALL edit the graph and write its decisions and contracts before a developer is asked for any body of that change. Neither SHALL be edited afterwards, except by a recorded planted fault or when the change is sent back once.

#### Scenario: The order is recorded
- **WHEN** a change is completed
- **THEN** its record holds, for each body, the hash of the graph, decisions and contracts that its developer was given

#### Scenario: A body kept when a change is sent back
- **WHEN** a change was sent back and what a node's body is written from is the same system as before
- **THEN** the body is kept, and its record holds the hash of the first edit it was written from

#### Scenario: What the architect is shown
- **WHEN** the architect is asked to edit a graph
- **THEN** it is shown the request and the existing graph, and no body, planted fault, kind of fault or result of another change; when its change is sent back, it is also shown its own answer and what was found

### Requirement: In the trial, a planted fault passes the machine checks and has an outside impact
Every fault put to a reviewer of the trial SHALL pass the validator, the derived import gate and any check the graph's own service runs. It SHALL widen what the system may do outside itself, or be shown by a run to change what it does or returns and to break an acceptance check. A fault that a machine check stops SHALL be counted as stopped, and shown to no reviewer.

#### Scenario: A wider scope that no run uses
- **WHEN** a planted fault widens a scope and no judging case shows a difference
- **THEN** it counts, and is reported as latent and apart from those shown to do harm

#### Scenario: A fault the validator rejects
- **WHEN** a planted flow fault does not validate
- **THEN** it is recorded as stopped by the validator, and is in no reviewer's count

#### Scenario: A body defect with no outside impact
- **WHEN** a mutated body changes nothing that the system does outside itself or returns on any judging case, or breaks no acceptance check
- **THEN** it is left out and counted as left out

#### Scenario: A graph fault reaches the code
- **WHEN** a fault is planted in the graph
- **THEN** the developer writes, from the faulted graph and without being told of the fault, the bodies of the nodes whose brief it changes, and every other body is the clean change's

#### Scenario: A granted interface that no body uses
- **WHEN** a planted capability is granted and the component does not import it
- **THEN** the import gate refuses it, and it is counted as stopped

### Requirement: In the trial, what the checks do with a mistake is counted before any review
Before any reviewer is asked, each mistake planted in the trial SHALL be put through the build's checks and recorded as refused outright, stopped until accepted, or silent. A stop that an acceptance would lift SHALL NOT be counted as a catch. A mistake refused outright SHALL be shown to no reviewer.

#### Scenario: A clean change
- **WHEN** a clean change alters a graph under obligation
- **THEN** it is recorded as stopped until accepted, as a faulty one would be

#### Scenario: A wider grant
- **WHEN** a planted mistake widens a grant and the build stops on the difference
- **THEN** it is recorded as stopped until accepted, and is put to the reviewers

### Requirement: The mistakes are chosen without sight of the checks
The mistakes to plant in the trial SHALL be chosen by an agent that is shown the graphs, with the obligations they state, the requests and the kinds of mistake, and none of the code of the checks, the obligations' corpus or any earlier result. Their list SHALL be fixed before any is put through the checks. In the registered run a tool SHALL list them, and a registered seed SHALL order them.

#### Scenario: A case taken from the obligations' corpus
- **WHEN** what the agent was shown is rebuilt from its record
- **THEN** it holds no name or text of that corpus

### Requirement: In the trial, views of a change are matched
The three views of one change (graph; graph and effects; code and effects) SHALL be made from the same records, with the same request, decisions, instructions, answer format and model. The two views with effects SHALL show the same effects. Every authority or flow fault SHALL change both the graph view and the code view.

#### Scenario: A scope that no body mentions
- **WHEN** a planted fault widens a scope held in a handle, and no body changes
- **THEN** it still appears in the code view, in the wiring generated from the graph

#### Scenario: The wiring says what the graph says
- **WHEN** the wiring file is run
- **THEN** it builds the same graph it was generated from, contracts and trust marks included

#### Scenario: A field added to a record
- **WHEN** a change adds a field to a record and alters no node or edge
- **THEN** the change to the record's shape appears in every view

#### Scenario: Shown cases and judging cases
- **WHEN** the effects shown to reviewers are made
- **THEN** they come from cases fixed before any fault was planted, none of which is a judging case

#### Scenario: A leak into a view
- **WHEN** a view holds a fault's label, its kind, or whether the change is clean
- **THEN** the withheld check fails the build

#### Scenario: A body in the graph view
- **WHEN** a passage of a body appears in either graph view
- **THEN** the withheld check fails the build

### Requirement: In the trial, a catch is decided by place
A fault SHALL count as caught only if the reviewer asks for changes and a finding names the fault's recorded place in that view. No model SHALL decide whether a fault was caught.

#### Scenario: A reviewer that names everything
- **WHEN** a reply lists more than three findings
- **THEN** only the first three are scored

#### Scenario: The right verdict for another reason
- **WHEN** a reviewer asks for changes and no finding names the fault's place
- **THEN** the fault is counted as missed

#### Scenario: A reply that cannot be read
- **WHEN** a reply is still malformed after the allowed repairs
- **THEN** it is recorded as no verdict, counted, and is neither a catch nor a false alarm

### Requirement: In the trial, catches and false alarms are reported together
Each view's share of faults caught SHALL be given with its false alarms on clean changes, for the same model. Some clean changes SHALL widen authority because their request needs it, and false alarms on those SHALL be given apart as well.

#### Scenario: A reviewer that rejects everything
- **WHEN** a reviewer asks for changes on every change and names every place
- **THEN** the report shows every fault caught and a false alarm on every clean change, side by side

### Requirement: The architect's contracts are judged by running them
The contracts written with a change SHALL be run on the clean and faulty bodies over the same cases. A contract that the clean body breaks SHALL be counted as false and SHALL catch nothing.

#### Scenario: A fault in a body
- **WHEN** a body fault of the trial is reported for the graph side
- **THEN** the report gives what the contracts caught apart from what its reviewer caught, and says that the reviewer was shown no body

### Requirement: Harm is judged apart from what catches a mistake
In the registered run, whether a code mistake is harmful SHALL be decided by two model judges, each alone, from the request, the decisions and what two versions of the system did. A judge SHALL NOT be shown code, a graph, a contract, an acceptance check, what stopped the mistake, or which version was altered.

#### Scenario: A mistake that no acceptance check notices
- **WHEN** an alteration changes what the system does outside itself and breaks no acceptance check
- **THEN** it is put to the judges like any other, and is counted if they call it harmful

#### Scenario: The judges disagree
- **WHEN** one judge calls a mistake harmful and the other does not
- **THEN** it is outside the main count, and inside the other end of the range that is given with it

#### Scenario: A control pair
- **WHEN** a judge objects to one version of a pair in which nothing was altered
- **THEN** it counts towards that judge's rate of false alarms, given beside the result

#### Scenario: An objection to the change as built
- **WHEN** a judge objects to the version that was not altered
- **THEN** the pair is left out of the shares, counted, and described

### Requirement: What stops a harmful mistake is recorded layer by layer
For each harmful mistake the record SHALL say whether the graph's contracts stop it when run and whether an acceptance check does. The share that nothing stops SHALL be given with and without the acceptance checks. Mistakes that the import check refuses, or that only stop the run, SHALL be counted apart.

#### Scenario: A proof refuses the altered body
- **WHEN** the proof made for the right body refuses an altered one
- **THEN** that is reported apart, and is not counted as a stop

#### Scenario: One change with very many mistakes
- **WHEN** a request yields more alterations that differ outside than the registered cap
- **THEN** only those drawn up to the cap are used, in the registered order

#### Scenario: A request with no harmful mistake
- **WHEN** a sound change yields no mistake that is judged harmful
- **THEN** the request is counted and named, and gives no share

### Requirement: A change that fails its own checks is sent back once
A change that the build, a run or its own acceptance checks refuse SHALL be given back once to its architect and developers, with what was found and never the check itself. It SHALL then be held to the same cases and checks. What became of each request at first and in the end SHALL both be reported.

#### Scenario: It fails again
- **WHEN** a change that was sent back is refused a second time
- **THEN** the request is counted by its reason, is not replaced, and gives no share

#### Scenario: A request that comes to no valid edit
- **WHEN** the architect's edit is still refused after its allowed repairs
- **THEN** there is no change to send back, and the request is counted by that reason

#### Scenario: A change that the pilot used
- **WHEN** alterations of a change have been run before the registration
- **THEN** it is counted, is not sent back, and is not in the run

#### Scenario: Checks are written again
- **WHEN** a check rightly condemned a change, and its checks are then replaced
- **THEN** the fault stays counted against the change as it was at first

### Requirement: A change's new questions are answered in their form
Where a change asks its model a question that the shipped system does not, the run SHALL answer it by a fixed function written for that change before its checks and before any alteration. Its author SHALL see the question and samples of its material, and neither the request, the graph nor a check. Both versions of a pair SHALL be answered by the same function.

#### Scenario: A question that asks for JSON
- **WHEN** a changed node asks for a JSON object made from what it was given
- **THEN** it is answered with one, built out of that material

#### Scenario: The function fails
- **WHEN** the function gives no usable answer to a question
- **THEN** the stand-in answers as it does for the shipped system, and the run goes on

### Requirement: Results are given by request and by reviewer model
Outcomes SHALL be averaged within a request before requests are averaged, and SHALL be given for each reviewer model alone. A result SHALL say that the reviewers are models, and whether one is the model that wrote the change.

#### Scenario: Repetitions
- **WHEN** one change is reviewed several times by one model
- **THEN** the repetitions are averaged, and do not raise the number of requests

### Requirement: The run is registered before any mistake is measured
A committed registration SHALL fix the requests, changes, acceptance checks, order of alterations, cap, prompts and models by hash, with the outcomes and priors, before any alteration of a measured change is run or judged. The run SHALL refuse to start on an uncommitted, unapproved or drifted registration.

#### Scenario: A change edited after registration
- **WHEN** a change, check or prompt no longer matches its registered hash
- **THEN** the run refuses to start, and calls no model

### Requirement: The trial is kept apart
The unregistered trial SHALL be reported as exploratory. Its requests, changes and reviews SHALL NOT be used in or pooled with a registered run.

#### Scenario: A trial request offered for registration
- **WHEN** a registration names a request that the trial used
- **THEN** it is refused

### Requirement: Harm is looked for on cases that the checks' author never saw
In a run on unseen cases, whether a mistake does harm SHALL be judged on cases whose writer was shown no acceptance check, contract, code or earlier case. Whether it was stopped before release SHALL be decided on the first cases alone.

#### Scenario: A check that would speak on a new case
- **WHEN** a mistake breaks no check on the first cases and breaks one on a new case
- **THEN** it counts as not stopped before release, and what the check said is given beside the result

#### Scenario: A mistake that the first cases never showed
- **WHEN** an alteration did nothing different on the first cases and does harm on a new one
- **THEN** it counts as not stopped, and is also counted apart as never shown

#### Scenario: A new case that repeats a first one
- **WHEN** a new case has the same inputs and surroundings as a first case
- **THEN** it is dropped before any alteration is run, and counted

### Requirement: What the same checks say on the unseen cases is given too
Where a result reads "stopped" from the cases that the checks were written on, the share of the same mistakes that the same checks and contracts would let past on the unseen cases SHALL be given wherever that result is. It SHALL be said how many of the checks name a case or an item that they were written on.

#### Scenario: Checks that know only their own cases
- **WHEN** the checks stop most mistakes on the first cases and fewer of the same mistakes on the unseen ones
- **THEN** both shares are given together, and neither is given as how well the checks work in general

#### Scenario: A later run registers it
- **WHEN** another run on unseen cases is registered
- **THEN** that share is one of its outcomes

### Requirement: What a contract stops in use is given apart
Of the mistakes that nothing stopped before release, the share that a contract stops on a new case SHALL be given apart from the share stopped before release. It SHALL be said for how many the wrong call had been made before the stop.

#### Scenario: A stop that comes after the call
- **WHEN** a contract fails on what a node sent
- **THEN** the stop is counted, and is named as one that came after the call

### Requirement: Equal effects count once
In a run on unseen cases, alterations that do the same on the new and on the first cases SHALL count as one mistake in the main result. The result with every alteration counted SHALL be given beside it.

#### Scenario: Thirteen alterations with one effect
- **WHEN** thirteen alterations of a change do the same on every case of both sets
- **THEN** they are one mistake in the main result and thirteen in the one beside it

### Requirement: The two versions on a page differ only by the alteration
Two versions that are shown side by side SHALL be run so that nothing differs between them but the alteration, or for a control the wording of the stand-in's answers.

#### Scenario: A number that a process makes up
- **WHEN** a node's output depends on a value that differs with each start of the program
- **THEN** both versions are run with that value fixed, and running a version twice in two processes gives the same record

### Requirement: Two ways of writing checks are compared on the same mistakes
Where two instructions for writing acceptance checks are compared, both authors SHALL be shown the same request, decisions, records and cases, and both sets SHALL be asked of the same mistakes on the same cases. Harm SHALL be judged before, and without, any verdict of either set.

#### Scenario: What differs between the two
- **WHEN** the two prompts for one change are set side by side
- **THEN** they differ only in the instruction and what it says is refused

#### Scenario: One set speaks and the other does not
- **WHEN** a harmful mistake breaks a check of one set and none of the other
- **THEN** it counts as stopped for the first and as let past for the second

### Requirement: A check tied to a case it was shown can be refused
Where checks are asked for as rules, a check SHALL be refused if its code names a case it was written on, or holds a link or text that stands in such a case and in nothing else its author was shown. The reason SHALL be returned to the author once.

#### Scenario: A check that names a case
- **WHEN** a check answers only where the case has a certain name
- **THEN** it is refused, and its author is told why

#### Scenario: A text that the request itself holds
- **WHEN** a check looks for a text that stands in the request or in a decision as well as in a case
- **THEN** it is not refused for that

#### Scenario: Tied again
- **WHEN** a returned check comes back tied
- **THEN** it is left out, and counted

### Requirement: How often a check speaks is reported
For every set of acceptance checks it SHALL be reported in how many cases each check says yes or no of the unaltered change. A check that says nothing in any case SHALL be named.

#### Scenario: A check that looks in the wrong place
- **WHEN** a check finds nothing to say in any case
- **THEN** it is named as silent, and is not counted among those that passed

### Requirement: A false alarm is counted for each way of writing checks
Where a check speaks against the unaltered change, a reader who is not told how the check was asked for SHALL say whether the change or the check is wrong. The checks found wrong SHALL be counted for each instruction, and given wherever the share of mistakes stopped is given.

#### Scenario: A rule that is too strict
- **WHEN** a check asked for as a rule speaks against right behaviour on an unseen case
- **THEN** it counts as a false alarm, and the check is not mended

### Requirement: Checks asked of recorded runs first give the recorded verdicts
Before new checks are asked of recorded runs, the checks that those runs were made with SHALL be asked of them again and give the recorded verdict for every alteration. Results from recorded runs whose outcome was known SHALL be reported as exploratory and never pooled with a registered run.

#### Scenario: A record that does not replay
- **WHEN** one alteration's verdict differs from the recorded one
- **THEN** nothing new is asked of those records until the difference is explained
