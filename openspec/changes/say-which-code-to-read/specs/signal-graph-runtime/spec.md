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

#### Scenario: A call that depends on the output
- **WHEN** a stated text has a hole for a field that the code supplies
- **THEN** the text is filled in with that field, and the code cannot send another

#### Scenario: A call that the contract leaves partly open
- **WHEN** a contract does not say how often a call is made, or leaves an argument open
- **THEN** the code keeps its handle, and each call is checked before it leaves

#### Scenario: A graph that does not ask
- **WHEN** a graph does not ask for this
- **THEN** its nodes run as before
