## ADDED Requirements

### Requirement: A handle can carry a budget scope
The type grammar SHALL accept budget arguments (`Calls`, `Tokens`, `Requests`, `Bytes`) as trailing scope arguments on their handle kinds, and a budgeted handle SHALL be assignable only to a slot that declares every budget it carries, each no larger. A malformed budget SHALL be rejected by the validator.

#### Scenario: A child declares a smaller call budget
- **WHEN** a parent routes `LLMClient<inference, Calls<'5'>>` to a child slot declared `LLMClient<inference, Calls<'3'>>`
- **THEN** the composition validates

#### Scenario: A child declares a larger call budget
- **WHEN** a parent routes `LLMClient<inference, Calls<'3'>>` to a child slot declared `LLMClient<inference, Calls<'5'>>`
- **THEN** the validator rejects the composition as a widening

### Requirement: Budgets are metered, not copied, at composition
A child's budget SHALL draw on its parent's meter, so the calls, tokens, requests or bytes spent by a whole sub-graph never exceed the budget the parent was granted.

#### Scenario: The child spends the parent's budget
- **WHEN** a parent granted `Calls<'3'>` routes it to a child that makes four calls
- **THEN** the fourth call is refused with `BudgetExhausted`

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
