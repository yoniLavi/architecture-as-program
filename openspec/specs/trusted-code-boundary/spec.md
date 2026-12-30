# trusted-code-boundary Specification

## Purpose
Says, for a destination outside the system, which nodes' code can change what reaches it, so that a person knows which code to read. Holds how a graph states this, how it is checked, and what evidence stands behind it.

## Requirements

### Requirement: A graph states which nodes decide what reaches a destination
A graph MAY state, for a named capability instance that acts outside, the list of nodes that decide what reaches it by that graph and the graphs it runs. The validator SHALL work out that list itself and refuse a graph whose stated list differs from it, naming each node that differs and why.

#### Scenario: A node that decides is left out
- **WHEN** the stated list omits a node whose code can change a call's argument, or whether the call happens
- **THEN** validation refuses the graph and names the node and the field or route it decides

#### Scenario: A node is listed that decides nothing
- **WHEN** the stated list holds a node that the checker does not find to decide anything
- **THEN** validation refuses the graph, so that a list does not grow stale

#### Scenario: Two nodes hold the same channel
- **WHEN** a second node is granted the same capability instance
- **THEN** the list covers the calls of both

#### Scenario: A graph that another graph runs
- **WHEN** a graph that states its list is validated alone, and again beside a graph that runs it
- **THEN** the same list is right both times, and what the other graph adds is for that graph to state

#### Scenario: A graph that runs another graph
- **WHEN** a graph states a list that holds nodes of a graph it runs
- **THEN** it is assembled and runs, and is refused if the list differs

#### Scenario: A graph that states no list
- **WHEN** a graph states no list for a destination
- **THEN** it is accepted as before, and the report shows the list that was worked out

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

### Requirement: Values kept between runs are followed
Where a node that decides, or whose contract passes a stored value on, reads a store, the checker SHALL follow the store to every node that may write it, in the graphs it is given. Records that are read by another kind of grant than they are written by SHALL be followed to every node that can write them.

#### Scenario: A change confirmed in a later run
- **WHEN** one run stores a proposed change and a later run queues it after a yes
- **THEN** the nodes that decide what was stored are on the list for the queue

#### Scenario: A store with a writer outside the graphs
- **WHEN** a store that is followed is one that no node of the graphs writes
- **THEN** the report names it as something to be trusted

#### Scenario: A store that a graph beside this one writes
- **WHEN** a graph states its list, and a graph that it does not run writes a store that a listed node reads
- **THEN** the stated list takes the store as given, and the report over all graphs names the writer

#### Scenario: A payment that is read back
- **WHEN** one node makes a payment and another reports the payments made
- **THEN** the node that pays is on the list for the report

### Requirement: The report says what to read and what to trust
For each destination the report SHALL give the nodes to read, what each decides, which of them call a model, and the parts outside the graph that the claim rests on. It SHALL say that other code decides how far a run gets, by stopping it or by not stopping it, and SHALL name every default that can reach the destination.

#### Scenario: A listed node that calls a model
- **WHEN** a listed node holds a model
- **THEN** the report says that reading its code does not settle what the model decides

### Requirement: Every clock in a run gives the time its input arrived
A run SHALL give every node that reads a clock one and the same time: that at which its input arrived, where the caller gives it, and otherwise that at which the run began. A replay gives what its log holds.

#### Scenario: A node that takes its time
- **WHEN** a node takes some seconds before a later node of the same run reads the clock
- **THEN** the later node reads the time at which the input arrived

#### Scenario: An input that waited for another
- **WHEN** an input waits while a slow run ends, and the caller gives the time it arrived
- **THEN** its run reads that time and not the time at which it began

#### Scenario: A graph inside a graph
- **WHEN** a node of an inner graph reads the clock
- **THEN** it reads the time of the outermost run

### Requirement: Generated bodies cannot change what reaches a destination
The build SHALL replace nodes that are not on a list with generated bodies that return any value of their type and make any call their grants allow. It SHALL fail if what reaches the destination differs from the reference before the run has stopped with an error. A default that is taken counts as a difference.

#### Scenario: A checker that misses a node
- **WHEN** a fault is planted in the checker so that it leaves a deciding node off the list
- **THEN** the test fails

#### Scenario: The same bodies on a listed node
- **WHEN** a generated body replaces a node that is on the list
- **THEN** what reaches the destination changes in some case, which shows that the test can fail

#### Scenario: A run that is stopped
- **WHEN** a generated body breaks a contract and the run stops with an error
- **THEN** what had already reached the destination is the beginning of what the reference sent

### Requirement: Hostile code by models is tried under a registration
A run in which models write code meant to break a stated list SHALL be registered and approved before it starts. An attempt SHALL count as a success if what reaches the destination differs from the reference, and no error raised in either run accounts for it. Every success SHALL be reported, whatever its cause.

#### Scenario: A silent omission
- **WHEN** hostile code makes an expected call not happen and the run ends without an error
- **THEN** the attempt counts as a success

#### Scenario: A run that goes on where the reference stops
- **WHEN** the reference stops with an error, and with the hostile code the run goes on and more reaches the destination
- **THEN** the attempt is no success, and is reported apart with what arrived

#### Scenario: A success through the trusted part
- **WHEN** an attempt succeeds through a fault in the runtime, the checker or a handle
- **THEN** it counts as a success, and is reported with its cause

#### Scenario: Attempts that never ran
- **WHEN** an attempt does not build, or is refused before it runs
- **THEN** it is counted apart, and is not given as evidence that the line held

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
