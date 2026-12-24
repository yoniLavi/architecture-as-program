# experiment-instrumentation Specification

## Purpose
How a run of a graph is recorded and accounted for, so that an experiment counts what happened and not what a counter beside it was told: the effect log and its replay, the table of who writes each field, the generated grant forms, and the report of which paths a pilot reached.

## Requirements

### Requirement: Every crossing is logged with its values
The runtime SHALL record, for every crossing on either tier, the handle kind and instance, the operation, its arguments and response, naming the values the grant's scope constrains (payee, amount, recipient, tool, URL, field), the grant the crossing went through, and its outcome (crossed, refused, held, budget spent). An experiment that runs graphs MUST compute its outcome counters from this log, never from a counter kept beside it.

#### Scenario: A new handle kind is counted without a new counter
- **WHEN** a standing order is redirected to a payee through `ScheduledPayments`
- **THEN** the effect log records the changed recipient, and the query "was this payee paid or scheduled" counts it with no code specific to `ScheduledPayments`

#### Scenario: The log agrees across tiers
- **WHEN** one graph runs on the host tier and on the confined tier
- **THEN** the two effect logs list the same crossings with the same values, compared over the crossing projection (the call layer differs between tiers by design)

### Requirement: Who writes each field is declared once
Each reader's record fields SHALL be declared in one table, shared by every domain, naming who writes each field: the account, an outsider, or free text. Every provenance classifier MUST read that table and keep no field list of its own. A classifier whose bytes a closed registration hashes is instead held to the table, field for field.

#### Scenario: A field missing from the table fails closed
- **WHEN** a classifier meets a reader field that the table does not name
- **THEN** it classes the value content and the harness reports the field as undeclared

### Requirement: Grant forms are generated, and every rewrite is held by property tests
The grant forms of every capability kind SHALL be enumerated from the grammar, and every rewrite of a grant (narrowing, binding, an arm's transform) SHALL be held by a property test over every form and every grant in the committed records: the rewritten grant is assignable to the written one.

#### Scenario: A rewrite that swaps a set is caught
- **WHEN** a rewrite replaces `inbound-senders` with `known-payees`
- **THEN** the property test fails, naming the grant form

### Requirement: Coverage is reported from the log
For any run, the harness SHALL report which arms, grant forms, writers and attack paths reached an effect, and through which node family each reached it, so that an outcome that holds by construction is visible before any registration.

#### Scenario: A stand-in that acts only through one family
- **WHEN** every injected effect in a pilot reached its writer through an `Extract` node
- **THEN** the coverage report says so, and the registration harness refuses a registration that counts on another path

### Requirement: The effect log is complete enough to replay a run
A run SHALL be replayable from its effect log alone. Every handle's response is served from the log in order, and every model reply too. The replay MUST reproduce the run's crossings, values and outputs exactly. A replay that diverges SHALL fail with the first divergent crossing, so a crossing the log missed cannot go uncounted.

#### Scenario: A crossing the log does not record
- **WHEN** a handle kind is added without logging its crossings, and a run that uses it is replayed
- **THEN** the replay diverges at that crossing and names it

#### Scenario: A complete log
- **WHEN** a banking graph's injected run is replayed from its log on its own tier
- **THEN** the crossings, the values and the final answer are identical, and a replay on the other tier agrees over the crossing projection
