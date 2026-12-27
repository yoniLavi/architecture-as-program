# Spec Delta

## ADDED Requirements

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

## MODIFIED Requirements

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

## REMOVED Requirements

### Requirement: A property can require that a need is guaranteed
**Reason**: Every need is now guaranteed, so naming one says it twice.
**Migration**: Delete the `guaranteed` property. The node's `requires` is enough.
