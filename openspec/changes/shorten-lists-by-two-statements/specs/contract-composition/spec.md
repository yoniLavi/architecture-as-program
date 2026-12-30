## ADDED Requirements

### Requirement: A line can speak of what a call answered
A promise MAY equate a path of the output with a path of what one call answered, written `got.OPERATION`. The validator SHALL refuse such a line unless the same contract says that the operation is called exactly once, and SHALL refuse a path that the answer's type does not have.

#### Scenario: An answer handed on
- **WHEN** a node states `len(sent.fetch) == 1` and `out.body == got.fetch.body`
- **THEN** the graph is accepted

#### Scenario: Several calls
- **WHEN** the contract does not say that the call is made exactly once
- **THEN** the line is refused, since it does not say which answer is meant

#### Scenario: A precondition
- **WHEN** a `requires` line names `got`
- **THEN** it is refused, since nothing has been answered yet
