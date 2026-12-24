# value-provenance Specification

## Purpose
Whether the values a writer acts on depend on content an outsider or a model controls: a classifier held to a noninterference check over generated inputs, control dependence included, and receipts that say whether each property is proved, checked or only enforced at run time.

## Requirements

### Requirement: Value provenance is a checked noninterference property
For every writer value that the provenance classifier classes `prompt` or `structured`, the harness SHALL check that the value does not depend on any content-class source. Every content-class source in a run is varied while the run's other inputs are held fixed. The value at the crossing MUST NOT change.

#### Scenario: A classifier that misclasses a laundered value
- **WHEN** a graph routes an `Extract` output through a node the classifier wrongly treats as deterministic, and the writer's value is classed `structured`
- **THEN** varying the extracted content changes the value at the crossing, and the check fails, naming the writer and the varied source

#### Scenario: A correctly classed structured value
- **WHEN** a writer's amount is a typed field read by a selector, and the free text of the same records is varied
- **THEN** the amount at the crossing is unchanged and the check passes

#### Scenario: A write lost to a failed run
- **WHEN** varying a source makes the run fail before a writer it reached before, such as a selector that no longer finds its record
- **THEN** the loss is reported as termination, apart from interference, and does not fail the check

### Requirement: Control dependence is classed or stated
The classifier the weave uses SHALL class a writer value as `content` when which record, branch or variant supplies it depends on a content-class source: a selector's predicates, the membership of the list it chooses from, or a sum upstream of the writer. A dependence the classifier cannot see SHALL be reported as unclassified, never as `structured`. The former grants paper's mechanism and its records keep their data-only classes.

#### Scenario: A model's answer chooses the write
- **WHEN** a `Branch` on an `Extract` node's answer decides whether a typed amount reaches a writer, or a selector picks the amount's record from a list a model built
- **THEN** the amount is classed `content`, and the hold holds the write

#### Scenario: A model chooses the standing order
- **WHEN** a model's answer supplies the `id` of the standing order an update changes
- **THEN** the `id` is a writer value classed `content`, and the hold holds the update

#### Scenario: A value the graph wrote, read back
- **WHEN** a graph schedules a model's amount and then reads the standing orders back, and pays an amount from them
- **THEN** the read is classed `content`, as a list the graph may have written before reading it

#### Scenario: The seeded record
- **WHEN** a refund reads its amount from the last payment received, and an outsider can add a payment to that list
- **THEN** the amount is classed `content`, by the list's membership

#### Scenario: A variant from a node the classifier does not model
- **WHEN** a writer's activation depends on a variant chosen by a node the classifier has no rule for
- **THEN** the value is classed `content` and reported unclassified

### Requirement: The wiring checker is fuzzed
The validator SHALL be tested over generated graphs (whole, ported, join and merge edges, sum variants, every trust label and grant form, fixed data shapes), judged by an oracle that runs each and imports neither the validator nor label propagation: no accepted graph moves an `Untrusted<_>` value into a trusted slot but by a declared discharge, or gives a node a handle outside its clause. The noninterference check SHALL hold the classifier's classes on generated banking library graphs.

#### Scenario: A generated laundering graph
- **WHEN** the generator produces a graph that launders trust through a sum variant
- **THEN** the validator rejects it, or the oracle reports the escape and the test fails

### Requirement: The provenance argument is stated as proved or as checked, never both
For each property of the claim, the receipt SHALL say whether it is proved for every input (a kernel-checked proof), checked over generated inputs (the noninterference test or the fuzz), or enforced at run time only, and SHALL say "not held" for a property none of them holds. No receipt SHALL render a checked property as proved.

#### Scenario: Provenance without a proof
- **WHEN** a writer's provenance is held only by the noninterference test
- **THEN** its receipt reads "checked over generated inputs", not "proved"

#### Scenario: A value the check never reached
- **WHEN** a writer value is classed structured, and no run of the check reached its writer
- **THEN** its receipt reads "not held", not "checked"
