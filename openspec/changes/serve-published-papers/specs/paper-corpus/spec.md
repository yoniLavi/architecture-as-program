## RENAMED Requirements

- FROM: `### Requirement: A published frozen paper is served from its published artifacts`
- TO: `### Requirement: A published paper is served from its published artifacts`

## MODIFIED Requirements

### Requirement: A published paper is served from its published artifacts
Every published paper, frozen or versioned, SHALL carry a machine-readable publication marker recording its
identifier, its record, its publication date, the source commit it was published from, the record's own
checksum of the published file, and a checksum for every artifact the corpus serves for it. The published
PDF SHALL be the record's file byte-for-byte.

#### Scenario: The build copies a published paper's artifacts
- **WHEN** the corpus builds a published paper
- **THEN** The build SHALL serve those stored artifacts rather than regenerate them, so that no shared build
  input — filter, citation style, bibliography, toolchain version, or a measurement re-taken on the build
  machine — can alter what readers of a published paper receive.

#### Scenario: The freeze guard checks the stored artifacts
- **WHEN** the freeze guard runs over a published paper
- **THEN** The freeze guard SHALL fail the build if a stored artifact is missing, differs from its recorded
  checksum, or is present but unlisted, or if the published PDF no longer matches the record's checksum.

#### Scenario: A derived web rendering is regenerated
- **WHEN** a derived web rendering of a published paper would change
- **THEN** Derived web renderings of a published paper MAY be regenerated at most by a deliberate,
  author-approved act recorded with the paper (its errata record if frozen, its publication marker if
  versioned), and SHALL NOT change as a side effect of any other change.

#### Scenario: A versioned paper publishes a new version
- **WHEN** a versioned published paper's new version is published
- **THEN** its stored artifacts and its marker's version, record and checksums SHALL change together in one
  commit, and until then its served artifacts remain those of the published version

#### Scenario: A published paper's source is revised before a new version
- **WHEN** a versioned paper's source is edited before its new version is published
- **THEN** the served artifacts are unchanged, and the revision builds only to a draft location that is not
  deployed

#### Scenario: A shared build input changes
- **WHEN** a filter, citation style, bibliography entry, or toolchain version used by the living papers changes
- **THEN** every published paper's served PDF, Markdown, HTML, and figures are byte-identical to its stored
  artifacts, because the build copies rather than regenerates them

#### Scenario: A stored artifact is altered
- **WHEN** a stored artifact of a published paper differs from the checksum in its publication marker, is
  missing, or an unlisted file appears beside it
- **THEN** the freeze guard fails the build

#### Scenario: The served PDF is the record
- **WHEN** the corpus is built
- **THEN** each published paper's PDF has the checksum the publication record states for its file
