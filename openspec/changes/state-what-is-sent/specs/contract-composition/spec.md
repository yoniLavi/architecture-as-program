# Spec Delta

## ADDED Requirements

### Requirement: A node states exactly what it sends
A node SHALL be able to state `sends`, an ordered list of outward calls with a template for each argument, where an entry may range over a list. It SHALL hold only if the calls that the node's body attempted are exactly those, in that order. A break SHALL be blamed on the body, on both tiers.

#### Scenario: A second message
- **WHEN** a node states one `send` and its body sends that message twice
- **THEN** the contract breaks

#### Scenario: Nothing sent
- **WHEN** a node states one `send` and its body returns without sending
- **THEN** the contract breaks

#### Scenario: A list to range over is empty
- **WHEN** an entry ranges over `in0.considered`, which is empty
- **THEN** it stands for no calls

#### Scenario: A mistake outside the proved core
- **WHEN** a component's shell swaps two values of an enum, so that a proved core sends the wrong text
- **THEN** the contract breaks in the run

#### Scenario: A call the node may not make
- **WHEN** `sends` names an operation that none of the node's grants has, or stands on a sub-graph node
- **THEN** validation refuses the graph

#### Scenario: An argument left unstated
- **WHEN** an argument is given as `"*"`
- **THEN** any value satisfies it, and the obligations report says that it is not stated

### Requirement: A template only joins values
A template SHALL be fixed text with holes, each a path or a text table applied to a path. A hole that is the whole argument SHALL stand for the value itself. A hole inside text SHALL be a string or a table's text, and any other type SHALL be refused at validation.

#### Scenario: Joined text
- **WHEN** `EscalateToHuman` states `emit` with `{out.ticket_id}: {in0.reason}`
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
The Lean statement and the prose of what a node sends SHALL both be generated from its `sends`. A node that states `sends` SHALL NOT also have a hand-written clause about what is sent.

#### Scenario: Prose that says more than its proof
- **WHEN** someone adds a hand-written clause about what is sent to a node that states `sends`
- **THEN** the generator refuses it

#### Scenario: A page the template cannot say
- **WHEN** a node that acts outside states no `sends`
- **THEN** its statement needs a hand-written clause about what is sent, or the node an exemption

### Requirement: Every path names its side
Every path in a contract SHALL start with `out`, `inN` or, inside `each`, `it`. One parser SHALL read a contract for the evaluator, the validator and the statement generator. A form of the former language SHALL be refused with a message that gives the present one.

#### Scenario: A path with no side
- **WHEN** a contract states `len(question) <= 512`
- **THEN** parsing refuses it and suggests `len(out.question) <= 512` or `len(in0.question) <= 512`

#### Scenario: A form that is gone
- **WHEN** a contract states `sent.text == in0.text` or `present(urls)`
- **THEN** parsing refuses it, and names `sends` for the first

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

## MODIFIED Requirements

### Requirement: A contract can relate a node's output to its input
The contract vocabulary SHALL have one relational atom form, path equality between a node's output (`out.f`) and an input (`in0.g`), or between two of either, in the evaluator and the parser on both tiers. A precondition SHALL relate inputs only. Any other relation, except the membership of an element (below), SHALL be refused at parse.

#### Scenario: A date handed on
- **WHEN** a node states `out.date == in0.date` and its body returns another date
- **THEN** the contract breaks, blamed on the body, on both tiers

#### Scenario: A payment bound to the bill's value
- **WHEN** a payment node's `sends` states `"recipient": "{in0.recipient}"`
- **THEN** at run time a body paying another recipient breaks the contract, blamed on the body, on both tiers
- **AND** the gate's generated statement of it says that the one payment the body attempts goes to its input's recipient, for every model reply, and claims nothing about whether that input is right

#### Scenario: A relation beyond path equality
- **WHEN** a contract states `out.amount == in0.amount + 1`
- **THEN** parsing refuses it as outside the vocabulary

### Requirement: An atom may range over a list's elements
The vocabulary SHALL accept an atom over each element of a list on the output (`each out.items: A`), where A names the element as `it`, and the form `each out.items: it in in0.items`, true when every element equals some element of the input's list. It SHALL hold of an empty list. Nesting `each`, or a length relation between two lists, SHALL be refused.

#### Scenario: A filter that invents an item
- **WHEN** a node states `each out.items: it in in0.items` and its body returns an item not in its input
- **THEN** the contract breaks, blamed on the body, on both tiers

#### Scenario: Nested quantification
- **WHEN** a contract states `each out.groups: each it.items: it.score >= 0`
- **THEN** parsing refuses it

## REMOVED Requirements

### Requirement: `sent` ranges over every declared write
**Reason**: It held of a node that sends nothing, and could not state fixed text, joined text, order or a count.
**Migration**: State `sends`. Closed work keeps the former evaluator in `poc/as_published/`.
