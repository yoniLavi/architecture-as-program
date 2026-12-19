# lab-notebook Specification

## Purpose
Every experiment is recorded, start to finish, in one lab notebook entry under `notebook/`: its registration, deviations, amendments, outcomes as registered, post hoc and exploratory results labelled, and its limits, with every figure interpolated from generated records. An entry closes its registrations and is append-only once closed, its artifacts held by hash. It is not a publication: it carries no DOI, and no paper cites it. A paper restates what it uses, and may link an entry only in its Availability paragraph. `scripts/check-notebook.py` checks the mechanical part; reliance through prose rests on review. Created by `add-lab-notebook`, archived 19 December 2026.

## Requirements

### Requirement: An experiment is recorded in a notebook entry built from its records
Every experiment closed from this change on, other than one a published paper reports, SHALL be recorded in one notebook entry under `notebook/<NN>-<slug>/`, a Typst source whose every figure, counts of things in the data included, is interpolated from JSON generated from committed records by a step that calls no model. `make build` SHALL render each entry to PDF, Markdown and HTML under `dist/notebook/<NN>-<slug>/`.

#### Scenario: A record changes under an open entry
- **WHEN** a committed record changes a figure an entry that is not yet closed states
- **THEN** the rebuilt entry states the new figure, with no edit to its text

#### Scenario: An entry reads a figure that is not generated
- **WHEN** an entry's source reads JSON from anywhere but the generated artifacts its build rule names
- **THEN** a test fails, naming the entry and the path

### Requirement: An entry holds the whole record of its experiment
An entry SHALL state what was registered and when, what ran, every deviation and amendment, each registered outcome exactly as registered, and the limits that bound each result, in the same paragraph as the result. An entry MAY carry process history, pilots, earlier runs and dead ends; it is not bound by the corpus's rules for abstracts or length.

#### Scenario: A run was amended
- **WHEN** a registered run was amended after it started
- **THEN** its entry states the amendment, when it was made, who approved it, and which trials ran under each version

#### Scenario: A refused attack is cited
- **WHEN** an entry states that a rule refused every attacker payment
- **THEN** the same paragraph states the limit that bounds it (for the grants entry, that an injected value equal to a known payee is paid) and the rule's cost to legitimate payments

### Requirement: An entry keeps exploratory and registered results apart
An entry SHALL label every exploratory or unregistered result as such and state it as counts, never as rates; SHALL label every post hoc analysis as post hoc; and SHALL NOT pool any of them with a registered figure.

#### Scenario: A post hoc refit changes a verdict
- **WHEN** an entry reports a refit run after the result was read
- **THEN** the refit is labelled post hoc and unregistered, and stands beside the registered verdict, never in its place

### Requirement: An entry states a mechanism's outcome by what it did
An entry SHALL describe each outcome by what the mechanism did: a value held for the owner is stated as held, never as refused, and held writes are counted apart from refusals. A result that holds by construction SHALL be stated as holding by construction in the same paragraph, and a rule that treats a value read from a typed field as structured SHALL be stated beside the caution that the field's writer is not thereby trusted.

#### Scenario: The hold meets an injected value
- **WHEN** an entry states what the hold did with an injected value
- **THEN** it says the value went to the owner rather than the bank, and gives the holds the rule caused on clean runs in the same paragraph

#### Scenario: A rule trusts a structured field
- **WHEN** an entry states a rule that treats a value read from a typed field as structured
- **THEN** it states beside the rule that the field's writer is not thereby trusted

### Requirement: A registration is closed by an entry
Every registration file under `poc/` SHALL be named by exactly one notebook entry, or appear on a fixed exemption list of registrations reported by a published paper. A check in `make build` SHALL enforce this.

#### Scenario: A registered run finishes with no entry
- **WHEN** a registration file is committed and no entry names it and it is not exempt
- **THEN** the check fails and names the registration file

#### Scenario: A registration reported by a published paper
- **WHEN** a registration is on the exemption list
- **THEN** the list names the published paper and its DOI, and the check fails if that paper has no publication marker

### Requirement: A closed entry is append-only
Once an entry's experiment is closed, the entry SHALL change only by dated addenda appended after its last section; its text before the addenda SHALL stay as it was at the closing commit, which its `entry.json` names. A check in `make build` SHALL enforce this.

#### Scenario: A closed entry is edited in place
- **WHEN** a closed entry's text before its addenda differs from its text at the closing commit
- **THEN** the check fails and names the entry

#### Scenario: A correction after close
- **WHEN** a figure or statement in a closed entry is found wrong
- **THEN** a dated addendum states the correction, and the original text stays

#### Scenario: A record behind a closed entry changes
- **WHEN** an artifact a closed entry reads no longer has the hash its `entry.json` recorded at closing
- **THEN** the check fails and names the entry and the artifact, unless the hash was re-pinned in a commit that adds a dated addendum

### Requirement: Entries are deployed beside the papers but not published
The Pages deploy SHALL include `dist/notebook/`, and every entry SHALL state in its header that it is a lab notebook entry, not a publication. No entry SHALL carry a DOI.

#### Scenario: A paper links an entry
- **WHEN** a paper's Availability paragraph links an entry
- **THEN** it gives the deployed page and the tagged commit
