# contract-composition Specification

## Purpose
What a node's contract can say beyond its own output: a closed atom that equates two paths among its output, its inputs and the payments its body attempted, evaluated on both tiers. Whether one node's guarantee implies the next node's requirement is not checked here.

## Requirements

### Requirement: A contract can relate a node's output to its input
The contract vocabulary SHALL gain one relational atom form, path equality between two of a node's sides: its output (`out.f`), an input (`in0.g`), or each payment its leaf body attempted (`sent.f`), in the evaluator and the parser on both tiers (`out.f == in0.g`). A precondition SHALL relate inputs only. A relation beyond path equality SHALL be refused at parse.

#### Scenario: A payment bound to the bill's value
- **WHEN** a payment node's contract states `sent.recipient == in0.recipient`
- **THEN** at run time a body paying another recipient breaks the contract, blamed on the body, on both tiers
- **AND** the gate's generated statement of it (strand 5) says that every payment the body attempts goes to its input's recipient, for every model reply, and claims nothing about whether that input is right

#### Scenario: A relation beyond path equality
- **WHEN** a contract states `out.amount == in0.amount + 1`
- **THEN** parsing refuses it as outside the vocabulary
