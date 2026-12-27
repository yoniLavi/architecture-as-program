## ADDED Requirements

### Requirement: What comes from outside is marked untrusted
For a graph that states obligations, validation SHALL refuse a node that takes a value from outside and has any output variant not marked `Untrusted<_>`. A value comes from outside if the node holds a capability that fetches from the network, or takes an unmarked data input that the obligations declare to be from outside. A graph that states none SHALL be judged as before.

#### Scenario: A fetch that comes back clean
- **WHEN** a node holding an `HTTPClient` in a graph under obligation declares an unmarked output
- **THEN** validation refuses it, by a rule of its own class beside the lattice

#### Scenario: One marked variant
- **WHEN** such a node declares `ok: FeedBatch | error: Untrusted<FetchError>`
- **THEN** validation refuses it, naming `ok`

#### Scenario: A customer's message with its mark removed
- **WHEN** customer support's obligations declare `CustomerRequest` to be from outside, and `ReceiveMessage` emits `RawMessage`
- **THEN** validation refuses the graph

#### Scenario: Sources the rule does not know
- **WHEN** a value comes from a store or a database whose contents someone outside wrote
- **THEN** the rule says nothing of it, and the report on the graph names such reads as trusted by declaration only

#### Scenario: A graph under obligation that declares nothing
- **WHEN** the obligations do not say, of one of the graph's data inputs, whether it is from outside
- **THEN** validation refuses it, so that silence is never read as trusted
