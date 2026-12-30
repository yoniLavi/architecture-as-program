# contract-composition Specification

## Purpose
What a node's contract can say of its output, its inputs, `sent`, the log of the outward calls its body attempted, `asked`, the calls that only ask, and `got`, what a call answered: bounds, counts, the equality of two paths or of a path and a text with holes, a guard on the output's variant, and an atom over each element of a list, all evaluated on both tiers. The validator also compares a node's guarantees with the needs of the nodes after it, over the plain atoms: it refuses a contradiction, and what it cannot settle stays enforced in the run.

## Requirements

### Requirement: A contract can relate a node's output to its input
The contract vocabulary SHALL have one relational atom form, path equality between a node's output (`out.f`) and an input (`in0.g`), or between two of either, or between an output and what a call answered (`got.OP.h`), in the evaluator and the parser on both tiers. A precondition SHALL relate inputs only. Any other relation, except membership of an element and joined text, SHALL be refused at parse.

#### Scenario: A date handed on
- **WHEN** a node states `out.date == in0.date` and its body returns another date
- **THEN** the contract breaks, blamed on the body, on both tiers

#### Scenario: A payment bound to the bill's value
- **WHEN** a payment node's contract states `len(sent) == 1` and `each sent.send: it.recipient == in0.recipient`
- **THEN** at run time a body paying another recipient breaks the contract, blamed on the body, on both tiers
- **AND** the gate's generated statement of it says that the one payment the body attempts goes to its input's recipient, for every model reply, and claims nothing about whether that input is right

#### Scenario: A relation beyond path equality
- **WHEN** a contract states `out.amount == in0.amount + 1`
- **THEN** parsing refuses it as outside the vocabulary

### Requirement: An atom may be guarded by the output's variant
The vocabulary SHALL accept an atom guarded by a test of the output's variant (`when out is V: A`), where A is any other atom and its output paths are under V. It SHALL hold when the output is another variant. A guard on anything but the output's variant, or a nested guard, SHALL be refused at parse.

#### Scenario: A rejected message keeps its text
- **WHEN** a moderation node states `when out is Rejected: out.text == in0.text` and its body returns `Rejected` with altered text
- **THEN** the contract breaks, blamed on the body, on both tiers

#### Scenario: A guard on an input
- **WHEN** a contract states `when in0 is Urgent: out.priority == 1`
- **THEN** parsing refuses it

### Requirement: An atom may range over a list's elements
The vocabulary SHALL accept an atom over each element of a list on the output or of `sent` (`each out.items: A`), where A names the element as `it`, and the forms `it in in0.items` and `it.f in in0.items`, true when the element, or its field, equals some element of the input's list. It SHALL hold of an empty list. Nesting `each`, or a length relation between two lists, SHALL be refused.

#### Scenario: A filter that invents an item
- **WHEN** a node states `each out.items: it in in0.items` and its body returns an item not in its input
- **THEN** the contract breaks, blamed on the body, on both tiers

#### Scenario: Nested quantification
- **WHEN** a contract states `each out.groups: each it.items: it.score >= 0`
- **THEN** parsing refuses it

### Requirement: Contracts are compared along edges
Validation SHALL decide, for each precondition on each edge, whether the contracts upstream imply it, contradict it, or leave it open. It SHALL refuse a contradicted precondition and a node whose own promises cannot all hold, and SHALL list what is left open. A form it cannot decide SHALL be listed as undecided and never as implied.

#### Scenario: A contradiction
- **WHEN** a producer ensures `len(out.overview) <= 600` and its consumer requires `len(in0.overview) >= 700`
- **THEN** validation refuses the graph, naming the edge and both contracts

#### Scenario: A need nothing promises
- **WHEN** a consumer requires a bound on a field and its producer's contract says nothing of it
- **THEN** the need is listed as open, and the graph is refused only if it is under obligation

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
- **WHEN** `ParseMessage` ensures `len(out.question) <= 512` and `ModerateContent` ensures that its `ok` output holds the query it was given
- **THEN** `FetchContext`'s need of `len(in0.query.question) <= 512` is implied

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
- **WHEN** a node emitting a `Selection` ensures `len(out.nothing) <= 12`
- **THEN** validation refuses the graph, naming the path and the record

#### Scenario: A graph whose records have no shape
- **WHEN** a graph names a record that the file does not hold, and is not under obligation
- **THEN** its contracts are checked for form alone, as before

### Requirement: What a node sent is a value like its output
`sent` SHALL be the list of outward calls that a node's leaf body attempted, and `sent.<operation>` those of one operation, with its arguments as fields and null for one left out. The forms that apply to a list on the output SHALL apply to them in an `ensures`. A break SHALL be blamed on the body, on both tiers.

#### Scenario: A second message
- **WHEN** a node states `len(sent) == 1` and its body sends its message twice
- **THEN** the contract breaks

#### Scenario: Nothing sent
- **WHEN** a node states `len(sent) == 1` and its body returns without sending
- **THEN** the contract breaks

#### Scenario: Sent on one outcome only
- **WHEN** a node states `when out is ok: len(sent) == 1`, sends nothing and returns its other variant
- **THEN** the contract holds

#### Scenario: A node that retries
- **WHEN** a node states `len(sent) <= 3` and its body tries twice
- **THEN** the contract holds

#### Scenario: A call through a nested handle
- **WHEN** a body calls once through a handle that was narrowed on the way
- **THEN** `sent` holds one call

#### Scenario: A mistake outside the proved core
- **WHEN** a component's shell swaps two values of an enum, so that a proved core sends the wrong text
- **THEN** the contract breaks in the run

#### Scenario: A call the node may not make
- **WHEN** a contract names an operation that none of the node's grants has, or speaks of `sent` on a sub-graph node or in a `requires`
- **THEN** validation refuses the graph

### Requirement: An operation shared by two grants is qualified
Where two of a node's grants have an operation of one name, a contract SHALL name the grant's kind (`sent.Payments.send`), and validation SHALL refuse the unqualified name.

#### Scenario: A node that pays and also messages
- **WHEN** a node holding both grants states `each sent.Payments.send: it.recipient == in0.recipient`, pays the right payee and sends a message
- **THEN** the contract holds; and if it pays another payee, it breaks

#### Scenario: Two grants of one kind
- **WHEN** a node holds two response channels
- **THEN** a contract cannot tell their calls apart, and the report says so

### Requirement: What is not promised of a call is reported
For each node that acts outside, the obligations report SHALL say whether the number of its calls is bounded, and SHALL name each argument of an operation it holds that no contract speaks of.

#### Scenario: A text left open
- **WHEN** a node promises `len(sent) == 1` and nothing of the text
- **THEN** the graph validates, and the report says that the text is not stated

### Requirement: A template only joins values
The right side of an equality SHALL accept quoted text with holes, each a path or a text table applied to a path, compared with any string field. A hole SHALL be a string or a table's text, and any other type SHALL be refused at validation.

#### Scenario: Joined text
- **WHEN** `EscalateToHuman` states `each sent.emit: it.event == "{out.ticket_id}: {in0.reason}"`
- **THEN** an event with another separator breaks the contract

#### Scenario: An enum in text
- **WHEN** a template holds `{in0.intent}` inside a sentence
- **THEN** validation refuses it, since a customer would be shown an identifier

#### Scenario: A condition
- **WHEN** a template holds a test, a loop or a format
- **THEN** parsing refuses it

### Requirement: A text table covers its enum
A text table SHALL name one enum and give one text for each of its values. Validation SHALL refuse a table that omits a value or holds one that the enum does not.

#### Scenario: A value is added to the enum
- **WHEN** `Intent` gains a value and `EscalationTopic` does not
- **THEN** validation refuses every graph that uses the table, naming the value

### Requirement: What is sent is proved from the same line
The Lean statement and the prose of what a node sends SHALL both be generated from its contract. A hand-written clause about what is sent SHALL be shown as hand-written in the report.

#### Scenario: Prose that says more than its proof
- **WHEN** a clause is generated from a contract line
- **THEN** its prose is rendered from the same tree as its Lean, and cannot be edited apart from it

#### Scenario: A page the template cannot say
- **WHEN** no contract of a node that acts outside speaks of `sent`
- **THEN** its statement needs a hand-written clause about what is sent, or the node an exemption

### Requirement: Every path names its side
Every path in a contract SHALL start with `out`, `inN`, `got` or, inside `each`, `it`. One parser SHALL read a contract for the evaluator, the validator and the statement generator. A form of the former language SHALL be refused with a message that gives the present one.

#### Scenario: A path with no side
- **WHEN** a contract states `len(question) <= 512`
- **THEN** parsing refuses it and suggests `len(out.question) <= 512` or `len(in0.question) <= 512`

#### Scenario: A form that is gone
- **WHEN** a contract states `sent.text == in0.text` or `present(urls)`
- **THEN** parsing refuses it, and gives `each sent.send: it.text == in0.text` for the first

### Requirement: Two absent values are equal
Equality SHALL hold between two absent values and SHALL NOT hold where a path does not resolve. The evaluator and the generated statement SHALL agree on this.

#### Scenario: An optional field handed on
- **WHEN** an update leaves its date unset and the call it makes leaves it unset too
- **THEN** the contract that equates them holds in the run, as it does in the proof

### Requirement: A literal fits its field
Where the shape of a record is known, validation SHALL refuse a contract that compares a field with a literal its type cannot hold.

#### Scenario: A category that does not exist
- **WHEN** a contract states `out.category == 'nonsense'` and the enum has no such value
- **THEN** validation refuses it

#### Scenario: A string held to be a number
- **WHEN** a contract states `out.title >= 3`
- **THEN** validation refuses it

### Requirement: A line can speak of the calls that only ask
A contract line MAY count, or range over, the calls by which a node only asks something, a read of a store or a question to a model without tools, written `asked`. They SHALL NOT be counted in `sent`, whose meaning does not change.

#### Scenario: A read
- **WHEN** a node reads a store once and states `len(asked.read) == 1` and `each asked.read: it.key == in0.key`
- **THEN** both are checked in the run, and a second read is refused before it is answered

#### Scenario: A graph written before
- **WHEN** a node that reads a store states `len(sent) == 1`
- **THEN** the read is not counted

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
