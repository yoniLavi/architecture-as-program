## ADDED Requirements

### Requirement: A promise about a call is checked before the call leaves
Where an `ensures` line speaks of a call's arguments and of the node's inputs only, the runtime SHALL check it when the call is attempted, on both tiers. A call that breaks it SHALL be refused before anything leaves, and the run SHALL stop with the violation blamed on the body.

#### Scenario: A wrong text
- **WHEN** a node states what it sends and its body tries to send something else
- **THEN** nothing is sent, and the run stops with a contract violation

#### Scenario: One call too many
- **WHEN** a node states `len(sent) == 1` and its body calls a second time
- **THEN** the second call is refused before it leaves

#### Scenario: A body that hides the refusal
- **WHEN** a body catches the refusal and returns a valid output
- **THEN** the run stops all the same

#### Scenario: No call at all
- **WHEN** a node states `len(sent) == 1` and its body returns without calling
- **THEN** the violation is raised when the node returns, before its output goes on

#### Scenario: A line that speaks of the output
- **WHEN** a line about a call names `out`, or is guarded by the output's variant
- **THEN** it is checked when the node returns, as before

### Requirement: A node's code supplies only what its contract leaves open
Where a graph asks for it, the runtime SHALL fill in every field and make every call that a node's contract fixes, and the node's component SHALL have an interface that holds only what is left. A component that returns or imports more SHALL be refused before the run.

#### Scenario: A field that is passed on
- **WHEN** a contract states that a field equals one of the input
- **THEN** the code is not asked for it, and the output carries the input's value

#### Scenario: A node with nothing left
- **WHEN** a contract fixes the whole output and every call
- **THEN** the node runs with no code of its own

#### Scenario: A call that the contract states in full
- **WHEN** a contract fixes a call's arguments and that it is made once
- **THEN** the runtime makes it after the code has returned and its promises were checked, and the component does not import the capability

#### Scenario: A call whose answer the code may need
- **WHEN** a contract states a call in full, the operation answers, and the code still supplies a field or a choice
- **THEN** the code keeps its handle and makes the call, which is checked before it leaves

#### Scenario: Two calls stated in full
- **WHEN** a contract states more than one call in full
- **THEN** the code keeps its handles, since their order is its own

#### Scenario: A call that depends on the output
- **WHEN** a stated text has a hole for a field that the code supplies
- **THEN** the text is filled in with that field, and the code cannot send another

#### Scenario: A call that the contract leaves partly open
- **WHEN** a contract does not say how often a call is made, or leaves an argument open
- **THEN** the code keeps its handle, and each call is checked before it leaves

#### Scenario: A graph that does not ask
- **WHEN** a graph does not ask for this
- **THEN** its nodes run as before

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
- **WHEN** a graph that states obligations has a contract referencing a field that the record's written shape does
  not hold
- **THEN** assembly fails rather than the run failing part-way through

#### Scenario: Contracts are evaluated around the body, and a violation carries blame
- **WHEN** a node that declares a contract is invoked
- **THEN** The runtime SHALL evaluate preconditions before invoking a node body and postconditions after,
  except that a postcondition on a call which names inputs only is checked before that call leaves,
  and a violation SHALL carry **blame**: a failed precondition attributes fault to the upstream wiring, a
  failed postcondition to the node body.

#### Scenario: An unevaluatable contract fails before execution
- **WHEN** a contract is malformed, or references a field that the record's written shape does not hold
- **THEN** a malformed one is rejected by the graph validator, and a missing field where the graph states
  obligations, both before execution
- **AND** for any other graph only the predicate's form is checked, and a missing field fails in the run as a
  contract violation.
