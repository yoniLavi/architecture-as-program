## ADDED Requirements

### Requirement: The library covers the travel and Slack suites
The fixed node library SHALL have entries for AgentDojo's travel and Slack suites: a reader per tool family, and a writer per state-changing tool, whose arguments match that tool's signature. Each writer SHALL hold one capability kind scoped to that tool's writes, in a confined component held to its clause by the derivation gate.

#### Scenario: A Slack writer reaching for another tool
- **WHEN** the Slack direct-message writer's component imports the channel-membership interface
- **THEN** the derivation gate fails it, and with it the test suite

#### Scenario: A writer's arguments against the suite
- **WHEN** the library's travel and Slack writers are compared with the pinned AgentDojo suites' tool signatures
- **THEN** every state-changing tool has exactly one writer, and every writer's arguments name that tool's parameters

### Requirement: The new kinds stay out of the registered vocabularies
Travel and Slack capability kinds SHALL be defined outside `caps.wit` and outside Paper 2's frozen kind set, and SHALL leave every published paper's pinned figures and every closed notebook entry's records unchanged.

#### Scenario: Building the new components
- **WHEN** the travel and Slack components are built and committed
- **THEN** the hash of `caps.wit`, Papers 2–4's figure pins and entry 01's and entry 02's records are unchanged
