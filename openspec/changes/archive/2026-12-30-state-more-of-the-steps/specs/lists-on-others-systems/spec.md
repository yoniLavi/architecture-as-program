## ADDED Requirements

### Requirement: What is promised of a kind of step has a source
A contract line that rests on the kind of a step, and not on a setting's value, SHALL name the file of the product's published code that it rests on, at a stated version, and the settings under which it holds. A step to which those conditions do not apply SHALL be left open.

#### Scenario: A step whose settings change what it gives
- **WHEN** a kind of step gives one result under one setting and may give none under another
- **THEN** the promise is made for the first alone, and a step with the second stays open

#### Scenario: A setting that is worked out as the workflow runs
- **WHEN** a condition of a promise rests on a setting that holds an expression
- **THEN** no promise is made

#### Scenario: A step that goes on after an error, or runs once for several items
- **WHEN** a step is set to go on after an error, to give something always, or to run for the first item alone
- **THEN** no promise is made of it

#### Scenario: Hand-written code
- **WHEN** a step holds code that somebody wrote, or is of a kind that is not published
- **THEN** no promise is made of it

### Requirement: Each promise is tried on the product's own code
Each promise SHALL be tried by running the published code of the step on made-up input, with stand-ins for its services and without a network. What was tried SHALL be recorded, and a promise that was only read and not tried SHALL be named as such.

#### Scenario: A promise that is wrong
- **WHEN** a promise says more than the code does in a case that is tried
- **THEN** the trial fails and names the promise

#### Scenario: A promise that is taken away
- **WHEN** a promise is removed from the table
- **THEN** a test fails that needs neither the product's code nor a network

### Requirement: The worth of stating more is measured on the same workflows
The report SHALL give the share to read with the promises and without them, by the same rules otherwise, and with each sort of promise alone. It SHALL say that the workflows had been seen before the promises were written, wherever that is so.

#### Scenario: Earlier figures
- **WHEN** the promises are not asked for
- **THEN** the lists of every workflow are those of the earlier record

#### Scenario: A gain on workflows that were seen
- **WHEN** the share falls on the workflows from which the kinds of step were chosen
- **THEN** the report calls the figure exploratory, and does not give it as one for the library

### Requirement: The report says what stating more does not reach
For each step that stays on a list, the report SHALL say what kind of step it is and which of the two promises it lacks.

#### Scenario: A step that hands on a service's answer
- **WHEN** a step gives exactly one result, and what it hands on is what a service answered
- **THEN** it is counted as lacking the second promise alone
