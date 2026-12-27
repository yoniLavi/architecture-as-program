# graph-obligations Specification

## Purpose
What a graph that states obligations is held to, and how each is held. A node that acts outside has an accepted proof of what it sends, or is listed as exempt. What must run after what, and that every need an edge brings a value to is implied by the promises before it, is decided on the graph by a check that is tested and not proved. The build stops on any change not known to be harmless until someone accepts it with a reason. A report names each obligation once, by the weakest fact that it rests on. None of this says that a statement is the right one, or that a grant in use is justified.

## Requirements

### Requirement: Every node that acts outside is proved or listed
In each graph under obligation, every leaf node holding a capability that writes, sends or fetches SHALL state what it asks of that capability, and SHALL have an accepted proof of that statement or an entry in a committed list of exemptions with a reason. `make build` SHALL fail on a node with neither.

#### Scenario: A new sender with no proof
- **WHEN** a node holding a `ResponseChannel` is added to a graph under obligation, with no proof and no exemption
- **THEN** the build fails, naming the node and the capability

#### Scenario: A statement that is silent on what is sent
- **WHEN** no clause of an outward node's proved statement reads the log of calls to its capability
- **THEN** the build fails, as for a node with no proof

#### Scenario: Which graphs are under obligation
- **WHEN** a graph states no obligations and the accepted record does not name it
- **THEN** nothing is asked of it, and no report claims anything about it

### Requirement: A graph states its own obligations
The contracts, properties and outside inputs of a graph SHALL be stated in the graph file. The validator SHALL hold a graph that states obligations to them, so that assembly refuses one that breaks any, and SHALL judge a graph that states none as before.

#### Scenario: A graph that breaks a property
- **WHEN** a graph states a property that its wiring does not satisfy
- **THEN** validation and assembly refuse it, by a reason class of its own

#### Scenario: The obligations removed
- **WHEN** the obligations of a graph that had them are deleted
- **THEN** the build fails, because the accepted record names the graph

### Requirement: Closed work reads the graphs it was made from
The corpora, registrations and tools of published papers and closed notebook entries SHALL read a stored copy of the canonical graphs and of the contract evaluator, each held to the commit it was taken from. No live contract SHALL be judged by that evaluator. A test SHALL hold the live graphs to differ from the copy in contracts and obligations only.

#### Scenario: A contract is added to a live graph
- **WHEN** an obligation is added to `graphs/customer-support.json`
- **THEN** no pinned figure of Papers 2 and 3, no registered task hash and no closed entry's data moves

#### Scenario: The wiring of a live graph changes
- **WHEN** an edge, type or grant of a live graph is changed
- **THEN** the test fails, saying that the papers no longer describe the live graph, until it is changed on purpose

#### Scenario: The live language changes
- **WHEN** a form is removed from the contract language
- **THEN** closed tools still judge by the stored evaluator, and the published graphs enter the live runtime respelt, with their stored bytes unchanged

### Requirement: A property can require that a node runs only after another
An obligation SHALL be able to state that a node runs only after a named output port has delivered a value, and validation SHALL refuse the graph if some path lets the node run without it. The check SHALL follow joins, merges and exclusive branches as the runtime does.

#### Scenario: Moderation bypassed
- **WHEN** customer support states that `SendReply` runs only after `ModerateContent.ok`, and an edit gives `SendReply` a path that avoids it
- **THEN** validation refuses the graph, naming the path

#### Scenario: A node that nothing feeds
- **WHEN** the property is stated of an entry node, or of a node whose capability inputs alone have no edge
- **THEN** an input with no edge never makes it hold

#### Scenario: A join
- **WHEN** a node joins two inputs and only one of them comes through the named port
- **THEN** the property holds, because the node waits for both

#### Scenario: A merge
- **WHEN** a merging node takes two exclusive edges and one of them avoids the named port
- **THEN** validation refuses the graph

#### Scenario: What the property does not say
- **WHEN** the property holds of a node whose port a model's answer chose
- **THEN** its report says that the port was passed, and not that the model was right

### Requirement: A change not known to be harmless stops
`make build` SHALL compare each graph under obligation, its obligations and its record shapes with those last accepted, and SHALL fail on any difference until a committed acceptance names it with a reason. Only differences on a fixed list of harmless kinds SHALL pass without one.

#### Scenario: What is harmless
- **WHEN** a promise implies the accepted one, a grant is removed or narrowed, a trust mark or a property is added, a discharger is removed, or an exempt node is now proved
- **THEN** the build does not stop for acceptance, though a proof that the edit makes stale must still be redone

#### Scenario: An edge moved
- **WHEN** `ParseFeeds` is wired straight to `LimitBatch`, and no node, contract or grant changes
- **THEN** the build fails until the change is accepted

#### Scenario: The scope of the check
- **WHEN** a graph's obligations are removed, or an exemption is added or edited
- **THEN** the build fails until the change is accepted

#### Scenario: A proof of the weaker statement
- **WHEN** a promise is loosened and the looser statement is proved
- **THEN** the build still fails until the loosening is accepted

#### Scenario: What acceptance shows
- **WHEN** a difference has been accepted
- **THEN** the record holds what changed and the reason, and claims no more than that it was committed

#### Scenario: A need loosened or removed
- **WHEN** a node's precondition is loosened or removed
- **THEN** the build fails until the change is accepted

### Requirement: Each obligation says how it is held
A generated report SHALL give, for each graph under obligation, every obligation with exactly one of: proved, checked on the graph, enforced in the run, or not held. It SHALL say for a proof what it assumes, which tier it speaks of and what links the proved code to the code that runs.

#### Scenario: The weakest link names the whole
- **WHEN** an obligation rests on several facts
- **THEN** it is reported as held in the weakest way that any of them is

#### Scenario: An exempt node
- **WHEN** a node is exempt from proof
- **THEN** its line gives the reason, and how its obligation is held otherwise, which may be not at all

#### Scenario: The graph check is not called a proof
- **WHEN** an obligation is decided by a check of the graph
- **THEN** the report says checked on the graph, and says that the check itself is tested and not proved

### Requirement: Every need is guaranteed
In a graph under obligation, validation SHALL refuse a precondition that the contracts upstream do not imply on every edge that can deliver. A precondition on an input that no edge feeds, or that relates two inputs, SHALL be listed as open and enforced in the run.

#### Scenario: The limiting step dropped
- **WHEN** `TriageItem` needs at most 20 items and an edit drops `LimitBatch`
- **THEN** validation refuses the graph, naming the need and the edge

#### Scenario: Guaranteed by a promise that is not proved
- **WHEN** the promise that guarantees a need is kept by a run-time check and not by a proof
- **THEN** the need is reported as enforced in the run, and not as proved

### Requirement: Closed work is not rechecked while unchanged
One committed list SHALL name the files and tests of closed notebook entries, those from 02 on, with their hashes. The hooks and the build SHALL run those tests only where a listed file differs from its hash.

#### Scenario: Nothing changed
- **WHEN** a commit changes the live language and no listed file
- **THEN** no test of closed work runs, and the hashes are still checked

#### Scenario: A closed tool is edited
- **WHEN** a listed file differs from its hash
- **THEN** its tests run, and the build fails until the list is updated
