## ADDED Requirements

### Requirement: A node's code is given what the node says it uses
Where a node states in `given` which fields of its inputs its code is given, the runtime SHALL give its code the named fields as they came in, and a fixed blank of the right type for every other field, on both tiers. Contract lines SHALL still be checked on the whole input.

#### Scenario: A body that reads a field that is not named
- **WHEN** a body reads such a field in two runs in which it differs
- **THEN** it finds the same blank in both

#### Scenario: A field that does not exist
- **WHEN** `given` names a field that the input's type does not have
- **THEN** the graph is refused

#### Scenario: A line on a field that is not named
- **WHEN** a node's `requires` speaks of a field that its code is not given, or its `ensures` does in a graph without remaining types
- **THEN** the graph is refused

#### Scenario: A graph that does not state it
- **WHEN** a node states no `given`
- **THEN** its code is given the whole input, as before

### Requirement: An answer is compared as the runtime saw it
Where a promise speaks of `got`, the runtime SHALL compare the output with the answer that passed the handle in the same run of the node, before the output leaves it. A difference SHALL be a breach by the node's code.

#### Scenario: A body that changes the answer
- **WHEN** a body returns something else than what the call answered
- **THEN** the run stops, and the breach names the node and the line

#### Scenario: An answer that the body changes in place
- **WHEN** a body alters the value that it was given as the answer
- **THEN** the comparison is with the answer as it passed the handle

#### Scenario: A default beside an answer
- **WHEN** a node promises to hand on what a call answered and states a default for when its time is spent
- **THEN** the graph is refused, since the default could not be kept
