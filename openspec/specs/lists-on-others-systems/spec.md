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
