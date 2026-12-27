# Spec Delta

## ADDED Requirements

### Requirement: What a node sent is a value like its output
`sent` SHALL be the list of outward calls that a node's leaf body attempted, and `sent.<operation>` the list of those of one operation, each with that operation's arguments as fields. The forms that apply to a list on the output SHALL apply to them in an `ensures`. A break SHALL be blamed on the body, on both tiers.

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
Every path in a contract SHALL start with `out`, `inN` or, inside `each`, `it`. One parser SHALL read a contract for the evaluator, the validator and the statement generator. A form of the former language SHALL be refused with a message that gives the present one.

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

## MODIFIED Requirements

### Requirement: A contract can relate a node's output to its input
The contract vocabulary SHALL have one relational atom form, path equality between a node's output (`out.f`) and an input (`in0.g`), or between two of either, in the evaluator and the parser on both tiers. A precondition SHALL relate inputs only. Any other relation, except the membership of an element (below), SHALL be refused at parse.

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

### Requirement: An atom may range over a list's elements
The vocabulary SHALL accept an atom over each element of a list on the output or of `sent` (`each out.items: A`), where A names the element as `it`, and the form `each out.items: it in in0.items`, true when every element equals some element of the input's list. It SHALL hold of an empty list. Nesting `each`, or a length relation between two lists, SHALL be refused.

#### Scenario: A filter that invents an item
- **WHEN** a node states `each out.items: it in in0.items` and its body returns an item not in its input
- **THEN** the contract breaks, blamed on the body, on both tiers

#### Scenario: Nested quantification
- **WHEN** a contract states `each out.groups: each it.items: it.score >= 0`
- **THEN** parsing refuses it

## REMOVED Requirements

### Requirement: `sent` ranges over every declared write
**Reason**: It held of a node that sends nothing, and could not state fixed text, joined text, order or a count.
**Migration**: State a count and `each sent.<operation>: it.f == in0.g`. Closed work keeps the former evaluator in `poc/as_published/`.
