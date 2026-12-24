## ADDED Requirements

### Requirement: Budgets are metered, not copied, at composition
A child's budget SHALL draw on its parent's meter, so the calls, tokens, requests or bytes spent by a whole sub-graph never exceed the budget the parent was granted.

#### Scenario: The child spends the parent's budget
- **WHEN** a parent granted `Calls<'3'>` routes it to a child that makes four calls
- **THEN** the fourth call is refused with `BudgetExhausted`
