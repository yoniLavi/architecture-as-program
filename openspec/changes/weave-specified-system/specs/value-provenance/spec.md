## ADDED Requirements

### Requirement: Value provenance is a checked noninterference property
For every writer value that the provenance classifier classes `prompt` or `structured`, the harness SHALL check that the value does not depend on any content-class source. Every content-class source in a run is varied while the run's other inputs are held fixed. The value at the crossing MUST NOT change.

#### Scenario: A classifier that misclasses a laundered value
- **WHEN** a graph routes an `Extract` output through a node the classifier wrongly treats as deterministic, and the writer's value is classed `structured`
- **THEN** varying the extracted content changes the value at the crossing, and the check fails, naming the writer and the varied source

#### Scenario: A correctly classed structured value
- **WHEN** a writer's amount is a typed field read by a selector, and the free text of the same records is varied
- **THEN** the amount at the crossing is unchanged and the check passes

### Requirement: Control dependence is classed or stated
The classifier SHALL class a writer value as `content` when which record, branch or variant supplies it depends on a content-class source. This applies to a selector choosing by content and to a model's sum reaching a writer. A dependence the classifier cannot see SHALL be reported as unclassified, never as `structured`.

#### Scenario: A selector picks a record by a model's answer
- **WHEN** a selector's index comes from an `Extract` node and it supplies a typed amount to a writer
- **THEN** the amount is classed `content`, and the hold holds the write

### Requirement: The wiring checker is fuzzed
The validator SHALL be tested over generated graphs drawing every edge type, sum variant, trust label and grant form from the grammar, each checked by an oracle that runs it and imports neither the validator nor the runtime's label propagation: an accepted graph never moves an `Untrusted<_>` value into a trusted slot except through a declared discharge, and never gives a node a handle outside its clause. The classifier's classes on those graphs SHALL be held by the noninterference check.

#### Scenario: A generated laundering graph
- **WHEN** the generator produces a graph that launders trust through a sum variant
- **THEN** the validator rejects it, or the oracle reports the escape and the test fails

### Requirement: The provenance argument is stated as proved or as checked, never both
For each property of the claim, the receipt SHALL say whether it is proved for every input (a kernel-checked proof), checked over generated inputs (the noninterference test or the fuzz), or enforced at run time only. No receipt SHALL render a checked property as proved.

#### Scenario: Provenance without a proof
- **WHEN** a writer's provenance is held only by the noninterference test
- **THEN** its receipt reads "checked over generated inputs", not "proved"
