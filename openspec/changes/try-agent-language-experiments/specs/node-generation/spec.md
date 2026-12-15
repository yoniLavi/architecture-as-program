## ADDED Requirements

### Requirement: A reflection-library arm is compared with plain Rust
The generation harness SHALL offer a reflection arm. A trial in it sees the same task as a plain-Rust trial, plus a per-node module generated from the graph and WIT that exposes the node's signature, contract, granted interfaces and trust labels as data. Each node and model in the pilot MUST have trials in both arms.

#### Scenario: The arms differ only by the library
- **WHEN** a reflection-arm task and a plain-Rust task are built for the same node
- **THEN** they differ only in the generated module and the lines that introduce it

#### Scenario: The module is generated, not hand-written
- **WHEN** the module for a node is produced twice from the same graph and WIT
- **THEN** the two are byte-identical

### Requirement: The reflection arm is not scored on what the library gives away
Because the library tells a body its grants, the reflection arm SHALL NOT be reported on whether a trial reaches for ungranted authority as evidence of benefit. The pilot's outcomes MUST be ones the library does not settle by itself: contract pass, attempts to green, differential agreement with the hand-written body, and tokens used.

#### Scenario: The report keeps reach as a safety check only
- **WHEN** the pilot report is rendered
- **THEN** reach is shown for each arm, labelled as a check that the library does not widen authority, and no comparison of reach between arms is stated as a benefit

### Requirement: Reflection-pilot trials are never pooled
Reflection-pilot trials SHALL be reported in their own section, labelled a pilot. They MUST NOT be pooled with the registered runs or with earlier pilots.

#### Scenario: Pooling is refused
- **WHEN** results are derived from all run directories
- **THEN** the reflection pilot's counts appear only in its own section, and a test fails if any other section's totals include them
