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
