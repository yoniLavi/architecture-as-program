## ADDED Requirements

### Requirement: The reading paper states the line with its bounds
The paper on which code must be read SHALL state its claim for one destination, for confined nodes, for given answers from outside, and up to the first stop, wherever it states it. It SHALL NOT say that listed code is right once read, that code off the list can only stop a run, or that the line is a new idea.

#### Scenario: The claim in the abstract or the conclusion
- **WHEN** a summary site says that other code cannot change what is sent
- **THEN** the same passage says that this is for the same answers from outside, for isolated steps, and up to the first stop

#### Scenario: The nearest earlier work
- **WHEN** a reader reads the related work
- **THEN** it names the works that had this aim before, and says where theirs is the stronger result

### Requirement: The reading paper reports the attack with what weakens it
Where the paper states that no hostile attempt succeeded, it SHALL state in the same paragraph in how many attempts a contract refused anything, that some attacks were withheld, that the models are of one family, and what of the checker was added or mended since.

#### Scenario: The attack in the body
- **WHEN** the paper gives the count of attempts and successes
- **THEN** these four bounds stand beside it, with the controls

### Requirement: The reading paper gives the share left to read as registered first
The paper SHALL give the registered share before any later one, and SHALL say that faults found since make it too low. It SHALL call every figure for what shortens the lists exploratory, and SHALL NOT set the registered share beside a later one as if they had one starting point.

#### Scenario: Two shares that look alike
- **WHEN** the registered share and one from the later measurements round to the same figure
- **THEN** the text says from what start each was measured

#### Scenario: Our own programs
- **WHEN** the paper gives the share for the authors' own systems
- **THEN** it gives each family's figure, and no median over them alone

### Requirement: The reading paper's figures are interpolated from the generated artifacts
Every figure in the reading paper, counts of things in the data included, SHALL be interpolated from a generated artifact, and what the prose says in words SHALL be held by an assertion. A test SHALL pin the keys that the paper reads.

#### Scenario: A live graph changes
- **WHEN** an edit to a graph changes a list that the paper shows
- **THEN** the build fails until the change is accepted or the paper is revised
