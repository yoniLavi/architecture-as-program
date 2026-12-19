## ADDED Requirements

### Requirement: The validator checks contract implication on every edge
The validator SHALL check, for every edge whose consumer declares a `requires`, whether the producer's `ensures` implies it, per path and per sum variant, without a solver, and SHALL report each edge's verdict.

#### Scenario: A guarantee discharges a requirement
- **WHEN** a producer ensures `len(q) <= 400` and the consumer requires `len(q) <= 512`
- **THEN** the edge is reported as discharged

#### Scenario: A guarantee that does not imply the requirement
- **WHEN** a producer ensures `len(q) <= 600` and the consumer requires `len(q) <= 512`
- **THEN** the edge is reported as not implied, as a warning

### Requirement: A contradicted or vacuous contract is an error
The validator SHALL reject a graph with an edge on which the producer's guarantee excludes every input the consumer accepts, or with a contract no value can satisfy; every other non-discharged verdict SHALL be a warning that does not reject.

#### Scenario: A contradicted edge
- **WHEN** a producer ensures `len(q) > 600` and the consumer requires `len(q) <= 512`
- **THEN** validation fails with the contradicted reason class

### Requirement: A discharged edge keeps its run-time check
A discharged verdict SHALL NOT remove the consumer's run-time `requires` check.

#### Scenario: A discharged edge at run time
- **WHEN** an edge is discharged and the graph runs
- **THEN** the consumer's `requires` is still evaluated at run time

### Requirement: Every verdict is held to the evaluator
The implication check SHALL be fuzzed against the contract evaluator for every verdict class, so that no verdict claims an implication, contradiction or vacuity that the evaluator refutes.

#### Scenario: An unsound verdict is introduced
- **WHEN** the check is changed to report discharged for a pair the evaluator separates
- **THEN** the fuzz test fails

### Requirement: A contract can relate a node's output to its input
The contract vocabulary SHALL gain one relational atom form, path equality between two of a node's sides: its output (`out.f`), an input (`in0.g`), or each payment its leaf body attempted (`sent.f`), in the evaluator and the parser on both tiers (`out.f == in0.g`). A precondition SHALL relate inputs only. A relation beyond path equality SHALL be refused at parse.

#### Scenario: A payment bound to the bill's value
- **WHEN** a payment node's contract states `sent.recipient == in0.recipient`
- **THEN** at run time a body paying another recipient breaks the contract, blamed on the body, on both tiers
- **AND** the gate's generated statement of it (strand 5) says that every payment the body attempts goes to its input's recipient, for every model reply, and claims nothing about whether that input is right

#### Scenario: A relation beyond path equality
- **WHEN** a contract states `out.amount == in0.amount + 1`
- **THEN** parsing refuses it as outside the vocabulary

### Requirement: The implication check carries a guarantee across a node
The implication check SHALL carry a guarantee across a node whose contract states a path equality, deciding equalities by union-find over paths, still without a solver.

#### Scenario: A pass-through node carries a bound
- **WHEN** a producer ensures `len(question) <= 512`, a pass-through node ensures `query.question == in0.question`, and the next consumer requires `len(query.question) <= 512`
- **THEN** that consumer's edge is reported as discharged
