# lists-on-others-systems Specification

## Purpose
Says how a workflow that others made is turned into a graph the checker can read, and how the share of its steps that would have to be read is measured, so that the figure is not one about our own designs.

## Requirements

### Requirement: A workflow is translated by fixed rules
The translator SHALL turn a workflow into a graph that the validator accepts, by written rules and with no judgement on a single workflow. A contract line SHALL be written only for what a setting of the workflow states, or for what its kind of step is known to do. Where a rule is in doubt, the value SHALL be left open.

#### Scenario: A value that is passed on
- **WHEN** a setting is a path into an earlier step's output
- **THEN** the graph states an equality with that field

#### Scenario: A value that is computed
- **WHEN** a setting holds an expression that does more than pass values on, or the step is hand-written code
- **THEN** the graph fixes nothing of it, and the step decides it

#### Scenario: A model that chooses among tools
- **WHEN** a step lets a model call tools
- **THEN** that step is on the list for every tool's destination, whatever the tools' settings fix

### Requirement: What cannot be translated is refused and counted
The translator SHALL refuse a workflow that the language cannot express, with a reason, and SHALL NOT drop or simplify a step to make it fit. The report SHALL give the refusals by reason and size beside every figure.

#### Scenario: A loop
- **WHEN** a workflow leads back to an earlier step
- **THEN** it is refused as a loop, and is counted

#### Scenario: Most are refused
- **WHEN** more than half of the sample is refused
- **THEN** the report's reading is "refused", which says that no figure is claimed for the library

### Requirement: The share to read is measured under a registration
The sample, the rules, the outcomes and what each result would mean SHALL be registered and approved before the sample is fetched. No workflow used to build the translator SHALL be in the sample.

#### Scenario: A rule that changes afterwards
- **WHEN** a rule is changed after the sample was fetched
- **THEN** it is reported as a deviation, with the figures before and after

### Requirement: The figures say what shortened a list
For each destination the report SHALL give the share by the wiring alone, the share with contracts, and what put each step on the list, and SHALL give the shares by size of workflow.

#### Scenario: Contracts that shorten nothing
- **WHEN** the list with contracts is as long as the wiring's
- **THEN** the report says so for that destination, and the summary counts it

### Requirement: Others' work is not republished
The repository SHALL hold only a workflow's number, its hash, its size, the reasons for refusal and the figures. It SHALL NOT hold a workflow's name, texts or author.

#### Scenario: A build on another machine
- **WHEN** the figures are rendered where the fetched workflows are absent
- **THEN** they are rendered from the committed records, and are the same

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

### Requirement: The worth of a statement is measured before it is built
Before a new kind of statement is added to the contract language for the sake of shorter lists, its worth SHALL be measured on the translated workflows, alone and with the others. The figure SHALL be called exploratory where the workflows had been seen.

#### Scenario: Statements that work only together
- **WHEN** a statement shortens little alone and more beside another
- **THEN** the report gives both figures, and names neither as the cause

### Requirement: What a step uses is tried by changing the rest
A condition under which a step is said to use only the fields that its settings name SHALL be tried on the product's own code, by changing every other field. What the step sends and gives SHALL stay the same, but for what it hands on.

#### Scenario: A step that falls back to all that came in
- **WHEN** a step sends the whole input in some case, whatever its settings name
- **THEN** the trial fails for the condition that admits that case
