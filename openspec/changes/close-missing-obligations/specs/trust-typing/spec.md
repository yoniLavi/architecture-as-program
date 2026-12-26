## ADDED Requirements

### Requirement: What comes from outside is marked untrusted
For a graph under obligation, the check SHALL refuse a node that takes a value from outside and has any output variant not marked `Untrusted<_>`. A value comes from outside if the node holds a capability that fetches from the network, or takes a data input that the obligations declare to be from outside. The validator's own verdicts SHALL be unchanged by this.

#### Scenario: A fetch that comes back clean
- **WHEN** a node holding an `HTTPClient` in a graph under obligation declares an unmarked output
- **THEN** the check refuses it, and the validator accepts the graph as before

#### Scenario: One marked variant
- **WHEN** such a node declares `ok: FeedBatch | error: Untrusted<FetchError>`
- **THEN** the check refuses it, naming `ok`

#### Scenario: A customer's message with its mark removed
- **WHEN** customer support's obligations declare `CustomerRequest` to be from outside, and `ReceiveMessage` emits `RawMessage`
- **THEN** the check refuses the graph

#### Scenario: Sources the rule does not know
- **WHEN** a value comes from a store or a database whose contents someone outside wrote
- **THEN** the rule says nothing of it, and the report on the graph names such reads as trusted by declaration only

#### Scenario: A graph under obligation that declares nothing
- **WHEN** the obligations do not say, of one of the graph's data inputs, whether it is from outside
- **THEN** the check refuses it, so that silence is never read as trusted
