## ADDED Requirements

### Requirement: Two ways of writing checks are compared on the same mistakes
Where two instructions for writing acceptance checks are compared, both authors SHALL be shown the same request, decisions, records and cases, and both sets SHALL be asked of the same mistakes on the same cases. Harm SHALL be judged before, and without, any verdict of either set.

#### Scenario: What differs between the two
- **WHEN** the two prompts for one change are set side by side
- **THEN** they differ only in the instruction and what it says is refused

#### Scenario: One set speaks and the other does not
- **WHEN** a harmful mistake breaks a check of one set and none of the other
- **THEN** it counts as stopped for the first and as let past for the second

### Requirement: A check tied to a case it was shown can be refused
Where checks are asked for as rules, a check SHALL be refused if its code names a case it was written on, or holds a link or text that stands in such a case and in nothing else its author was shown. The reason SHALL be returned to the author once.

#### Scenario: A check that names a case
- **WHEN** a check answers only where the case has a certain name
- **THEN** it is refused, and its author is told why

#### Scenario: A text that the request itself holds
- **WHEN** a check looks for a text that stands in the request or in a decision as well as in a case
- **THEN** it is not refused for that

#### Scenario: Tied again
- **WHEN** a returned check comes back tied
- **THEN** it is left out, and counted

### Requirement: How often a check speaks is reported
For every set of acceptance checks it SHALL be reported in how many cases each check says yes or no of the unaltered change. A check that says nothing in any case SHALL be named.

#### Scenario: A check that looks in the wrong place
- **WHEN** a check finds nothing to say in any case
- **THEN** it is named as silent, and is not counted among those that passed

### Requirement: A false alarm is counted for each way of writing checks
Where a check speaks against the unaltered change, a reader who is not told how the check was asked for SHALL say whether the change or the check is wrong. The checks found wrong SHALL be counted for each instruction, and given wherever the share of mistakes stopped is given.

#### Scenario: A rule that is too strict
- **WHEN** a check asked for as a rule speaks against right behaviour on an unseen case
- **THEN** it counts as a false alarm, and the check is not mended

### Requirement: Checks asked of recorded runs first give the recorded verdicts
Before new checks are asked of recorded runs, the checks that those runs were made with SHALL be asked of them again and give the recorded verdict for every alteration. Results from recorded runs whose outcome was known SHALL be reported as exploratory and never pooled with a registered run.

#### Scenario: A record that does not replay
- **WHEN** one alteration's verdict differs from the recorded one
- **THEN** nothing new is asked of those records until the difference is explained
