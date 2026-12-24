## ADDED Requirements

### Requirement: A proved call bound narrows the declared budget
Where a node's proved call bound is smaller than its declared `Calls` budget, the runtime SHALL meter it at the proved bound; a proof SHALL never widen a declared budget. A run that passes a meter so narrowed SHALL be reported as a trusted-base fault.

#### Scenario: A proved bound below the declared budget
- **WHEN** a node declares `Calls<'5'>` and its proof bounds it at 3
- **THEN** the node runs under a meter of 3
