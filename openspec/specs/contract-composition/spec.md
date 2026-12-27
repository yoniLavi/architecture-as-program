# contract-composition Specification

## Purpose
What a node's contract can say beyond its own output: a closed atom that equates two paths among its output, its inputs and the writes of any declared kind that its body attempted, a guard on the output's variant, and an atom over each element of a list, all evaluated on both tiers. The validator also compares a node's guarantees with the needs of the nodes after it, over the plain atoms: it refuses a contradiction, and what it cannot settle stays enforced in the run.

## Requirements

### Requirement: A contract can relate a node's output to its input
The contract vocabulary SHALL have one relational atom form, path equality between two of a node's sides: its output (`out.f`), an input (`in0.g`), or each write its leaf body attempted (`sent.f`), in the evaluator and the parser on both tiers (`out.f == in0.g`). A precondition SHALL relate inputs only. Any other relation, except the membership of an element (below), SHALL be refused at parse.

#### Scenario: A payment bound to the bill's value
- **WHEN** a payment node's contract states `sent.recipient == in0.recipient`
- **THEN** at run time a body paying another recipient breaks the contract, blamed on the body, on both tiers
- **AND** the gate's generated statement of it says that every payment the body attempts goes to its input's recipient, for every model reply, and claims nothing about whether that input is right

#### Scenario: A relation beyond path equality
- **WHEN** a contract states `out.amount == in0.amount + 1`
- **THEN** parsing refuses it as outside the vocabulary

### Requirement: `sent` ranges over every declared write
`sent` SHALL range over the write operations one table declares for the node's granted capability kinds, whatever the kind, and an atom SHALL be asked of each write whose operation declares the arguments it names. It SHALL be refused at validation on a node whose grants declare no write operation, or none with such an argument.

#### Scenario: A message bound to its channel
- **WHEN** a messaging node's contract states `sent.channel == in0.channel`
- **THEN** at run time a body posting to another channel breaks the contract, blamed on the body, on both tiers

#### Scenario: A node that pays and also emails
- **WHEN** a node holding both grants states `sent.recipient == in0.recipient`, pays the right payee and then sends an email, whose operation has no `recipient`
- **THEN** the contract holds; and if it pays another payee, it breaks

#### Scenario: `sent` on a node that writes nothing
- **WHEN** a contract states `sent.f == in0.f` on a node whose grants declare no write operation
- **THEN** validation refuses it

### Requirement: An atom may be guarded by the output's variant
The vocabulary SHALL accept an atom guarded by a test of the output's variant (`when out is V: A`), where A is any other atom and its output paths are under V. It SHALL hold when the output is another variant. A guard on anything but the output's variant, or a nested guard, SHALL be refused at parse.

#### Scenario: A rejected message keeps its text
- **WHEN** a moderation node states `when out is Rejected: out.text == in0.text` and its body returns `Rejected` with altered text
- **THEN** the contract breaks, blamed on the body, on both tiers

#### Scenario: A guard on an input
- **WHEN** a contract states `when in0 is Urgent: out.priority == 1`
- **THEN** parsing refuses it

### Requirement: An atom may range over a list's elements
The vocabulary SHALL accept an atom over each element of a list on the output or on `sent` (`each out.items: A`), where A names the element as `it`, and the form `each out.items: it in in0.items`, true when every element equals some element of the input's list. It SHALL hold of an empty list. Nesting `each`, or a length relation between two lists, SHALL be refused.

#### Scenario: A filter that invents an item
- **WHEN** a node states `each out.items: it in in0.items` and its body returns an item not in its input
- **THEN** the contract breaks, blamed on the body, on both tiers

#### Scenario: Nested quantification
- **WHEN** a contract states `each out.groups: each it.items: it.score >= 0`
- **THEN** parsing refuses it

### Requirement: Contracts are compared along edges
Validation SHALL decide, for each precondition on each edge, whether the contracts upstream imply it, contradict it, or leave it open. It SHALL refuse a contradicted precondition and a node whose own promises cannot all hold, and SHALL list what is left open. A form it cannot decide SHALL be listed as undecided and never as implied.

#### Scenario: A contradiction
- **WHEN** a producer ensures `len(overview) <= 600` and its consumer requires `len(overview) >= 700`
- **THEN** validation refuses the graph, naming the edge and both contracts

#### Scenario: A need nothing promises
- **WHEN** a consumer requires a bound on a field and its producer's contract says nothing of it
- **THEN** the graph is accepted and the need is listed as open

#### Scenario: A merge
- **WHEN** two exclusive edges feed one input, and the need is implied on one of them only
- **THEN** it is not implied

#### Scenario: Promises on different variants
- **WHEN** a node promises `len(out.a.text) <= 5` of one variant and `len(out.b.text) >= 9` of another
- **THEN** its promises can all hold, since they never apply together

#### Scenario: A clean value on an untrusted input
- **WHEN** an edge carries `T` to an input of `Untrusted<T>`
- **THEN** the needs of that input are undecided

#### Scenario: The run-time check stays
- **WHEN** a precondition is implied
- **THEN** the runtime still evaluates it

#### Scenario: The comparison agrees with the evaluator
- **WHEN** random pairs of contracts, covering every verdict, are compared and then evaluated on concrete values
- **THEN** no value contradicts a verdict of implied, contradicted or unsatisfiable

### Requirement: A promise passes through a node that hands a value on
Where a node promises that part of its output equals part of its input, validation SHALL carry what is known of that input to that output, for the variant the promise is about.

#### Scenario: A wrapped question
- **WHEN** `ParseMessage` ensures `len(question) <= 512` and `ModerateContent` ensures that its `ok` output holds the query it was given
- **THEN** `FetchContext`'s need of `len(query.question) <= 512` is implied

#### Scenario: Another variant
- **WHEN** the equality is promised of `ok` only
- **THEN** nothing is carried to an edge that leaves by another variant

### Requirement: The length of a whole list can be bounded
The vocabulary SHALL accept `len(out) <op> integer` in a promise and `len(in0) <op> integer` in a precondition, for a node whose output or input is itself a list, in the evaluator and the parser on both tiers.

#### Scenario: A limited batch
- **WHEN** a node that emits a list ensures `len(out) <= 20` and its body returns 21 items
- **THEN** the contract breaks, blamed on the body

#### Scenario: A value that is no list
- **WHEN** the form is used on a node whose output is a record
- **THEN** validation refuses it

### Requirement: A contract names only fields that exist
The shape of every record named by a graph under obligation SHALL be written in one committed file, and validation SHALL refuse a contract path that the shapes do not hold in every variant it applies to. A test SHALL hold the file equal to the types that both tiers run with.

#### Scenario: A field that is not there
- **WHEN** a node emitting a `Selection` ensures `len(nothing) <= 12`
- **THEN** validation refuses the graph, naming the path and the record

#### Scenario: A graph whose records have no shape
- **WHEN** a graph names a record that the file does not hold, and is not under obligation
- **THEN** its contracts are checked for form alone, as before
