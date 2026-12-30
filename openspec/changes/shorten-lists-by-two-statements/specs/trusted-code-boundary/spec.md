## ADDED Requirements

### Requirement: A statement of what a node uses is held by what it is given
Where a list rests on a statement that a node uses only some fields of its inputs, the runtime SHALL give the node's code those fields alone. A statement that is not held in this way SHALL NOT shorten a list.

#### Scenario: A field that is not named
- **WHEN** two runs differ only in a field that the node does not name
- **THEN** the node's code is given the same input in both

#### Scenario: A statement that is wrong
- **WHEN** a node's code reads a field that the graph does not name
- **THEN** it finds a fixed blank, and what is sent still rests only on nodes that are listed

### Requirement: What a handle is bound to is asked about
Where a grant is bound to a value, by the node that holds it or by a node that runs its graph, the checker SHALL ask what decides that value for every call made by the grant.

#### Scenario: A bind on the node that runs a graph
- **WHEN** a node binds the payee to a field of its input, and a node in the graph it runs makes the payment
- **THEN** what decides that field is asked about

#### Scenario: A bind by a field that the code is not given
- **WHEN** a node names the fields its code is given, and binds a grant by another
- **THEN** the graph is refused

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

#### Scenario: A page that a node posted
- **WHEN** one node posts to a site and another hands on a page that it fetched
- **THEN** the node that posts is asked about

#### Scenario: A node that writes to what it reads
- **WHEN** a node's code both changes what a store or a service holds and hands on what that answered
- **THEN** the node is listed, since its code picks the order, unless the runtime makes the change

#### Scenario: Two calls
- **WHEN** a node may call the operation more than once
- **THEN** the statement is refused, since it does not say which answer is meant

## MODIFIED Requirements

### Requirement: The list rests only on what is enforced
The checker SHALL treat a node as deciding everything that its contracts do not fix. A contract line SHALL count only if the runtime checks it before the value or the call it speaks of leaves the node.

#### Scenario: A value with no equality
- **WHEN** a contract bounds a field's length and does not say what it equals
- **THEN** the node decides that field

#### Scenario: A route left open
- **WHEN** no contract ties the output's variant to the input
- **THEN** the node decides whether everything after that branch happens

#### Scenario: A promise about a call that names the output
- **WHEN** a line about a call speaks of `out`, which is not known when the call is made
- **THEN** the node decides that argument

#### Scenario: What a listed node reads
- **WHEN** a node is on the list
- **THEN** the nodes that decide its inputs are on the list too, but for a field that its code is not given

#### Scenario: A node on the host tier
- **WHEN** a node that is not on the list runs on the host tier
- **THEN** the report says that the list holds there by discipline and not by enforcement
