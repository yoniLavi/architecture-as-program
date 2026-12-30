## ADDED Requirements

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

## MODIFIED Requirements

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

### Requirement: Every path names its side
Every path in a contract SHALL start with `out`, `inN`, `got` or, inside `each`, `it`. One parser SHALL read a contract for the evaluator, the validator and the statement generator. A form of the former language SHALL be refused with a message that gives the present one.

#### Scenario: A path with no side
- **WHEN** a contract states `len(question) <= 512`
- **THEN** parsing refuses it and suggests `len(out.question) <= 512` or `len(in0.question) <= 512`

#### Scenario: A form that is gone
- **WHEN** a contract states `sent.text == in0.text` or `present(urls)`
- **THEN** parsing refuses it, and gives `each sent.send: it.text == in0.text` for the first
