## ADDED Requirements

### Requirement: A paper never cites the lab notebook
A paper SHALL NOT cite a notebook entry: no bibliography entry may point into the notebook, and no claim may rest on an entry. A paper MAY link an entry as supporting material in its Availability paragraph only. A check in `make build` SHALL enforce the mechanical part; that no claim rests on a linked entry stays on review.

#### Scenario: A bibliography entry points into the notebook
- **WHEN** `citations.bib` holds an entry whose URL or note names a notebook path
- **THEN** the check fails and names the entry

#### Scenario: A paper links an entry outside its Availability paragraph
- **WHEN** a paper's source names a notebook path anywhere but its Availability paragraph
- **THEN** the check fails and names the paper and the line

### Requirement: A paper restates every result it relies on
A paper SHALL state each result it relies on in its own text, with its figures interpolated from the generated artifacts, and SHALL carry with it the registration, deviations and limits its argument needs. A reader SHALL NOT need a notebook entry to judge a claim the paper makes.

#### Scenario: A paper reports a registered run
- **WHEN** a paper states a registered run's result
- **THEN** it states what was registered, the outcome as registered, and the limits that bound it, and none of these is left to an entry

### Requirement: Experiments do not imply papers
A paper SHALL be proposed for an argument, not for an experiment: an experiment is closed by its notebook entry, and a paper MAY draw on any number of entries or on none.

#### Scenario: A registered run finishes
- **WHEN** a registered experiment's run is complete
- **THEN** it closes with its notebook entry, and no paper is proposed on that account alone
