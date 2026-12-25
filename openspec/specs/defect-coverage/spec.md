# defect-coverage Specification

## Purpose
How the programme measures what share of the defects in node bodies a graph's statements can say
anything about: under a named version of the vocabulary, with the size counted before the classes,
statements checked on held-out cases, and defects made by our own operators told apart from the
mutation tool's. It measures what could be stated, not what is caught. Created by archiving
`second-coverage-run` on 26 December 2026.

## Requirements

### Requirement: Coverage is computed under a named vocabulary version
The coverage measure SHALL be computed under a named vocabulary version, and every version once used in a closed notebook entry SHALL stay reproducible: the same mutants, cases and observations SHALL give the same classes under it after any later widening of the vocabulary.

#### Scenario: Entry 02's classes under its own vocabulary
- **WHEN** entry 02's committed banking observations are classified under V0 after V1 is added
- **THEN** every mutant gets the class its committed record holds

#### Scenario: The same defects under two versions
- **WHEN** a run is classified under V0 and V1
- **THEN** each mutant has a class under each, and no mutant is covered under V0 and not under V1

### Requirement: Candidate statements come from the grammar alone
The candidate statements for a node SHALL be enumerated from the version's grammar over the node's signature and graph, with literals only from types, the graph's own contracts, 0, and, for a call bound, the reference's own maximum, which SHALL be reported apart. A statement the version's grammar does not parse SHALL be refused.

#### Scenario: An atom outside the version
- **WHEN** a guarded atom is offered as a candidate under V0
- **THEN** it is refused as outside that version's vocabulary

### Requirement: Families are counted before any defect is classified
A run SHALL observe its defects and count, per field family, the functions with a silent defect, and SHALL record that count before any defect is classified. Classification SHALL refuse to start until that record is committed.

#### Scenario: Classification before the count
- **WHEN** classification is started on a set with no committed family count
- **THEN** it refuses, and nothing is classified

#### Scenario: The count reveals no coverage
- **WHEN** the family count is recorded
- **THEN** it holds the number of functions and defects per family and no class, atom or coverage figure

### Requirement: Passed-through values are those a body sent
In a run registered under this definition, the family of values passed through SHALL hold only a difference in an argument a body sent across a crossing that is not a model call. A difference in what a service answered SHALL be its own family.

#### Scenario: A defect only in a service's answer
- **WHEN** a mutant differs from its reference only in a value it read from a service
- **THEN** it falls in the family of what a service answered, and not in values passed through

### Requirement: Overfitting is measured by hold-out
For each node, the strongest statable specification SHALL also be fitted on a registered half of the node's cases and checked on the other half, and the run SHALL report the share of fitted atoms that fail on the held-out half and the coverage that rests on them.

#### Scenario: An atom true only of the cases tried
- **WHEN** a fixture's reference satisfies an atom on its fitted half and breaks it on the held-out half
- **THEN** the atom is reported as failing hold-out, and the defects it alone covers are reported apart

### Requirement: Operators we wrote are told apart from the tool's
Where a set is seeded by rules written in this repository as well as by an independent mutation tool, each mutant SHALL carry its operator, and every count, coverage and belief over that set SHALL be given for all its mutants and for the tool's alone. A rule SHALL be applied wherever it applies, with nothing left out by hand, and a set registered in a closed entry SHALL keep the operators it was registered with.

#### Scenario: A set seeded by both
- **WHEN** a set's record is made
- **THEN** it holds the figures for both operators together, and beside them those for the tool's mutants alone

#### Scenario: A rule applied to every argument
- **WHEN** the argument rules are applied to a writer
- **THEN** every argument of every writing call is emptied, and each with a later argument of its type is swapped with the next
