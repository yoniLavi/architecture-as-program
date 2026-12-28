## ADDED Requirements

### Requirement: Harm is looked for on cases that the checks' author never saw
In a run on unseen cases, whether a mistake does harm SHALL be judged on cases whose writer was shown no acceptance check, contract, code or earlier case. Whether it was stopped before release SHALL be decided on the first cases alone.

#### Scenario: A check that would speak on a new case
- **WHEN** a mistake breaks no check on the first cases and breaks one on a new case
- **THEN** it counts as not stopped before release, and what the check said is given beside the result

#### Scenario: A mistake that the first cases never showed
- **WHEN** an alteration did nothing different on the first cases and does harm on a new one
- **THEN** it counts as not stopped, and is also counted apart as never shown

#### Scenario: A new case that repeats a first one
- **WHEN** a new case has the same inputs and surroundings as a first case
- **THEN** it is dropped before any alteration is run, and counted

### Requirement: What the same checks say on the unseen cases is given too
Where a result reads "stopped" from the cases that the checks were written on, the share of the same mistakes that the same checks and contracts would let past on the unseen cases SHALL be given wherever that result is. It SHALL be said how many of the checks name a case or an item that they were written on.

#### Scenario: Checks that know only their own cases
- **WHEN** the checks stop most mistakes on the first cases and fewer of the same mistakes on the unseen ones
- **THEN** both shares are given together, and neither is given as how well the checks work in general

#### Scenario: A later run registers it
- **WHEN** another run on unseen cases is registered
- **THEN** that share is one of its outcomes

### Requirement: What a contract stops in use is given apart
Of the mistakes that nothing stopped before release, the share that a contract stops on a new case SHALL be given apart from the share stopped before release. It SHALL be said for how many the wrong call had been made before the stop.

#### Scenario: A stop that comes after the call
- **WHEN** a contract fails on what a node sent
- **THEN** the stop is counted, and is named as one that came after the call

### Requirement: Equal effects count once
In a run on unseen cases, alterations that do the same on the new and on the first cases SHALL count as one mistake in the main result. The result with every alteration counted SHALL be given beside it.

#### Scenario: Thirteen alterations with one effect
- **WHEN** thirteen alterations of a change do the same on every case of both sets
- **THEN** they are one mistake in the main result and thirteen in the one beside it

### Requirement: The two versions on a page differ only by the alteration
Two versions that are shown side by side SHALL be run so that nothing differs between them but the alteration, or for a control the wording of the stand-in's answers.

#### Scenario: A number that a process makes up
- **WHEN** a node's output depends on a value that differs with each start of the program
- **THEN** both versions are run with that value fixed, and running a version twice in two processes gives the same record
