## MODIFIED Requirements

### Requirement: The demonstrator ships a reproducible evaluation artifact
The repository SHALL produce, on demand, a reproducible evaluation artifact that consolidates the
demonstrator's evidence: the accept/reject verdicts of the graph-mutation corpus, the capability-boundary
overhead measurements, and the prompt-injection attenuation outcome across the host and sandbox enforcement
tiers.

#### Scenario: The artifact is generated rather than hand-maintained
- **WHEN** the artifact's contents are produced
- **THEN** The artifact SHALL be generated from the existing corpus, benchmark, and demonstration rather than
  hand-maintained, so its contents cannot drift from the code that produces them.

#### Scenario: The artifact bounds what it shows
- **WHEN** the artifact reports the corpus and the two tiers
- **THEN** The artifact SHALL state that the corpus is curated and illustrative and SHALL report both tiers
  honestly, so it cannot be read as a soundness proof or a stronger guarantee than the demonstrator provides.

#### Scenario: The evaluation artifact is generated on build
- **WHEN** the corpus build runs
- **THEN** the evaluation's pins run, and the artifact is not produced: since 21 November 2026 it is
  generated on demand (`make evaluation`, or a draft of a paper that typesets from it), from the corpus,
  benchmark, and demonstration
- **AND** when produced, it reports the corpus accept/reject counts, the overhead figures, and the
  host-vs-sandbox tier outcomes

#### Scenario: The artifact does not overclaim
- **WHEN** a reader consults the evaluation artifact
- **THEN** it states the corpus is curated and illustrative and reports the host tier's escapes as a recorded
  gap alongside the sandbox tier's confinement

## ADDED Requirements

### Requirement: The build runs the evaluation's pins without measuring
The corpus build SHALL run every pin of the evaluation (corpus verdicts and reason classes, the
graph-to-binary derivation and its negative controls, the injection traces, the tier table) and SHALL NOT
take the overhead measurement or write the evaluation artifact, because no served paper typesets a
measurement and the measurement is a fact about the machine. Neither SHALL the test suite the build runs.

#### Scenario: The build on any machine
- **WHEN** `make build` runs on a machine whose crossing cost would fall outside the band
- **THEN** the build is unaffected, and a broken pin still fails it

#### Scenario: A real measurement is asked for
- **WHEN** a figure from the measurement will be typeset, or a test is run with `AAP_MEASURE=1`
- **THEN** the overhead is measured, and the band is enforced where the artifact is written
