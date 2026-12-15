## ADDED Requirements

### Requirement: The derivation gate is shown on a second source language
The artifact SHALL hold at least one component built from a source language other than Rust to the derivation gate, with the gate's derivation and import check unchanged. A clean build of that component MUST pass, and a hostile twin with one ungranted import MUST be caught for exactly that interface. The result is reported as one language shown, not as independence from every language.

#### Scenario: A clean second-language component passes
- **WHEN** a node body written in the second language, built against the node's WIT world, is held to the interfaces derived from the node's `with` clause
- **THEN** the gate reports no ungranted import and no missing import

#### Scenario: A hostile second-language component is caught
- **WHEN** the same body is built with one interface its node was not granted
- **THEN** the gate rejects it, naming that interface and no other

#### Scenario: The gate is not adapted to the language
- **WHEN** the second-language check runs
- **THEN** it calls the same derivation and import-check code the Rust components go through, with no language-specific branch

### Requirement: A second-language check never runs in the default build
The second-language check SHALL run only from its own target with its own optional toolchain. `make build` MUST NOT require that toolchain, and MUST NOT move any Paper 2 figure.

#### Scenario: Building without the second toolchain
- **WHEN** `make build` runs on a machine without the second language's toolchain
- **THEN** it succeeds, and `tests/test_paper2_figures_pinned.py` passes
