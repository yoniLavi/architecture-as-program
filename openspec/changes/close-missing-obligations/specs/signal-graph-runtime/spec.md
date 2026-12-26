## MODIFIED Requirements

### Requirement: Nodes may carry checkable pre- and postconditions
A node SHALL be able to declare preconditions over its inputs and postconditions over its outputs,
expressed as conjunctions of predicates over field paths of its already-declared types. The predicate
vocabulary SHALL be closed: comparisons, membership, presence, and the bounded forms of
`contract-composition`. It SHALL hold no open quantification, recursion, or embedded code, so that a
contract stays checkable without a solver or a new dependency.

#### Scenario: A precondition violation blames upstream
- **WHEN** a node receives an input violating its declared precondition
- **THEN** the run fails with a contract violation attributing fault to the wiring that supplied it

#### Scenario: A postcondition violation blames the node body
- **WHEN** a node body emits an output violating its declared postcondition
- **THEN** the run fails with a contract violation attributing fault to that node's implementation

#### Scenario: A malformed contract is rejected by the validator
- **WHEN** a node declares a predicate outside the closed vocabulary
- **THEN** graph validation rejects it rather than deferring the error to execution

#### Scenario: An unresolvable field is rejected at assembly
- **WHEN** a graph under obligation is assembled with its obligations, and a contract references a field that the
  record's written shape does not hold
- **THEN** assembly fails rather than the run failing part-way through

#### Scenario: Contracts are evaluated around the body, and a violation carries blame
- **WHEN** a node that declares a contract is invoked
- **THEN** The runtime SHALL evaluate preconditions before invoking a node body and postconditions after,
  and a violation SHALL carry **blame**: a failed precondition attributes fault to the upstream wiring, a
  failed postcondition to the node body.

#### Scenario: An unevaluatable contract fails before execution
- **WHEN** a contract is malformed, or references a field that the record's written shape does not hold
- **THEN** a malformed one is rejected by the graph validator, and a missing field where the graph is held to its
  obligations, both before execution
- **AND** for any other graph only the predicate's form is checked, and a missing field fails in the run as a
  contract violation.
