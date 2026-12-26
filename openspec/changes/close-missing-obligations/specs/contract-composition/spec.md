## ADDED Requirements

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
