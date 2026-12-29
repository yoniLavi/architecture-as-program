# resource-budgets Specification

## Purpose
What a node may spend: budget scopes in the type grammar, which composition may only narrow, and a store budget of fuel, memory and time that the confined tier enforces. Uses of a budgeted handle are not metered yet, and the runtime refuses one.

## Requirements

### Requirement: A handle can carry a budget scope
The type grammar SHALL accept budget arguments (`Calls`, `Tokens`, `Requests`, `Bytes`) as trailing scope arguments on their handle kinds, and a budgeted handle SHALL be assignable only to a slot that declares every budget it carries, each no larger. A malformed budget SHALL be rejected by the validator.

#### Scenario: A child declares a smaller call budget
- **WHEN** a parent routes `LLMClient<inference, Calls<'5'>>` to a child slot declared `LLMClient<inference, Calls<'3'>>`
- **THEN** the composition validates

#### Scenario: A child declares a larger call budget
- **WHEN** a parent routes `LLMClient<inference, Calls<'3'>>` to a child slot declared `LLMClient<inference, Calls<'5'>>`
- **THEN** the validator rejects the composition as a widening

### Requirement: Budget exhaustion is not a capability error
Exhaustion of a budget (a store's fuel, memory or deadline, or the `uses` count of a bind naming no payee or amount) SHALL raise `BudgetExhausted`, which is not a `CapabilityError`. A spent bind naming a payee or amount SHALL stay a `CapabilityError` (D17). A resource failure, an incomplete host binding and an ungranted import SHALL each keep their own error.

#### Scenario: A spent counter is not a security fault
- **WHEN** a node exhausts the `uses` count of a bind that names no payee or amount
- **THEN** the error raised is `BudgetExhausted`
- **AND** an `except CapabilityError` handler does not catch it

#### Scenario: A spent bound grant is still a refusal
- **WHEN** a node exhausts the `uses` count of a bind that names a payee
- **THEN** the error raised is a `CapabilityError`

### Requirement: A confined node can run under a store budget
A node SHALL be able to declare a `budget` of fuel, memory and a deadline, enforced by the confined tier's engine, with every fuel figure stated together with its one-check-interval overshoot. A budget no store would enforce (on a host-tier node, a sub-graph or per-item node, or a body that builds no store) SHALL be refused, never ignored.

#### Scenario: A runaway guest is stopped
- **WHEN** a confined node that loops forever runs under a fuel budget
- **THEN** it is stopped and the error is classed as fuel exhaustion
- **AND** the fuel consumed exceeds the budget by at most one check interval

#### Scenario: A budget nothing would enforce is refused
- **WHEN** a host-tier node, or a sub-graph node, declares a budget
- **THEN** the run or the validation fails, naming the budget

### Requirement: A node that runs out of time can give a stated default
A confined node with a limit on fuel or time MAY state a default output that fixes every field from literals and its inputs. When the limit is reached, the runtime SHALL close the node's handles, hold the default to the node's contract, pass it on, and record in the trace that it was taken.

#### Scenario: A slow node
- **WHEN** a node with a stated default does not finish within its limit
- **THEN** the default goes on in place of its output, and the trace names the node and the limit

#### Scenario: A model that does not answer
- **WHEN** a node waits for a model until its time is spent
- **THEN** the wait ends and the default goes on

#### Scenario: A late call
- **WHEN** a body tries to act after its limit was reached
- **THEN** the call does not leave

#### Scenario: A promise that was not kept in time
- **WHEN** a node must send one message, and its time runs out before it has
- **THEN** the default breaks the node's contract, and the run stops with an error

#### Scenario: No default is stated
- **WHEN** a node with a limit and no default runs out of time
- **THEN** the run stops, as before

#### Scenario: A fault is not a timeout
- **WHEN** a body crashes, breaks its contract or uses too much memory
- **THEN** the run stops, and the default is not used

#### Scenario: A default that leaves something open
- **WHEN** a default does not fix a field, breaks the node's contract for every input, or is stated on a host-tier or sub-graph node or one with no limit
- **THEN** it is refused, before the run where the graph alone shows it
