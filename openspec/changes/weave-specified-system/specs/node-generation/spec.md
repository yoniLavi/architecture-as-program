## ADDED Requirements

### Requirement: A developer agent can read its node's specification as code
For each node, a module SHALL be generated from the graph and the WIT that exposes the node's signature, contract, granted interfaces, budget and trust labels as data, with the contract's predicates as typed checks. It MUST NOT offer any way to obtain a capability handle: it describes authority and never grants it.

#### Scenario: The module is generated, not hand-written
- **WHEN** the module for a node is produced twice from the same graph and WIT
- **THEN** the two are byte-identical

#### Scenario: The module grants nothing
- **WHEN** a body uses the module
- **THEN** its built component imports exactly the interfaces its world names, as without the module
