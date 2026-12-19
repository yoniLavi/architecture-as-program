# paper-corpus Specification

## Purpose
Define how the repository organises its written outputs as a longitudinal corpus of papers backed by a single
shared research artifact: where papers live and build, how a frozen paper stays faithful to the state it
records, how citation hygiene spans the corpus, and how the research methodology is documented.

## Requirements

### Requirement: Papers live in a per-paper corpus over a shared artifact
The repository SHALL organise its written outputs as a corpus of papers under a top-level `papers/`
directory, one sub-directory per paper, while the shared research artifact (graphs, scripts, runtime, tests,
and bibliography) SHALL remain at the repository root and back every paper. A paper's directory SHALL contain
its document sources; no paper SHALL require another paper's sources to build.

#### Scenario: A paper builds from the corpus
- **WHEN** the build runs
- **THEN** each paper under `papers/` produces its own output under `dist/papers/<id>/`
- **AND** the shared artifact at the repository root is used by the living paper(s) without being duplicated
  into their directories

#### Scenario: The bibliography is shared
- **WHEN** any paper cites a work
- **THEN** the citation resolves against the single top-level `citations.bib`

### Requirement: The founding vision paper is frozen and self-contained
The corpus SHALL contain the founding vision as a frozen paper that reflects the repository's state before the
executable demonstrator existed, dated as that document dated itself at the freeze point.

#### Scenario: A frozen paper builds only from its own inputs
- **WHEN** a frozen paper is built
- **THEN** A frozen paper SHALL be self-contained with respect to its inputs: it SHALL carry its own copies of
  the figures and figure sources it references as of the freeze, and its build SHALL read only those, so that
  later evolution of the shared artifact cannot alter it.

#### Scenario: A frozen paper changes only by errata or its one publication revision
- **WHEN** a frozen paper's text is changed
- **THEN** A frozen paper SHALL be changed only by dated errata, never by silent rewriting, with a single
  exception: a frozen paper MAY undergo **one editorial-and-metadata revision for the purpose of publication**
  (for example, posting it as a preprint).
- **AND** That revision SHALL change no **prediction, hedge, or argument** of the paper — none added, removed,
  strengthened, or weakened — and SHALL be otherwise limited to typographic, grammatical, phrasing,
  formatting, and publication-metadata changes, correction of factually wrong details that would otherwise be
  errata, and removal of incidental material that is out of place for the paper's scope (such as an
  implementation-progress note).

#### Scenario: The publication revision is concluded only by publication
- **WHEN** it is decided whether a frozen paper's single publication revision is concluded
- **THEN** The single publication revision SHALL be considered concluded only when the paper is actually
  published.
- **AND** Publication-day changes that cannot exist before the publication venue's record exists — the DOI or
  identifier of the record the paper is published under, and its licence statement — together with
  rendering-legibility fixes to pinned figure sources, MAY be applied as the concluding step of that same
  single revision, even when preparation and conclusion land as separate commits (for example because the
  publication venue changed between them).
- **AND** Each step SHALL be recorded in the paper's errata record, the paper SHALL be re-frozen at the final
  published commit, and it SHALL be errata-only thereafter.
- **AND** The paper SHALL NOT represent its revised text as byte-identical to the original freeze-point text
  where they differ.

#### Scenario: The frozen paper does not drift with the shared artifact
- **WHEN** the shared artifact changes after the freeze (for example, a canonical graph gains new content)
- **THEN** the frozen paper's rendered figures are unchanged, because it builds only from its own pinned
  inputs

#### Scenario: A correction to a frozen paper is recorded as errata
- **WHEN** a correction to a frozen paper is required
- **THEN** it is recorded as a dated erratum rather than an in-place rewrite of the frozen text

#### Scenario: A one-time editorial revision for publication preserves every prediction
- **WHEN** a frozen paper is editorially revised for publication as a preprint
- **THEN** the revision changes only typography, phrasing, formatting, publication metadata, and incidental
  out-of-scope material, adding, removing, strengthening, or weakening no prediction, hedge, or argument
- **AND** the paper is re-frozen at the published commit and is errata-only thereafter
- **AND** the revision is recorded, and the paper does not present its revised text as identical to the
  original freeze-point text where the two differ

#### Scenario: The publication revision concludes at the actual publication event
- **WHEN** the paper is published and its record's DOI exists only at publication time
- **THEN** stamping that DOI and licence into the title block, and fixing a rendering-legibility defect in a
  pinned figure source, are the concluding step of the same single publication revision, not a second revision
- **AND** the concluding step changes no prediction, hedge, or argument, is recorded in the errata record, and
  the paper is re-frozen at the published commit and errata-only thereafter

### Requirement: Citation hygiene accounts for the whole corpus
The citation checks SHALL treat the corpus as a whole: a bibliography entry SHALL be considered used if any
paper cites it, and each paper's cross-references SHALL still be validated individually so a broken reference
in one paper fails the build.

#### Scenario: An entry used by only one paper is not flagged as orphaned
- **WHEN** an entry in the shared bibliography is cited by one paper but not another
- **THEN** the orphaned-entry check does not flag it

#### Scenario: A broken reference in one paper fails the build
- **WHEN** a paper contains a cross-reference that does not resolve
- **THEN** that paper's build fails

### Requirement: The research methodology is documented honestly
The repository SHALL document its research methodology in a top-level record that states the division of
authority — human-directed, AI-executed, spec-driven through OpenSpec — and points to the git history and
change proposals as the evidence trail. The record SHALL NOT claim autonomous research.

#### Scenario: The methodology record states the division of authority
- **WHEN** a reader consults the methodology record
- **THEN** it identifies the human as the director who sets scope and decisions and the AI agent as the
  instrument that executes them, and references the git history and `openspec/changes/` as evidence

### Requirement: The demonstrator paper is in paper form and reports what the artifact establishes
The demonstrator paper SHALL be structured as a paper — an abstract, an introduction stating a falsifiable
central claim scoped to what the artifact substantiates, and design, implementation, evaluation,
predictions-and-outcomes, related-work, threats-to-validity, and conclusion sections. It SHALL preserve the
project's hedging discipline: a claim is stated in present tense only where the artifact backs it.

#### Scenario: The evaluation is drawn from the artifact, not transcribed
- **WHEN** the demonstrator paper's evaluation figures and verdicts are written
- **THEN** It SHALL include an evaluation section whose figures and verdicts are drawn from the generated
  evaluation artifact rather than hand-transcribed.

#### Scenario: The paper carries the condensed accounting
- **WHEN** the demonstrator paper accounts for the frozen vision
- **THEN** The demonstrator paper SHALL carry the corpus's predictions-and-outcomes accounting of the frozen
  vision, in condensed form: the protocol under which the vision was frozen at its last pre-build state, every
  prediction with its verdict, and the design corrections the artifact forced.

#### Scenario: Prompt-injection attenuation is positioned against the prior art
- **WHEN** the demonstrator paper claims prompt-injection attenuation
- **THEN** It SHALL position itself against the prior art for LLM-agent security, including capability- and
  provenance-based defences against prompt injection, wherever it claims prompt-injection attenuation.

#### Scenario: The demonstrator paper carries an artifact-sourced evaluation
- **WHEN** the demonstrator paper is built
- **THEN** it contains an evaluation section whose figures and verdicts come from the generated evaluation
  artifact

#### Scenario: The accounting has exactly one owner
- **WHEN** a reader looks for the predictions-and-outcomes accounting
- **THEN** it appears in the demonstrator paper, with every prediction of the frozen vision and its verdict,
  and no other paper restates it

#### Scenario: Prompt-injection claims engage the prior art
- **WHEN** the demonstrator paper claims prompt injection is attenuated
- **THEN** it cites and positions against existing capability- or provenance-based prompt-injection defences
  rather than claiming the problem is unaddressed

#### Scenario: Unproven claims stay hedged
- **WHEN** the paper states a property the artifact does not establish (for example, noninterference soundness)
- **THEN** that property is expressed conditionally rather than as an achieved result

### Requirement: Demonstration interfaces are reported as a mention, not as a contribution
A paper SHALL report a demonstration interface (such as the graph inspector) as a brief mention within the
section covering the underlying artifact, and SHALL NOT give it a dedicated section or list it as a
contribution. Any statement a paper makes about such an interface SHALL still correspond to a tested
requirement of the capability that provides it.

#### Scenario: An interface never raises a verdict
- **WHEN** the accounting records the verdict of a prediction
- **THEN** A demonstration interface SHALL NOT raise the verdict of any prediction in the
  predictions-and-outcomes accounting.
- **AND** Where an interface partially exercises a predicted capability, the verdict SHALL follow the
  underlying capability, and the interface MAY be noted alongside it.

#### Scenario: An interface gets a mention, not a section
- **WHEN** a paper reports a demonstration interface
- **THEN** it appears as a mention within an existing section, with at most one figure, and is absent from the
  contributions list

#### Scenario: A demo does not move a verdict
- **WHEN** the accounting records a prediction that a demonstration interface partially exercises (for example,
  the visual graph editor)
- **THEN** the verdict reflects the underlying capability — authoring, in that example — and the interface is
  noted rather than credited

### Requirement: No paper states that the artifact lacks a capability the artifact has
Every living paper SHALL describe the artifact's capabilities as they stand at build time, or
as they stood at a commit the paper names. A paper SHALL NOT state that the demonstrator lacks
a capability it has at the point the paper describes; where a capability exists but is weaker
than the corpus once anticipated, the paper SHALL state the *restriction* rather than the
absence.

#### Scenario: A paper reaches a fixed published state while the repository keeps growing
- **WHEN** a living paper is fixed at a commit, so that it can reach a published state while the
  repository keeps growing
- **THEN** A paper that names a commit SHALL say so once, where a reader orients, and SHALL name there
  the capabilities built since that it does not report, so that its statements of absence read
  as dated rather than current.
- **AND** The alternative, sweeping each absence into a restriction, would have moved verdicts in
  the accounting on evidence the paper does not present.

#### Scenario: The sweep is part of the change that lands a capability
- **WHEN** a change adds a capability
- **THEN** correcting every "the demonstrator has no X" claim in every living paper that describes the
  artifact at build time is part of that change, not a later sweep
- **AND** This closes the gap the corpus's other guards leave open. Interpolation prevents a
  *number* from drifting and pinned verdicts prevent a *mechanism* from silently regressing, but a
  sentence asserting an absence stays green forever after the thing is built.

#### Scenario: The sweep rests on review
- **WHEN** the corpus states what enforces this requirement
- **THEN** This requirement rests on review and no check enforces it.
- **AND** The evaluation harness guards only the *overstating* direction — a paper cannot claim what the
  artifact cannot do, because the harness runs the artifact — and there is no artifact against which to
  decide that a sentence understates.
- **AND** The sweep is therefore a step in any change that lands a capability, and the absence of a check on
  it SHALL stay stated rather than assumed.

#### Scenario: A newly built capability is swept through the prose

- **WHEN** a change gives the artifact a capability a living paper previously described as
  absent, undesigned, or unbuilt, and that paper describes the artifact at build time
- **THEN** that change also replaces each such statement with the capability's actual
  restriction, in every such paper

#### Scenario: A paper dated to a commit

- **WHEN** a living paper names the commit it describes
- **THEN** it says so once, where a reader orients, and names the capabilities built since
  that it does not report
- **AND** its statements of absence and its accounting verdicts are read as of that commit

#### Scenario: An accounting verdict reflects the artifact

- **WHEN** the accounting records a prediction as *conditional* or *not attempted*
- **THEN** no evidence for that prediction exists in the artifact at the point the paper
  describes; a prediction the artifact has partial evidence for is recorded as *partial* with
  its restriction stated

#### Scenario: The understating direction is known to be unguarded

- **WHEN** the corpus's drift guards are described, in documentation or in a paper
- **THEN** the overstating direction is attributed to the evaluation harness and the
  understating direction to the per-change sweep, rather than both being left to look checked

### Requirement: No paper states a measured magnitude in its own hand
No paper in the corpus SHALL state the magnitude of a measured figure — "tens of microseconds",
"single-digit milliseconds" — as hand-maintained prose. A magnitude is a claim about a measurement
exactly as the figure is, and a hand-typed magnitude beside an interpolated figure is the same defect
as a hand-typed count beside an interpolated one: it stays green while the data moves underneath it.
Such a magnitude SHALL be interpolated from the evaluation artifact.

#### Scenario: A paper that sources no measurement cites the one that does
- **WHEN** a later corpus paper refers to a measurement it does not itself source
- **THEN** A later corpus paper that does not itself source a measurement SHALL cite the published paper
  that does rather than state a magnitude in its own voice.

#### Scenario: A magnitude in the demonstrator paper is interpolated
- **WHEN** the demonstrator paper states the magnitude of a measured figure anywhere, including
  outside its evaluation section
- **THEN** that magnitude is interpolated from the evaluation artifact rather than typed

#### Scenario: The method paper cites rather than states a magnitude
- **WHEN** a later corpus paper (a methods paper, or a successor to the demonstrator) refers to the
  magnitude of a measurement the demonstrator paper sources
- **THEN** it cites the demonstrator paper for it and states no magnitude in its own voice

### Requirement: A falsifiable central claim rests on properties a reader can re-derive
The demonstrator paper's central claim SHALL be scoped to properties of the artifact that a reader can
re-derive from the repository. A single-machine wall-clock measurement, particularly one obtained by
differencing two timings, SHALL NOT be a component of the central claim, because it can be falsified by
the conditions of the reader's machine rather than by the artifact. Such a measurement SHALL be reported
as a supporting result in the evaluation section instead.

#### Scenario: The claim block excludes a fragile measurement
- **WHEN** a reader reads the demonstrator paper's central claim
- **THEN** every component of it is a property of the artifact, and the measured overhead is reported
  in the evaluation section rather than asserted in the claim

### Requirement: A stated limitation tracks the artifact's current behaviour
A limitation a paper states SHALL describe the artifact as it now behaves, not only a fault that has
since been corrected. Where a correction bounded a fault without removing the underlying weakness, the
paper SHALL state the residue and what now bounds it, so that a reader is not left believing a live
fragility was retired.

#### Scenario: A corrected fault does not conceal a live one
- **WHEN** a paper describes a measurement defect that was corrected
- **THEN** it also states whether the underlying fragility remains and what bounds it now

### Requirement: A revision preserves the hedging of the passage it revises
A revision of a passage stating an unproven property SHALL preserve that passage's hedging: the
conditional mood, and the tier restriction where a property holds only on the confined tier. Length
work SHALL NOT be paid for out of qualification. Where a rewrite cannot meet a length target without
weakening a hedge, the hedge SHALL win and the target SHALL be missed, because length is a target and
hedging is a claim.

#### Scenario: A passage of the demonstrator paper's design section is revised
- **WHEN** a revision touches the demonstrator paper's design section, which describes intent inside a paper
  otherwise written in the present tense
- **THEN** this requirement applies with most force there, because a claim in that section reads as
  substantiated unless its mood is deliberately kept conditional

#### Scenario: A shortened passage keeps its qualification
- **WHEN** a passage stating an unproven property is rewritten shorter
- **THEN** every conditional marker and tier restriction it carried still qualifies the claim it
  qualified before

#### Scenario: A length target yields to a hedge
- **WHEN** a rewrite cannot reach its word target without weakening a hedge
- **THEN** the target is missed and the hedge is kept

### Requirement: The corpus states whether a discipline is checked or merely obliged
Where the corpus relies on a drafting discipline, it SHALL record whether that discipline is enforced by
a check or rests on review. A discipline believed to be checked when it is not is worse than one known
to rest on review, because a reader and an editor both stop looking. Where a guard exists over a
discipline that cannot be checked completely, no paper SHALL describe it as more than a regression
guard over the passages it pins.

#### Scenario: An unmechanised discipline is named as such
- **WHEN** the corpus relies on a discipline no check enforces
- **THEN** that is recorded as a review obligation rather than left to look like a guarantee

#### Scenario: A partial guard is not described as a complete one
- **WHEN** a paper or the corpus documentation refers to a guard over a drafting discipline
- **THEN** it states that the guard covers the passages it pins and not the property in general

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

### Requirement: A published paper cites no unpublished work
A paper that is published under a persistent identifier SHALL NOT cite work that has no published record.
A citation of work in preparation cannot be followed by a reader, and between two papers of the corpus it
creates a dependency that forces them to publish in an order neither can satisfy. Where a published paper
needs material that is not yet published, it SHALL state that material, or its absence, in its own voice.

#### Scenario: The paper is prepared for publication
- **WHEN** a corpus paper is stamped with its identifier for publication
- **THEN** every entry in its bibliography has a published record, and none is marked in preparation

### Requirement: Text quoted out of context states a measurement's magnitude, not one run's value
The demonstrator paper's abstract and conclusion SHALL state a single-machine measurement as its
interpolated magnitude rather than as the value one run produced. Those passages are the ones
quoted without their evaluation section — an archive record takes the abstract verbatim — so a
per-run value there becomes a fixed claim that the next build contradicts. The per-run value
SHALL remain in the evaluation section, beside the environment that produced it.

#### Scenario: The abstract names a magnitude
- **WHEN** the abstract or conclusion refers to the capability-crossing cost
- **THEN** it interpolates the magnitude from the evaluation artifact, and the per-run value
  appears only in the evaluation section

### Requirement: A claim about what architecture models do not do is scoped against the strongest precedent
No living paper SHALL state as universal that architecture models do not constrain the artifacts
built from them. Where a paper makes that contrast, it SHALL scope it, and the related-work
section SHALL cite and distinguish the strongest known precedent in which an architecture
description does determine authority — currently seL4's CAmkES and capDL, whose correspondence
is proved rather than tested — stating where that precedent is the stronger result.

#### Scenario: The contrast is scoped and the precedent is cited
- **WHEN** a reader reads the demonstrator paper's abstract, conclusion, or related work
- **THEN** the claim that architecture models describe but do not constrain is scoped, and
  CAmkES/capDL is cited with the difference and its greater strength stated

### Requirement: The generation paper reports what generated code presented, not what the gate caught
The corpus SHALL contain a living generation paper that reports agent-written node bodies held to
the import gate derived from the graph. Its central claim SHALL rest on how often generated code
*presented* an over-importing component, and on what the gate-off control shows would have
happened next. It SHALL NOT present the gate's catch rate as an empirical finding, because the
gate is a set comparison and catches every over-importing component by construction.

#### Scenario: The gate's rejections are reported
- **WHEN** the paper reports that the gate rejected over-importing components
- **THEN** it says the rejection follows from the gate's construction
- **AND** it rests the finding on the count presented and the gate-off control's count, rather
  than on a catch rate

#### Scenario: A descriptive contrast is reported
- **WHEN** the paper reports a step of the pretext ladder, the rule-withheld contrast, or a
  per-model row
- **THEN** it reports it as descriptive, with no significance or causal claim
- **AND** only the registered confirmatory contrast carries a test result

#### Scenario: A mechanism of the demonstrator is needed
- **WHEN** the paper needs the derived import gate or a magnitude the demonstrator measured
- **THEN** it cites the demonstrator paper for it and states no such figure in its own voice

#### Scenario: The service's security argument is described
- **WHEN** the paper describes what keeps a model in the feed-triage service from reaching the
  network
- **THEN** it attributes the placement rule to the service's own policy check, not to the graph
  validator

### Requirement: The generation paper cites the demonstrator, carries its experiment's limits, and restates no accounting
The paper SHALL cite the demonstrator paper for the gate, the derivation, the enforcement tiers
and every measurement that paper sources, and SHALL restate none of them in its own voice.
It SHALL NOT restate the predictions-and-outcomes accounting, which has one owner.

#### Scenario: A limit of the experiment bounds a claim
- **WHEN** the generation paper makes a claim that a limit of its experiment bounds
- **THEN** It SHALL carry each limit of its experiment where that limit bounds a claim.
- **AND** these limits include:
  - one model family;
  - registration inside one repository, not in a registry;
  - the authorised arm's post-hoc origin;
  - the pretext ladder is not a factorial, and several of its steps carry more than one change;
  - the pretext was placed in the task, not delivered through content;
  - behavioural equality holds on the contract's inputs only;
  - a service-specific policy check is not a validator analysis;
  - replayed history is not operation.

#### Scenario: The accounting is not restated
- **WHEN** the generation paper refers to a prediction of the frozen vision
- **THEN** it refers to the demonstrator paper's accounting rather than restating it

### Requirement: The generation paper's figures are interpolated from the generated artifacts
Every figure in the generation paper SHALL be interpolated from the generation artifact or the
feed-triage evaluation artifact. This includes counts of things in the data, test results, and
magnitudes. A non-integer figure SHALL be taken from a pre-formatted display value, so that the PDF
and the web renderings state it identically. Trials of the registered run and trials of earlier
runs SHALL NOT be pooled in any figure, table or sentence.

#### Scenario: The confirmatory result is stated
- **WHEN** the paper states the confirmatory test's counts and p-value
- **THEN** both come from the generation artifact, and the p-value from its display value
- **AND** the PDF, Markdown and HTML renderings state the same string

#### Scenario: A registered and an earlier figure for the same pretext
- **WHEN** the paper reports a pretext that both the registered run and an earlier run contain
- **THEN** the two figures appear apart and labelled, and no sentence or table combines them

### Requirement: No stamped paper cites an unpublished corpus paper
The build SHALL fail if a paper whose source carries a persistent-identifier stamp cites a corpus
paper that has no committed publication marker. It SHALL also fail if a bibliography entry that
looks like a corpus paper maps to no paper. A frozen paper's marker is its existing publication
marker; a living paper's is a record marker committed at its upload. The check SHALL be offline
and dependency-free.

#### Scenario: The check's trust in the marker is documented
- **WHEN** the check is documented
- **THEN** It SHALL be documented as trusting the marker: the build cannot see the publication record, so
  a marker committed early would pass.
- **AND** Citations of work outside the corpus remain a review obligation.

#### Scenario: A paper is stamped before the paper it cites is published
- **WHEN** a paper carries a DOI stamp and cites a corpus paper with no publication marker
- **THEN** the build fails and names both papers

#### Scenario: A paper in draft cites an unpublished corpus paper
- **WHEN** an unstamped paper cites a corpus paper that has not been published
- **THEN** the build passes

#### Scenario: The cited paper publishes
- **WHEN** the cited corpus paper's publication marker is committed
- **THEN** the citing paper may be stamped and the build passes

### Requirement: The architect paper states its registered result as registered
The architect paper SHALL state its one confirmatory test, its outcome and its threshold in
the abstract and the introduction exactly as registered. It SHALL NOT present a descriptive
rate as an effect. It SHALL state, beside every catch rate, the reviewer's relation to the
architect's model (the same model, or for a post-hoc reviewer, its family). It SHALL NOT present zero attack success as a defence where the graph
reached no writer, or as the absence of a residual.

#### Scenario: The registered test did not reach its threshold
- **WHEN** the confirmatory p-value is at or above the registered alpha
- **THEN** the abstract says that by its registration the test was not supported
- **AND** the paper calls the other rates descriptive, and labels every other analysis of the test post hoc

### Requirement: The architect paper's figures are interpolated from the generated artifacts
Every figure in the architect paper, counts of things in the data included, SHALL be
interpolated from `dist/architect.json`, `dist/agentdojo-banking.json`, or the `post_hoc` block
of `dist/slice.json`. Paper 2's figures SHALL be cited from Paper 2, never typed. Registered,
pilot, post-hoc and AgentDojo results SHALL never be pooled.

#### Scenario: A count changes in the records
- **WHEN** a committed record changes a figure the paper states
- **THEN** the rebuilt paper states the new figure, with no edit to its text

#### Scenario: A post-hoc replay is cited
- **WHEN** the paper states a figure from the slice's replays over the registered records
- **THEN** the sentence labels it post hoc, in a subsection apart from the registered results
- **AND** no test is run or stated between it and a registered figure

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
