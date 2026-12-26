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
