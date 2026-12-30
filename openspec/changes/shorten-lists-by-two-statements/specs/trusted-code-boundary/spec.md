## ADDED Requirements

### Requirement: A statement of what a node uses is held by what it is given
Where a list rests on a statement that a node uses only some fields of its inputs, the runtime SHALL give the node's code those fields alone. A statement that is not held in this way SHALL NOT shorten a list.

#### Scenario: A field that is not named
- **WHEN** two runs differ only in a field that the node does not name
- **THEN** the node's code is given the same input in both

#### Scenario: A statement that is wrong
- **WHEN** a node's code reads a field that the graph does not name
- **THEN** it finds a fixed blank, and what is sent still rests only on nodes that are listed

### Requirement: An answer moves the question to what was asked
Where a contract says that an output is what a call answered, the checker SHALL ask what decides that call's arguments and what may have changed what the service holds. Where the graph does not state the call in full, the node SHALL stay on the list.

#### Scenario: A stated question
- **WHEN** a node makes one call whose arguments are all stated, and hands on the answer
- **THEN** it is not listed for that value, and what decides the arguments is asked about

#### Scenario: A question that the code chose
- **WHEN** an argument of the call is not stated
- **THEN** the node is listed

#### Scenario: Another node wrote to the service
- **WHEN** a node may have changed what the service holds
- **THEN** that node is asked about

#### Scenario: Two calls
- **WHEN** a node may call the operation more than once
- **THEN** the statement is refused, since it does not say which answer is meant
